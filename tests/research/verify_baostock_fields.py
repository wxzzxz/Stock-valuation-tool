"""
==============================================================================
baostock 数据可得性验证脚本
==============================================================================

目的
----
进入 Build 阶段前，验证 baostock 是否覆盖 MVP 所需的全部财务字段。
对应 PRD.md 第十节"待办与依赖"第 1 项、STRATEGY.md 第五节"数据需求总表"。

为什么要单独验证
--------------
data_layer 的设计依赖"baostock 主、akshare 补"。但 baostock 到底缺哪些字段，
之前的对比测试没细查。如果财务模块要画的 4 张图缺字段，Tech Design 就要返工。
所以在写 Tech Design 之前，先把"哪些字段 baostock 有、哪些要 akshare 补"摸清楚。

验证清单（对应 MVP 财务 + 估值需求）
--------------------------------
A. 利润表字段     → 业绩趋势图、利润现金流图、PE/PS（营收、净利润）
B. 资产负债表字段 → 资产负债结构图、PB（总资产、总负债、净资产、货币资金、应收、商誉…）
C. 现金流量表字段 → 利润现金流图、DCF 预备（经营现金流净额、资本支出）
D. 杜邦/盈利能力  → ROE 图（roeAvg 等）
E. 分红数据       → 分红分析（baostock 是否有 query_dividend_data）
F. 季度可得性     → 能否按季度取（防止年度累加掩盖拐点）
G. 估值快照       → baostock 自带的 peTTM/pbMRQ/psTTM（用于和自算结果交叉验证）

依赖
----
    pip install baostock pandas

运行
----
    conda activate stock
    cd F:\金融\估值分析
    python tests/verify_baostock_fields.py

输出
----
- 控制台打印每个接口返回的字段清单 + 关键字段是否命中
- 生成 tests/baostock_fields_report.md：字段覆盖对照表 + 缺失项 + 建议
"""

import time
from datetime import datetime
from pathlib import Path

import baostock as bs
import pandas as pd


# ============================================================================
# 配置
# ============================================================================

TEST_STOCK = "sh.600519"        # 贵州茅台（财务字段最完整，适合摸字段）
TEST_STOCK_PLAIN = "600519"     # 项目内部格式
PROBE_YEAR = 2024
PROBE_QUARTER = 3               # 用 2024Q3，最新的完整季报


# MVP 财务模块需要的关键字段（按策略需求列出）
# key = baostock 字段名（猜测/待验证），value = 业务含义 + 用途
REQUIRED_FIELDS = {
    "利润表 (query_profit_data)": {
        "MBRevenue": "主营营业收入 → 业绩趋势图 / PS",
        "netProfit": "净利润 → 利润现金流图 / PE",
        "roeAvg": "净资产收益率(平均) → ROE 图",
        "npMargin": "销售净利率 → 杜邦拆解",
        "gpMargin": "销售毛利率 → 定价权判断",
        "totalShare": "总股本 → 市值反算",
        "liqaShare": "流通股本 → 流通市值",
    },
    "资产负债表 (query_balance_data)": {
        "currentRatio": "流动比率",
        "liabilityToAsset": "资产负债率 → 资产负债结构图",
        "assetToEquity": "权益乘数 → 杜邦拆解",
    },
    "现金流量表 (query_cash_flow_data)": {
        "CAToAsset": "流动资产/总资产",
        "cashToLiability": "现金/流动负债",
        "CFOToNP": "经营现金流/净利润 → 利润含金量",
    },
    "盈利能力 (query_growth_data / 杜邦)": {
        "YOYEquity": "净资产同比增长",
        "YOYAsset": "总资产同比增长",
        "YOYNI": "净利润同比增长 → 成长性",
    },
    "估值快照 (query_history_k_data_plus)": {
        "peTTM": "滚动市盈率 → 交叉验证自算 PE",
        "pbMRQ": "市净率 → 交叉验证自算 PB",
        "psTTM": "滚动市销率 → 交叉验证自算 PS",
    },
}


# ============================================================================
# 结果收集
# ============================================================================

report_sections = []   # 每段是 (标题, 文本块)

def log(msg: str = ""):
    print(msg)


def section(title: str):
    log("\n" + "=" * 70)
    log(title)
    log("=" * 70)


# ============================================================================
# 各接口探测
# ============================================================================

def probe_profit():
    """利润表 query_profit_data：拿字段清单 + 关键字段命中情况。"""
    section("A. 利润表 query_profit_data")
    rs = bs.query_profit_data(code=TEST_STOCK, year=PROBE_YEAR, quarter=PROBE_QUARTER)
    fields = rs.fields
    rows = []
    while (rs.error_code == "0") and rs.next():
        rows.append(rs.get_row_data())
    log(f"返回字段 ({len(fields)} 个): {fields}")
    if rows:
        log(f"示例数据: {dict(zip(fields, rows[0]))}")
    _record_section("利润表 query_profit_data", fields, rows)
    return fields


