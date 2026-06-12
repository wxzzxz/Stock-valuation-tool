# TECH_DESIGN.md — 技术设计文档

> 本文档定义"怎么实现"：模块划分、数据层接口、各数据源适配器、脏数据处理、缓存、UI 结构。
>
> 与其他文档的关系：`PRD.md` 讲做什么功能，`STRATEGY.md` 讲业务逻辑，`AGENTS.md` 讲代码规范，**本文讲技术架构**。冲突时优先级见 AGENTS.md 9.3。
>
> 版本：MVP (v0.1)　|　编写日期：2026-06-11　|　基于：PRD.md + DATA_SOURCES.md + AGENTS.md

---

## 〇、关键技术决策（先读）

本次设计阶段拍板的几个选型（依据 PRD + 数据验证结果）：

| 决策点 | 选择 | 理由 |
|---|---|---|
| data_layer 接口风格 | **一组独立函数**（`get_daily_klines()` 等）| 简单直接，AGENTS.md 示例一致，新手友好 |
| 定性表单存储 | **每只股一个 JSON**（`data/research/<code>.json`）| 可读、可手改、可版本控制 |
| 首个端到端闭环 | **PE/PB/PS 分位图** | 数据最现成（baostock 日线自带 peTTM 等），不用拼 TTM，最快验证技术栈 |
| 估值分位数据源 | baostock 日线现成的 `peTTM/pbMRQ/psTTM` | 省掉"日市值×季度TTM"时间序列拼接（最易错部分）|
| 财报科目明细 | akshare 新浪三表 | baostock 只有比率没有金额 |
| 缓存 | Parquet 文件，按股票+数据类型分文件 | AGENTS.md 6.2 |

---

## 一、整体架构

### 1.1 分层架构图

```
┌─────────────────────────────────────────────────────────────┐
│  UI 层 (src/ui/)            Streamlit 一页式研究面板          │
│  - 输入股票代码                                              │
│  - 渲染图表 + 定性表单                                       │
└───────────────────────────┬─────────────────────────────────┘
                            │ 只调用业务层，不碰数据源
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│ screening/   │   │ valuation/   │   │ research/    │
│ 过滤+财务图  │   │ 估值分位算法 │   │ 定性表单存取 │
└──────┬───────┘   └──────┬───────┘   └──────┬───────┘
       │                  │                  │
       └──────────────────┼──────────────────┘
                          │ 只调用 data_layer 暴露的函数
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  data_layer/              统一数据访问层                     │
│  - 对上暴露 get_xxx() 函数（业务层只认这些）                │
│  - 内部决定调哪个 source、做字段标准化、脏数据清洗、缓存    │
│  ┌──────────┬──────────────┬────────────┬────────────────┐  │
│  │baostock_ │ akshare_sina_│ tencent_   │ cache.py       │  │
│  │source    │ source       │ source     │ (Parquet)      │  │
│  └──────────┴──────────────┴────────────┴────────────────┘  │
└─────────────────────────────────────────────────────────────┘
       │              │              │
       ▼              ▼              ▼
   baostock     akshare新浪    腾讯HTTP
```

### 1.2 依赖方向（铁律）

```
ui → screening/valuation/research → data_layer → (各 source) → 第三方库
```

- **依赖只能从上往下**，不能反向，不能跨层
- UI 不准 import baostock/akshare（AGENTS.md 6.1）
- 业务层（screening/valuation/research）不准 import baostock/akshare，只能 import data_layer
- 只有 `data_layer/sources/*` 里才能 import baostock/akshare/requests

---

## 二、目录结构（落地版）

在 AGENTS.md 四的基础上细化：

```
src/
├── __init__.py
├── config.py                      # 全局常量（窗口年数、缓存路径、股票代码常量等）
├── exceptions.py                  # 自定义异常（DataNotFoundError, DataSourceError）
│
├── data_layer/
│   ├── __init__.py                # 对上暴露的统一函数（业务层 import 这里）
│   ├── codes.py                   # 股票代码格式转换 + 市场判断（AGENTS.md 5.4）
│   ├── cleaning.py                # 脏数据清洗（分红"或"字、空值、负值）
│   ├── cache.py                   # Parquet 读写
│   └── sources/
│       ├── __init__.py
│       ├── baostock_source.py     # 行情/财务比率/估值快照/行业/分红/基本信息
│       ├── akshare_sina_source.py # 财报三表科目明细
│       └── tencent_source.py      # 实时 PE/PB/市值
│
├── valuation/
│   ├── __init__.py
│   ├── ttm.py                     # TTM 计算（必须单测）
│   └── relative.py                # PE/PB/PS 历史分位（均值±标准差）
│
├── screening/
│   ├── __init__.py
│   ├── filters.py                 # ST/退市过滤
│   └── financial_charts.py        # 财务 4 张图的数据准备
│
├── research/
│   ├── __init__.py
│   └── qualitative.py             # 定性表单 JSON 存取
│
└── ui/
    ├── __init__.py
    ├── app.py                     # Streamlit 入口
    └── components/                # 可复用 UI 组件（图表渲染等）
        ├── __init__.py
        ├── valuation_chart.py
        ├── financial_charts.py
        └── qualitative_form.py

data/
├── klines/                        # <code>_klines.parquet
├── financial/                     # <code>_financial.parquet
└── research/                      # <code>.json（定性表单）
```

