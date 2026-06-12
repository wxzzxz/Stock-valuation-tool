# 在 F:\金融\估值分析 下，conda activate stock 后跑
from src.data_layer import get_balance_sheet, get_income_statement
from src.data_layer.cleaning import cumulative_to_quarterly

bs = get_balance_sheet("600519")
print("资产负债表 列数:", len(bs.columns), "期数:", len(bs))
print("有 report_date 吗:", "report_date" in bs.columns)
print("货币资金列(模糊匹配):", [c for c in bs.columns if "货币资金" in c])
print("应收列(模糊匹配):", [c for c in bs.columns if "应收" in c])

inc = get_income_statement("600519")
rev_col = [c for c in inc.columns if "营业总收入" in c]
print("营业总收入列:", rev_col)
if rev_col and "report_date" in inc.columns:
    s = inc.set_index("report_date")[rev_col[0]].sort_index()
    q = cumulative_to_quarterly(s)
    print("最近4期单季营收(亿):", [round(x/1e8, 1) if x==x else None for x in q.tail(4)])