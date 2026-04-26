import os
import sys
import re
from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException, Depends, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
import pandas as pd
import hashlib
from datetime import datetime
import shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = "SimHei"
plt.rcParams["axes.unicode_minus"] = False

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chb.web_analysis import (
    preprocess_data, analyze_data, generate_all_results, get_analysis_summary
)

app = FastAPI(title="电影评论分析系统")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
USERS_FILE = os.path.join(BASE_DIR, "users.xlsx")
CHB_DIR = os.path.join(BASE_DIR, "chb")

os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

app.add_middleware(SessionMiddleware, secret_key="movie_analysis_secret_key_2024")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def init_users_file():
    if not os.path.exists(USERS_FILE):
        users_data = {
            "username": ["admin", "user1", "user2"],
            "password": [
                hash_password("admin123"),
                hash_password("123456"),
                hash_password("123456")
            ],
            "role": ["admin", "user", "user"],
            "created_at": [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ]
        }
        df = pd.DataFrame(users_data)
        df.to_excel(USERS_FILE, index=False)


def get_users():
    if not os.path.exists(USERS_FILE):
        init_users_file()
    return pd.read_excel(USERS_FILE)


def save_users(df):
    df.to_excel(USERS_FILE, index=False)


def get_current_user(request: Request):
    username = request.session.get("username")
    if not username:
        return None
    users = get_users()
    user = users[users["username"] == username]
    if user.empty:
        return None
    return user.iloc[0].to_dict()


def require_login(request: Request):
    user = get_current_user(request)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_302_FOUND,
            detail="Please login",
            headers={"Location": "/login"}
        )
    return user


def require_admin(request: Request):
    user = require_login(request)
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    return user


init_users_file()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    user = get_current_user(request)
    if user is None:
        return RedirectResponse(url="/login")
    if user["role"] == "admin":
        return RedirectResponse(url="/admin")
    return RedirectResponse(url="/dashboard")


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    users = get_users()
    user = users[users["username"] == username]

    if user.empty:
        return templates.TemplateResponse("login.html", {"request": request, "error": "用户名不存在"})

    stored_password = user.iloc[0]["password"]
    if hash_password(password) != stored_password:
        return templates.TemplateResponse("login.html", {"request": request, "error": "密码错误"})

    request.session["username"] = username
    return RedirectResponse(url="/", status_code=302)


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request, "error": None})


@app.post("/register")
async def register(request: Request, username: str = Form(...), password: str = Form(...),
                   confirm_password: str = Form(...)):
    if password != confirm_password:
        return templates.TemplateResponse("register.html", {"request": request, "error": "两次密码不一致"})

    if len(username) < 3 or len(username) > 20:
        return templates.TemplateResponse("register.html", {"request": request, "error": "用户名长度应在3-20个字符之间"})

    users = get_users()
    if not users[users["username"] == username].empty:
        return templates.TemplateResponse("register.html", {"request": request, "error": "用户名已存在"})

    new_user = pd.DataFrame({
        "username": [username],
        "password": [hash_password(password)],
        "role": ["user"],
        "created_at": [datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
    })

    users = pd.concat([users, new_user], ignore_index=True)
    save_users(users)

    request.session["username"] = username
    return RedirectResponse(url="/dashboard", status_code=302)


@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login")


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    user = require_login(request)
    if user["role"] == "admin":
        return RedirectResponse(url="/admin")
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user": user,
        "analysis_complete": request.session.get("analysis_complete", False),
        "movie_name": request.session.get("movie_name")
    })


@app.post("/upload")
async def upload_file(request: Request, file: UploadFile = File(...)):
    user = require_login(request)

    if not file.filename.endswith(('.xlsx', '.xls')):
        return JSONResponse(status_code=400, content={"error": "只支持 Excel 文件 (.xlsx, .xls)"})

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_ext = os.path.splitext(file.filename)[1]
    safe_filename = f"upload_{timestamp}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    request.session["uploaded_file"] = safe_filename
    request.session["original_filename"] = file.filename

    match = re.search(r'([\u4E00-\u9FA5]+)', file.filename)
    if match:
        movie_name = match.group(1)
    else:
        movie_name = f"电影_{timestamp}"

    request.session["movie_name"] = movie_name

    return RedirectResponse(url="/dashboard", status_code=302)


