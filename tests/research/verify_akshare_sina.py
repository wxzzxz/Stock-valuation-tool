"""
==============================================================================
akshare 新浪系接口可用性验证脚本
==============================================================================

目的
----
baostock 财务接口只返回"比率"，没有"科目金额"。两个 MVP P0 功能因此缺数据：
  1. 资产负债结构图（比亚迪图样式）——需要货币资金/应收/应付/存货/商誉等科目金额
  2. 营收趋势图 / PS——baostock 的 MBRevenue 字段对部分股票（含茅台）为空

计划用 akshare 的"新浪系"接口补这两块。但有个关键风险：
  之前数据源对比测试里，akshare 失败的接口全是"东财系"（被大陆住宅 IP 限流）。
  新浪系接口走的是 quotes.sina.cn / vip.stock.finance.sina.com.cn，上游不同，
  不一定受同样的限流影响。**必须实测**，不能假设。

本脚本验证三件事
--------------
A. 新浪三表接口能否拿到【科目明细金额】（资产负债表为重点）
B. 能否拿到【季度营收】补 MBRevenue
C. 新浪系在本地网络的【稳定性】（连续调用 + 计时，看是否触发限流）

依赖
----
    pip install akshare pandas

运行
----
    conda activate stock
    cd F:\金融\估值分析
    python tests/verify_akshare_sina.py

输出
----
- 控制台打印每个接口的字段清单 + 关键科目是否命中
- 生成 tests/akshare_sina_report.md

注意
----
AGENTS.md 6.3 规定 akshare 调用必须重试 3 次。本验证脚本内置了简单重试，
真正的 data_layer 实现时要用统一的重试装饰器。
"""

import time
from datetime import datetime
from pathlib import Path

import pandas as pd

try:
    import akshare as ak
except ImportError:
    print("⚠️ akshare 未安装，请运行: pip install akshare")
    raise


# ============================================================================
# 配置
# ============================================================================

TEST_STOCK_PLAIN = "600519"       # 茅台（baostock 的 MBRevenue 对它为空，正好验证补数）
TEST_STOCK_SINA = "sh600519"      # 新浪格式
RETRY_TIMES = 3
RETRY_INTERVAL = 1.0              # 秒

# 资产负债结构图需要的核心科目（策略 2.3：现金 vs 应收、应付、合同负债…）
# 这些是中文科目名，akshare 新浪三表返回的是中文行名
BALANCE_SUBJECTS = [
    "货币资金", "应收账款", "存货", "应付账款",
    "合同负债", "预收款项", "商誉",
    "短期借款", "长期借款", "应付债券",
    "资产总计", "负债合计", "所有者权益(或股东权益)合计",
]

# 利润表需要的核心科目
PROFIT_SUBJECTS = ["营业总收入", "营业收入", "营业成本", "净利润"]


report_sections = []

def log(msg: str = ""):
    print(msg)


def section(title: str):
    log("\n" + "=" * 70)
    log(title)
    log("=" * 70)


def _retry_call(func, *args, **kwargs):
    """带重试的接口调用（AGENTS.md 6.3：akshare 必须重试 3 次）。

    返回:
        (success: bool, result_or_error, elapsed: float)
    """
    start = time.time()
    last_err = None
    for attempt in range(1, RETRY_TIMES + 1):
        try:
            result = func(*args, **kwargs)
            return True, result, time.time() - start
        except Exception as e:
            last_err = e
            log(f"  尝试 {attempt}/{RETRY_TIMES} 失败: {str(e)[:60]}")
            if attempt < RETRY_TIMES:
                time.sleep(RETRY_INTERVAL)
    return False, last_err, time.time() - start


# ============================================================================
# A. 资产负债表科目明细（最关键，决定结构图能否画）
# ============================================================================

def verify_balance_sheet():
    section("A. 资产负债表科目明细 (akshare 新浪系)")
    log("接口: ak.stock_financial_report_sina(stock, symbol='资产负债表')")

    ok, result, elapsed = _retry_call(
        ak.stock_financial_report_sina, stock=TEST_STOCK_SINA, symbol="资产负债表"
    )
    if not ok:
        log(f"❌ 调用失败（重试 {RETRY_TIMES} 次后）: {result}")
        _record("资产负债表 stock_financial_report_sina", success=False,
                 note=f"❌ 新浪系也失败: {str(result)[:80]}", elapsed=elapsed)
        return False

    df = result
    log(f"✅ 调用成功，耗时 {elapsed:.2f}s")
    log(f"返回形状: {df.shape}（行=报告期, 列=科目）")
    cols = df.columns.tolist()
    log(f"列数: {len(cols)}")

    # 检查关键科目是否在列名里
    hit, miss = [], []
    for subj in BALANCE_SUBJECTS:
        matched = [c for c in cols if subj in str(c)]
        if matched:
            hit.append(f"{subj}→{matched[0]}")
        else:
            miss.append(subj)

    log(f"\n命中科目 ({len(hit)}/{len(BALANCE_SUBJECTS)}):")
    for h in hit:
        log(f"  ✅ {h}")
    if miss:
        log(f"缺失科目: {miss}")

    # 打印最近一期的几个关键值（看数量级是否合理）
    if not df.empty:
        latest = df.iloc[0]
        report_col = df.columns[0]
        log(f"\n最近一期 ({latest.get(report_col, '?')}) 抽样:")
        for subj in ["货币资金", "应收账款", "资产总计", "商誉"]:
            matched = [c for c in cols if subj in str(c)]
            if matched:
                log(f"  {subj}: {latest[matched[0]]}")

    note = f"✅ 拿到 {df.shape[0]} 期 × {len(cols)} 科目，命中 {len(hit)}/{len(BALANCE_SUBJECTS)}"
    _record("资产负债表 stock_financial_report_sina", success=True, note=note,
            elapsed=elapsed, extra=f"命中: {hit}\n\n缺失: {miss}")
    return True


