# 测试脚本 - 验证数据加载和分析功能
import sys
import os
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from chb.movie_comment_analysis_main import df, movie_name, movie_id

print("="*50)
print("测试数据加载功能")
print("="*50)

# 测试1: 直接加载数据
test_file = "d:\\TREA\\movie_analysis\\movie_analysis\\chb\\西虹市首富.xlsx"
print(f"\n测试文件: {test_file}")
print(f"文件是否存在: {os.path.exists(test_file)}")

if os.path.exists(test_file):
    try:
        df = pd.read_excel(test_file, parse_dates=["time"])
        print(f"✓ 数据加载成功，共 {len(df)} 条记录")
        print(f"✓ 数据列: {df.columns.tolist()}")
        print(f"✓ 前5行数据:")
        print(df.head())
    except Exception as e:
        print(f"✗ 数据加载失败: {e}")
        import traceback
        traceback.print_exc()
else:
    print("✗ 文件不存在")

# 测试2: 测试文件名解析
print("\n" + "="*50)
print("测试文件名解析")
print("="*50)

test_paths = [
    "D:/TREA/movie_analysis/movie_analysis/chb/西虹市首富.xlsx",
    "d:\\TREA\\movie_analysis\\movie_analysis\\chb\\哪吒之魔童降世.xlsx",
    "流浪地球.xlsx"
]

for path in test_paths:
    base_name = os.path.basename(path)
    if base_name.endswith('.xlsx'):
        name = base_name[:-5]
    elif base_name.endswith('.csv'):
        name = base_name[:-4]
    else:
        name = base_name.split('.')[0]
    print(f"路径: {path}")
    print(f"解析后的电影名: {name}")
    print()

# 测试3: 测试数据分析模块
print("="*50)
print("测试数据分析模块")
print("="*50)

if df is not None and len(df) > 0:
    try:
        from chb.data_analysis import data_analysis
        print("\n开始数据分析...")
        df_result = data_analysis(df)
        print(f"✓ 数据分析成功")
        print(f"✓ 结果数量: {len(df_result)}")
        for i, r in enumerate(df_result):
            print(f"  结果{i}: 类型={type(r)}, 形状={r.shape if hasattr(r, 'shape') else 'N/A'}")
    except Exception as e:
        print(f"✗ 数据分析失败: {e}")
        import traceback
        traceback.print_exc()
else:
    print("✗ 没有数据可分析")

print("\n" + "="*50)
print("测试完成")
print("="*50)