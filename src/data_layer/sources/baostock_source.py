"""baostock 数据源适配器。

TECH_DESIGN 3.2：在适配器出口做字段标准化（vendor 字段 → 项目统一 schema）
TECH_DESIGN 3.6：内置重试 + VPN 提示异常

本适配器封装的 baostock 功能（按 DATA_SOURCES.md 字段映射）：
  - 日线行情（含 peTTM/pbMRQ/psTTM 估值快照）
  - 股票基本信息（全称/行业/上市日期）
  - 行业分类
  - ST/退市检测
  - 分红数据
  - 财务比率（query_profit_data / balance / cashflow / dupont / growth）
"""

import time
from datetime import datetime

import baostock as bs
import pandas as pd

from src.config import DEFAULT_HISTORY_YEARS, RETRY_INTERVAL_SECONDS, RETRY_TIMES
from src.data_layer.cleaning import safe_float
from src.data_layer.codes import to_baostock
from src.exceptions import DataNotFoundError, DataSourceError

# 日线行情 → 项目统一字段（TECH_DESIGN 3.2）
_KLINES_COLUMN_MAP = {
    "date": "date",
    "code": "code",
    "open": "open",
    "high": "high",
    "low": "low",
    "close": "close",
    "volume": "volume",
    "amount": "amount",
    "peTTM": "pe_ttm",
    "pbMRQ": "pb",
    "psTTM": "ps_ttm",
    "pcfNcfTTM": "pcf_ttm",
}


# ============================================================================
# 内部重试包装
# ============================================================================

def _retry(func, *args):
    """AGENTS.md 6.3：重试 3 次，间隔 1 秒；耗尽抛 DataSourceError。"""
    last_err = None
    for _ in range(RETRY_TIMES):
        try:
            return func(*args)
        except DataNotFoundError:
            raise       # 数据不存在不重试
        except Exception as e:
            last_err = e
            time.sleep(RETRY_INTERVAL_SECONDS)
    raise DataSourceError(f"baostock 重试 {RETRY_TIMES} 次后仍失败: {last_err}")


def _ensure_bs_login():
    """确保已登录 baostock（幂等）。"""
    lg = bs.login()
    if lg.error_code != "0":
        raise DataSourceError(f"baostock 登录失败: {lg.error_msg}")
    return lg


# ============================================================================
# 日线行情
# ============================================================================

def get_daily_klines(
    code: str, start_date: str, end_date: str
) -> pd.DataFrame:
    """获取日线行情（含估值快照 peTTM/pbMRQ/psTTM）。

    参数:
        code: 项目内部 6 位数字 → 内部转 baostock 格式
        start_date/end_date: 'YYYY-MM-DD'
        adjustflag: '2'=前复权

    返回:
        DataFrame，列名为项目统一 schema，date 已转 pd.Timestamp
        字段: date/open/high/low/close/volume/amount/pe_ttm/pb/ps_ttm/pcf_ttm
    """
    bs_code = to_baostock(code)

    def _fetch():
        lg = _ensure_bs_login()
        rs = bs.query_history_k_data_plus(
            bs_code,
            "date,code,open,high,low,close,volume,amount,peTTM,pbMRQ,psTTM,pcfNcfTTM",
            start_date=start_date,
            end_date=end_date,
            frequency="d",
            adjustflag="2",
        )
        rows = []
        while (rs.error_code == "0") and rs.next():
            rows.append(rs.get_row_data())
        if not rows:
            raise DataNotFoundError(f"baostock: {code} 在 [{start_date}, {end_date}] 无日线数据")
        df = pd.DataFrame(rows, columns=rs.fields)
        # 字段标准化 + 日期解析
        df = df.rename(columns=_KLINES_COLUMN_MAP)
        # 只保留映射后的列
        keep = [c for c in _KLINES_COLUMN_MAP.values() if c in df.columns]
        df = df[keep]
        # 日期 → pd.Timestamp（AGENTS.md 5.3）
        df["date"] = pd.to_datetime(df["date"])
        # 删除 code 列（业务层不关心，由 data_layer 控制）
        return df

    return _retry(_fetch)


