"""Parquet 本地缓存工具。

TECH_DESIGN 3.5：历史日线 / 历史财务数据落 Parquet，每天最多刷新一次。
实时估值不使用本模块缓存。
"""

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from src.config import CACHE_MAX_AGE_HOURS, FINANCIAL_DIR, KLINES_DIR
from src.data_layer.codes import normalize

_FINANCIAL_TYPES = {
    "balance_sheet",
    "income_statement",
    "cash_flow_statement",
}


def cache_path(code: str, data_type: str) -> Path:
    """生成缓存文件路径。

    参数:
        code: 6 位股票代码
        data_type: 数据类型，如 klines / balance_sheet / financial_ratios_5y

    返回:
        Parquet 缓存路径。日线放 data/klines，财务类放 data/financial。
    """
    normalized = normalize(code)
    directory = _cache_dir(data_type)
    return directory / f"{normalized}_{data_type}.parquet"


def read_cache(
    code: str,
    data_type: str,
    max_age_hours: int = CACHE_MAX_AGE_HOURS,
) -> pd.DataFrame | None:
    """读取未过期的 Parquet 缓存。

    参数:
        code: 6 位股票代码
        data_type: 数据类型，如 klines / balance_sheet / financial_ratios_5y
        max_age_hours: 缓存最大有效期，单位：小时

    返回:
        未过期则返回 DataFrame；不存在、过期或读取失败返回 None。
    """
    path = cache_path(code, data_type)
    if not path.exists():
        return None

    modified_at = datetime.fromtimestamp(path.stat().st_mtime)
    if datetime.now() - modified_at > timedelta(hours=max_age_hours):
        return None

    try:
        return pd.read_parquet(path)
    except Exception:
        return None


def write_cache(code: str, data_type: str, df: pd.DataFrame) -> None:
    """写入 Parquet 缓存。

    参数:
        code: 6 位股票代码
        data_type: 数据类型，如 klines / balance_sheet / financial_ratios_5y
        df: 待缓存 DataFrame

    返回:
        None。空 DataFrame 不写入，避免把数据源异常固化到缓存。
    """
    if df.empty:
        return

    path = cache_path(code, data_type)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


def _cache_dir(data_type: str) -> Path:
    """按数据类型选择缓存目录。"""
    if data_type == "klines":
        return KLINES_DIR
    if data_type in _FINANCIAL_TYPES or data_type.startswith("financial_ratios"):
        return FINANCIAL_DIR
    return FINANCIAL_DIR
