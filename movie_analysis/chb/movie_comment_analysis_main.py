# 调度主模块
import os
import re

from PyQt5 import QtWidgets

from chb.data_analysis import data_analysis
from chb.gen_analy_result import gen_analy_result
from chb.pre_process_data import pre_process_data
from chb.prepare_datat import prepare_data


movie_id = 1211270
movie_name = "哪吒之魔童降世"
df = None

def select_movie(sel_movie_cbx):
    global movie_id  # 提升作用域为全局
    global movie_name

    movie_name = sel_movie_cbx.currentText()
    movie_idx = sel_movie_cbx.currentIndex()

    if movie_idx == 0:
        movie_id = 1211270

    if movie_idx == 1:
        movie_id = 1212592

    print(movie_name, movie_id)


# 下载数据
def down_data(state_label):
    # 1.准备数据
    movie_file = movie_name + ".xlsx"
    if os.path.exists(movie_file):
        print("电影评论文件已经存在")
    else:
        state_label.setText("正在下载数据...")
        prepare_data(movie_id, movie_name)
    state_label.setText("数据准备完毕")


def open_file(MainWindow):
    global movie_name
    global df

    file_name, file_type = QtWidgets.QFileDialog.getOpenFileName(MainWindow, "请导入数据", "",
                                                                 "Excel文件 (*.xlsx);;CSV文件 (*.csv)")  # 设置文件扩展名过滤
    print(f"选择的文件: {file_name}")
    
    # 提取文件名
    if file_name:
        # 方法1: 使用os.path.basename提取文件名，然后去掉扩展名
        import os
        base_name = os.path.basename(file_name)
        print(f"文件名: {base_name}")
        
        # 去掉扩展名
        if base_name.endswith('.xlsx'):
            movie_name = base_name[:-5]  # 去掉.xlsx
        elif base_name.endswith('.csv'):
            movie_name = base_name[:-4]  # 去掉.csv
        else:
            # 尝试用正则匹配
            s = re.search(r'([\u4E00-\u9FA5]+)', base_name)
            if s:
                movie_name = s.group(1)
            else:
                movie_name = base_name.split('.')[0]
        
        print(f"设置电影名: {movie_name}")
        
        # 直接加载数据
        try:
            import pandas as pd
            df = pd.read_excel(file_name, parse_dates=["time"])
            print(f"数据加载成功，共{len(df)}条记录")
            print(f"数据列: {df.columns.tolist()}")
        except Exception as e:
            print(f"数据加载失败: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("未选择文件")


# 数据清洗
def pre_data(state_label):
    # 2.数据预处理
    global df

    df = pre_process_data(movie_name)
    state_label.setText("数据清洗完毕")

# 数据分析
def movie_analysis(wc_view, state_label):
    # 3.各项数据分析
    global df
    if df is None:
        state_label.setText("请先导入数据或下载数据")
        print("数据未加载，无法分析")
        return
    try:
        df_result = data_analysis(df)
        # 4.可视化与生成分析结果
        gen_analy_result(df_result, df, movie_name, wc_view, state_label)
        print("Done")
    except Exception as e:
        state_label.setText(f"分析失败: {str(e)}")
        print(f"分析错误: {e}")