---

## 三、data_layer 设计（核心）

### 3.1 对外暴露的函数（业务层只认这些）

`src/data_layer/__init__.py` 暴露一组独立函数。业务层 `from src.data_layer import xxx`：

```python
# ---- 行情 ----
def get_daily_klines(code: str, start: str, end: str,
                     use_cache: bool = True) -> pd.DataFrame:
    """日线行情（含 peTTM/pbMRQ/psTTM 估值快照）。来源：baostock。"""

# ---- 估值 ----
def get_valuation_series(code: str, years: int = 8) -> pd.DataFrame:
    """历史 PE/PB/PS 序列（用于分位图）。来源：baostock 日线现成字段。"""

def get_realtime_valuation(code: str) -> dict:
    """实时 PE/PB/市值。来源：腾讯 HTTP。返回 {pe_ttm, pb, market_cap, ...}。"""

# ---- 财务 ----
def get_financial_ratios(code: str, years: int = 10) -> pd.DataFrame:
    """财务比率（ROE/毛利率/资产负债率等，按季度）。来源：baostock。"""

def get_balance_sheet(code: str) -> pd.DataFrame:
    """资产负债表科目明细（货币资金/应收/应付/商誉等）。来源：akshare 新浪。"""

def get_income_statement(code: str) -> pd.DataFrame:
    """利润表科目明细（营收/净利润等，补 baostock MBRevenue 空缺）。来源：akshare 新浪。"""

def get_dividend(code: str) -> pd.DataFrame:
    """分红历史。来源：baostock（已清洗"或"字脏数据）。"""

# ---- 基本信息 ----
def get_stock_basic(code: str) -> dict:
    """公司全称/行业/上市日期。来源：baostock。"""

def get_industry(code: str) -> str:
    """所属行业（证监会分类）。来源：baostock。"""

def is_tradable(code: str) -> bool:
    """是否可交易（非 ST/退市）。来源：baostock。screening 过滤用。"""
```

### 3.2 字段标准化（关键设计）

**每个 source 适配器负责把原始字段翻译成项目统一命名**，业务层永远看不到 vendor 差异。

例：日线行情统一 schema（baostock 字段 → 项目字段）：

| 项目字段 | baostock 原字段 | 类型/单位 |
|---|---|---|
| `date` | `date` | pd.Timestamp |
| `code` | `code`（去掉 sh./sz.）| str '600519' |
| `open/high/low/close` | 同名 | float 元 |
| `volume` | `volume` | int 股 |
| `pe_ttm` | `peTTM` | float 倍 |
| `pb` | `pbMRQ` | float 倍 |
| `ps_ttm` | `psTTM` | float 倍 |

标准化在 source 适配器**出口处**完成。统一 schema 定义放在 `data_layer/__init__.py` 或单独的 `schemas.py`，作为契约。

### 3.3 股票代码转换（codes.py）

实现 AGENTS.md 5.4 的约定：

```python
def to_baostock(code: str) -> str:
    """'600519' → 'sh.600519'。按首位判断市场。"""

def to_tencent(code: str) -> str:
    """'600519' → 'sh600519'。"""

def to_sina(code: str) -> str:
    """'600519' → 'sh600519'。"""

def detect_market(code: str) -> str:
    """返回 'sh'/'sz'/'bj'。6/9→sh, 0/3→sz, 4/8→bj。"""

def normalize(code: str) -> str:
    """任意格式 → 6 位纯数字。入口处统一调用。"""
```

**这个模块必须单测**（AGENTS.md 7.1 列了"股票代码格式转换"为必测项）。

### 3.4 脏数据清洗（cleaning.py）

集中处理 DATA_SOURCES.md 发现的脏数据：

```python
def parse_dividend_cash(raw: str) -> float | None:
    """解析分红现金字段，处理'23.3199或25.911'这类脏数据。
    规则：含"或"取第一个数；空字符串返回 None；纯数字直接转。
    """

def safe_float(raw, default=None) -> float | None:
    """安全转 float：空字符串/None/'--' → default。"""

def clean_valuation(value: float | None) -> float | None:
    """估值指标清洗：负值（如负 PE、负市现率）返回 None。
    依据 AGENTS.md 5.5：负值 UI 显示 '—'。
    """
```

