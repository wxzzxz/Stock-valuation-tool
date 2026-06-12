"""数据清洗函数单元测试。

对应 src/data_layer/cleaning.py。
全部使用合成数据，不绑定真实公司实时行情。
"""

import math

import pandas as pd
import pytest

from src.data_layer.cleaning import (
    clean_valuation,
    cumulative_to_quarterly,
    parse_dividend_cash,
    safe_float,
)


# ============================================================================
# safe_float：空值 / 占位符 / 数字字符串安全转换
# ============================================================================

class TestSafeFloat:
    """safe_float 的正常 / 边界 / 异常用例。"""

    @pytest.mark.parametrize(
        "raw, expected",
        [
            ("12.34", 12.34),
            (" 12.34 ", 12.34),
            ("1,234.56", 1234.56),
            (10, 10.0),
        ],
    )
    def test_safe_float_normal_case(self, raw, expected):
        """正常数字和数字字符串能转成 float。"""
        assert safe_float(raw) == expected

    @pytest.mark.parametrize("raw", ["", " ", "--", "-", "—", None, float("nan")])
    def test_safe_float_empty_returns_default(self, raw):
        """空值和占位符返回默认值。"""
        assert safe_float(raw) is None
        assert safe_float(raw, default=0.0) == 0.0

    def test_safe_float_invalid_returns_default(self):
        """无法转换的异常字符串返回默认值。"""
        assert safe_float("not-a-number") is None
        assert safe_float("not-a-number", default=-1.0) == -1.0


# ============================================================================
# parse_dividend_cash：分红字段"或"字脏数据
# ============================================================================

class TestParseDividendCash:
    """parse_dividend_cash 的正常 / 边界 / 异常用例。"""

    def test_parse_dividend_cash_normal_case(self):
        """纯数字分红字段直接转成 float。"""
        assert parse_dividend_cash("23.3199") == 23.3199

    def test_parse_dividend_cash_or_value_uses_first_number(self):
        """含'或'的分红字段取第一个数字。"""
        assert parse_dividend_cash("23.3199或25.911") == 23.3199

    @pytest.mark.parametrize("raw", ["", None, "--", "abc或25.911"])
    def test_parse_dividend_cash_invalid_returns_none(self, raw):
        """空值或第一个候选无法解析时返回 None。"""
        assert parse_dividend_cash(raw) is None


# ============================================================================
# clean_valuation：负值估值清洗
# ============================================================================

class TestCleanValuation:
    """clean_valuation 的正常 / 边界 / 异常用例。"""

    def test_clean_valuation_normal_case(self):
        """正数估值指标原样转成 float。"""
        assert clean_valuation("18.25") == 18.25

    def test_clean_valuation_negative_returns_none(self):
        """负值估值指标返回 None，UI 层应显示横线。"""
        assert clean_valuation("-461") is None

    @pytest.mark.parametrize("raw", [None, "", "--", "bad"])
    def test_clean_valuation_invalid_returns_none(self, raw):
        """空值和异常字符串返回 None。"""
        assert clean_valuation(raw) is None


# ============================================================================
# cumulative_to_quarterly：新浪利润表累计值转单季值
# ============================================================================

class TestCumulativeToQuarterly:
    """cumulative_to_quarterly 的正常 / 边界 / 异常用例。"""

    def test_cumulative_to_quarterly_normal_case(self):
        """同一年累计值按季度差分。"""
        series = pd.Series(
            [100.0, 250.0, 450.0, 700.0],
            index=pd.to_datetime(["2024-03-31", "2024-06-30", "2024-09-30", "2024-12-31"]),
        )

        result = cumulative_to_quarterly(series)

        assert result.tolist() == [100.0, 150.0, 200.0, 250.0]

    def test_cumulative_to_quarterly_resets_each_year(self):
        """跨年时 Q1 不减上一年年报。"""
        series = pd.Series(
            [700.0, 120.0, 280.0],
            index=pd.to_datetime(["2023-12-31", "2024-03-31", "2024-06-30"]),
        )

        result = cumulative_to_quarterly(series)

        assert result.tolist() == [700.0, 120.0, 160.0]

    def test_cumulative_to_quarterly_preserves_original_order(self):
        """输入为新浪常见的新期在前时，输出仍保持原索引顺序。"""
        series = pd.Series(
            [450.0, 250.0, 100.0],
            index=pd.to_datetime(["2024-09-30", "2024-06-30", "2024-03-31"]),
        )

        result = cumulative_to_quarterly(series)

        assert result.tolist() == [200.0, 150.0, 100.0]

    def test_cumulative_to_quarterly_invalid_index_falls_back_to_diff(self):
        """无法解析报告期索引时，按输入顺序做简单差分。"""
        series = pd.Series([100.0, 250.0, 450.0], index=["q1", "q2", "q3"])

        result = cumulative_to_quarterly(series)

        assert result.tolist() == [100.0, 150.0, 200.0]

    def test_cumulative_to_quarterly_none_value_keeps_nan(self):
        """累计值缺失时，差分结果显式保留 NaN。"""
        series = pd.Series(
            [100.0, None, 450.0],
            index=pd.to_datetime(["2024-03-31", "2024-06-30", "2024-09-30"]),
        )

        result = cumulative_to_quarterly(series)

        assert result.iloc[0] == 100.0
        assert math.isnan(result.iloc[1])
        assert math.isnan(result.iloc[2])

    def test_cumulative_to_quarterly_index_named_report_date(self):
        """index.name 为 'report_date' 时不应与内部列名冲突。

        回归测试：真实新浪利润表数据的 report_date 既是列又作索引名，
        旧实现在此场景会抛 'ambiguous' ValueError。
        """
        idx = pd.DatetimeIndex(
            ["2024-03-31", "2024-06-30", "2024-09-30", "2024-12-31"],
            name="report_date",
        )
        series = pd.Series([100.0, 250.0, 450.0, 700.0], index=idx)

        result = cumulative_to_quarterly(series)

        assert result.tolist() == [100.0, 150.0, 200.0, 250.0]

    def test_cumulative_to_quarterly_non_series_raises(self):
        """非 Series 输入抛 TypeError。"""
        with pytest.raises(TypeError):
            cumulative_to_quarterly([100.0, 250.0])  # type: ignore[arg-type]
