"""财务 4 张图的数据准备。

TECH_DESIGN 5.2：本模块只准备 DataFrame，不画图。
依赖边界：只调用 src.data_layer 暴露的统一函数，不直接接触 baostock/akshare。

单位约定（AGENTS.md 5.1）：
    底层和本模块一律使用"元"和"小数"，UI 层负责显示成"亿元/百分数"。
"""

import pandas as pd

from src.data_layer import (
    get_balance_sheet,
    get_cash_flow_statement,
    get_financial_ratios,
    get_income_statement,
)
from src.data_layer.cleaning import cumulative_to_quarterly
from src.exceptions import DataNotFoundError

_RECENT_QUARTERS = 20
_ROE_YEARS = 5

_ASSET_ITEMS = [
    ("cash", "货币资金"),
    ("receivable", "应收项目"),
    ("inventory", "存货"),
    ("goodwill", "商誉"),
]

_LIABILITY_ITEMS = [
    ("payable", "应付项目"),
    ("contract_liability", "合同负债/预收"),
    ("short_debt", "短期借款"),
    ("long_debt", "长期借款"),
    ("bond_payable", "应付债券"),
]


def prepare_revenue_trend(code: str) -> pd.DataFrame:
    """准备业绩趋势图数据：季度营收 + 经营现金流。

    参数:
        code: 6 位股票代码

    返回:
        DataFrame，列为 report_date/revenue/operating_cash_flow。
        revenue 和 operating_cash_flow 单位：元；季度值由新浪累计值年内差分得到。

    数据源出处:
        营收来自 akshare 新浪利润表"营业总收入"；经营现金流来自 akshare 新浪现金流量表。
    """
    income = get_income_statement(code)
    cash_flow = get_cash_flow_statement(code)

    revenue = _quarterly_amount_frame(income, "revenue", "revenue")
    operating_cash_flow = _quarterly_amount_frame(
        cash_flow,
        "operating_cash_flow",
        "operating_cash_flow",
    )

    df = pd.merge(revenue, operating_cash_flow, on="report_date", how="outer")
    return _recent_quarters(df)


def prepare_profit_cashflow(code: str) -> pd.DataFrame:
    """准备利润现金流图数据：净利润 + 现金流净额。

    参数:
        code: 6 位股票代码

    返回:
        DataFrame，列为 report_date/net_profit/cash_flow_net。
        net_profit 和 cash_flow_net 单位：元；季度值由新浪累计值年内差分得到。

    数据源出处:
        净利润来自 akshare 新浪利润表；现金流净额来自 akshare 新浪现金流量表。
    """
    income = get_income_statement(code)
    cash_flow = get_cash_flow_statement(code)

    net_profit = _quarterly_amount_frame(income, "net_profit", "net_profit")
    cash_flow_net = _quarterly_amount_frame(cash_flow, "cash_flow_net", "cash_flow_net")

    df = pd.merge(net_profit, cash_flow_net, on="report_date", how="outer")
    return _recent_quarters(df)


def prepare_balance_structure(code: str) -> pd.DataFrame:
    """准备资产负债结构图数据。

    参数:
        code: 6 位股票代码

    返回:
        长表 DataFrame，列为 report_date/side/item/amount。
        amount 单位：元；缺失科目为 None，不用 0 伪造。

    数据源出处:
        akshare 新浪资产负债表。科目列由 data_layer 用模糊匹配标准化。
    """
    balance = get_balance_sheet(code)
    if balance.empty:
        raise DataNotFoundError(f"{code} 无资产负债表数据")
    if "report_date" not in balance.columns:
        raise DataNotFoundError(f"{code} 资产负债表缺 report_date 字段")

    latest = balance.sort_values("report_date", ascending=False).iloc[0]
    report_date = latest["report_date"]

    rows = []
    rows.extend(_balance_rows(latest, report_date, "asset", _ASSET_ITEMS))
    rows.extend(
        _other_balance_row(
            latest,
            report_date,
            "asset",
            "其他资产",
            "total_assets",
            _ASSET_ITEMS,
        )
    )
    rows.extend(_balance_rows(latest, report_date, "liability", _LIABILITY_ITEMS))
    rows.extend(
        _other_balance_row(
            latest,
            report_date,
            "liability",
            "其他负债",
            "total_liabilities",
            _LIABILITY_ITEMS,
        )
    )

    result = pd.DataFrame(rows, columns=["report_date", "side", "item", "amount"])
    result["amount"] = result["amount"].astype(object)
    result.loc[result["amount"].isna(), "amount"] = None
    return result


