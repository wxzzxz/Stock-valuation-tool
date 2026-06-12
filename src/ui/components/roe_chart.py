"""ROE 趋势图组件。

本组件只负责展示，ROE 在 UI 层由小数换算成百分数。
"""

import pandas as pd
import plotly.graph_objects as go


def build_roe_figure(df: pd.DataFrame) -> go.Figure:
    """构建近 5 年年度 ROE 趋势图。

    参数:
        df: 含 report_date/fiscal_year/roe/is_annual 的 DataFrame。
            roe 为小数，例如 0.15 表示 15%。

    返回:
        Plotly Figure，纵轴显示单位：%。
    """
    years = df["fiscal_year"].astype(str) if "fiscal_year" in df.columns else _year_labels(df)
    roe_percent = pd.to_numeric(df["roe"], errors="coerce") * 100
    marker_symbols = _marker_symbols(df)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=years,
            y=roe_percent,
            mode="lines+markers",
            name="ROE",
            line=dict(color="#1f77b4", width=2),
            marker=dict(symbol=marker_symbols, size=9),
        )
    )
    fig.update_layout(
        title="近 5 年年度 ROE",
        xaxis_title="年份",
        yaxis_title="%",
        hovermode="x unified",
        height=340,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig


def _year_labels(df: pd.DataFrame) -> pd.Series:
    """从 report_date 生成年度标签。"""
    return pd.to_datetime(df["report_date"]).dt.year.astype(str)


def _marker_symbols(df: pd.DataFrame) -> list[str]:
    """年报点用圆点，尚未发布年报的临时累计点用菱形。"""
    if "is_annual" not in df.columns:
        return ["circle"] * len(df)
    return ["circle" if is_annual else "diamond" for is_annual in df["is_annual"]]
