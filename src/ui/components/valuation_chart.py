"""估值分位图组件（Plotly）。

渲染"招商银行图"样式：历史 PE/PB/PS 折线 + 3 条水平参考线（均值/高估/低估）+ 当前值标记。
方法论：STRATEGY.md 3.4，高估线=均值+标准差，低估线=均值−标准差。

本组件只负责画图，数据和算法由 data_layer / valuation 提供。
"""

import pandas as pd
import plotly.graph_objects as go

from src.valuation.relative import calculate_band, classify_valuation

# 三条参考线的颜色
_COLOR_HIGH = "#d62728"     # 高估线 - 红
_COLOR_MEAN = "#7f7f7f"     # 均值线 - 灰
_COLOR_LOW = "#2ca02c"      # 低估线 - 绿
_COLOR_LINE = "#1f77b4"     # 历史曲线 - 蓝


def build_valuation_figure(
    df: pd.DataFrame, metric_col: str, metric_name: str
) -> tuple:
    """构建一个估值指标的分位图。

    参数:
        df: 含 'date' 和 metric_col 列的 DataFrame（来自 data_layer）
        metric_col: 指标列名，如 'pe_ttm' / 'pb' / 'ps_ttm'
        metric_name: 显示名，如 'PE(TTM)' / 'PB' / 'PS(TTM)'

    返回:
        (fig, summary)
        fig: plotly Figure
        summary: {'current', 'mean', 'high', 'low', 'label'} 供 UI 显示文字结论
    """
    # 数据准备：转数值，date 已是 Timestamp
    series = pd.to_numeric(df[metric_col], errors="coerce")
    dates = pd.to_datetime(df["date"])

    # 算分位带（calculate_band 内部会去 None/负值）
    band = calculate_band(series)

    # 当前值 = 最后一个有效值
    valid = series.dropna()
    valid = valid[valid > 0]
    current = float(valid.iloc[-1]) if len(valid) > 0 else None

    label = classify_valuation(current, band) if current is not None else ""

    # ---- 画图 ----
    fig = go.Figure()

    # 历史曲线
    fig.add_trace(go.Scatter(
        x=dates, y=series, mode="lines", name=metric_name,
        line=dict(color=_COLOR_LINE, width=1.5),
    ))

    # 三条水平参考线（仅在 band 有效时画）
    if band["mean"] is not None:
        _add_hline(fig, band["mean"], f"均值 {band['mean']}", _COLOR_MEAN)
    if band["high"] is not None:
        _add_hline(fig, band["high"], f"高估 {band['high']}", _COLOR_HIGH)
    if band["low"] is not None:
        _add_hline(fig, band["low"], f"低估 {band['low']}", _COLOR_LOW)

    # 当前值标记
    if current is not None:
        fig.add_trace(go.Scatter(
            x=[dates.iloc[-1]], y=[current], mode="markers",
            name=f"当前 {round(current, 2)}",
            marker=dict(color="#ff7f0e", size=10, symbol="diamond"),
        ))

    fig.update_layout(
        title=f"{metric_name} 历史分位（均值 ± 1 标准差，8 年）",
        xaxis_title="日期",
        yaxis_title=metric_name,
        hovermode="x unified",
        height=400,
        margin=dict(l=40, r=20, t=50, b=40),
    )

    summary = {
        "current": round(current, 2) if current is not None else None,
        "mean": band["mean"],
        "high": band["high"],
        "low": band["low"],
        "label": label,
    }
    return fig, summary


def _add_hline(fig: go.Figure, y: float, text: str, color: str) -> None:
    """加一条带标注的水平参考线。"""
    fig.add_hline(
        y=y, line=dict(color=color, width=1, dash="dash"),
        annotation_text=text, annotation_position="right",
        annotation_font_color=color,
    )
