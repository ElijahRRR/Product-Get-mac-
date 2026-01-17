import pandas as pd
import os

source_file = "amazon_results.xlsx"
output_file = "amazon_results_strict_clean.xlsx"


def clean_data():
    if not os.path.exists(source_file):
        print(f"❌ 找不到文件: {source_file}")
        return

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