"""5b-2a akshare 新浪三表本地验证脚本。

目的：确认外部 AI 写的 akshare 新浪三表接口在真实数据上正确——
报告期识别、科目模糊匹配、累计值差分三件事。

⚠️ 运行前请先关闭 VPN/全局代理，否则连不上新浪境内数据源。

运行方式（在 Anaconda Prompt 里逐行复制粘贴）：
    conda activate stock
    cd /d F:\金融\估值分析
    python tests/research/verify_5b2_akshare.py
"""

import sys
from pathlib import Path

import pandas as pd

# 把项目根目录加入 sys.path（脚本在 tests/research/ 下，向上两级是项目根）
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.data_layer import get_balance_sheet, get_income_statement
from src.data_layer.cleaning import cumulative_to_quarterly
from src.exceptions import DataSourceError, DataNotFoundError


def main() -> None:
    print("=" * 60)
    print("5b-2a akshare 新浪三表验证（茅台 600519）")
    print("如果下面报连接错误，请确认已关闭 VPN/代理")
    print("=" * 60)

    try:
        # ---- 1. 资产负债表：报告期识别 + 科目模糊匹配 ----
        print("\n【1】资产负债表 get_balance_sheet('600519')")
        bs = get_balance_sheet("600519")
        print(f"  列数: {len(bs.columns)}  期数: {len(bs)}")
        print(f"  有 report_date 列吗: {'report_date' in bs.columns}")
        cash_cols = [c for c in bs.columns if "货币资金" in c]
        recv_cols = [c for c in bs.columns if "应收" in c]
        goodwill_cols = [c for c in bs.columns if "商誉" in c]
        print(f"  货币资金列(模糊匹配): {cash_cols}")
        print(f"  应收列(模糊匹配): {recv_cols}")
        print(f"  商誉列(模糊匹配): {goodwill_cols}")

        # ---- 2. 利润表：营业总收入 ----
        print("\n【2】利润表 get_income_statement('600519')")
        inc = get_income_statement("600519")
        rev_cols = [c for c in inc.columns if "营业总收入" in c]
        print(f"  列数: {len(inc.columns)}  期数: {len(inc)}")
        print(f"  营业总收入列: {rev_cols}")

        # ---- 3. 累计值差分：最近 4 期单季营收 ----
        print("\n【3】累计值转单季 cumulative_to_quarterly")
        if rev_cols and "report_date" in inc.columns:
            # 先 reset_index 清掉可能的 index.name，再手动构造 series，避免歧义
            sub = inc.reset_index(drop=True)[["report_date", rev_cols[0]]].copy()
            sub = sub.dropna(subset=["report_date"]).sort_values("report_date")
            series = pd.Series(
                sub[rev_cols[0]].to_numpy(),
                index=pd.DatetimeIndex(sub["report_date"]),
            )
            quarterly = cumulative_to_quarterly(series)
            recent = quarterly.tail(4)
            print("  最近 4 期单季营收(亿元):")
            for date, value in recent.items():
                yi = round(value / 1e8, 1) if value == value else None  # NaN 检查
                print(f"    {str(date)[:10]}: {yi}")
        else:
            print("  ⚠️ 缺营业总收入列或 report_date，无法验证差分")

        print("\n" + "=" * 60)
        print("✅ 验证完成。请把以上全部输出复制发给 Claude 判断。")
        print("=" * 60)

    except DataSourceError as e:
        print(f"\n❌ 连接失败: {e}")
        print("   → 请确认已关闭 VPN/代理，然后重新运行。")
    except DataNotFoundError as e:
        print(f"\n❌ 数据未找到: {e}")
    except Exception as e:
        print(f"\n❌ 意外错误: {type(e).__name__}: {e}")
        print("   → 把这个错误信息发给 Claude。")


if __name__ == "__main__":
    main()
