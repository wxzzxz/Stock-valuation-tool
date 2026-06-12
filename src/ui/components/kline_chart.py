"""K 线图组件（Plotly）。

本组件只负责画图，数据来自 data_layer.get_daily_klines。
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build_kline_figure(df: pd.DataFrame) -> go.Figure:
    """构建 K 线图。

    参数:
        df: 含 date/open/high/low/close/volume 的 DataFrame。
            价格单位：元；成交量单位：股。

    返回:
        Plotly Figure，上方为 K 线，下方为成交量。
    """
    work = df.copy()
    work["date"] = pd.to_datetime(work["date"])
    for col in ["open", "high", "low", "close", "volume"]:
        work[col] = pd.to_numeric(work[col], errors="coerce")
    work = work.dropna(subset=["date", "open", "high", "low", "close"])

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        row_heights=[0.72, 0.28],
        vertical_spacing=0.04,
    )
    fig.add_trace(
        go.Candlestick(
            x=work["date"],
            open=work["open"],
            high=work["high"],
            low=work["low"],
            close=work["close"],
            name="K线",
            increasing_line_color="#d62728",
            decreasing_line_color="#2ca02c",
        ),
        row=1,
        col=1,
    )
    if "volume" in work.columns:
        fig.add_trace(
            go.Bar(
                x=work["date"],
                y=work["volume"],
                name="成交量",
                marker_color="#7f7f7f",
            ),
            row=2,
            col=1,
        )

    fig.update_layout(
        title="股价 K 线",
        xaxis_title="日期",
        yaxis_title="价格（元）",
        yaxis2_title="成交量（股）",
        hovermode="x unified",
        height=520,
        margin=dict(l=40, r=20, t=50, b=40),
        xaxis_rangeslider_visible=False,
    )
    return fig
