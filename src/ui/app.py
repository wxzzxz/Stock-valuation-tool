"""Streamlit 应用入口 —— 单股研究面板。

进度：
  5a   ✅ 骨架
  5b-1 ✅ 估值面板（PE/PB/PS 分位图）—— 首个端到端闭环
  5b-2 ✅ 财务面板（4 张图）
  5c   ✅ 股价面板（实时估值 + K线）
  5d   ✅ 定性研究表单 + 缓存打磨

运行方式:
    conda activate stock
    cd F:\金融\估值分析
    streamlit run src/ui/app.py
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

# 把项目根目录加入 sys.path，确保 `streamlit run src/ui/app.py` 时能 import src.*
# （streamlit 不像 pytest 那样自动注入项目根路径，必须手动加）
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import streamlit as st

from src.config import ensure_data_dirs
from src.data_layer import (
    get_daily_klines,
    get_realtime_valuation,
    get_valuation_series,
    get_stock_basic,
    get_industry,
    is_tradable,
)
from src.data_layer.codes import normalize, detect_market
from src.exceptions import (
    InvalidStockCodeError,
    DataNotFoundError,
    DataSourceError,
)
from src.research import load_research, save_research
from src.ui.components.kline_chart import build_kline_figure
from src.screening.financial_charts import (
    prepare_balance_structure,
    prepare_profit_cashflow,
    prepare_revenue_trend,
    prepare_roe,
)
from src.ui.components.balance_structure_chart import build_balance_structure_figure
from src.ui.components.profit_cashflow_chart import build_profit_cashflow_figure
from src.ui.components.revenue_trend_chart import build_revenue_trend_figure
from src.ui.components.roe_chart import build_roe_figure
from src.ui.components.valuation_chart import build_valuation_figure
from src.valuation.relative import recommend_metric

# 确保缓存目录存在
ensure_data_dirs()

# 估值指标配置：(数据列名, 显示名)
_METRICS = [
    ("pe_ttm", "PE(TTM)"),
    ("pb", "PB"),
    ("ps_ttm", "PS(TTM)"),
]

# 温度标签 → 颜色
_LABEL_COLOR = {"偏低": "green", "合理": "gray", "偏高": "red"}
_KLINE_HISTORY_DAYS = 365
_YUAN_PER_YI = 1e8
_PRICING_POWER_OPTIONS = ["", "是", "否", "不知道"]
_INDUSTRY_CYCLE_OPTIONS = ["", "导入", "成长", "成熟", "衰退"]
_COMPETITION_OPTIONS = ["", "百舸争流", "一超多强", "巨头垄断"]
_CHAIN_POSITION_OPTIONS = ["", "前端", "中端", "后端"]


@st.cache_data(show_spinner="正在拉取数据...", ttl=3600)
def _load_valuation(code: str):
    """带缓存地拉取估值序列（避免每次交互重新请求）。"""
    return get_valuation_series(code)


@st.cache_data(ttl=3600)
def _load_basic(code: str):
    """带缓存地拉取基本信息 + 行业。"""
    basic = get_stock_basic(code)
    try:
        industry = get_industry(code)
    except (DataNotFoundError, DataSourceError):
        industry = "未知"
    return basic, industry


@st.cache_data(show_spinner="正在拉取财务数据...", ttl=3600)
def _load_financial_charts(code: str):
    """带缓存地准备财务 4 张图数据。"""
    return {
        "revenue_trend": prepare_revenue_trend(code),
        "profit_cashflow": prepare_profit_cashflow(code),
        "balance_structure": prepare_balance_structure(code),
        "roe": prepare_roe(code),
    }


@st.cache_data(show_spinner="正在拉取 K 线数据...", ttl=3600)
def _load_kline(code: str):
    """带缓存地拉取近一年日线 K 线。"""
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=_KLINE_HISTORY_DAYS)).strftime("%Y-%m-%d")
    return get_daily_klines(code, start_date, end_date)


def main() -> None:
    """渲染主页面。"""
    st.set_page_config(page_title="股票估值分析工具", page_icon="📈", layout="wide")

    st.title("📈 股票估值分析工具")
    st.caption("单只股票研究辅助 · 价值投资两步法 · MVP v0.1（5d MVP 完成）")

    # ---- 股票代码输入 ----
    raw_code = st.text_input(
        "股票代码",
        value="600519",
        help="输入 6 位 A 股代码，如 600519（贵州茅台）。支持 sh.600519 等格式。",
    )

    if not raw_code:
        st.info("请输入股票代码开始研究。")
        return

    # ---- 代码归一化 ----
    try:
        code = normalize(raw_code)
        market = detect_market(code)
    except InvalidStockCodeError as e:
        st.error(f"代码格式有误：{e}")
        return

    # ---- ST/退市过滤（screening 第一道，STRATEGY.md 2.4）----
    try:
        if not is_tradable(code):
            st.warning(f"⚠️ {code} 可能是 ST / 退市股，MVP 阶段不参与估值分析。")
            return
    except DataSourceError as e:
        st.error(f"数据获取失败：{e}")
        return

    # ---- ① 基本信息 ----
    _render_basic_info(code, market)

    st.divider()

    # ---- ② 估值面板（首个端到端闭环）----
    _render_valuation_panel(code)

    st.divider()

    # ---- ③ 股价面板 ----
    _render_price_panel(code)

    st.divider()

    # ---- ④ 财务面板 ----
    _render_financial_panel(code)

    st.divider()

    # ---- ⑤ 定性研究表单 ----
    _render_research_form(code)

    st.divider()
    st.caption("⚠️ 本工具仅供个人学习研究，输出不构成投资建议。")


def _render_basic_info(code: str, market: str) -> None:
    """① 基本信息条。"""
    st.subheader("① 基本信息")
    market_name = {"sh": "上海", "sz": "深圳", "bj": "北交所"}.get(market, market)
    try:
        basic, industry = _load_basic(code)
    except (DataNotFoundError, DataSourceError) as e:
        st.error(f"基本信息获取失败：{e}")
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("股票", f"{basic.get('code_name', '?')}")
    col2.metric("代码", f"{code}（{market_name}）")
    col3.metric("行业", industry or "未知")
    col4.metric("上市日期", basic.get("ipo_date", "?"))


def _render_valuation_panel(code: str) -> None:
    """② 估值面板：PE/PB/PS 三个分位图 + 温度结论。"""
    st.subheader("② 估值面板 · 相对估值分位")

    try:
        df = _load_valuation(code)
    except DataNotFoundError as e:
        st.error(f"未找到估值数据：{e}")
        return
    except DataSourceError as e:
        st.error(f"数据获取失败：{e}")
        return

    # 三个指标各画一张图，用 tab 切换
    tabs = st.tabs([name for _, name in _METRICS])
    for tab, (col, name) in zip(tabs, _METRICS):
        with tab:
            if col not in df.columns:
                st.info(f"{name} 数据缺失。")
                continue
            fig, summary = build_valuation_figure(df, col, name)

            # 文字结论
            if summary["current"] is None:
                st.info(f"{name} 无有效数据（可能长期为负或缺失）。")
            else:
                label = summary["label"]
                color = _LABEL_COLOR.get(label, "gray")
                c1, c2, c3, c4 = st.columns(4)
                c1.metric(f"当前 {name}", summary["current"])
                c2.metric("8年均值", summary["mean"])
                c3.metric("低估线 / 高估线", f"{summary['low']} / {summary['high']}")
                c4.markdown(
                    f"**估值温度**　:{color}[{label or '—'}]",
                )
            st.plotly_chart(fig, use_container_width=True)


def _render_financial_panel(code: str) -> None:
    """④ 财务面板：业绩趋势 / 利润现金流 / 资产负债结构 / ROE。"""
    st.subheader("④ 财务面板")

    try:
        chart_data = _load_financial_charts(code)
    except DataNotFoundError as e:
        st.error(f"未找到财务数据：{e}")
        return
    except DataSourceError as e:
        st.error(f"财务数据获取失败：{e}")
        return

    tabs = st.tabs(["业绩趋势", "利润现金流", "资产负债结构", "ROE"])
    with tabs[0]:
        st.plotly_chart(
            build_revenue_trend_figure(chart_data["revenue_trend"]),
            use_container_width=True,
        )
    with tabs[1]:
        st.plotly_chart(
            build_profit_cashflow_figure(chart_data["profit_cashflow"]),
            use_container_width=True,
        )
    with tabs[2]:
        st.plotly_chart(
            build_balance_structure_figure(chart_data["balance_structure"]),
            use_container_width=True,
        )
    with tabs[3]:
        st.plotly_chart(build_roe_figure(chart_data["roe"]), use_container_width=True)


def _render_price_panel(code: str) -> None:
    """③ 股价面板：实时估值 + 推荐指标 + K 线。"""
    st.subheader("③ 股价面板 · 实时估值与 K 线")

    try:
        realtime = get_realtime_valuation(code)
        _, industry = _load_basic(code)
    except DataNotFoundError as e:
        st.error(f"未找到实时估值数据：{e}")
        return
    except DataSourceError as e:
        st.error(f"实时估值获取失败：{e}")
        return

    recommended = recommend_metric(industry or "")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("实时股价", _format_price(realtime.get("price")))
    c2.metric("实时 PE(TTM)", _format_number(realtime.get("pe_ttm")))
    c3.metric("实时 PB", _format_number(realtime.get("pb")))
    c4.metric("总市值", _format_yi(realtime.get("market_cap")))
    c5.metric("推荐关注", recommended)

    pct_change = _format_percent(realtime.get("pct_change"))
    turnover = _format_percent(realtime.get("turnover_rate"))
    st.caption(f"涨跌幅：{pct_change}　换手率：{turnover}　实时估值来源：腾讯财经 HTTP")

    try:
        kline_df = _load_kline(code)
    except DataNotFoundError as e:
        st.error(f"未找到 K 线数据：{e}")
        return
    except DataSourceError as e:
        st.error(f"K 线数据获取失败：{e}")
        return

    st.plotly_chart(build_kline_figure(kline_df), use_container_width=True)


def _render_research_form(code: str) -> None:
    """⑤ 定性研究表单：人工填写 Checklist 维度，并保存为本地 JSON。"""
    st.subheader("⑤ 定性研究表单")

    data = load_research(code)
    company = data.get("company", {})
    industry = data.get("industry", {})
    notes = data.get("notes", {})

    with st.form(key=f"research_form_{code}"):
        st.markdown("**公司与产品**")
        mission_vision = st.text_area(
            "使命与愿景",
            value=company.get("mission_vision", ""),
            height=90,
        )
        core_products = st.text_area(
            "核心产品",
            value=company.get("core_products", ""),
            height=90,
        )
        pricing_power = st.selectbox(
            "是否有定价权",
            _PRICING_POWER_OPTIONS,
            index=_option_index(_PRICING_POWER_OPTIONS, company.get("pricing_power", "")),
        )
        market_analysis = st.text_area(
            "市场分析",
            value=company.get("market_analysis", ""),
            height=110,
        )
        ownership = st.text_area(
            "股权架构 / 管理层",
            value=company.get("ownership", ""),
            height=90,
        )

        st.markdown("**行业与竞争**")
        c1, c2, c3 = st.columns(3)
        with c1:
            cycle = st.selectbox(
                "行业周期",
                _INDUSTRY_CYCLE_OPTIONS,
                index=_option_index(_INDUSTRY_CYCLE_OPTIONS, industry.get("cycle", "")),
            )
        with c2:
            competition = st.selectbox(
                "竞争格局",
                _COMPETITION_OPTIONS,
                index=_option_index(_COMPETITION_OPTIONS, industry.get("competition", "")),
            )
        with c3:
            chain_position = st.selectbox(
                "微笑曲线位置",
                _CHAIN_POSITION_OPTIONS,
                index=_option_index(_CHAIN_POSITION_OPTIONS, industry.get("chain_position", "")),
            )

        bargaining_power = st.text_area(
            "上下游议价能力",
            value=industry.get("bargaining_power", ""),
            height=90,
        )

        st.markdown("**结论与待验证**")
        risks = st.text_area("主要风险", value=notes.get("risks", ""), height=90)
        open_questions = st.text_area(
            "待验证问题",
            value=notes.get("open_questions", ""),
            height=90,
        )
        summary = st.text_area("研究小结", value=notes.get("summary", ""), height=110)

        submitted = st.form_submit_button("保存定性研究")

    if submitted:
        save_research(
            code,
            {
                "company": {
                    "mission_vision": mission_vision,
                    "core_products": core_products,
                    "pricing_power": pricing_power,
                    "market_analysis": market_analysis,
                    "ownership": ownership,
                },
                "industry": {
                    "cycle": cycle,
                    "competition": competition,
                    "chain_position": chain_position,
                    "bargaining_power": bargaining_power,
                },
                "notes": {
                    "risks": risks,
                    "open_questions": open_questions,
                    "summary": summary,
                },
            },
        )
        st.success("定性研究已保存到本地 JSON。")

    updated_at = data.get("updated_at")
    if updated_at:
        st.caption(f"上次保存：{updated_at}")


def _option_index(options: list[str], value: str) -> int:
    """返回 selectbox 默认选项索引。"""
    return options.index(value) if value in options else 0


def _format_price(value: object) -> str:
    """格式化价格，仅 UI 层加单位。"""
    if value is None:
        return "—"
    return f"{float(value):.2f} 元"


def _format_number(value: object) -> str:
    """格式化估值倍数。"""
    if value is None:
        return "—"
    return f"{float(value):.2f}"


def _format_yi(value: object) -> str:
    """把底层元单位金额显示为亿元。"""
    if value is None:
        return "—"
    return f"{float(value) / _YUAN_PER_YI:.2f} 亿"


def _format_percent(value: object) -> str:
    """把底层小数显示为百分数。"""
    if value is None:
        return "—"
    return f"{float(value) * 100:.2f}%"


if __name__ == "__main__":
    main()
