"""腾讯实时估值 source 单元测试。

对应 src/data_layer/sources/tencent_source.py。
全部使用合成腾讯返回字符串，禁止绑定真实行情。
"""

import pytest

from src.data_layer.sources.tencent_source import parse_realtime_valuation_response
from src.exceptions import DataNotFoundError


def _fake_tencent_text(
    pe_ttm: str = "19.24",
    pb: str = "5.94",
    market_cap: str = "15911.79",
    float_market_cap: str = "15911.79",
    price: str = "1266.70",
) -> str:
    """构造腾讯 ~ 分隔格式的合成返回。"""
    fields = [""] * 47
    fields[1] = "贵州茅台"
    fields[2] = "600519"
    fields[3] = price
    fields[31] = "1.23"
    fields[32] = "0.10"
    fields[38] = "0.25"
    fields[39] = pe_ttm
    fields[44] = float_market_cap
    fields[45] = market_cap
    fields[46] = pb
    return f'v_sh600519="{"~".join(fields)}";'


def test_parse_realtime_valuation_response_normal_case():
    """正常情况：字段标准化，市值从亿元转为元。"""
    result = parse_realtime_valuation_response(_fake_tencent_text(), "600519")

    assert result["code"] == "600519"
    assert result["code_name"] == "贵州茅台"
    assert result["price"] == 1266.70
    assert result["pe_ttm"] == 19.24
    assert result["pb"] == 5.94
    assert result["market_cap"] == 15911.79e8
    assert result["float_market_cap"] == 15911.79e8
    assert result["pct_change"] == 0.001
    assert result["turnover_rate"] == 0.0025


def test_parse_realtime_valuation_response_negative_valuation_returns_none():
    """负值 PE/PB 应清洗为 None，不返回负估值。"""
    result = parse_realtime_valuation_response(
        _fake_tencent_text(pe_ttm="-12.3", pb="-1.5"),
        "600519",
    )

    assert result["pe_ttm"] is None
    assert result["pb"] is None


def test_parse_realtime_valuation_response_missing_values_return_none():
    """缺失估值和市值字段返回 None，不用 0 猜测。"""
    result = parse_realtime_valuation_response(
        _fake_tencent_text(pe_ttm="", pb="--", market_cap="", float_market_cap="--"),
        "600519",
    )

    assert result["pe_ttm"] is None
    assert result["pb"] is None
    assert result["market_cap"] is None
    assert result["float_market_cap"] is None


@pytest.mark.parametrize("text", ["", "bad response", 'v_sh600519="1~贵州茅台";'])
def test_parse_realtime_valuation_response_bad_format_raises(text):
    """空返回、格式异常、字段不足时抛 DataNotFoundError。"""
    with pytest.raises(DataNotFoundError):
        parse_realtime_valuation_response(text, "600519")


def test_parse_realtime_valuation_response_code_mismatch_raises():
    """腾讯返回代码与请求代码不一致时抛异常。"""
    with pytest.raises(DataNotFoundError):
        parse_realtime_valuation_response(_fake_tencent_text(), "000001")
