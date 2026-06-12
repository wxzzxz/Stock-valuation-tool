"""腾讯财经实时估值数据源适配器。

TECH_DESIGN 3.2：在适配器出口做字段标准化（vendor 字段 → 项目统一 schema）。
TECH_DESIGN 3.6：内置重试 + VPN 提示异常。

本适配器封装的腾讯 HTTP 功能（按 DATA_SOURCES.md 字段映射）：
  - 实时股价
  - 实时 PE(TTM) / PB
  - 总市值 / 流通市值
"""

import time
from collections.abc import Callable
from typing import Any

import requests

from src.config import REQUEST_TIMEOUT_SECONDS, RETRY_INTERVAL_SECONDS, RETRY_TIMES
from src.data_layer.cleaning import clean_valuation, safe_float
from src.data_layer.codes import normalize, to_tencent
from src.exceptions import DataNotFoundError, DataSourceError

_TENCENT_URL = "http://qt.gtimg.cn/q={symbol}"
_YUAN_PER_YI = 1e8


# ============================================================================
# 内部重试包装
# ============================================================================

def _retry(func: Callable[..., dict], *args: Any, **kwargs: Any) -> dict:
    """AGENTS.md 6.3：重试 3 次，间隔 1 秒；耗尽抛 DataSourceError。"""
    last_err = None
    for _ in range(RETRY_TIMES):
        try:
            return func(*args, **kwargs)
        except DataNotFoundError:
            raise
        except Exception as err:
            last_err = err
            time.sleep(RETRY_INTERVAL_SECONDS)
    raise DataSourceError(
        f"腾讯实时估值重试 {RETRY_TIMES} 次后仍失败，请确认是否关闭 VPN/代理: {last_err}"
    )


# ============================================================================
# 字段解析
# ============================================================================

def parse_realtime_valuation_response(text: str, code: str) -> dict:
    """解析腾讯财经实时行情返回字符串。

    参数:
        text: 腾讯 HTTP 原始返回，例如 v_sh600519="1~贵州茅台~600519~..."
        code: 项目内部 6 位股票代码

    返回:
        dict，金额单位：元；估值单位：倍数；涨跌幅/换手率为小数。
        字段包括 code/code_name/price/pe_ttm/pb/market_cap/float_market_cap 等。

    数据源出处:
        腾讯财经 HTTP qt.gtimg.cn，字段分隔符为 "~"。实测关键位置：
        3=现价，39=PE(TTM)，44=流通市值(亿元)，45=总市值(亿元)，46=PB。
    """
    normalized = normalize(code)
    raw = _extract_payload(text)
    fields = raw.split("~")
    if len(fields) <= 46:
        raise DataNotFoundError(f"腾讯实时估值: {normalized} 返回字段不足")

    stock_code = fields[2].strip() if len(fields) > 2 else normalized
    if stock_code and stock_code != normalized:
        raise DataNotFoundError(f"腾讯实时估值: 返回代码 {stock_code} 与请求 {normalized} 不一致")

    return {
        "code": normalized,
        "code_name": fields[1].strip() if len(fields) > 1 else "",
        "price": _round_or_none(safe_float(fields[3]), 2),
        "change": _round_or_none(safe_float(fields[31]), 2),
        "pct_change": _percent_to_decimal(fields[32]),
        "turnover_rate": _percent_to_decimal(fields[38]),
        "pe_ttm": clean_valuation(fields[39]),
        "pb": clean_valuation(fields[46]),
        "market_cap": _yi_to_yuan(fields[45]),
        "float_market_cap": _yi_to_yuan(fields[44]),
    }


def _extract_payload(text: str) -> str:
    """从腾讯返回文本中提取等号右侧的字段串。"""
    if not text or "=" not in text:
        raise DataNotFoundError("腾讯实时估值: 返回内容为空或格式异常")
    payload = text.split("=", 1)[1].strip().strip('";')
    if not payload:
        raise DataNotFoundError("腾讯实时估值: 返回字段为空")
    return payload


def _yi_to_yuan(raw: object) -> float | None:
    """把腾讯市值字段从亿元转为元。"""
    value = safe_float(raw, default=None)
    if value is None:
        return None
    return round(value * _YUAN_PER_YI, 2)


def _percent_to_decimal(raw: object) -> float | None:
    """把腾讯百分数字段转换为小数。"""
    value = safe_float(raw, default=None)
    if value is None:
        return None
    return round(value / 100, 4)


def _round_or_none(value: float | None, digits: int) -> float | None:
    """保留小数位，None 原样返回。"""
    if value is None:
        return None
    return round(value, digits)


# ============================================================================
# 对外函数
# ============================================================================

def get_realtime_valuation(code: str) -> dict:
    """获取实时估值快照。

    参数:
        code: 项目内部 6 位股票代码，内部转换为腾讯格式，例如 sh600519

    返回:
        dict，金额单位：元；估值单位：倍数；涨跌幅/换手率为小数。
        字段包括 code/code_name/price/pe_ttm/pb/market_cap/float_market_cap。

    数据源出处:
        腾讯财经 HTTP qt.gtimg.cn。实时数据不缓存，调用方每次查询即拉取最新值。
    """
    symbol = to_tencent(code)

    def _fetch() -> dict:
        response = requests.get(_TENCENT_URL.format(symbol=symbol), timeout=REQUEST_TIMEOUT_SECONDS)
        response.encoding = "gbk"
        response.raise_for_status()
        return parse_realtime_valuation_response(response.text, code)

    return _retry(_fetch)


__all__ = ["get_realtime_valuation", "parse_realtime_valuation_response"]