@app.post("/analyze")
async def analyze(request: Request):
    user = require_login(request)

    uploaded_file = request.session.get("uploaded_file")
    if not uploaded_file:
        return JSONResponse(status_code=400, content={"error": "请先上传数据文件"})

    file_path = os.path.join(UPLOAD_DIR, uploaded_file)
    if not os.path.exists(file_path):
        return JSONResponse(status_code=400, content={"error": "文件不存在，请重新上传"})

    movie_name = request.session.get("movie_name", "未知电影")

    user_output_dir = os.path.join(OUTPUT_DIR, user["username"])
    os.makedirs(user_output_dir, exist_ok=True)

    try:
        df_clean = preprocess_data(file_path, movie_name)
        df_result = analyze_data(df_clean)
        results = generate_all_results(df_clean, df_result, movie_name, user_output_dir, CHB_DIR)
        summary = get_analysis_summary(df_result, df_clean, movie_name)

        request.session["analysis_complete"] = True
        request.session["results"] = results
        request.session["summary"] = summary

        return RedirectResponse(url="/results", status_code=302)

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"分析过程出错: {str(e)}"})


@app.get("/results", response_class=HTMLResponse)
async def results(request: Request):
    user = require_login(request)

    if not request.session.get("analysis_complete"):
        return RedirectResponse(url="/dashboard")

    results = request.session.get("results", {})
    summary = request.session.get("summary", {})

    return templates.TemplateResponse("results.html", {
        "request": request,
        "user": user,
        "summary": summary,
        "results": results
    })


@app.get("/image/{filename}")
async def get_image(request: Request, filename: str):
    user = require_login(request)
    user_output_dir = os.path.join(OUTPUT_DIR, user["username"])
    file_path = os.path.join(user_output_dir, filename)

    if os.path.exists(file_path):
        return FileResponse(file_path)
    else:
        return FileResponse(os.path.join(OUTPUT_DIR, filename))


@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    user = require_admin(request)
    users = get_users()
    users_list = users.to_dict('records')

    return templates.TemplateResponse("admin.html", {
        "request": request,
        "user": user,
        "users": users_list
    })


@app.post("/admin/add_user")
async def admin_add_user(request: Request, username: str = Form(...), password: str = Form(...),
                         role: str = Form(...)):
    user = require_admin(request)

    users = get_users()
    if not users[users["username"] == username].empty:
        return JSONResponse(status_code=400, content={"error": "用户名已存在"})

    new_user = pd.DataFrame({
        "username": [username],
        "password": [hash_password(password)],
        "role": [role],
        "created_at": [datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
    })

    users = pd.concat([users, new_user], ignore_index=True)
    save_users(users)

    return RedirectResponse(url="/admin", status_code=302)


@app.post("/admin/delete_user/{username}")
async def admin_delete_user(request: Request, username: str):
    user = require_admin(request)

    if username == user["username"]:
        return JSONResponse(status_code=400, content={"error": "不能删除自己的账号"})

    users = get_users()
    users = users[users["username"] != username]
    save_users(users)

    return RedirectResponse(url="/admin", status_code=302)


@app.post("/admin/reset_password/{username}")
async def admin_reset_password(request: Request, username: str, new_password: str = Form(...)):
    user = require_admin(request)

    users = get_users()
    user_idx = users[users["username"] == username].index
    if len(user_idx) == 0:
        return JSONResponse(status_code=400, content={"error": "用户不存在"})

    users.loc[user_idx[0], "password"] = hash_password(new_password)
    save_users(users)

    return RedirectResponse(url="/admin", status_code=302)


@app.post("/admin/update_role/{username}")
async def admin_update_role(request: Request, username: str, role: str = Form(...)):
    user = require_admin(request)

    if username == user["username"]:
        return JSONResponse(status_code=400, content={"error": "不能修改自己的角色"})

    users = get_users()
    user_idx = users[users["username"] == username].index
    if len(user_idx) == 0:
        return JSONResponse(status_code=400, content={"error": "用户不存在"})

    users.loc[user_idx[0], "role"] = role
    save_users(users)

    return RedirectResponse(url="/admin", status_code=302)
