"""数据访问层统一入口。

AGENTS.md 6.1：业务层（valuation/screening/research/ui）只能从这里 import，
禁止直接 import baostock/akshare。换数据源只改这一层。

对外暴露一组独立函数（TECH_DESIGN 3.1，独立函数风格）。
内部决定调哪个 source、做字段标准化、缓存。
"""

import pandas as pd

from src.config import DEFAULT_HISTORY_YEARS
from src.config import VALUATION_WINDOW_YEARS
from src.data_layer.cache import read_cache, write_cache
from src.data_layer.sources import akshare_sina_source as _sina
from src.data_layer.sources import baostock_source as _bs
from src.data_layer.sources import tencent_source as _tencent


# ============================================================================
# 行情 / 估值
# ============================================================================

def get_daily_klines(
    code: str,
    start_date: str,
    end_date: str,
    use_cache: bool = True,
) -> pd.DataFrame:
    """日线行情（含 pe_ttm/pb/ps_ttm 估值快照）。来源：baostock。

    参数:
        code: 6 位股票代码
        start_date/end_date: 'YYYY-MM-DD'（闭区间）
        use_cache: 是否使用 Parquet 本地缓存

    返回:
        标准化后的 DataFrame，列含 date/open/high/low/close/volume/
        amount/pe_ttm/pb/ps_ttm/pcf_ttm
    """
    if use_cache:
        cached = read_cache(code, "klines")
        if _cache_covers_start(cached, start_date):
            return _filter_date_range(cached, start_date, end_date)

    df = _bs.get_daily_klines(code, start_date, end_date)
    if use_cache:
        write_cache(code, "klines", df)
    return df


def get_valuation_series(code: str, years: int = VALUATION_WINDOW_YEARS) -> pd.DataFrame:
    """取近 N 年 PE/PB/PS 历史序列（用于分位图）。来源：baostock 日线现成字段。

    参数:
        code: 6 位股票代码
        years: 回溯年数，默认 8（STRATEGY.md 3.4 分位窗口）

    返回:
        DataFrame，列含 date/pe_ttm/pb/ps_ttm 等
    """
    start, end = _bs.default_history_range(years)
    return get_daily_klines(code, start, end)


def get_realtime_valuation(code: str) -> dict:
    """实时 PE/PB/市值。来源：腾讯 HTTP。

    参数:
        code: 6 位股票代码

    返回:
        dict，金额单位：元；估值单位：倍数；涨跌幅/换手率为小数。
        字段含 price/pe_ttm/pb/market_cap/float_market_cap 等。

    数据源出处:
        腾讯财经 HTTP。实时估值不做本地缓存。
    """
    return _tencent.get_realtime_valuation(code)


# ============================================================================
# 财务
# ============================================================================

def get_financial_ratios(code: str, years: int = DEFAULT_HISTORY_YEARS) -> pd.DataFrame:
    """财务比率季度序列。来源：baostock。

    参数:
        code: 6 位股票代码
        years: 回溯年数，单位：年；默认 10 年

    返回:
        DataFrame，列含 report_date/roe_avg/np_margin/gp_margin/net_profit 等。
        ROE/毛利率/净利率为小数，净利润单位：元。
    """
    data_type = f"financial_ratios_{years}y"
    cached = read_cache(code, data_type)
    if cached is not None:
        return cached

    df = _bs.get_financial_ratios(code, years)
    write_cache(code, data_type, df)
    return df


def get_balance_sheet(code: str) -> pd.DataFrame:
    """资产负债表科目明细。来源：akshare 新浪。

    参数:
        code: 6 位股票代码

    返回:
        DataFrame，金额科目单位：元；含 code/report_date，中文科目列原样保留。
    """
    cached = read_cache(code, "balance_sheet")
    if cached is not None:
        return cached

    df = _sina.get_balance_sheet(code)
    write_cache(code, "balance_sheet", df)
    return df


def get_income_statement(code: str) -> pd.DataFrame:
    """利润表科目明细。来源：akshare 新浪。

    参数:
        code: 6 位股票代码

    返回:
        DataFrame，金额科目单位：元；含 code/report_date，中文科目列原样保留。
        新浪利润表季度值为累计值，单季趋势需做年内差分。
    """
    cached = read_cache(code, "income_statement")
    if cached is not None:
        return cached

    df = _sina.get_income_statement(code)
    write_cache(code, "income_statement", df)
    return df


def get_cash_flow_statement(code: str) -> pd.DataFrame:
    """现金流量表科目明细。来源：akshare 新浪。

    参数:
        code: 6 位股票代码

    返回:
        DataFrame，金额科目单位：元；含 code/report_date、
        operating_cash_flow/cash_flow_net 等标准字段。
    """
    cached = read_cache(code, "cash_flow_statement")
    if cached is not None:
        return cached

    df = _sina.get_cash_flow_statement(code)
    write_cache(code, "cash_flow_statement", df)
    return df


def _cache_covers_start(cached: pd.DataFrame | None, start_date: str) -> bool:
    """判断日线缓存是否覆盖请求起始日期。"""
    if cached is None or cached.empty or "date" not in cached.columns:
        return False
    dates = pd.to_datetime(cached["date"], errors="coerce").dropna()
    if dates.empty:
        return False
    return dates.min() <= pd.to_datetime(start_date)


def _filter_date_range(df: pd.DataFrame, start_date: str, end_date: str) -> pd.DataFrame:
    """按闭区间过滤日线缓存。"""
    result = df.copy()
    result["date"] = pd.to_datetime(result["date"], errors="coerce")
    start = pd.to_datetime(start_date)
    end = pd.to_datetime(end_date)
    mask = (result["date"] >= start) & (result["date"] <= end)
    return result.loc[mask].reset_index(drop=True)


# ============================================================================
# 基本信息
# ============================================================================

def get_stock_basic(code: str) -> dict:
    """公司全称 / 股票简称 / 上市日期。来源：baostock。"""
    return _bs.get_stock_basic(code)


def get_industry(code: str) -> str:
    """所属行业（证监会分类）。来源：baostock。"""
    return _bs.get_industry(code)


def is_tradable(code: str) -> bool:
    """是否可交易（非 ST / 退市）。来源：baostock。screening 过滤用。"""
    return _bs.is_tradable(code)


__all__ = [
    "get_daily_klines",
    "get_valuation_series",
    "get_realtime_valuation",
    "get_financial_ratios",
    "get_balance_sheet",
    "get_income_statement",
    "get_cash_flow_statement",
    "get_stock_basic",
    "get_industry",
    "is_tradable",
]
