"""股票代码转换的单元测试。

对应 src/data_layer/codes.py。
AGENTS.md 7.1 把"股票代码格式转换"列为必测项。
"""

import pytest

from src.data_layer.codes import (
    normalize,
    detect_market,
    to_baostock,
    to_tencent,
    to_sina,
)
from src.exceptions import InvalidStockCodeError


# ============================================================================
# normalize：各种输入格式 → 6 位纯数字
# ============================================================================

class TestNormalize:
    """normalize 的正常 / 边界 / 异常用例。"""

    @pytest.mark.parametrize("raw, expected", [
        ("600519", "600519"),          # 已经是标准格式
        ("sh.600519", "600519"),       # baostock 格式
        ("sz.000001", "000001"),       # 深圳，保留前导 0
        ("sh600519", "600519"),        # 腾讯/新浪格式
        ("SH600519", "600519"),        # 大写
        ("600519.SH", "600519"),       # 后缀格式
        ("  600519  ", "600519"),      # 带空白
        ("688981", "688981"),          # 科创板
        ("300750", "300750"),          # 创业板
        ("830799", "830799"),          # 北交所
    ])
    def test_normalize_valid_formats(self, raw, expected):
        """各种合法格式都能正确归一化。"""
        assert normalize(raw) == expected

    def test_normalize_preserves_leading_zero(self):
        """深圳代码前导 0 不能丢。"""
        assert normalize("sz.000001") == "000001"
        assert len(normalize("000001")) == 6

    @pytest.mark.parametrize("bad", [
        "60051",        # 只有 5 位
        "6005199",      # 7 位
        "abcdef",       # 非数字
        "",             # 空字符串
        "sh.",          # 没有数字
    ])
    def test_normalize_invalid_raises(self, bad):
        """非法格式抛 InvalidStockCodeError。"""
        with pytest.raises(InvalidStockCodeError):
            normalize(bad)

    def test_normalize_non_string_raises(self):
        """非字符串输入抛异常。"""
        with pytest.raises(InvalidStockCodeError):
            normalize(600519)  # type: ignore


# ============================================================================
# detect_market：首位判断市场
# ============================================================================

class TestDetectMarket:

    @pytest.mark.parametrize("code, market", [
        ("600519", "sh"),   # 6 开头 - 上海主板
        ("900901", "sh"),   # 9 开头 - 上海 B 股
        ("688981", "sh"),   # 688 - 科创板（属上海）
        ("000001", "sz"),   # 0 开头 - 深圳主板
        ("300750", "sz"),   # 3 开头 - 创业板（属深圳）
        ("830799", "bj"),   # 8 开头 - 北交所
        ("430047", "bj"),   # 4 开头 - 北交所
    ])
    def test_detect_market(self, code, market):
        """各板块代码归属正确。"""
        assert detect_market(code) == market

    def test_detect_market_accepts_prefixed(self):
        """带前缀的输入也能判断（内部会先 normalize）。"""
        assert detect_market("sh.600519") == "sh"
        assert detect_market("sz000001") == "sz"


# ============================================================================
# to_baostock / to_tencent / to_sina：转各数据源格式
# ============================================================================

class TestFormatConversion:

    def test_to_baostock(self):
        assert to_baostock("600519") == "sh.600519"
        assert to_baostock("000001") == "sz.000001"
        assert to_baostock("830799") == "bj.830799"

    def test_to_tencent(self):
        assert to_tencent("600519") == "sh600519"
        assert to_tencent("000001") == "sz000001"

    def test_to_sina(self):
        assert to_sina("600519") == "sh600519"
        assert to_sina("300750") == "sz300750"

    def test_conversion_is_idempotent_via_normalize(self):
        """已带前缀的输入再转换不会出错（先归一化）。"""
        assert to_baostock("sh.600519") == "sh.600519"
        assert to_tencent("sh600519") == "sh600519"