def probe_balance():
    """资产负债表 query_balance_data。"""
    section("B. 资产负债表 query_balance_data")
    rs = bs.query_balance_data(code=TEST_STOCK, year=PROBE_YEAR, quarter=PROBE_QUARTER)
    fields = rs.fields
    rows = []
    while (rs.error_code == "0") and rs.next():
        rows.append(rs.get_row_data())
    log(f"返回字段 ({len(fields)} 个): {fields}")
    if rows:
        log(f"示例数据: {dict(zip(fields, rows[0]))}")
    _record_section("资产负债表 query_balance_data", fields, rows)
    return fields


def probe_cashflow():
    """现金流量表 query_cash_flow_data。"""
    section("C. 现金流量表 query_cash_flow_data")
    rs = bs.query_cash_flow_data(code=TEST_STOCK, year=PROBE_YEAR, quarter=PROBE_QUARTER)
    fields = rs.fields
    rows = []
    while (rs.error_code == "0") and rs.next():
        rows.append(rs.get_row_data())
    log(f"返回字段 ({len(fields)} 个): {fields}")
    if rows:
        log(f"示例数据: {dict(zip(fields, rows[0]))}")
    _record_section("现金流量表 query_cash_flow_data", fields, rows)
    return fields


def probe_growth():
    """成长能力 query_growth_data。"""
    section("D. 成长能力 query_growth_data")
    rs = bs.query_growth_data(code=TEST_STOCK, year=PROBE_YEAR, quarter=PROBE_QUARTER)
    fields = rs.fields
    rows = []
    while (rs.error_code == "0") and rs.next():
        rows.append(rs.get_row_data())
    log(f"返回字段 ({len(fields)} 个): {fields}")
    if rows:
        log(f"示例数据: {dict(zip(fields, rows[0]))}")
    _record_section("成长能力 query_growth_data", fields, rows)
    return fields


def probe_dupont():
    """杜邦指数 query_dupont_data（ROE 拆解，策略 2.3 提到）。"""
    section("E. 杜邦指数 query_dupont_data")
    try:
        rs = bs.query_dupont_data(code=TEST_STOCK, year=PROBE_YEAR, quarter=PROBE_QUARTER)
        fields = rs.fields
        rows = []
        while (rs.error_code == "0") and rs.next():
            rows.append(rs.get_row_data())
        log(f"返回字段 ({len(fields)} 个): {fields}")
        if rows:
            log(f"示例数据: {dict(zip(fields, rows[0]))}")
        _record_section("杜邦指数 query_dupont_data", fields, rows)
        return fields
    except Exception as e:
        log(f"⚠️ query_dupont_data 调用异常: {e}")
        _record_section("杜邦指数 query_dupont_data", [], [], note=f"异常: {e}")
        return []


def probe_dividend():
    """分红数据 query_dividend_data —— 这是 PRD 重点待验证项。"""
    section("F. 分红数据 query_dividend_data（重点验证）")
    try:
        # baostock 分红接口按年查询，yearType 取 'report'（预案公告年）或 'operate'（除权除息年）
        rs = bs.query_dividend_data(code=TEST_STOCK, year="2023", yearType="report")
        fields = rs.fields
        rows = []
        while (rs.error_code == "0") and rs.next():
            rows.append(rs.get_row_data())
        log(f"error_code={rs.error_code}, error_msg={rs.error_msg}")
        log(f"返回字段 ({len(fields)} 个): {fields}")
        if rows:
            log(f"示例数据 (共 {len(rows)} 条): {dict(zip(fields, rows[0]))}")
            note = f"✅ 有分红数据，{len(rows)} 条记录"
        else:
            note = "⚠️ 接口可调用但 2023 report 年无数据返回，需换年份或确认口径"
        _record_section("分红数据 query_dividend_data", fields, rows, note=note)
        return fields
    except Exception as e:
        log(f"❌ query_dividend_data 不存在或异常: {e}")
        _record_section("分红数据 query_dividend_data", [], [],
                        note=f"❌ 异常，可能需用 akshare 补: {e}")
        return []


def probe_valuation_snapshot():
    """估值快照：日线里的 peTTM/pbMRQ/psTTM。"""
    section("G. 估值快照 (日线 peTTM/pbMRQ/psTTM)")
    rs = bs.query_history_k_data_plus(
        TEST_STOCK,
        "date,code,close,peTTM,pbMRQ,psTTM,pcfNcfTTM",
        start_date="2024-12-01",
        end_date="2024-12-31",
        frequency="d",
        adjustflag="3",
    )
    fields = rs.fields
    rows = []
    while (rs.error_code == "0") and rs.next():
        rows.append(rs.get_row_data())
    log(f"返回字段: {fields}")
    if rows:
        log(f"最新一条: {dict(zip(fields, rows[-1]))}")
        note = f"✅ 日线自带估值快照，{len(rows)} 个交易日"
    else:
        note = "⚠️ 无数据"
    _record_section("估值快照 (日线 peTTM/pbMRQ/psTTM)", fields, rows, note=note)
    return fields


