import sys
import redis
import pandas as pd
import os
import time
import tkinter as tk
from tkinter import filedialog
from scrapy.cmdline import execute

# --- Redis 配置 ---
REDIS_HOST = 'localhost'
REDIS_PORT = 6379
REDIS_KEY = 'amazon:requests'

# --- [新增] 指定保存目录 ---
SAVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "产品采集数据")


def get_user_selected_file():
    root = tk.Tk()
    root.withdraw()
    print("⏳ 正在打开文件选择窗口...")
    file_path = filedialog.askopenfilename(
        title="请选择包含 ASIN 的文件",
        filetypes=[
            ("数据文件", "*.xlsx *.xls *.txt *.csv"),  # 新增 CSV 支持
            ("Excel 文件", "*.xlsx *.xls"),
            ("CSV 文件", "*.csv"),
            ("文本文件", "*.txt"),
            ("所有文件", "*.*")
        ]
    )
    root.destroy()
    return file_path


def load_asins_to_redis(filename):
    if not filename or not os.path.exists(filename):
        return False
    
    asins = []
    print(f"📖 读取文件: {filename}")

    try:
        if filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(filename, dtype=str)
            col_name = next((col for col in df.columns if 'asin' in col.lower()), df.columns[0])
            asins = df[col_name].dropna().astype(str).str.strip().tolist()
        elif filename.endswith('.csv'):
            # 新增 CSV 文件支持
            df = pd.read_csv(filename, dtype=str)
            col_name = next((col for col in df.columns if 'asin' in col.lower()), df.columns[0])
            asins = df[col_name].dropna().astype(str).str.strip().tolist()
        elif filename.endswith('.txt'):
            with open(filename, 'r', encoding='utf-8') as f:
                asins = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"❌ 读取失败: {e}")
        return False

    if not asins:
        print("⚠️ 未找到有效 ASIN")
        return False

    # 过滤有效 ASIN (长度大于 5)
    valid_asins = [asin for asin in asins if len(asin) > 5]
    
    if not valid_asins:
        print("⚠️ 未找到有效 ASIN (长度需大于5)")
        return False

    try:
        r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
        r.ping()
    except redis.ConnectionError:
        print("❌ Redis 连接失败")
        return False

    # 清空旧数据
    r.delete(REDIS_KEY)
    r.delete('amazon_dist:dupefilter')

    print(f"🚀 注入 {len(valid_asins)} 个任务到 Redis ...")

    # 使用 Pipeline 批量注入，提高效率
    pipe = r.pipeline()
    for asin in valid_asins:
        pipe.lpush(REDIS_KEY, f"https://www.amazon.com/dp/{asin}")
    pipe.execute()

    print(f"✅ 批量注入完成")
    return True


def main():
    print("=" * 50)
    print("🤖 亚马逊采集启动器 v3.1")
    print("=" * 50)

    # 1. 确保保存目录存在
    if not os.path.exists(SAVE_DIR):
        print(f"📂 正在创建保存目录: {SAVE_DIR}")
        os.makedirs(SAVE_DIR)

    # 2. 选择文件
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        print(f"📂 [自动运行] 使用命令行指定文件: {input_file}")
    else:
        input_file = get_user_selected_file()
    
    if not input_file:
        return

    # 3. 注入并启动
    if load_asins_to_redis(input_file):
        print("-" * 50)
        print("⚡ 爬虫正在启动...")
        print(f"💾 数据将保存至: {SAVE_DIR}")
        print("-" * 50)
        time.sleep(1)
        execute(["scrapy", "crawl", "amazon_dist", "-s", "LOG_LEVEL=INFO"])


if __name__ == "__main__":
    main()