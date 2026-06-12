"""
==============================================================================
数据源对比测试脚本 v1
==============================================================================

目的
----
对比 3 个候选数据源在 MVP P0 数据上的表现，作为 DATA_SOURCES.md 选型决策的依据。

测试候选
--------
1. akshare              - 最主流的免费 A 股数据库
2. baostock             - 简单纯净的免费替代
3. a-stock-data 直连风格 - mootdx + 腾讯财经 HTTP 直连（无中间封装层）

测试维度（共 5 项）
-----------------
A. 主流场景（贵州茅台 600519）
   1) 2024 年日线行情
   2) 财务数据（净利润、营收、ROE 等）
   3) 公司基本信息（行业、上市日期等）

B. 边界场景
   4) 10 年历史深度（2016 起）—— 你的硬需求
   5) 科创板支持（中芯国际 688981）

依赖安装
--------
    pip install akshare baostock mootdx pandas requests

运行方式
--------
    cd F:\金融\估值分析
    python tests/test_data_sources.py

输出
----
- 控制台打印每项测试的成功/失败/耗时
- 在 tests/ 目录下生成 test_report.md 汇总对比表
"""

import time
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd


# ============================================================================
# 测试配置
# ============================================================================

MAIN_STOCK = "600519"       # 贵州茅台（主流测试标的）
STAR_STOCK = "688981"       # 中芯国际（科创板边界测试）

# 测试日期范围
RECENT_START = "20240101"
RECENT_END = "20241231"
HISTORY_START = "20160101"  # 测 10 年深度


# ============================================================================
# 结果收集器
# ============================================================================

results = []  # 所有测试结果汇总到这里

def record(source: str, test: str, ok: bool, elapsed: float, notes: str = ""):
    """记录一条测试结果。"""
    status = "✅" if ok else "❌"
    print(f"  [{status}] {test:20s} 耗时 {elapsed:5.2f}s  {notes}")
    results.append({
        "数据源": source,
        "测试项": test,
        "成功": ok,
        "耗时(秒)": round(elapsed, 2),
        "备注": notes,
    })


# ============================================================================
# 候选 1: akshare
# ============================================================================

def test_akshare():
    print("\n" + "=" * 70)
    print("【候选 1】akshare —— 最主流的免费 A 股数据库")
    print("=" * 70)

    try:
        import akshare as ak
    except ImportError:
        print("  ⚠️  akshare 未安装，请运行: pip install akshare")
        record("akshare", "安装检查", False, 0, "未安装")
        return

    # ---- 测试 1: 2024 年日线行情 ----
    start = time.time()
    try:
        df = ak.stock_zh_a_hist(
            symbol=MAIN_STOCK,
            period="daily",
            start_date=RECENT_START,
            end_date=RECENT_END,
            adjust="qfq",  # 前复权
        )
        elapsed = time.time() - start
        record("akshare", "日线行情(2024)", True, elapsed,
               f"{len(df)} 行, 字段 {len(df.columns)} 个")
    except Exception as e:
        record("akshare", "日线行情(2024)", False, time.time() - start, str(e)[:80])

    # ---- 测试 2: 财务摘要 ----
    start = time.time()
    try:
        df = ak.stock_financial_abstract(symbol=MAIN_STOCK)
        elapsed = time.time() - start
        record("akshare", "财务摘要", True, elapsed,
               f"{len(df)} 行, 含字段: {df.columns.tolist()[:3]}...")
    except Exception as e:
        record("akshare", "财务摘要", False, time.time() - start, str(e)[:80])

    # ---- 测试 3: 公司基本信息 ----
    start = time.time()
    try:
        df = ak.stock_individual_info_em(symbol=MAIN_STOCK)
        elapsed = time.time() - start
        # 该接口返回 key-value 形式
        info_dict = dict(zip(df["item"], df["value"])) if "item" in df.columns else {}
        industry = info_dict.get("行业", "未知")
        record("akshare", "基本信息", True, elapsed, f"行业: {industry}")
    except Exception as e:
        record("akshare", "基本信息", False, time.time() - start, str(e)[:80])

    # ---- 测试 4: 10 年历史深度 ----
    start = time.time()
    try:
        df = ak.stock_zh_a_hist(
            symbol=MAIN_STOCK,
            period="daily",
            start_date=HISTORY_START,
            end_date=RECENT_END,
            adjust="qfq",
        )
        elapsed = time.time() - start
        # 计算实际跨度
        date_col = df.columns[0]
        days = (pd.to_datetime(df[date_col].iloc[-1]) -
                pd.to_datetime(df[date_col].iloc[0])).days
        years = days / 365.25
        record("akshare", "10年历史深度", True, elapsed,
               f"{len(df)} 行, 实际跨度 {years:.1f} 年")
    except Exception as e:
        record("akshare", "10年历史深度", False, time.time() - start, str(e)[:80])

    # ---- 测试 5: 科创板 ----
    start = time.time()
    try:
        df = ak.stock_zh_a_hist(
            symbol=STAR_STOCK,
            period="daily",
            start_date=RECENT_START,
            end_date=RECENT_END,
            adjust="qfq",
        )
        elapsed = time.time() - start
        record("akshare", "科创板(688981)", True, elapsed, f"{len(df)} 行")
    except Exception as e:
        record("akshare", "科创板(688981)", False, time.time() - start, str(e)[:80])


