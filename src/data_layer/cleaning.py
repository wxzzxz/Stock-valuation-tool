"""数据层脏数据清洗工具。

集中处理 DATA_SOURCES.md / REVIEW_GUIDE.md 已记录的源数据脏坑：
分红字段含"或"字、空值占位、负值估值指标，以及新浪利润表累计值转单季值。
"""

import warnings

import pandas as pd


def safe_float(raw: object, default: float | None = None) -> float | None:
    """安全转换浮点数。

    参数:
        raw: 原始值，可能来自 baostock / akshare / 腾讯 HTTP，单位由调用方字段决定
        default: 空值或无法转换时返回的默认值，默认 None

    返回:
        float 或 default。空字符串、None、'--'、'-'、'—'、NaN 会返回 default。

    数据源出处:
        通用清洗函数，用于 data_layer 各 source 适配器出口。
    """
    if raw is None:
        return default
    if isinstance(raw, float) and pd.isna(raw):
        return default

    text = str(raw).strip()
    if text.lower() in ("", "--", "-", "—", "nan", "none", "null"):
        return default

    try:
        return float(text.replace(",", ""))
    except (TypeError, ValueError):
        return default


def parse_dividend_cash(raw: object) -> float | None:
    """解析分红现金字段。

    规则:
        含"或"取第一个数，例如 '23.3199或25.911' 解析为 23.3199。

    参数:
        raw: baostock 分红现金字段原始值，单位沿用源字段约定

    返回:
        解析后的现金分红数值；空串、None 或无法解析时返回 None。

    数据源出处:
        baostock query_dividend_data 分红字段。
    """
    if raw is None:
        return None
    first_value = str(raw).strip().split("或", maxsplit=1)[0]
    return safe_float(first_value, default=None)


def clean_valuation(value: object) -> float | None:
    """清洗估值指标。

    参数:
        value: 原始估值指标，单位为倍数（无量纲），例如 PE/PB/PS

    返回:
        非负估值指标返回 float；负值、空值或无法转换时返回 None。

    数据源出处:
        baostock 日线 peTTM/pbMRQ/psTTM/pcfNcfTTM 或腾讯实时估值字段。
    """
    parsed = safe_float(value, default=None)
    if parsed is None or parsed < 0:
        return None
    return parsed


def cumulative_to_quarterly(series: pd.Series) -> pd.Series:
    """把利润表累计值转换为单季值。

    新浪利润表的季度数据是年内累计值，画季度趋势时必须做年内差分：
    Q1 单季 = Q1 累计；Q2 单季 = 半年报累计 - Q1 累计；
    Q3 单季 = 三季报累计 - 半年报累计；Q4 单季 = 年报累计 - 三季报累计。

    参数:
        series: 以报告期为索引的累计金额序列，单位：元

    返回:
        与输入索引顺序一致的单季金额序列，单位：元。无法转换的值保留为 NaN。

    数据源出处:
        akshare 新浪利润表 stock_financial_report_sina(symbol='利润表')。
    """
    if not isinstance(series, pd.Series):
        raise TypeError("series 必须是 pandas Series")
    if series.empty:
        return series.copy()

    values = pd.to_numeric(series, errors="coerce")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        report_dates = pd.to_datetime(series.index, errors="coerce")
    if report_dates.isna().any():
        quarterly = values.diff()
        quarterly.iloc[0] = values.iloc[0]
        return quarterly

    work = pd.DataFrame(
        {
            "value": values.to_numpy(),
            "_rdate": pd.to_datetime(pd.Index(report_dates)),
            "original_order": range(len(series)),
        }
    ).sort_values("_rdate")
    # 用默认 RangeIndex + 内部列名 "_rdate"，避免 series.index.name == "report_date"
    # 时索引名与列名冲突（真实新浪数据的 report_date 既是列又作索引名，会触发歧义）。

    year = work["_rdate"].dt.year
    work["quarterly"] = work.groupby(year)["value"].diff()
    first_in_year = work.groupby(year).head(1).index
    work.loc[first_in_year, "quarterly"] = work.loc[first_in_year, "value"]

    restored = work.sort_values("original_order")["quarterly"]
    restored.index = series.index
    return restored