def probe_industry():
    """行业分类 query_stock_industry（ROE 横向对比需要）。"""
    section("H. 行业分类 query_stock_industry")
    try:
        rs = bs.query_stock_industry(code=TEST_STOCK)
        fields = rs.fields
        rows = []
        while (rs.error_code == "0") and rs.next():
            rows.append(rs.get_row_data())
        log(f"返回字段: {fields}")
        if rows:
            log(f"示例: {dict(zip(fields, rows[0]))}")
            note = "✅ 有行业分类"
        else:
            note = "⚠️ 无数据"
        _record_section("行业分类 query_stock_industry", fields, rows, note=note)
        return fields
    except Exception as e:
        log(f"⚠️ 异常: {e}")
        _record_section("行业分类 query_stock_industry", [], [], note=f"异常: {e}")
        return []


# ============================================================================
# 报告记录
# ============================================================================

def _record_section(name: str, fields: list, rows: list, note: str = ""):
    """把一个接口的探测结果存进报告。"""
    block = [f"### {name}\n"]
    if note:
        block.append(f"**结论**: {note}\n")
    block.append(f"- 字段数: {len(fields)}")
    block.append(f"- 返回记录数: {len(rows)}")
    block.append(f"- 全部字段: `{', '.join(fields) if fields else '(无)'}`")
    if rows:
        sample = dict(zip(fields, rows[0]))
        block.append(f"- 示例值: `{sample}`")
    report_sections.append("\n".join(block))


def check_required_coverage(all_fields_by_api: dict):
    """对照 REQUIRED_FIELDS，检查关键字段是否命中，生成覆盖表。"""
    section("覆盖检查：MVP 需要的关键字段是否都有")
    coverage_rows = []
    for api_label, field_map in REQUIRED_FIELDS.items():
        # 找到对应 api 实际返回的字段（用模糊匹配 api 名）
        actual = []
        for k, v in all_fields_by_api.items():
            if api_label.split()[0][:3] in k or k in api_label:
                actual = v
                break
        for fname, meaning in field_map.items():
            hit = fname in actual
            mark = "✅" if hit else "❌ 缺失"
            coverage_rows.append((api_label, fname, meaning, mark))
            log(f"  [{mark}] {fname:18s} ({meaning})")

    # 写入报告
    block = ["### MVP 关键字段覆盖表\n",
             "| 接口 | 字段 | 用途 | 是否命中 |",
             "|---|---|---|---|"]
    for api_label, fname, meaning, mark in coverage_rows:
        block.append(f"| {api_label} | `{fname}` | {meaning} | {mark} |")
    report_sections.append("\n".join(block))
    return coverage_rows


# ============================================================================
# 主流程
# ============================================================================

def main():
    log("\n" + "█" * 70)
    log("baostock 数据可得性验证")
    log(f"测试股票: {TEST_STOCK}  探测期: {PROBE_YEAR}Q{PROBE_QUARTER}")
    log(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log("█" * 70)

    lg = bs.login()
    if lg.error_code != "0":
        log(f"❌ 登录失败: {lg.error_msg}")
        return
    log(f"✅ 登录成功 (error_code={lg.error_code})")

    all_fields = {}
    try:
        all_fields["利润表 query_profit_data"] = probe_profit()
        all_fields["资产负债表 query_balance_data"] = probe_balance()
        all_fields["现金流量表 query_cash_flow_data"] = probe_cashflow()
        all_fields["成长能力 query_growth_data"] = probe_growth()
        all_fields["杜邦指数 query_dupont_data"] = probe_dupont()
        all_fields["分红数据 query_dividend_data"] = probe_dividend()
        all_fields["估值快照"] = probe_valuation_snapshot()
        all_fields["行业分类 query_stock_industry"] = probe_industry()

        check_required_coverage(all_fields)
    finally:
        bs.logout()
        log("\n✅ 已登出")

    _write_report()


def _write_report():
    """生成 Markdown 报告。"""
    report_path = Path(__file__).parent / "baostock_fields_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# baostock 数据可得性验证报告\n\n")
        f.write(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"测试股票: {TEST_STOCK}　探测期: {PROBE_YEAR}Q{PROBE_QUARTER}\n\n")
        f.write("> 目的：进入 Build 前确认 baostock 字段覆盖，缺失项决定用 akshare 补。\n")
        f.write("> 对应 PRD.md 第十节、STRATEGY.md 第五节。\n\n")
        f.write("---\n\n")
        for block in report_sections:
            f.write(block + "\n\n---\n\n")
        f.write("## 下一步建议（人工填写）\n\n")
        f.write("- [ ] 标 ❌ 的字段，确认是否真的缺，还是只是字段名猜错了\n")
        f.write("- [ ] 真缺的字段，决定用 akshare 哪个接口补\n")
        f.write("- [ ] 更新 DATA_SOURCES.md，记录最终的字段来源映射\n")
        f.write("- [ ] 商誉字段：query_balance_data 没有明细科目，"
                "若资产负债结构图需要商誉，需用 akshare 财报明细补\n")
    log(f"\n📄 报告已生成: {report_path}")


if __name__ == "__main__":
    main()
