import collections
import os
import numpy as np
import pandas as pd
import jieba
from wordcloud import WordCloud, ImageColorGenerator
import imageio
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = "SimHei"
plt.rcParams["axes.unicode_minus"] = False
plt.switch_backend('agg')

from snownlp import SnowNLP

def preprocess_data(file_path, movie_name):
    print("===================开始数据清洗======================")
    df = pd.read_excel(file_path, parse_dates=["time"])
    df["小时"] = df["time"].map(lambda x: int(x.strftime("%H")))
    df = df.drop_duplicates()
    print("数据去重完毕")
    df = df.dropna(subset=["cityName"])
    df = df.dropna(subset=["gender"])
    print("去除空值完毕")
    print("===================数据清洗完毕======================")
    return df


def analyze_data(df_comment):
    print("===================开始数据分析======================")
    df_comment_list = []
    df_score = df_comment.groupby(["cityName"])['score']
    df_gen_score = df_comment.groupby(["gender"])['score']
    df_time_score = df_comment.groupby(["time"])['time']
    time_count = df_comment.groupby("小时")["nick"].agg(['count'])

    comment_gender_sum = df_gen_score.agg(['sum'])
    df_comment_list.append(comment_gender_sum)
    comment_time_count = df_time_score.agg(['count'])
    comment_score_mean_count = df_score.agg(['mean', 'count'])

    comment_score_mean_count.reset_index(inplace=True)
    comment_score_mean_count['mean'] = round(comment_score_mean_count['mean'], 2)
    df_comment_list.append(comment_score_mean_count)
    df_comment_list.append(comment_time_count)

    df_score = df_comment.groupby(["score"])
    df_score_nick = df_score["nick"]
    score_count = df_score_nick.agg(['count'])
    df_comment_list.append(score_count)
    df_comment_list.append(time_count)
    print("===================数据分析完毕======================")
    return df_comment_list


def generate_wordcloud(df_source, movie_name, output_dir, bg_image_dir):
    full_comment = " ".join(df_source["content"].astype(str))
    word_list = []
    words_gen = jieba.cut_for_search(full_comment)
    for w in words_gen:
        word_list.append(w)
    word_list = [k for k in word_list if len(k) > 1]

    if movie_name == "流浪地球":
        bg_path = os.path.join(bg_image_dir, "地球图片.jpg")
    elif movie_name == "大话西游":
        bg_path = os.path.join(bg_image_dir, "星爷.jpg")
    elif movie_name == "哪吒之魔童降世":
        bg_path = os.path.join(bg_image_dir, "哪吒.jpg")
    else:
        bg_path = os.path.join(bg_image_dir, "草莓.jpg")

    if os.path.exists(bg_path):
        bg_color = imageio.imread(bg_path)
    else:
        bg_color = None

    wc_params = {
        'background_color': 'white',
        'max_words': 200,
        'max_font_size': 300,
        'font_path': "simfang",
        'random_state': 42,
    }
    if bg_color is not None:
        wc_params['mask'] = bg_color

    wc = WordCloud(**wc_params)

    counter = collections.Counter(word_list)
    wc.generate_from_frequencies(counter)

    if bg_color is not None:
        image_colors = ImageColorGenerator(bg_color)
        wc = wc.recolor(color_func=image_colors)

    output_path = os.path.join(output_dir, f"{movie_name}词云.jpg")
    wc.to_file(output_path)
    return output_path


