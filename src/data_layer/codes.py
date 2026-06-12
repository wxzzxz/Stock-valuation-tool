"""股票代码格式转换与市场判断。

实现 AGENTS.md 5.4 的约定：项目内部统一用 6 位纯数字字符串，
各数据源在边界处转成自己需要的格式。

市场判断规则（按代码首位）：
    6 / 9 开头 → 上海 (sh)
    0 / 3 开头 → 深圳 (sz)
    4 / 8 开头 → 北交所 (bj)

本模块是 data_layer 的基础工具，必须有单元测试覆盖（AGENTS.md 7.1）。
"""

import re

from src.exceptions import InvalidStockCodeError

# 6 位纯数字
_CODE_PATTERN = re.compile(r"^\d{6}$")


def normalize(code: str) -> str:
    """把任意常见格式的股票代码统一成 6 位纯数字字符串。

    支持的输入格式:
        '600519'      → '600519'
        'sh.600519'   → '600519'  (baostock)
        'sz.000001'   → '000001'
        'sh600519'    → '600519'  (腾讯/新浪)
        'SH600519'    → '600519'  (大小写不敏感)
        '600519.SH'   → '600519'  (部分接口的后缀格式)

    参数:
        code: 原始股票代码字符串

    返回:
        6 位纯数字字符串

    异常:
        InvalidStockCodeError: 无法解析成 6 位数字时抛出
    """
    if not isinstance(code, str):
        raise InvalidStockCodeError(f"代码必须是字符串，收到 {type(code).__name__}")

    # 去空白、转小写，去掉市场前缀/后缀里的字母和点
    cleaned = code.strip().lower()
    # 去掉 sh./sz./bj. 前缀，或 .sh/.sz 后缀，或 sh/sz 紧贴数字
    digits = re.sub(r"[^0-9]", "", cleaned)

    if not _CODE_PATTERN.match(digits):
        raise InvalidStockCodeError(f"无法解析为 6 位 A 股代码: {code!r}")

    return digits


def detect_market(code: str) -> str:
    """判断股票所属市场。

    参数:
        code: 任意格式的股票代码（内部会先 normalize）

    返回:
        'sh'（上海）/ 'sz'（深圳）/ 'bj'（北交所）

    异常:
        InvalidStockCodeError: 代码非法，或首位不在已知规则内
    """
    normalized = normalize(code)
    first = normalized[0]
    if first in ("6", "9"):
        return "sh"
    if first in ("0", "3"):
        return "sz"
    if first in ("4", "8"):
        return "bj"
    raise InvalidStockCodeError(f"无法判断市场，未知首位 {first!r}: {code!r}")


def to_baostock(code: str) -> str:
    """转 baostock 格式：'600519' → 'sh.600519'。"""
    normalized = normalize(code)
    return f"{detect_market(normalized)}.{normalized}"


def to_tencent(code: str) -> str:
    """转腾讯格式：'600519' → 'sh600519'。"""
    normalized = normalize(code)
    return f"{detect_market(normalized)}{normalized}"


def to_sina(code: str) -> str:
    """转新浪格式：'600519' → 'sh600519'（与腾讯同形）。"""
    normalized = normalize(code)
    return f"{detect_market(normalized)}{normalized}"
