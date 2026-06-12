"""相对估值法单元测试。

关键原则（AGENTS.md 7.3）：
    用合成数据验证算法，禁止绑定真实公司行情（如 assert pe == 6.32）。
    真实行情值每天变化，写成断言必然过期失败。
"""

import pytest
import pandas as pd

from src.valuation.relative import calculate_band, classify_valuation, recommend_metric


# ============================================================================
# calculate_band
# ============================================================================

class TestCalculateBand:

    def test_normal_with_known_values(self):
        """用一条均值和标准差已知的数列验证。

        序列 [5, 10, 15]：均值=10, 标准差≈4.08 (ddof=0) → 高估≈14.08, 低估≈5.92
        """
        s = pd.Series([5.0, 10.0, 15.0])
        band = calculate_band(s)
        assert band["mean"] == 10.0
        assert band["high"] > band["mean"] > band["low"]

    def test_simple_two_values(self):
        """两个值：10 和 20 → 均值=15, std=5, high=20, low=10。"""
        s = pd.Series([10.0, 20.0])
        band = calculate_band(s)
        assert band["mean"] == 15.0
        assert band["high"] == 20.0
        assert band["low"] == 10.0

    def test_series_with_nans(self):
        """含 NaN 的序列应自动跳过，不影响 band。"""
        s = pd.Series([10.0, None, 20.0, float("nan")])
        band = calculate_band(s)
        assert band["mean"] == 15.0         # 只有 [10,20] 被计入

    def test_series_with_negatives(self):
        """负值应被过滤掉（负 PE 无意义）。"""
        s = pd.Series([10.0, -5.0, 20.0, -888.0])
        band = calculate_band(s)
        assert band["mean"] == 15.0         # 只计 [10,20]

    def test_empty_returns_none(self):
        """全 None/空序列返回 {mean:None, ...} 而非抛异常。"""
        s = pd.Series([], dtype=float)
        band = calculate_band(s)
        assert band["mean"] is None

    def test_all_negatives(self):
        """全部负值 → 过滤后为空 → 返回 None。"""
        s = pd.Series([-5.0, -10.0])
        band = calculate_band(s)
        assert band["mean"] is None

    def test_single_value(self):
        """只有一个值 → 返回该值作为 mean，其他为 None。"""
        s = pd.Series([8.0])
        band = calculate_band(s)
        assert band["mean"] == 8.0
        assert band["high"] is None
        assert band["low"] is None


# ============================================================================
# classify_valuation
# ============================================================================

class TestClassifyValuation:

    #       10        20        30
    #   ----|---------|---------|----
    #  low=15      mean=20    high=25

    band = {"mean": 20.0, "std": 5.0, "high": 25.0, "low": 15.0}

    def test_below_low(self):
        assert classify_valuation(10.0, self.band) == "偏低"

    def test_at_low(self):
        assert classify_valuation(15.0, self.band) == "合理"

    def test_at_mean(self):
        assert classify_valuation(20.0, self.band) == "合理"

    def test_at_high(self):
        assert classify_valuation(25.0, self.band) == "合理"

    def test_above_high(self):
        assert classify_valuation(30.0, self.band) == "偏高"

    def test_negative_current(self):
        """当前值为负 → 返回空，不瞎分类。"""
        assert classify_valuation(-5.0, self.band) == ""

    def test_zero_current(self):
        """当前值为零 → 返回空。"""
        assert classify_valuation(0.0, self.band) == ""

    def test_no_band_data(self):
        """band 数据不足（mean 为 None）→ 返回空。"""
        assert classify_valuation(10.0, {"mean": None}) == ""

    def test_band_no_high_low(self):
        """只有 mean 没有 high/low（如单条数据）→ 归为合理。"""
        band = {"mean": 20.0, "high": None, "low": None}
        assert classify_valuation(25.0, band) == "合理"


# ============================================================================
# recommend_metric
# ============================================================================

class TestRecommendMetric:

    def test_bank_returns_pb(self):
        assert recommend_metric("银行") == "PB"

    def test_steel_returns_pb(self):
        assert recommend_metric("钢铁") == "PB"

    def test_general_returns_pe(self):
        assert recommend_metric("白酒") == "PE"      # 消费类默认 PE

    def test_pharma_not_growth_treated_as_pe(self):
        """'生物制药'命中 growth 集 → PS。"""
        assert recommend_metric("生物制药") == "PS"

    def test_empty_string_defaults_pe(self):
        assert recommend_metric("") == "PE"
