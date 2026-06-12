"""项目自定义异常。

依据 AGENTS.md 5.5 / 6.3：
- 数据源返回空 → DataNotFoundError（不要静默返回 None 让上层猜）
- 重试耗尽后的连接错误 → DataSourceError
"""


class StockToolError(Exception):
    """项目所有自定义异常的基类，方便上层统一捕获。"""


class DataNotFoundError(StockToolError):
    """数据源能连上，但查不到该标的的数据（如代码不存在、已退市无数据）。"""


class DataSourceError(StockToolError):
    """数据源连接失败（重试耗尽后抛出）。

    消息中应包含 VPN 提示，因为境内数据源在开 VPN 时会连不上
    （DATA_SOURCES.md 风险表 / VPN 教训）。
    """

    DEFAULT_HINT = "数据获取失败，请确认是否已关闭 VPN/代理后重试。"

    def __init__(self, message: str = "", *, with_hint: bool = True):
        if with_hint and self.DEFAULT_HINT not in message:
            message = f"{message}（{self.DEFAULT_HINT}）" if message else self.DEFAULT_HINT
        super().__init__(message)


class InvalidStockCodeError(StockToolError):
    """股票代码格式非法（无法识别成 6 位 A 股代码）。"""