def draw_scatter_plot(df_result, movie_name, output_dir):
    city_result = df_result[1]
    city_main = city_result.sort_values("count", ascending=False)[0:10]

    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.array(city_main['count'].tolist())
    y = np.array(city_main['mean'].tolist())
    colors = y * 10
    area = y * 100

    scatter = ax.scatter(x, y, marker="o", s=area, c=colors, alpha=0.6)
    ax.set_title("城市评论数量与评分关系图", loc="center", fontsize=14)

    for a, b in zip(x, y):
        ax.text(a, b, b, ha="center", va="center", fontsize=10, color="white",
                bbox=dict(boxstyle='round,pad=0.3', facecolor='blue', alpha=0.5))
    ax.set_xlabel('评论数量', fontsize=12)
    ax.set_ylabel('平均分', fontsize=12)
    ax.grid(False)
    plt.tight_layout()

    output_path = os.path.join(output_dir, f"{movie_name}scatter.jpg")
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def draw_score_bar(df_result, movie_name, output_dir):
    score_result = df_result[3]
    fig, ax = plt.subplots(figsize=(10, 6))

    x = np.array(score_result.index)
    y = np.array(score_result['count'].tolist())

    bars = ax.bar(x, y, color="#3498db", label="评分数量")
    ax.set_title(f"{movie_name} 评分统计", loc="center", fontsize=14)

    for a, b in zip(x, y):
        ax.text(a, b, str(b), ha="center", va="bottom", fontsize=11)

    ax.set_xlabel('星级', fontsize=12)
    ax.set_ylabel('数量', fontsize=12)
    ax.set_xticks(np.arange(0, 6, 1))
    ax.legend()
    plt.tight_layout()

    output_path = os.path.join(output_dir, f"{movie_name}bar.jpg")
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def draw_city_analysis(df_result, movie_name, output_dir):
    city_result = df_result[1]
    city_main = city_result.sort_values("count", ascending=False)[0:10]

    fig, ax1 = plt.subplots(figsize=(12, 7))
    x = city_main['cityName'].tolist()
    y1 = city_main['mean'].tolist()
    y2 = city_main['count'].tolist()

    ax2 = ax1.twinx()
    bars = ax1.bar(x, y2, color="#3498db", label="评论数量", alpha=0.7)
    line = ax2.plot(x, y1, color="#e74c3c", linestyle="solid", linewidth=2, marker="o", markersize=8,
                    label="平均评分")

    ax1.set_title(f"{movie_name} - TOP10城市评论数量与平均评分", loc="center", fontsize=14)

    for a, b in zip(x, y1):
        ax2.text(a, b, str(b), ha="center", va="bottom", fontsize=11, color="#e74c3c")
    for a, b in zip(x, y2):
        ax1.text(a, b, str(b), ha="center", va="bottom", fontsize=11, color="#3498db")

    ax1.set_xlabel('城市', fontsize=12)
    ax1.set_ylabel('评论数量', fontsize=12)
    ax2.set_ylabel('平均评分', fontsize=12)
    ax1.set_xticks(np.arange(0, 10, 1))

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")
    plt.tight_layout()

    output_path = os.path.join(output_dir, f"{movie_name}bar_plot.jpg")
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def draw_gender_pie(df_result, movie_name, output_dir):
    gender_result = df_result[0]
    fig, ax = plt.subplots(figsize=(10, 7))

    x = np.array(gender_result['sum'])
    labels = []
    for idx in gender_result.index:
        if idx == 1:
            labels.append("男")
        elif idx == 2:
            labels.append("女")
        else:
            labels.append(f"未知({idx})")

    colors = ['#3498db', '#e74c3c']
    explode = [0.05, 0]

    ax.pie(x, labels=labels, autopct="%.1f%%", explode=explode, radius=1.0,
           labeldistance=1.1, colors=colors, shadow=True, startangle=90)
    ax.set_title(f"{movie_name} 评分男女占比", loc="center", fontsize=14)
    plt.tight_layout()

    output_path = os.path.join(output_dir, f"{movie_name}pie.jpg")
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def draw_time_stackplot(df_result, movie_name, output_dir):
    time_result = df_result[4]
    fig, ax = plt.subplots(figsize=(12, 7))

    x = np.array(time_result.index)
    y = np.array(time_result['count'].tolist())

    ax.stackplot(x, y, labels=["评论数量"], colors=['#3498db'], alpha=0.7)
    ax.set_title("评论数量与时间的关系图", loc="center", fontsize=14)
    ax.set_xlabel('时间/小时', fontsize=12)
    ax.set_ylabel('评论数量', fontsize=12)
    ax.grid(True, alpha=0.3)
    ax.legend()
    plt.tight_layout()

    output_path = os.path.join(output_dir, f"{movie_name}stack.jpg")
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def sentiment_analysis(df_comment, movie_name, output_dir):
    print("===================开始情感分析======================")
    comments = df_comment["content"].astype(str).tolist()

    positive = 0
    negative = 0
    neutral = 0
    sentiment_details = []

    for idx, comment in enumerate(comments):
        try:
            s = SnowNLP(comment)
            sentiment = s.sentiments

            if sentiment > 0.6:
                positive += 1
                sentiment_details.append({"comment": comment[:50] + ("..." if len(comment) > 50 else ""),
                                          "sentiment": "正向", "score": round(sentiment, 3)})
            elif sentiment < 0.4:
                negative += 1
                sentiment_details.append({"comment": comment[:50] + ("..." if len(comment) > 50 else ""),
                                          "sentiment": "负向", "score": round(sentiment, 3)})
            else:
                neutral += 1
                sentiment_details.append({"comment": comment[:50] + ("..." if len(comment) > 50 else ""),
                                          "sentiment": "中性", "score": round(sentiment, 3)})
        except:
            neutral += 1

    total = positive + negative + neutral
    print(f"情感分析结果: 正向={positive}, 负向={negative}, 中性={neutral}")

    fig, ax = plt.subplots(figsize=(10, 7))
    labels = ['正向', '负向', '中性']
    sizes = [positive, negative, neutral]
    colors = ['#27ae60', '#e74c3c', '#f39c12']
    explode = [0.05, 0, 0]

    ax.pie(sizes, labels=labels, autopct="%.1f%%", explode=explode, radius=1.0,
           labeldistance=1.1, colors=colors, shadow=True, startangle=90)
    ax.set_title(f"{movie_name} 评论情感倾向分析", loc="center", fontsize=14)
    plt.tight_layout()

    output_path = os.path.join(output_dir, f"{movie_name}sentiment.jpg")
    fig.savefig(output_path)
    plt.close(fig)

    sentiment_stats = {
        "positive": positive,
        "negative": negative,
        "neutral": neutral,
        "total": total,
        "positive_pct": round(positive / total * 100, 1) if total > 0 else 0,
        "negative_pct": round(negative / total * 100, 1) if total > 0 else 0,
        "neutral_pct": round(neutral / total * 100, 1) if total > 0 else 0,
        "details": sentiment_details[:50],
        "pie_chart": output_path
    }

    print("===================情感分析完毕======================")
    return sentiment_stats