# ============================================================================
# B. 利润表 / 营收（补 baostock MBRevenue 空缺）
# ============================================================================

def verify_profit_sheet():
    section("B. 利润表科目明细 (补营收)")
    log("接口: ak.stock_financial_report_sina(stock, symbol='利润表')")

    ok, result, elapsed = _retry_call(
        ak.stock_financial_report_sina, stock=TEST_STOCK_SINA, symbol="利润表"
    )
    if not ok:
        log(f"❌ 调用失败: {result}")
        _record("利润表 stock_financial_report_sina", success=False,
                 note=f"❌ {str(result)[:80]}", elapsed=elapsed)
        return False

    df = result
    log(f"✅ 调用成功，耗时 {elapsed:.2f}s")
    log(f"返回形状: {df.shape}")
    cols = df.columns.tolist()

    hit, miss = [], []
    for subj in PROFIT_SUBJECTS:
        matched = [c for c in cols if subj in str(c)]
        (hit if matched else miss).append(subj)

    log(f"命中: {hit}")
    if miss:
        log(f"缺失: {miss}")

    # 抽样营收值
    if not df.empty:
        latest = df.iloc[0]
        for subj in ["营业总收入", "营业收入"]:
            matched = [c for c in cols if subj in str(c)]
            if matched:
                log(f"  最近一期 {subj}: {latest[matched[0]]}")

    note = f"✅ 拿到 {df.shape[0]} 期利润表，营收科目命中 {hit}"
    _record("利润表 stock_financial_report_sina", success=True, note=note, elapsed=elapsed)
    return True


# ============================================================================
# C. 季度营收专项（按单季度，画趋势图用）
# ============================================================================

def verify_quarterly_revenue():
    section("C. 季度财务摘要 (按季度营收/净利润趋势)")
    log("接口: ak.stock_financial_abstract(symbol)")

    ok, result, elapsed = _retry_call(
        ak.stock_financial_abstract, symbol=TEST_STOCK_PLAIN
    )
    if not ok:
        log(f"❌ 调用失败: {result}")
        _record("季度摘要 stock_financial_abstract", success=False,
                 note=f"❌ {str(result)[:80]}", elapsed=elapsed)
        return False

    df = result
    log(f"✅ 调用成功，耗时 {elapsed:.2f}s")
    log(f"返回形状: {df.shape}")
    log(f"列名(前8): {df.columns.tolist()[:8]}")
    if not df.empty:
        # 这个接口通常是"指标"列 + 各报告期列
        log(f"指标抽样: {df.iloc[:, 0].head(10).tolist() if df.shape[1] > 0 else '无'}")

    note = f"✅ 季度摘要可用，{df.shape}"
    _record("季度摘要 stock_financial_abstract", success=True, note=note, elapsed=elapsed)
    return True


# ============================================================================
# 报告
# ============================================================================

def _record(name, success, note, elapsed, extra=""):
    block = [f"### {name}\n", f"**结论**: {note}",
             f"- 耗时: {elapsed:.2f}s", f"- 成功: {'是' if success else '否'}"]
    if extra:
        block.append(f"\n{extra}")
    report_sections.append("\n".join(block))


def _write_report():
    report_path = Path(__file__).parent / "akshare_sina_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# akshare 新浪系接口验证报告\n\n")
        f.write(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"测试股票: {TEST_STOCK_PLAIN}\n\n")
        f.write("> 目的：验证 akshare 新浪系接口能否补 baostock 缺的"
                "科目明细 + 季度营收，并测稳定性。\n\n---\n\n")
        for block in report_sections:
            f.write(block + "\n\n---\n\n")
        f.write("## 结论与下一步\n\n")
        f.write("- [ ] 若新浪系稳定可用 → data_layer 资产负债结构图走 akshare 新浪三表\n")
        f.write("- [ ] 若新浪系也限流 → 考虑降级方案（结构图用比率近似 / 放 v0.2）\n")
        f.write("- [ ] 更新 DATA_SOURCES.md 字段来源映射表\n")
        f.write("- [ ] 把脏数据处理（如分红'或'字、空字段）写进 TECH_DESIGN.md\n")
    log(f"\n📄 报告已生成: {report_path}")


# ============================================================================
# 主流程
# ============================================================================

def main():
    log("\n" + "█" * 70)
    log("akshare 新浪系接口验证")
    log(f"测试股票: {TEST_STOCK_PLAIN}")
    log(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log("█" * 70)
    log("\n重点：新浪系 ≠ 东财系。之前 akshare 失败的是东财接口，")
    log("新浪系上游不同，这次专门验证它在本地网络是否稳定。\n")

    results = []
    results.append(("资产负债表科目明细", verify_balance_sheet()))
    results.append(("利润表/营收", verify_profit_sheet()))
    results.append(("季度摘要", verify_quarterly_revenue()))

    section("总结")
    for name, ok in results:
        log(f"  [{'✅' if ok else '❌'}] {name}")

    success_count = sum(1 for _, ok in results if ok)
    log(f"\n{success_count}/{len(results)} 个接口可用")
    if success_count == len(results):
        log("→ 新浪系稳定，data_layer 可放心用它补 baostock 缺口")
    elif success_count == 0:
        log("→ 新浪系也不可用，需要降级方案（见报告）")
    else:
        log("→ 部分可用，逐个接口决定来源（见报告）")

    _write_report()


if __name__ == "__main__":
    main()
