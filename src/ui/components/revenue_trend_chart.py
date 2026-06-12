"""业绩趋势图组件。

本组件只负责展示，金额单位在 UI 层由元换算成亿元。
"""

import pandas as pd
import plotly.graph_objects as go

_YUAN_PER_YI = 1e8


def build_revenue_trend_figure(df: pd.DataFrame) -> go.Figure:
    """构建季度营收 + 经营现金流图。

    参数:
        df: 含 report_date/revenue/operating_cash_flow 的 DataFrame，金额单位：元

    返回:
        Plotly Figure，纵轴显示单位：亿元。
    """
    dates = pd.to_datetime(df["report_date"])
    revenue = pd.to_numeric(df["revenue"], errors="coerce") / _YUAN_PER_YI
    operating_cash_flow = (
        pd.to_numeric(df["operating_cash_flow"], errors="coerce") / _YUAN_PER_YI
    )

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=dates,
            y=revenue,
            name="季度营收",
            marker_color="#2f6f9f",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=operating_cash_flow,
            mode="lines+markers",
            name="经营现金流",
            line=dict(color="#d9822b", width=2),
        )
    )
    fig.update_layout(
        title="季度营收与经营现金流",
        xaxis_title="报告期",
        yaxis_title="亿元",
        hovermode="x unified",
        height=360,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig
