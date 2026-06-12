"""利润现金流图组件。

本组件只负责展示，金额单位在 UI 层由元换算成亿元。
"""

import pandas as pd
import plotly.graph_objects as go

_YUAN_PER_YI = 1e8


def build_profit_cashflow_figure(df: pd.DataFrame) -> go.Figure:
    """构建季度净利润 + 现金流净额图。

    参数:
        df: 含 report_date/net_profit/cash_flow_net 的 DataFrame，金额单位：元

    返回:
        Plotly Figure，纵轴显示单位：亿元。
    """
    dates = pd.to_datetime(df["report_date"])
    net_profit = pd.to_numeric(df["net_profit"], errors="coerce") / _YUAN_PER_YI
    cash_flow_net = pd.to_numeric(df["cash_flow_net"], errors="coerce") / _YUAN_PER_YI

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=dates,
            y=net_profit,
            name="季度净利润",
            marker_color="#3f7d20",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=cash_flow_net,
            mode="lines+markers",
            name="现金流净额",
            line=dict(color="#8f3985", width=2),
        )
    )
    fig.update_layout(
        title="季度净利润与现金流净额",
        xaxis_title="报告期",
        yaxis_title="亿元",
        hovermode="x unified",
        height=360,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig
