"""资产负债结构图组件。

本组件只负责展示，金额单位在 UI 层由元换算成亿元。
"""

import pandas as pd
import plotly.graph_objects as go

_YUAN_PER_YI = 1e8
_SIDE_NAME = {"asset": "资产端", "liability": "负债端"}


def build_balance_structure_figure(df: pd.DataFrame) -> go.Figure:
    """构建资产端 / 负债端科目金额图。

    参数:
        df: 含 report_date/side/item/amount 的长表 DataFrame，amount 单位：元

    返回:
        Plotly Figure，纵轴显示单位：亿元。
    """
    work = df.copy()
    work["amount_yi"] = pd.to_numeric(work["amount"], errors="coerce") / _YUAN_PER_YI
    work["side_name"] = work["side"].map(_SIDE_NAME).fillna(work["side"])

    fig = go.Figure()
    for side in ["asset", "liability"]:
        subset = work[work["side"] == side]
        fig.add_trace(
            go.Bar(
                x=subset["item"],
                y=subset["amount_yi"],
                name=_SIDE_NAME.get(side, side),
            )
        )

    report_date = pd.to_datetime(work["report_date"].dropna()).max()
    title_date = report_date.strftime("%Y-%m-%d") if pd.notna(report_date) else "最新一期"
    fig.update_layout(
        title=f"资产负债结构（{title_date}）",
        xaxis_title="科目",
        yaxis_title="亿元",
        barmode="group",
        hovermode="x unified",
        height=380,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig
