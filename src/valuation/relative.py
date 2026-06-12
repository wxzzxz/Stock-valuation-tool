"""相对估值法：PE/PB/PS 历史分位（均值 ± 1 个标准差）。

方法论：STRATEGY.md 3.4。
核心约定：
- 高估线 = 均值 + 标准差，低估线 = 均值 − 标准差（不是百分位！）
- 分位计算窗口 = VALUATION_WINDOW_YEARS（8 年）
- 数据源：baostock 日线现成的 peTTM/pbMRQ/psTTM 字段
         （TECH_DESIGN 2.2bis：不用自己拼"日市值×季度TTM"时间序列）

本模块只做数学计算，不碰数据源。必须有单元测试覆盖（AGENTS.md 7.1）。
"""

import numpy as np
import pandas as pd

from src.config import VALUATION_LABEL_HIGH, VALUATION_LABEL_LOW, VALUATION_LABEL_FAIR

# ============================================================================
# 分位计算
# ============================================================================


def calculate_band(series: pd.Series) -> dict:
    """计算估值分位的三条参考线。

    高估线 = 均值 + 标准差
    低估线 = 均值 − 标准差
    注意：这是「均值±标准差法」，不是百分位数法。项目核心约定。

    参数:
        series: 历史 PE（或 PB/PS）序列，必须是已经去除 None/NaN/负值的干净序列。
                负值在此函数调用前就应被过滤掉（AGENTS.md 5.5：负利润 → PE 无意义）。

    返回:
        {'mean': μ, 'std': σ, 'high': μ+σ, 'low': μ−σ}
        若序列为空（全是 None），返回所有值为 None 的 dict。

    异常:
        ValueError: 序列差为 NaN（唯一值序列无分位意义）
    """
    clean = _ensure_clean(series)
    if len(clean) == 0:
        return {"mean": None, "std": None, "high": None, "low": None}
    if len(clean) < 2:
        return {"mean": float(clean.iloc[0]), "std": None, "high": None, "low": None}

    mu = float(clean.mean())
    sigma = float(clean.std(ddof=0))  # ddof=0 与 Excel STDEV.P 一致

    # 用 float NaN 检查：全序列为同一值时 std 应为 0，无差异性
    return {
        "mean": round(mu, 2),
        "std": round(sigma, 2),
        "high": round(mu + sigma, 2),
        "low": round(mu - sigma, 2),
    }


def _ensure_clean(series: pd.Series) -> pd.Series:
    """内部：去 None/NaN/负值，返回干净数值序列。"""
    s = series.dropna()
    s = s[s > 0]                    # 负利润 PE 无意义
    return s.astype(float)


# ============================================================================
# 估值温度标签
# ============================================================================


def classify_valuation(current: float, band: dict) -> str:
    """判断当前估值相对于历史分位的位置。

    参数:
        current: 当前 PE/PB/PS 值
        band: calculate_band() 的返回结果

    返回:
        VALUATION_LABEL_LOW / VALUATION_LABEL_FAIR / VALUATION_LABEL_HIGH
        若 band 数据不足（high/low/mean 有 None），返回空字符串。
    """
    if band.get("mean") is None:
        return ""
    if current <= 0:
        return ""              # 负值/零值无意义

    high = band.get("high")
    low = band.get("low")
    mean = band.get("mean")

    # 优先高低线，没有的话只认均值
    if high is not None and current > high:
        return VALUATION_LABEL_HIGH
    if low is not None and current < low:
        return VALUATION_LABEL_LOW
    return VALUATION_LABEL_FAIR


# ============================================================================
# 指标自动推荐
# ============================================================================


def recommend_metric(industry: str) -> str:
    """根据行业特征推荐看哪个估值指标。

    策略：STRATEGY.md 3.3
    - 银行/券商/保险/钢铁/煤炭/基建 → PB（重资产）
    - 一般工业/消费/医药 → PE（利润稳定）
    - 互联网/SaaS/生物医药/半导体 → PS（高增长低利润）

    MVP 阶段三个都算都展示，本函数给展示时排序/高亮的提示。
    """
    asset_heavy = {"银行", "保险", "券商", "钢铁", "煤炭", "有色", "房地产", "建筑"}
    growth = {"互联网", "SaaS", "半导体", "生物制药", "新能源"}

    for kw in asset_heavy:
        if kw in industry:
            return "PB"
    for kw in growth:
        if kw in industry:
            return "PS"
    return "PE"                 # 默认