# ============================================================================
# 候选 2: baostock
# ============================================================================

def test_baostock():
    print("\n" + "=" * 70)
    print("【候选 2】baostock —— 简单纯净的免费替代")
    print("=" * 70)

    try:
        import baostock as bs
    except ImportError:
        print("  ⚠️  baostock 未安装，请运行: pip install baostock")
        record("baostock", "安装检查", False, 0, "未安装")
        return

    # baostock 需要登录会话
    lg = bs.login()
    if lg.error_code != "0":
        record("baostock", "登录", False, 0, lg.error_msg)
        return

    try:
        # ---- 测试 1: 日线行情 ----
        start = time.time()
        try:
            rs = bs.query_history_k_data_plus(
                f"sh.{MAIN_STOCK}",
                "date,code,open,high,low,close,volume,amount,pctChg",
                start_date="2024-01-01",
                end_date="2024-12-31",
                frequency="d",
                adjustflag="2",  # 前复权
            )
            data = []
            while (rs.error_code == "0") and rs.next():
                data.append(rs.get_row_data())
            elapsed = time.time() - start
            record("baostock", "日线行情(2024)", True, elapsed,
                   f"{len(data)} 行")
        except Exception as e:
            record("baostock", "日线行情(2024)", False,
                   time.time() - start, str(e)[:80])

        # ---- 测试 2: 财务数据（利润表） ----
        start = time.time()
        try:
            rs = bs.query_profit_data(code=f"sh.{MAIN_STOCK}", year=2024, quarter=3)
            data = []
            while (rs.error_code == "0") and rs.next():
                data.append(rs.get_row_data())
            elapsed = time.time() - start
            record("baostock", "财务数据(24Q3)", True, elapsed,
                   f"{len(data)} 行, 字段含 ROE/净利润等")
        except Exception as e:
            record("baostock", "财务数据(24Q3)", False,
                   time.time() - start, str(e)[:80])

        # ---- 测试 3: 公司基本信息 ----
        start = time.time()
        try:
            rs = bs.query_stock_basic(code=f"sh.{MAIN_STOCK}")
            data = []
            while (rs.error_code == "0") and rs.next():
                data.append(rs.get_row_data())
            elapsed = time.time() - start
            record("baostock", "基本信息", True, elapsed,
                   f"字段: {rs.fields[:3]}...")
        except Exception as e:
            record("baostock", "基本信息", False,
                   time.time() - start, str(e)[:80])

        # ---- 测试 4: 10 年历史深度 ----
        start = time.time()
        try:
            rs = bs.query_history_k_data_plus(
                f"sh.{MAIN_STOCK}",
                "date,open,close",
                start_date="2016-01-01",
                end_date="2024-12-31",
                frequency="d",
                adjustflag="2",
            )
            data = []
            while (rs.error_code == "0") and rs.next():
                data.append(rs.get_row_data())
            elapsed = time.time() - start
            if data:
                years = (datetime.strptime(data[-1][0], "%Y-%m-%d") -
                         datetime.strptime(data[0][0], "%Y-%m-%d")).days / 365.25
                record("baostock", "10年历史深度", True, elapsed,
                       f"{len(data)} 行, 跨度 {years:.1f} 年")
            else:
                record("baostock", "10年历史深度", False, elapsed, "返回空")
        except Exception as e:
            record("baostock", "10年历史深度", False,
                   time.time() - start, str(e)[:80])

        # ---- 测试 5: 科创板 ----
        start = time.time()
        try:
            rs = bs.query_history_k_data_plus(
                f"sh.{STAR_STOCK}",
                "date,open,close",
                start_date="2024-01-01",
                end_date="2024-12-31",
                frequency="d",
                adjustflag="2",
            )
            data = []
            while (rs.error_code == "0") and rs.next():
                data.append(rs.get_row_data())
            elapsed = time.time() - start
            record("baostock", "科创板(688981)", True, elapsed, f"{len(data)} 行")
        except Exception as e:
            record("baostock", "科创板(688981)", False,
                   time.time() - start, str(e)[:80])

    finally:
        bs.logout()