def generate_all_results(df_source, df_result, movie_name, output_dir, bg_image_dir):
    print("===================开始生成所有结果======================")

    results = {}

    results['wordcloud'] = generate_wordcloud(df_source, movie_name, output_dir, bg_image_dir)
    results['city_analysis'] = draw_city_analysis(df_result, movie_name, output_dir)
    results['gender_pie'] = draw_gender_pie(df_result, movie_name, output_dir)
    results['score_bar'] = draw_score_bar(df_result, movie_name, output_dir)
    results['scatter'] = draw_scatter_plot(df_result, movie_name, output_dir)
    results['time_stack'] = draw_time_stackplot(df_result, movie_name, output_dir)
    results['sentiment'] = sentiment_analysis(df_source, movie_name, output_dir)

    print("===================所有结果生成完毕======================")
    return results


def get_analysis_summary(df_result, df_source, movie_name):
    summary = {
        "movie_name": movie_name,
        "total_comments": len(df_source),
        "unique_users": df_source['nick'].nunique(),
        "score_stats": {
            "mean": round(df_source['score'].mean(), 2),
            "median": df_source['score'].median(),
            "max": df_source['score'].max(),
            "min": df_source['score'].min()
        },
        "gender_stats": {},
        "top_cities": [],
        "time_stats": {}
    }

    gender_result = df_result[0]
    for idx in gender_result.index:
        gender_label = "男" if idx == 1 else "女" if idx == 2 else f"未知({idx})"
        summary["gender_stats"][gender_label] = int(gender_result.loc[idx, 'sum'])

    city_result = df_result[1]
    top_cities = city_result.sort_values("count", ascending=False)[0:5]
    for _, row in top_cities.iterrows():
        summary["top_cities"].append({
            "city": row['cityName'],
            "count": int(row['count']),
            "avg_score": round(row['mean'], 2)
        })

    time_result = df_result[4]
    summary["time_stats"]["peak_hour"] = int(time_result['count'].idxmax())
    summary["time_stats"]["peak_count"] = int(time_result['count'].max())

    return summary