### 3.5 缓存（cache.py）

```python
def cache_path(code: str, data_type: str) -> Path:
    """data/<data_type>/<code>_<data_type>.parquet"""

def read_cache(code: str, data_type: str, max_age_hours: int = 24) -> pd.DataFrame | None:
    """读缓存，超过 max_age 返回 None（触发重新拉取）。"""

def write_cache(code: str, data_type: str, df: pd.DataFrame) -> None:
    """写 Parquet。"""
```

缓存策略（AGENTS.md 6.2）：历史财务/日线缓存，当日刷新一次；实时估值不缓存。

### 3.6 重试与异常（exceptions.py + 装饰器）

```python
# exceptions.py
class DataNotFoundError(Exception): ...   # 数据源返回空
class DataSourceError(Exception): ...     # 重试耗尽后的连接错误

# 重试装饰器（AGENTS.md 6.3：3 次，间隔 1 秒）
@retry(times=3, interval=1.0)
def _fetch_xxx(...): ...
```

**VPN 友好提示**（DATA_SOURCES.md 风险表）：akshare/腾讯类接口连接失败时，`DataSourceError` 的消息要包含"请确认是否关闭 VPN"，UI 层捕获后明确提示用户，而不是只报一个网络错误。

---

## 四、valuation 模块设计

### 4.1 TTM 计算（ttm.py，必须单测）

实现 AGENTS.md 5.6 / STRATEGY.md 3.5 的公式：

```python
def calculate_ttm(annual_report: float, latest_quarter_cumulative: float,
                  same_quarter_last_year_cumulative: float) -> float:
    """TTM = 最新年报 + 最新季报累计 − 去年同期季报累计。

    参数（单位均为元）:
        annual_report: 去年全年报数值
        latest_quarter_cumulative: 今年最新季报的累计值
        same_quarter_last_year_cumulative: 去年同期季报的累计值
    """
    return annual_report + latest_quarter_cumulative - same_quarter_last_year_cumulative
```

> 用途：MVP 分位图主路径用 baostock 现成的 peTTM，但本函数仍要实现 + 单测，
> 用于**交叉验证** baostock 现成值是否可信（旁路对照），也为 v0.2 DCF 打基础。

### 4.2 历史分位（relative.py，必须单测）

实现 STRATEGY.md 3.4 —— **均值 ± 1 个标准差**（不是百分位）：

```python
def calculate_band(series: pd.Series) -> dict:
    """计算估值分位三条线。

    方法论：STRATEGY.md 3.4。高估线=均值+标准差，低估线=均值−标准差，窗口 8 年。

    参数:
        series: 历史 PE（或 PB/PS）序列，已去除 None/负值

    返回:
        {'mean': μ, 'std': σ, 'high': μ+σ, 'low': μ−σ}
    """

def classify_valuation(current: float, band: dict) -> str:
    """判断估值温度：current < low→'偏低'；current > high→'偏高'；否则'合理'。"""
```

**单测用合成数据**（AGENTS.md 7.3）：喂一组已知均值/标准差的假序列，断言 high/low 等于 μ±σ。**禁止**写 `assert pe == 6.32` 这种绑定真实行情的断言。

### 4.3 指标自动推荐（relative.py）

实现 STRATEGY.md 3.3：

```python
def recommend_metric(industry: str, profit_stability: float) -> str:
    """推荐看 PE/PB/PS。利润稳定大公司→PE；重资产/银行→PB；高增长低利润→PS。
    MVP 阶段三个都算都展示，本函数只给提示标签。
    """
```

---

## 五、screening 模块设计

### 5.1 过滤（filters.py）

```python
def is_st_or_delisted(code: str) -> bool:
    """是否 ST/退市（看名称含 ST/*ST/退）。"""

def filter_valid(code: str) -> None:
    """无效标的抛 DataNotFoundError，UI 给提示。MVP 在面板入口调用。"""
```

### 5.2 财务图表数据准备（financial_charts.py）

为 PRD F1.2 的 4 张图准备数据（不画图，只准备 DataFrame，画图在 ui/components）：

```python
def prepare_revenue_trend(code: str) -> pd.DataFrame:
    """业绩趋势图数据：季度营收 + 经营现金流。营收来自 akshare 新浪利润表。"""

def prepare_profit_cashflow(code: str) -> pd.DataFrame:
    """利润现金流图数据：净利润 + 现金流净额。"""

def prepare_balance_structure(code: str) -> pd.DataFrame:
    """资产负债结构图数据：资产端/负债端科目金额。来自 akshare 新浪资产负债表。"""

def prepare_roe(code: str) -> pd.DataFrame:
    """ROE 图数据：近 5 年 ROE。来自 baostock。"""
```

---

## 六、research 模块设计（定性表单）

### 6.1 存储格式（qualitative.py）

每只股一个 JSON，`data/research/<code>.json`：