# ============================================================================
# 候选 3: a-stock-data 直连风格（mootdx + 腾讯 HTTP）
# ============================================================================

def test_a_stock_data_style():
    print("\n" + "=" * 70)
    print("【候选 3】a-stock-data 直连风格 (mootdx + 腾讯 HTTP)")
    print("=" * 70)

    # ---- mootdx 部分：K 线和历史深度 ----
    try:
        from mootdx.quotes import Quotes
    except ImportError:
        print("  ⚠️  mootdx 未安装，请运行: pip install mootdx")
        record("a-stock-data", "mootdx 安装检查", False, 0, "未安装")
        mootdx_ok = False
    else:
        mootdx_ok = True

    if mootdx_ok:
        client = Quotes.factory(market="std")

        # ---- 测试 1: 2024 年日线 ----
        start = time.time()
        try:
            # mootdx 用 offset 控制行数，先粗略要 300 行（一年约 240 个交易日）
            df = client.bars(symbol=MAIN_STOCK, frequency=9, offset=300)
            elapsed = time.time() - start
            record("a-stock-data", "日线行情(mootdx)", True, elapsed,
                   f"{len(df)} 行 (近 300 个交易日)")
        except Exception as e:
            record("a-stock-data", "日线行情(mootdx)", False,
                   time.time() - start, str(e)[:80])

        # ---- 测试 4: 10 年历史深度 ----
        # ⚠️ 关键修复：通达信 TCP 协议单次最多返回 800 根 K 线
        # 即使你传 offset=2500，mootdx 也只会给 800 根。必须分批拉取后拼接。
        # 思路：用 start 参数控制"从倒数第几根开始"，每次拉 800 根，循环 N 次。
        start = time.time()
        try:
            all_bars = []
            batch_size = 800
            cursor = 0          # 从最近一根开始
            max_batches = 5     # 安全阀：最多拉 5 批 = 4000 根 ≈ 16 年
            for batch_idx in range(max_batches):
                df_part = client.bars(
                    symbol=MAIN_STOCK,
                    frequency=9,
                    offset=batch_size,
                    start=cursor,
                )
                if df_part is None or len(df_part) == 0:
                    break
                all_bars.append(df_part)
                cursor += len(df_part)
                if len(df_part) < batch_size:
                    break  # 已经拉到上市初期
            elapsed = time.time() - start
            if all_bars:
                full_df = pd.concat(all_bars, ignore_index=True)
                # mootdx 返回的字段中有 datetime（或 date），取出来算跨度
                date_col = next((c for c in ("datetime", "date") if c in full_df.columns),
                                full_df.columns[-1])
                try:
                    dates = pd.to_datetime(full_df[date_col])
                    years = (dates.max() - dates.min()).days / 365.25
                    record("a-stock-data", "10年历史深度(mootdx)", True, elapsed,
                           f"{len(full_df)} 行 (分 {len(all_bars)} 批), 跨度 {years:.1f} 年")
                except Exception:
                    record("a-stock-data", "10年历史深度(mootdx)", True, elapsed,
                           f"{len(full_df)} 行 (分 {len(all_bars)} 批, 日期列解析失败)")
            else:
                record("a-stock-data", "10年历史深度(mootdx)", False, elapsed, "无数据返回")
        except Exception as e:
            record("a-stock-data", "10年历史深度(mootdx)", False,
                   time.time() - start, str(e)[:80])

        # ---- 测试 5: 科创板 ----
        start = time.time()
        try:
            df = client.bars(symbol=STAR_STOCK, frequency=9, offset=300)
            elapsed = time.time() - start
            record("a-stock-data", "科创板(mootdx)", True, elapsed, f"{len(df)} 行")
        except Exception as e:
            record("a-stock-data", "科创板(mootdx)", False,
                   time.time() - start, str(e)[:80])

    # ---- 腾讯财经 HTTP 部分：PE/PB/市值 ----
    try:
        import requests
    except ImportError:
        print("  ⚠️  requests 未安装，请运行: pip install requests")
        return

    # ---- 测试 2: 估值数据 ----
    start = time.time()
    try:
        url = f"http://qt.gtimg.cn/q=sh{MAIN_STOCK}"
        resp = requests.get(url, timeout=5)
        # 腾讯返回格式: v_sh600519="1~贵州茅台~600519~..."（字段以 ~ 分隔）
        resp.encoding = "gbk"
        text = resp.text
        # 取等号后的字符串，去掉两边引号和分号
        raw = text.split("=", 1)[1].strip().strip('";')
        fields = raw.split("~")
        # 关键字段位置参考 a-stock-data 文档（实测校准）：
        #   3=名称  39=PE(TTM)  46=PB  45=总市值  44=流通市值  43=振幅%
        elapsed = time.time() - start
        pe = fields[39] if len(fields) > 39 else "?"
        pb = fields[46] if len(fields) > 46 else "?"
        mc = fields[45] if len(fields) > 45 else "?"
        record("a-stock-data", "PE/PB/市值(腾讯)", True, elapsed,
               f"PE(TTM)={pe}, PB={pb}, 总市值(亿)={mc}")
    except Exception as e:
        record("a-stock-data", "PE/PB/市值(腾讯)", False,
               time.time() - start, str(e)[:80])

    # ---- 测试 3: 基本信息 ----
    # ⚠️ 关键修复：之前用 f100 取行业是错的，正确字段是 f127
    # 东财 push2 字段码常用速查（实测校准）：
    #   f57=代码  f58=名称  f127=所属行业  f102=市场(沪/深/北)
    #   f173=ROE  f262=上市日期  f128=概念板块  f250=总股本
    start = time.time()
    try:
        fields = "f57,f58,f127,f102,f173,f262,f128,f250"
        url = ("https://push2.eastmoney.com/api/qt/stock/get"
               f"?secid=1.{MAIN_STOCK}&fields={fields}")
        resp = requests.get(url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
        data = resp.json().get("data", {})
        elapsed = time.time() - start
        if not data:
            record("a-stock-data", "基本信息(东财)", False, elapsed,
                   "返回 data 为空，接口可能被限流")
        else:
            name = data.get("f58", "?")
            industry = data.get("f127", "未知")
            market = data.get("f102", "?")
            ipo = data.get("f262", "?")
            record("a-stock-data", "基本信息(东财)", True, elapsed,
                   f"{name} | 行业:{industry} | 市场:{market} | 上市:{ipo}")
    except Exception as e:
        record("a-stock-data", "基本信息(东财)", False,
               time.time() - start, str(e)[:80])

    # 提示：财务数据 a-stock-data 用新浪三表 + mootdx 季报快照，
    # 这里不展开测试，等用户读完 SKILL.md 后再补


# ============================================================================
# 报告生成
# ============================================================================

def generate_report():
    """生成 Markdown 对比报告。"""
    if not results:
        print("\n⚠️  无测试结果")
        return

    df = pd.DataFrame(results)

    # 透视表：行=测试项，列=数据源，值=耗时(秒)+成功标识
    print("\n" + "=" * 70)
    print("汇总")
    print("=" * 70)
    print(df.to_string(index=False))

    # 写入 Markdown 报告
    report_path = Path(__file__).parent / "test_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# 数据源测试报告\n\n")
        f.write(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("## 详细结果\n\n")
        f.write(df.to_markdown(index=False))
        f.write("\n\n## 对比矩阵（耗时秒/成功)\n\n")
        # 构造一个对比矩阵
        pivot = df.pivot_table(
            index="测试项",
            columns="数据源",
            values="耗时(秒)",
            aggfunc="first",
        )
        success_pivot = df.pivot_table(
            index="测试项",
            columns="数据源",
            values="成功",
            aggfunc="first",
        )

        def fmt(value, ok):
            if pd.isna(value):
                return "—"
            mark = "✅" if ok else "❌"
            return f"{mark} {value:.2f}s"

        combined = pivot.copy().astype(object)
        for col in combined.columns:
            for idx in combined.index:
                combined.loc[idx, col] = fmt(
                    pivot.loc[idx, col], success_pivot.loc[idx, col]
                )
        f.write(combined.to_markdown())
        f.write("\n\n## 决策建议（待填写）\n\n")
        f.write("根据上述结果，把选型理由和最终结论写到 `DATA_SOURCES.md`。\n\n")
        f.write("**评估维度**：\n")
        f.write("- 覆盖完整性：哪个能跑通的项最多？\n")
        f.write("- 速度：日常使用是否会被 IO 等待拖慢？\n")
        f.write("- 历史深度：10 年数据能否完整拿到？\n")
        f.write("- 易用性：API 设计是否清晰？\n")

    print(f"\n📄 报告已生成: {report_path}")


# ============================================================================
# 主函数
# ============================================================================

def main():
    print("\n" + "█" * 70)
    print("数据源对比测试")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"主测股票: {MAIN_STOCK}（贵州茅台）  /  科创板边界: {STAR_STOCK}（中芯国际）")
    print("█" * 70)

    test_akshare()
    test_baostock()
    test_a_stock_data_style()

    generate_report()

    print("\n✅ 全部测试完成。下一步：根据 test_report.md 写 DATA_SOURCES.md\n")


if __name__ == "__main__":
    main()
