import redis
import subprocess
import time
import sys


def start_test():
    # 1. 连接 Redis
    try:
        r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)
        r.ping()
        print("[INFO] 本机 Redis 连接成功！")
    except Exception as e:
        print(f"[ERROR] 无法连接本机 Redis: {e}")
        return

    # 2. 清空旧队列和指纹，确保 100 个任务全部重新跑
    spider_key = 'amazon:requests'
    r.delete(spider_key)
    r.delete("amazon_dist:dupefilter")
    print(f"[INFO] 已清理 Redis 旧任务和去重指纹库。")

    # 3. 注入你的 100 个 SKU
    target_asins = [
        "B0F3HWP6JB", "B09924416X", "B09WR5RDTJ", "B0FBFTR733", "B09R3T32VS",
        "B0CG9DJ7GG", "B0CKRD7SSC", "B0D3VD82GY", "B0DYTSKZ34", "B0F9PJV2N3",
        "B0FNR79PY4", "B0FK9M78Y7", "B09Z2SSSLL", "B07G8NBBTQ", "B0CJJR2GKQ",
        "B0FX9PHLSP", "B0B4S393Q4", "B0DRCWC5SW", "B09XV3VBCM", "B0D83NYV1V",
        "B0FL7C88JZ", "B0FJWQS8PN", "B01I2TCBVQ", "B0D7HD64SF", "B0D9VXD4MV",
        "B0CCTYMG3Q", "B08C7T1H2B", "B0CLTPQZZ6", "B0DQ7W1C7V", "B0F66L6BNB",
        "B0F6NCDPCG", "B0DFD1R3N3", "B0874FTQHF", "B0D2NYWMMK", "B08MZ5JSWV",
        "B0FK4F36P2", "B0FPWKFJ7V", "B0DJ6ZW497", "B0DZH8PCVX", "B0FDQ27J3B",
        "B0FDQQWYRY", "B0FPWWWN8J", "B07VRQWJV6", "B0D6QVSGBH", "B088D7DZQC",
        "B008FCU9TW", "B09TXFBBTK", "B0CHVN17ZX", "B0DBPP2KVY", "B0DXDNC5XZ",
        "B0FX22TNTY", "B0DLBK68YB", "B0FBWDWBJ7", "B0BTS17C56", "B0CT2YW6JZ",
        "B0D22MLFMD", "B0D9NXM8VL", "B0F1YYJMX6", "B0F7RJGQBK", "B0FF4JYCLV",
        "B0FJC4TQ1K", "B0FT7F6NXK", "B01DACCMO6", "B07WVVGM6S", "B09N9BRGQ4",
        "B0FJLSBMW3", "B0FK37XG45", "B0196B8CMG", "B0F1CQZ8YG", "B0FLJB2NYC",
        "B0FPQNGCKM", "B0778SYMT1", "B0CG1LNJZW", "B07CN3KJFB", "B0BB9TKJ2L",
        "B0CNRNWRBT", "B0DDPXJL8B", "B0DK6M66L4", "B0F13PNFMQ", "B0F6N1TN99",
        "B0FHQR1S7F", "B0FPCTPZ3R", "B0FQ4T1C4S", "B0FT7FK5SC", "B0G1TTWWZN",
        "B00L7Y6OHG", "B07PKMRGM5", "B0DK8HGCXK", "B0F9XYPVKD", "B0978JTT5Q",
        "B0CF1Q4JL3", "B0DDC86GKG", "B0DST5W23V", "B0FX8C924R", "B0DSF8P9S2",
        "B0F7X424HT", "B0FL6K9FV8", "B09CY4Y74Y", "B0C5VPMQ4R","B0DKJL6Y9R",
        "B077DCGVSM",
        "B0F99F5WX6",
        "B0DQCK8J2W",
        "B07WHQF36C",
        "B0D1HBJFJF",
        "B00XM3J9CC",
        "B0FDG9XDN9",
        "B0DH5ZH7TM",
        "B06XR61C6T",
        "B0C6MK9C3P",
        "B002NHTDHO",
        "B010674IW2",
        "B0DXBK8JFN",
        "B0F2MP8RBX",
        "B0FDTFKZP6",
        "B0DCQ5D7YC",
        "B0FMK735KZ",
        "B0F4QZ45FD",
        "B0DG9QYTRX",
        "B0F82XPLD7"
    ]

    print(f"[INFO] 正在向 Redis 注入 {len(target_asins)} 个 SKU...")

    # 批量推送，效率更高
    pipe = r.pipeline()
    for asin in target_asins:
        url = f"https://www.amazon.com/dp/{asin}"
        pipe.lpush(spider_key, url)
    pipe.execute()

    print(f"[INFO] 注入完成！准备启动 16 线程狂暴采集模式...")
    print("-" * 50)
    print("⚠️  请确保 amazon_results.xlsx 已经关闭！")
    print("⚠️  请确保你已经更新了 amazon_dist.py (最新解析版)")
    print("-" * 50)
    time.sleep(2)  # 给 2 秒让你反应一下是否关了 Excel

    # 4. 启动 Scrapy
    try:
        # 使用 -L WARNING 可以让控制台清爽一点，只看报错和关键信息
        # 如果你想看每条抓取日志，改成 -L INFO
        cmd = [sys.executable, "-m", "scrapy", "crawl", "amazon_dist", "-L", "INFO"]
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n[INFO] 用户停止采集。")


if __name__ == "__main__":
    start_test()