```json
{
  "code": "600519",
  "updated_at": "2026-06-11T10:30:00",
  "company": {
    "mission_vision": "用户手填",
    "core_products": "",
    "pricing_power": "是/否/不知道",
    "market_analysis": "",
    "ownership": ""
  },
  "industry": {
    "cycle": "成长/成熟/...",
    "competition": "百舸争流/一超多强/巨头垄断",
    "chain_position": "前端/中端/后端",
    "bargaining_power": ""
  }
}
```

```python
def load_research(code: str) -> dict:
    """读定性表单，不存在返回空模板。"""

def save_research(code: str, data: dict) -> None:
    """写 JSON，更新 updated_at。"""

def empty_template(code: str) -> dict:
    """返回空模板（字段齐全，值为空）。"""
```

---

## 七、UI 设计（Streamlit 一页式）

### 7.1 页面结构（app.py）

```
┌────────────────────────────────────────────┐
│  [输入框: 股票代码]  [查询按钮]              │
├────────────────────────────────────────────┤
│  ❶ 基本信息条：全称 | 行业 | 上市日期 | 市值 │
│     （无效标的此处提示 ST/退市）             │
├────────────────────────────────────────────┤
│  ❷ 估值面板（首个闭环，先做这个）           │
│     - PE/PB/PS 当前值 + 温度标签             │
│     - 历史分位图（招商银行图样式）           │
├────────────────────────────────────────────┤
│  ❸ 财务面板（5b 阶段做）                     │
│     - 业绩趋势 / 利润现金流 / 资产负债 / ROE │
├────────────────────────────────────────────┤
│  ❹ 定性研究表单（5d 阶段做）                 │
│     - 使命愿景/竞争格局... 输入框，可保存    │
└────────────────────────────────────────────┘
```

### 7.2 图表组件（components/）

- 用 **Plotly**（AGENTS.md 二：Streamlit 内置 + Plotly）
- `valuation_chart.py`：折线（历史 PE）+ 3 条水平参考线（均值/高估/低估）+ 当前值标记
- 负值/缺失：显示 "—"，不画异常点

### 7.3 缓存与交互

- 用 `@st.cache_data` 包数据获取（避免每次交互重新拉数）
- 定性表单用 `st.session_state` 暂存，点"保存"才写 JSON

---

## 八、首个端到端闭环（5a + 5b 起步）

按 PRD 里程碑，第一个可运行闭环聚焦**估值分位图**（数据最现成）：

```
最小链路：
输入 '600519'
  → data_layer.is_tradable() 过滤
  → data_layer.get_valuation_series('600519', years=8)   [baostock 日线 peTTM]
  → valuation.calculate_band(series['pe_ttm'])           [算均值±std]
  → valuation.classify_valuation(current, band)          [温度标签]
  → ui/components/valuation_chart 渲染分位图
```

这条链路打通 = 5a 骨架完成（数据流 + UI 跑通）+ 5b 第一个真实功能。

**这条链路要写的单测**：
- `test_codes.py`：代码转换
- `test_ttm.py`：TTM 公式（合成数据）
- `test_relative.py`：分位 band 计算 + 温度分类（合成数据）

---

## 九、构建顺序（对接 Step 5）

| 子阶段 | 做什么 | 产出 |
|---|---|---|
| 5a 骨架 | 项目骨架 + config/exceptions + codes.py + 一个占位 Streamlit 页 | 能 `streamlit run` |
| 5b-1 估值闭环 | data_layer 估值函数 + valuation 分位 + 估值面板 | **首个端到端可演示** |
| 5b-2 财务图 | akshare 新浪三表接入 + 财务 4 图 | 财务面板 |
| 5c 完善估值 | 腾讯实时估值 + 指标推荐 + K线 | 股价面板完整 |
| 5d 打磨 | 定性表单 + 缓存 + 错误处理 + VPN 提示 | MVP 完成 |

每个子阶段结束都是"可运行 + 可演示"状态。

---

## 十、待确认 / 风险

| 项 | 说明 |
|---|---|
| akshare 新浪季度营收的"单季 vs 累计" | 新浪利润表给的是累计值，画季度柱状图要做差分（Q2=半年报−Q1）。实现时验证 |
| baostock peTTM 与自算 TTM 的一致性 | 5b 阶段做一次交叉验证，差异大要查原因 |
| 资产负债表科目名跨公司差异 | 用模糊匹配（"应收"in col），不硬编码全名 |
| Streamlit 多次 rerun 的性能 | 用 `@st.cache_data` + Parquet 缓存控制；必要时加 loading 提示 |

---

## 修订日志
- 2026-06-11 v0.1：初版。基于 PRD + 数据验证结果。确定独立函数式 data_layer、JSON 定性存储、PE/PB/PS 分位图为首个闭环。