def get_valuation_series(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """取历史 PE/PB/PS 序列（用于分位图）。对 get_daily_klines 的便捷封装。"""
    return get_daily_klines(code, start_date, end_date)


# ============================================================================
# 基本信息
# ============================================================================

def get_stock_basic(code: str) -> dict:
    """公司全称、股票名称、上市日期。"""
    bs_code = to_baostock(code)

    def _fetch():
        lg = _ensure_bs_login()
        rs = bs.query_stock_basic(code=bs_code)
        rows = []
        while (rs.error_code == "0") and rs.next():
            rows.append(rs.get_row_data())
        if not rows:
            raise DataNotFoundError(f"baostock: {code} 无基本信息")
        fields = rs.fields
        raw = dict(zip(fields, rows[0]))
        return {
            "code": code,
            "code_name": raw.get("code_name", ""),
            "ipo_date": raw.get("ipoDate", ""),
        }

    return _retry(_fetch)


def get_industry(code: str) -> str:
    """所属行业（证监会分类）。"""
    bs_code = to_baostock(code)

    def _fetch():
        lg = _ensure_bs_login()
        rs = bs.query_stock_industry(code=bs_code)
        rows = []
        while (rs.error_code == "0") and rs.next():
            rows.append(rs.get_row_data())
        if not rows:
            raise DataNotFoundError(f"baostock: {code} 无行业信息")
        return rows[0][rs.fields.index("industry")] if "industry" in rs.fields else ""

    return _retry(_fetch)


def get_code_name(code: str) -> str:
    """只取股票简称（ST 过滤用）."""
    import re
    bs_code = to_baostock(code)

    def _fetch():
        lg = _ensure_bs_login()
        rs = bs.query_stock_basic(code=bs_code)
        rows = []
        while (rs.error_code == "0") and rs.next():
            rows.append(rs.get_row_data())
        if not rows:
            raise DataNotFoundError(f"baostock: {code} 无基本信息")
        return rows[0][rs.fields.index("code_name")] if "code_name" in rs.fields else ""

    return _retry(_fetch)


def is_tradable(code: str) -> bool:
    """是否可交易（非 ST / 非退市）。

    ST 判断规则（AGENTS.md 5.5）：
    名称含 ST/*ST/退 的标记不可交易。MVP 阶段在 screening 层过滤。
    """
    import re
    try:
        name = get_code_name(code)
        return not bool(re.search(r"(ST|\*ST|退)", name))
    except DataNotFoundError:
        return False             # 查不到就是不可交易


# ============================================================================
# 财务比率
# ============================================================================

def get_financial_ratios(code: str, years: int = DEFAULT_HISTORY_YEARS) -> pd.DataFrame:
    """获取财务比率季度序列。

    参数:
        code: 项目内部 6 位股票代码，内部转换为 baostock 格式
        years: 回溯年数，单位：年；默认 10 年

    返回:
        DataFrame，按 report_date 升序排列。字段包括:
        code/year/quarter/pub_date/report_date/roe_avg/np_margin/gp_margin/
        net_profit/eps_ttm/total_share/liqa_share。
        其中 ROE/毛利率/净利率为小数，净利润单位：元，股本单位：股。

    数据源出处:
        baostock query_profit_data 接口。营收不使用 MBRevenue，因为部分股票为空；
        营收统一走 akshare 新浪利润表"营业总收入"。
    """
    bs_code = to_baostock(code)
    current_year = datetime.now().year
    start_year = current_year - years + 1

    def _fetch() -> pd.DataFrame:
        _ensure_bs_login()
        rows = []
        for year in range(start_year, current_year + 1):
            for quarter in range(1, 5):
                rs = bs.query_profit_data(code=bs_code, year=year, quarter=quarter)
                if rs.error_code != "0":
                    raise DataSourceError(
                        f"baostock 财务比率查询失败: {code} {year}Q{quarter} {rs.error_msg}"
                    )

                while rs.next():
                    raw = dict(zip(rs.fields, rs.get_row_data()))
                    rows.append(
                        {
                            "code": code,
                            "year": year,
                            "quarter": quarter,
                            "pub_date": pd.to_datetime(raw.get("pubDate"), errors="coerce"),
                            "report_date": pd.to_datetime(raw.get("statDate"), errors="coerce"),
                            "roe_avg": safe_float(raw.get("roeAvg")),
                            "np_margin": safe_float(raw.get("npMargin")),
                            "gp_margin": safe_float(raw.get("gpMargin")),
                            "net_profit": safe_float(raw.get("netProfit")),
                            "eps_ttm": safe_float(raw.get("epsTTM")),
                            "total_share": safe_float(raw.get("totalShare")),
                            "liqa_share": safe_float(raw.get("liqaShare")),
                        }
                    )

        if not rows:
            raise DataNotFoundError(f"baostock: {code} 近 {years} 年无财务比率数据")

        df = pd.DataFrame(rows)
        df = df.dropna(subset=["report_date"])
        df = df.drop_duplicates(subset=["report_date"], keep="last")
        return df.sort_values("report_date").reset_index(drop=True)

    return _retry(_fetch)


# ============================================================================
# 日期范围工具
# ============================================================================

def _years_back_date(years: int) -> str:
    """返回 N 年前日期（'YYYY-MM-DD'），粗略——用自然日不要求精确到交易日。"""
    from datetime import timedelta
    return (datetime.now() - timedelta(days=years * 365)).strftime("%Y-%m-%d")


def default_history_range(years: int = 8) -> tuple:
    """默认历史范围：N 年前至今。"""
    return _years_back_date(years), datetime.now().strftime("%Y-%m-%d")