def prepare_roe(code: str) -> pd.DataFrame:
    """准备 ROE 图数据：近 5 年年度 ROE。

    参数:
        code: 6 位股票代码

    返回:
        DataFrame，列为 report_date/fiscal_year/roe/is_annual。
        roe 为小数，例如 0.15 表示 15%。baostock roeAvg 是年内累计 ROE，
        因此只取 report_date 为 12-31 的年报值；若最新一期属于尚未发布年报的
        新年度，则保留该最新累计值并标记 is_annual=False，避免和完整年度混淆。

    数据源出处:
        baostock query_profit_data.roeAvg，经 data_layer.get_financial_ratios 暴露。
    """
    ratios = get_financial_ratios(code, years=_ROE_YEARS)
    _require_columns(ratios, ["report_date", "roe_avg"], "财务比率")

    df = ratios[["report_date", "roe_avg"]].copy()
    df = df.rename(columns={"roe_avg": "roe"})
    df["report_date"] = pd.to_datetime(df["report_date"], errors="coerce")
    df["roe"] = pd.to_numeric(df["roe"], errors="coerce")
    df = df.dropna(subset=["report_date", "roe"])
    df = df.sort_values("report_date").reset_index(drop=True)
    df["fiscal_year"] = df["report_date"].dt.year
    df["is_annual"] = (df["report_date"].dt.month == 12) & (df["report_date"].dt.day == 31)

    annual = df[df["is_annual"]].copy()
    latest = df.iloc[[-1]].copy() if not df.empty else df.copy()

    if not annual.empty and not latest.empty:
        last_annual_year = int(annual["fiscal_year"].max())
        latest_year = int(latest["fiscal_year"].iloc[0])
        if latest_year > last_annual_year:
            annual = pd.concat([annual, latest], ignore_index=True)
    elif annual.empty:
        annual = latest

    return annual.tail(_ROE_YEARS).reset_index(drop=True)


def _quarterly_amount_frame(df: pd.DataFrame, source_col: str, target_col: str) -> pd.DataFrame:
    """把指定累计金额列转为单季金额列。"""
    _require_columns(df, ["report_date", source_col], "财报明细")

    work = df[["report_date", source_col]].copy()
    work["report_date"] = pd.to_datetime(work["report_date"], errors="coerce")
    work[source_col] = pd.to_numeric(work[source_col], errors="coerce")
    work = work.dropna(subset=["report_date"]).sort_values("report_date")

    series = pd.Series(work[source_col].to_numpy(), index=pd.DatetimeIndex(work["report_date"]))
    quarterly = cumulative_to_quarterly(series)
    return pd.DataFrame(
        {
            "report_date": quarterly.index,
            target_col: quarterly.to_numpy(),
        }
    )


def _recent_quarters(df: pd.DataFrame) -> pd.DataFrame:
    """统一保留最近 20 个季度，并按报告期升序返回。"""
    if df.empty:
        return df
    result = df.copy()
    result["report_date"] = pd.to_datetime(result["report_date"], errors="coerce")
    result = result.dropna(subset=["report_date"]).sort_values("report_date")
    return result.tail(_RECENT_QUARTERS).reset_index(drop=True)


def _require_columns(df: pd.DataFrame, columns: list[str], name: str) -> None:
    """检查必需字段是否存在。"""
    missing = [col for col in columns if col not in df.columns]
    if missing:
        raise DataNotFoundError(f"{name}缺少字段: {missing}")


def _balance_rows(
    row: pd.Series,
    report_date: pd.Timestamp,
    side: str,
    items: list[tuple[str, str]],
) -> list[dict]:
    """生成资产负债结构明细行。"""
    result = []
    for col, label in items:
        amount = _clean_amount(row.get(col))
        result.append(
            {
                "report_date": report_date,
                "side": side,
                "item": label,
                "amount": amount,
            }
        )
    return result


def _other_balance_row(
    row: pd.Series,
    report_date: pd.Timestamp,
    side: str,
    label: str,
    total_col: str,
    items: list[tuple[str, str]],
) -> list[dict]:
    """用总额减已展示科目，生成"其他资产/负债"行。"""
    total = _clean_amount(row.get(total_col))
    if total is None:
        return [{"report_date": report_date, "side": side, "item": label, "amount": None}]

    known_values = [_clean_amount(row.get(col)) for col, _ in items]
    known_sum = sum(value for value in known_values if value is not None)
    return [{"report_date": report_date, "side": side, "item": label, "amount": total - known_sum}]


def _clean_amount(value: object) -> float | None:
    """金额列清洗：缺失返回 None，保留真实负数。"""
    if value is None:
        return None
    parsed = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    if pd.isna(parsed):
        return None
    return float(parsed)
