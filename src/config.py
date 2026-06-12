"""全局配置与常量。

集中存放项目级常量，避免代码里出现"魔法数字"（AGENTS.md 9.2）。
所有路径基于项目根目录动态计算，不硬编码绝对路径。
"""

from pathlib import Path

# ============================================================================
# 路径
# ============================================================================

# 项目根目录：本文件在 src/config.py，向上两级即根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# 数据缓存根目录
DATA_DIR = PROJECT_ROOT / "data"
KLINES_DIR = DATA_DIR / "klines"          # 日线缓存
FINANCIAL_DIR = DATA_DIR / "financial"    # 财务缓存
RESEARCH_DIR = DATA_DIR / "research"      # 定性表单 JSON


# ============================================================================
# 业务常量
# ============================================================================

# 估值分位计算窗口（年）。注意区分：
#   - 数据存储深度 = 10 年（RESEARCH.md）
#   - 分位计算窗口 = 8 年（STRATEGY.md 3.4，视频经验值）
VALUATION_WINDOW_YEARS = 8

# 历史数据默认拉取深度（年）
DEFAULT_HISTORY_YEARS = 10

# 一年的近似交易日数（A 股约 242 个）
TRADING_DAYS_PER_YEAR = 242


# ============================================================================
# 数据源 / 网络
# ============================================================================

# 数据源调用失败时的重试参数（AGENTS.md 6.3）
RETRY_TIMES = 3
RETRY_INTERVAL_SECONDS = 1.0

# 网络请求超时（秒）
REQUEST_TIMEOUT_SECONDS = 10

# 缓存有效期（小时）。超过则重新拉取（AGENTS.md 6.2：每天最多刷新一次）
CACHE_MAX_AGE_HOURS = 24


# ============================================================================
# 估值温度标签（STRATEGY.md 3.4）
# ============================================================================

VALUATION_LABEL_LOW = "偏低"
VALUATION_LABEL_FAIR = "合理"
VALUATION_LABEL_HIGH = "偏高"


def ensure_data_dirs() -> None:
    """确保数据缓存目录存在。应用启动时调用一次。"""
    for d in (KLINES_DIR, FINANCIAL_DIR, RESEARCH_DIR):
        d.mkdir(parents=True, exist_ok=True)
