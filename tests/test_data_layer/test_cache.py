"""Parquet 缓存工具单元测试。

对应 src/data_layer/cache.py。
使用 tmp_path，禁止写入真实 data 目录。
"""

from datetime import datetime, timedelta
import os

import pandas as pd

from src.data_layer import cache


def test_cache_write_read_round_trip(tmp_path, monkeypatch):
    """写入后可读回，字段和值保持一致。"""
    monkeypatch.setattr(cache, "KLINES_DIR", tmp_path / "klines")
    monkeypatch.setattr(cache, "FINANCIAL_DIR", tmp_path / "financial")
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-01", "2024-01-02"]),
            "close": [10.0, 11.0],
        }
    )

    cache.write_cache("600519", "klines", df)
    result = cache.read_cache("600519", "klines")

    assert result is not None
    assert result["close"].tolist() == [10.0, 11.0]
    assert cache.cache_path("600519", "klines").exists()


def test_cache_expired_returns_none(tmp_path, monkeypatch):
    """超过有效期的缓存返回 None。"""
    monkeypatch.setattr(cache, "KLINES_DIR", tmp_path / "klines")
    monkeypatch.setattr(cache, "FINANCIAL_DIR", tmp_path / "financial")
    df = pd.DataFrame({"value": [1.0]})

    cache.write_cache("600519", "klines", df)
    path = cache.cache_path("600519", "klines")
    old_time = (datetime.now() - timedelta(hours=25)).timestamp()
    os.utime(path, (old_time, old_time))

    assert cache.read_cache("600519", "klines", max_age_hours=24) is None


def test_financial_cache_uses_financial_dir(tmp_path, monkeypatch):
    """财务类缓存写入 data/financial 对应目录。"""
    monkeypatch.setattr(cache, "KLINES_DIR", tmp_path / "klines")
    monkeypatch.setattr(cache, "FINANCIAL_DIR", tmp_path / "financial")

    path = cache.cache_path("600519", "balance_sheet")

    assert path.parent == tmp_path / "financial"
    assert path.name == "600519_balance_sheet.parquet"
