"""akshare 新浪财报明细数据源适配器。

TECH_DESIGN 3.2：在适配器出口做字段标准化。
TECH_DESIGN 3.6：内置重试 + VPN 提示异常。

本适配器封装的 akshare 新浪三表功能（按 DATA_SOURCES.md 字段映射）：
  - 资产负债表科目明细：货币资金 / 应收 / 应付 / 存货 / 合同负债 / 商誉等
  - 利润表科目明细：营业总收入 / 营业收入 / 净利润等
"""

import time
from collections.abc import Callable
from typing import Any

import akshare as ak
import pandas as pd

from src.config import RETRY_INTERVAL_SECONDS, RETRY_TIMES
from src.data_layer.cleaning import cumulative_to_quarterly, safe_float
from src.data_layer.codes import normalize, to_sina
from src.exceptions import DataNotFoundError, DataSourceError

_REPORT_DATE_CANDIDATES = (
    "报告日",
    "报告日期",
    "报表日期",
    "截止日期",
    "日期",
)

_BALANCE_SUBJECT_MAP = {
    "cash": ("货币资金",),
    "receivable": ("应收",),
    "inventory": ("存货",),
    "contract_liability": ("合同负债", "预收"),
    "payable": ("应付",),
    "goodwill": ("商誉",),
    "short_debt": ("短期借款",),
    "long_debt": ("长期借款",),
    "bond_payable": ("应付债券",),
    "total_assets": ("资产总计", "资产合计"),
    "total_liabilities": ("负债合计",),
    "equity": ("所有者权益", "股东权益"),
}

_INCOME_SUBJECT_MAP = {
    "revenue": ("营业总收入", "营业收入"),
    "operating_cost": ("营业成本",),
    "net_profit": ("净利润",),
}

_CASH_FLOW_SUBJECT_MAP = {
    "operating_cash_flow": ("经营活动产生的现金流量净额", "经营活动现金流量净额", "经营"),
    "cash_flow_net": ("现金及现金等价物净增加额", "现金净增加额", "现金及现金等价物净增加"),
}


# ============================================================================
# 内部重试包装
# ============================================================================

def _retry(func: Callable[..., pd.DataFrame], *args: Any, **kwargs: Any) -> pd.DataFrame:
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
        f"akshare 新浪接口重试 {RETRY_TIMES} 次后仍失败，请确认关闭 VPN/代理: {last_err}"
    )


def _find_report_date_column(df: pd.DataFrame) -> str | None:
    """在新浪返回字段中识别报告期列。"""
    for candidate in _REPORT_DATE_CANDIDATES:
        matched = [col for col in df.columns if candidate in str(col)]
        if matched:
            return matched[0]

    first_col = df.columns[0]
    parsed = pd.to_datetime(df[first_col], errors="coerce")
    if parsed.notna().any():
        return first_col
    return None


def _standardize_report(df: pd.DataFrame, code: str) -> pd.DataFrame:
    """标准化新浪财报明细表：股票代码、报告期、金额列清洗。"""
    if df.empty:
        raise DataNotFoundError(f"akshare 新浪财报: {code} 返回空表")

    normalized = normalize(code)
    result = df.copy()
    result.columns = [str(col).strip() for col in result.columns]

    report_col = _find_report_date_column(result)
    if report_col is not None:
        result.insert(0, "report_date", pd.to_datetime(result[report_col], errors="coerce"))

    result.insert(0, "code", normalized)

    skip_columns = {"code", "report_date"}
    if report_col is not None:
        skip_columns.add(report_col)

    for col in result.columns:
        if col not in skip_columns:
            result[col] = result[col].map(lambda raw: safe_float(raw, default=None))

    if "report_date" in result.columns:
        result = result.sort_values("report_date", ascending=False).reset_index(drop=True)

    return result


def _find_subject_column(df: pd.DataFrame, keywords: tuple[str, ...]) -> str | None:
    """按关键词模糊匹配科目列，避免依赖跨公司不稳定的完整科目名。"""
    source_columns = [col for col in df.columns if col not in {"code", "report_date"}]
    for keyword in keywords:
        matched = [col for col in source_columns if keyword in str(col)]
        if matched:
            return _choose_best_subject_column(matched)
    return None


def _choose_best_subject_column(columns: list[str]) -> str:
    """从多个模糊命中列中选更适合图表展示的科目列。"""
    non_current = [col for col in columns if "流动" not in str(col)]
    return non_current[0] if non_current else columns[0]


def _add_standard_columns(
    df: pd.DataFrame,
    subject_map: dict[str, tuple[str, ...]],
) -> pd.DataFrame:
    """根据科目关键词补充项目统一 schema 英文字段。"""
    result = df.copy()
    for standard_col, keywords in subject_map.items():
        source_col = _find_subject_column(result, keywords)
        result[standard_col] = result[source_col] if source_col is not None else None
    return result


def _get_financial_report(
    code: str,
    symbol: str,
    subject_map: dict[str, tuple[str, ...]],
) -> pd.DataFrame:
    """调用新浪财报接口并做统一清洗。"""
    sina_code = to_sina(code)

    def _fetch() -> pd.DataFrame:
        df = ak.stock_financial_report_sina(stock=sina_code, symbol=symbol)
        if df is None or df.empty:
            raise DataNotFoundError(f"akshare 新浪财报: {code} {symbol} 无数据")
        return df

    raw_df = _retry(_fetch)
    df = _standardize_report(raw_df, code)
    return _add_standard_columns(df, subject_map)


# ============================================================================
# 对外函数
# ============================================================================

def get_balance_sheet(code: str) -> pd.DataFrame:
    """获取资产负债表科目明细。

    参数:
        code: 项目内部 6 位股票代码，内部转换为新浪格式，例如 sh600519

    返回:
        DataFrame，金额科目单位：元；新增标准字段 code/report_date。
        中文科目列原样保留，便于业务层用 `"应收" in col` 做模糊匹配。

    数据源出处:
        akshare stock_financial_report_sina(stock=新浪格式, symbol='资产负债表')。
    """
    return _get_financial_report(code, "资产负债表", _BALANCE_SUBJECT_MAP)


def get_income_statement(code: str) -> pd.DataFrame:
    """获取利润表科目明细。

    参数:
        code: 项目内部 6 位股票代码，内部转换为新浪格式，例如 sh600519

    返回:
        DataFrame，金额科目单位：元；新增标准字段 code/report_date。
        新浪利润表季度字段为累计值，单季趋势需用
        src.data_layer.cleaning.cumulative_to_quarterly 做年内差分。

    数据源出处:
        akshare stock_financial_report_sina(stock=新浪格式, symbol='利润表')。
    """
    return _get_financial_report(code, "利润表", _INCOME_SUBJECT_MAP)


def get_cash_flow_statement(code: str) -> pd.DataFrame:
    """获取现金流量表科目明细。

    参数:
        code: 项目内部 6 位股票代码，内部转换为新浪格式，例如 sh600519

    返回:
        DataFrame，金额科目单位：元；新增标准字段 code/report_date、
        operating_cash_flow/cash_flow_net。新浪现金流量表季度字段为累计值，
        单季趋势需用 cumulative_to_quarterly 做年内差分。

    数据源出处:
        akshare stock_financial_report_sina(stock=新浪格式, symbol='现金流量表')。
    """
    return _get_financial_report(code, "现金流量表", _CASH_FLOW_SUBJECT_MAP)


__all__ = [
    "cumulative_to_quarterly",
    "get_balance_sheet",
    "get_income_statement",
    "get_cash_flow_statement",
]
