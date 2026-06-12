"""财务图表数据准备单元测试。

对应 src/screening/financial_charts.py。
全部使用合成数据，禁止绑定真实公司行情。
"""

import pandas as pd

from src.screening import financial_charts


def _fake_income_statement() -> pd.DataFrame:
    """构造利润表累计值：用于验证单季差分。"""
    return pd.DataFrame(
        {
            "report_date": pd.to_datetime(
                [
                    "2024-06-30",
                    "2024-03-31",
                    "2023-12-31",
                    "2023-09-30",
                ]
            ),
            "revenue": [260.0, 100.0, 700.0, 450.0],
            "net_profit": [65.0, 25.0, 140.0, 90.0],
        }
    )


def _fake_cash_flow_statement() -> pd.DataFrame:
    """构造现金流量表累计值：用于验证单季差分。"""
    return pd.DataFrame(
        {
            "report_date": pd.to_datetime(
                [
                    "2024-06-30",
                    "2024-03-31",
                    "2023-12-31",
                    "2023-09-30",
                ]
            ),
            "operating_cash_flow": [210.0, 80.0, 560.0, 360.0],
            "cash_flow_net": [30.0, -10.0, 70.0, 45.0],
        }
    )


def _fake_balance_sheet() -> pd.DataFrame:
    """构造资产负债表最新两期数据。"""
    return pd.DataFrame(
        {
            "report_date": pd.to_datetime(["2024-06-30", "2024-03-31"]),
            "cash": [100.0, 90.0],
            "receivable": [20.0, 18.0],
            "inventory": [30.0, 25.0],
            "goodwill": [None, None],
            "total_assets": [200.0, 180.0],
            "payable": [40.0, 35.0],
            "contract_liability": [10.0, 8.0],
            "short_debt": [5.0, 4.0],
            "long_debt": [15.0, 12.0],
            "bond_payable": [None, None],
            "total_liabilities": [90.0, 80.0],
        }
    )


def _fake_financial_ratios(include_latest_interim: bool = False) -> pd.DataFrame:
    """构造多年 × 4 季度累计 ROE，用于验证只取年报口径。"""
    rows = []
    quarter_dates = {
        1: "03-31",
        2: "06-30",
        3: "09-30",
        4: "12-31",
    }
    for year in range(2018, 2025):
        for quarter, month_day in quarter_dates.items():
            rows.append(
                {
                    "report_date": pd.Timestamp(f"{year}-{month_day}"),
                    "roe_avg": round((year - 2010) / 100 + quarter / 1000, 3),
                }
            )

    if include_latest_interim:
        rows.extend(
            [
                {"report_date": pd.Timestamp("2025-03-31"), "roe_avg": 0.031},
                {"report_date": pd.Timestamp("2025-06-30"), "roe_avg": 0.067},
                {"report_date": pd.Timestamp("2025-09-30"), "roe_avg": 0.102},
            ]
        )

    return pd.DataFrame(rows)


def test_prepare_revenue_trend_cumulative_to_quarterly(monkeypatch):
    """营收和经营现金流应从累计值转成单季值，跨年 Q1 自动重置。"""
    monkeypatch.setattr(
        financial_charts,
        "get_income_statement",
        lambda code: _fake_income_statement(),
    )
    monkeypatch.setattr(
        financial_charts,
        "get_cash_flow_statement",
        lambda code: _fake_cash_flow_statement(),
    )

    result = financial_charts.prepare_revenue_trend("600519")

    assert result["report_date"].dt.strftime("%Y-%m-%d").tolist() == [
        "2023-09-30",
        "2023-12-31",
        "2024-03-31",
        "2024-06-30",
    ]
    assert result["revenue"].tolist() == [450.0, 250.0, 100.0, 160.0]
    assert result["operating_cash_flow"].tolist() == [360.0, 200.0, 80.0, 130.0]


def test_prepare_profit_cashflow_allows_negative_cash_flow(monkeypatch):
    """现金流净额可以为负，不能被清洗成 None 或 0。"""
    monkeypatch.setattr(
        financial_charts,
        "get_income_statement",
        lambda code: _fake_income_statement(),
    )
    monkeypatch.setattr(
        financial_charts,
        "get_cash_flow_statement",
        lambda code: _fake_cash_flow_statement(),
    )

    result = financial_charts.prepare_profit_cashflow("600519")

    assert result["net_profit"].tolist() == [90.0, 50.0, 25.0, 40.0]
    assert result["cash_flow_net"].tolist() == [45.0, 25.0, -10.0, 40.0]


def test_prepare_balance_structure_latest_period_and_missing_none(monkeypatch):
    """资产负债结构取最新一期，缺失科目保留 None，不用 0。"""
    monkeypatch.setattr(financial_charts, "get_balance_sheet", lambda code: _fake_balance_sheet())

    result = financial_charts.prepare_balance_structure("600519")

    goodwill = result[result["item"] == "商誉"].iloc[0]
    other_assets = result[result["item"] == "其他资产"].iloc[0]
    other_liabilities = result[result["item"] == "其他负债"].iloc[0]

    assert goodwill["amount"] is None
    assert other_assets["amount"] == 50.0
    assert other_liabilities["amount"] == 20.0
    assert result["report_date"].dt.strftime("%Y-%m-%d").unique().tolist() == ["2024-06-30"]


def test_prepare_roe_uses_annual_reports_only(monkeypatch):
    """ROE 图只保留年报 12-31 的全年 roe_avg，不画季度累计假波动。"""
    monkeypatch.setattr(
        financial_charts,
        "get_financial_ratios",
        lambda code, years: _fake_financial_ratios(),
    )

    result = financial_charts.prepare_roe("600519")

    assert len(result) == 5
    assert result["report_date"].dt.strftime("%Y-%m-%d").tolist() == [
        "2020-12-31",
        "2021-12-31",
        "2022-12-31",
        "2023-12-31",
        "2024-12-31",
    ]
    assert result["roe"].tolist() == [0.104, 0.114, 0.124, 0.134, 0.144]
    assert result["is_annual"].tolist() == [True, True, True, True, True]


def test_prepare_roe_keeps_latest_interim_when_annual_not_published(monkeypatch):
    """当最新年度年报未发布时，保留最新累计 ROE 并标记为非年报。"""
    monkeypatch.setattr(
        financial_charts,
        "get_financial_ratios",
        lambda code, years: _fake_financial_ratios(include_latest_interim=True),
    )

    result = financial_charts.prepare_roe("600519")

    assert len(result) == 5
    assert result["report_date"].dt.strftime("%Y-%m-%d").tolist() == [
        "2021-12-31",
        "2022-12-31",
        "2023-12-31",
        "2024-12-31",
        "2025-09-30",
    ]
    assert result["roe"].tolist() == [0.114, 0.124, 0.134, 0.144, 0.102]
    assert result["is_annual"].tolist() == [True, True, True, True, False]


def test_prepare_revenue_trend_missing_required_column_raises(monkeypatch):
    """必需字段缺失时抛 DataNotFoundError，而不是用 0 猜测。"""
    income = _fake_income_statement().drop(columns=["revenue"])
    monkeypatch.setattr(financial_charts, "get_income_statement", lambda code: income)
    monkeypatch.setattr(
        financial_charts,
        "get_cash_flow_statement",
        lambda code: _fake_cash_flow_statement(),
    )

    try:
        financial_charts.prepare_revenue_trend("600519")
    except Exception as err:
        assert type(err).__name__ == "DataNotFoundError"
    else:
        raise AssertionError("缺少 revenue 字段时应抛 DataNotFoundError")
