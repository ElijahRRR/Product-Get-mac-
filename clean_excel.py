import pandas as pd
import os
import sys
import glob

# 获取脚本所在目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "产品采集数据")


def _find_latest_excel():
    """自动查找最新的采集 Excel 文件"""
    if not os.path.exists(DATA_DIR):
        return None
    
    # 查找所有 _产品采集.xlsx 文件
    pattern = os.path.join(DATA_DIR, "*_产品采集.xlsx")
    files = glob.glob(pattern)
    
    if not files:
        # 兼容旧版文件名
        old_file = os.path.join(SCRIPT_DIR, "amazon_results.xlsx")
        if os.path.exists(old_file):
            return old_file
        return None
    
    # 按修改时间排序，返回最新的
    files.sort(key=os.path.getmtime, reverse=True)
    return files[0]


def clean_data(source_file=None):
    # 确定输入文件
    if source_file is None:
        if len(sys.argv) > 1:
            source_file = sys.argv[1]
        else:
            source_file = _find_latest_excel()
    
    if not source_file:
        print("❌ 未找到可清洗的 Excel 文件")
        print(f"💡 请将文件放入: {DATA_DIR}")
        print("💡 或使用命令行参数指定: python clean_excel.py <文件路径>")
        return
    
    # 生成输出文件名
    base_name = os.path.splitext(os.path.basename(source_file))[0]
    output_dir = os.path.dirname(source_file) or SCRIPT_DIR
    output_file = os.path.join(output_dir, f"{base_name}_clean.xlsx")

    print(f"📖 正在读取 {source_file} ...")
    try:
        # 读取 Excel，所有列都按字符串读取，防止报错
        df = pd.read_excel(source_file, dtype=str)
        original_count = len(df)

        # 定义垃圾值 (小写)
        bad_values = ["n/a", "nan", "null", "none", "", "kaput"]

        # --- 核心清洗逻辑 ---

        # 步骤 1: 清洗【商品标题】
        # 规则：标题不能为空，且不能在垃圾值列表中
        mask_title_ok = (
                df['商品标题'].notna() &
                (~df['商品标题'].str.lower().str.strip().isin(bad_values))
        )

        # 步骤 2: 清洗【当前价格】(如果您不需要这一步，把下面这行改成 mask_price_ok = True)
        # 规则：价格不能为空，不能是 N/A
        mask_price_ok = (
                df['当前价格'].notna() &
                (~df['当前价格'].str.lower().str.strip().isin(bad_values))
        )

        # 综合筛选：只有 标题好 AND 价格好 的行才保留
        df_clean = df[mask_title_ok & mask_price_ok]

        # --- 结果统计 ---
        cleaned_count = len(df_clean)
        deleted_count = original_count - cleaned_count

        if deleted_count == 0:
            print("\n⚠️ 提示：没有发现任何【标题】或【价格】缺失的数据。")
            print("您的数据质量很高，所有行都包含了有效的标题和价格！")
        else:
            df_clean.to_excel(output_file, index=False)
            print("-" * 30)
            print(f"✅ 严格清洗完成！")
            print(f"原始行数: {original_count}")
            print(f"剩余行数: {cleaned_count}")
            print(f"🗑️ 删除废行: {deleted_count} (标题或价格缺失)")
            print(f"💾 已保存到: {output_file}")
            print("-" * 30)

    except Exception as e:
        print(f"❌ 处理出错: {e}")


if __name__ == "__main__":
    clean_data()