# AGENTS.md — AI 协作规则

> 这份文档是项目的"宪法"。所有 AI 助手（Claude / Codex / 其他）在为本项目生成代码、文档、回答问题时，**必须遵循这里的规则**。
>
> 用户在协作时也可以直接把"按 AGENTS.md 来"放在请求里，AI 应自动加载并对照。
>
> 当规则不能覆盖具体情况时，AI 应**主动询问而不是猜测**。

---

## 一、项目概况（AI 必读）

| 项目 | 内容 |
|---|---|
| 名称 | 股票估值分析工具 |
| 阶段 | 学习 + 验证（个人项目） |
| 用户 | 仅作者本人 |
| 目标 | 自动化筛选 A 股中"业绩优、估值低"的公司，辅助长期投资决策 |
| 工作目录 | `F:\金融\估值分析` |
| 主要文档 | `RESEARCH.md` / `DATA_SOURCES.md` / `PRD.md` / `TECH_DESIGN.md` / `STRATEGIES/` |

---

## 二、技术栈（强约束）

| 层 | 选型 | 备注 |
|---|---|---|
| Python | **3.11**（Miniconda 环境 `stock`） | 不允许降级到 3.8/3.9 |
| 数据主源 | **baostock** | 详见 `DATA_SOURCES.md` |
| 数据辅源 | 腾讯财经 HTTP 直连 | 用于实时 PE/PB/市值 |
| 数据后备 | akshare | 仅在 baostock 不覆盖时使用，且必须加重试 |
| UI | **Streamlit** | 不引入 React/Vue/Flask 等额外框架 |
| 数据处理 | pandas | 主要数据结构 |
| 测试 | **pytest** | 关键公式必须有单测 |
| 本地缓存 | SQLite 或 Parquet 文件 | MVP 阶段先用 Parquet，简单 |
| 绘图 | Streamlit 内置 + Plotly | 不引入 matplotlib 单独使用 |

**禁止未经讨论引入新库**。AI 如果觉得某场景需要新库（如 `talib` / `mplfinance` / `sqlalchemy`），**先在回复里提出并等用户确认**，再写代码。

---

## 三、代码风格

### 3.1 格式化与规范

- 遵循 **PEP 8**
- 行宽 **100 字符**（不是默认 79）
- 推荐使用 **Black** 自动格式化（行宽 100）
- 推荐使用 **Ruff** 或 **flake8** 做 linting
- 缩进：4 个空格（不用 Tab）

### 3.2 类型注解

**强制**为所有公开函数（不以下划线开头）添加类型注解：

```python
def calculate_pe_ttm(net_profit: float, market_cap: float) -> float:
    """计算 PE(TTM)。"""
    ...
```

私有函数（`_xxx`）可以省略，但鼓励加。

### 3.3 命名约定

| 类型 | 风格 | 示例 |
|---|---|---|
| 文件 / 目录 | snake_case | `data_layer/baostock_source.py` |
| 函数 / 变量 | snake_case | `calculate_pe_ttm` / `stock_code` |
| 类 | PascalCase | `BaostockSource` / `ValuationEngine` |
| 常量 | UPPER_SNAKE | `DEFAULT_HISTORY_YEARS = 10` |
| 私有 | 前置下划线 | `_internal_helper()` |

**变量名一律用英文**，禁止中文变量名（会和 IDE、第三方库冲突）。

### 3.4 注释与 docstring

- **注释和 docstring 用中文**
- **变量名、字符串字面量用英文**
- 公开函数必须有 docstring，说明：
  - 一句话描述
  - 参数含义（含单位！如 `市值(亿元)`）
  - 返回值含义
  - 关键公式（如果涉及）
  - 数据源出处（如果涉及）

示例：

```python
def calculate_pe_ttm(net_profit_ttm: float, market_cap: float) -> float:
    """计算 PE(TTM)。

    公式：PE(TTM) = 总市值 / 滚动 12 个月净利润

    参数:
        net_profit_ttm: 滚动 12 个月净利润，单位：元
        market_cap: 总市值，单位：元

    返回:
        PE 倍数（无量纲），保留 2 位小数
        若净利润 <= 0 返回 None（亏损公司 PE 无意义）

    数据源约定:
        net_profit 来自 baostock query_profit_data 接口
        market_cap 来自 baostock 或腾讯 HTTP
    """
    if net_profit_ttm <= 0:
        return None
    return round(market_cap / net_profit_ttm, 2)
```

---

## 四、目录结构（统一约定）

```
F:\金融\估值分析\
├── AGENTS.md                # 本文件
├── RESEARCH.md              # 业务研究
├── DATA_SOURCES.md          # 数据源选型
├── PRD.md                   # 产品需求（Step 3 产出）
├── TECH_DESIGN.md           # 技术设计（Step 4 产出）
├── STRATEGIES\              # 估值策略知识库
│   ├── INDEX.md
│   └── PE_RELATIVE.md
├── src\                     # 源代码
│   ├── data_layer\          # 数据获取与缓存
│   │   ├── sources\         # 各数据源适配器
│   │   └── cache.py
│   ├── valuation\           # 估值算法
│   │   ├── pe_relative.py
│   │   └── dcf.py
│   ├── screening\           # 筛选策略
│   └── ui\                  # Streamlit 界面
│       └── app.py
├── tests\                   # pytest 测试
│   ├── test_valuation\      # 估值公式测试（强制）
│   ├── test_data_layer\     # 数据层测试
│   └── test_screening\      # 筛选逻辑测试
├── data\                    # 本地缓存（Parquet）
└── notebooks\               # 临时探索的 Jupyter（可选，不入主流程）
```

**AI 生成新模块时必须遵守这个结构**，不要把所有代码堆在 `src/` 根目录或 `main.py` 里。

---

## 五、金融领域约定（重点 · AI 易错点）

这一节是项目最容易出错的地方。AI 生成代码时**必须**严格遵守。

### 5.1 数字精度

| 场景 | 单位 | 精度 | 类型 |
|---|---|---|---|
| 股价 | 元 | 2 位小数 | float |
| 涨跌幅 | 小数（0.0523 表示 5.23%） | 4 位小数 | float |
| 显示用涨跌幅 | 百分数字符串 | 2 位小数 + `%` | str (仅 UI 层) |
| 总市值 / 流通市值 | **元**（存储） / **亿元**（显示） | 存储原值，显示保留 2 位 | float |
| 净利润 / 营业收入 | **元**（存储） / **亿元**（显示） | 同上 | float |
| PE / PB / PS | 倍数（无量纲） | 2 位小数 | float |
| ROE / 毛利率 | 小数（0.15 表示 15%） | 4 位小数 | float |
| 成交量 | 股 | 整数 | int |
| 成交额 | 元 | 2 位小数 | float |

**底层存储一律用"元"和"小数"**，UI 层负责换算单位和格式化。绝对禁止"有时候用万有时候用亿"的混乱。

### 5.2 涉及货币计算时

- 估值公式（PE / PB）内部计算用 `float` 足够，因为这些是比值
- 单只股票的金额累加（如组合估值汇总）也用 `float`
- 不需要为 MVP 引入 `Decimal`，避免过度工程

### 5.3 日期处理

- 日期一律用 **`pd.Timestamp` 或 `datetime.date`**，禁止用字符串到处传
- 数据源接口边界处做转换：拿到字符串立即解析成 `date`
- 区分**交易日**和**自然日**：估值历史分位、PE 中位数等用交易日；持有期、距上市天数等用自然日
- 日期范围统一用 **闭区间**：`[start_date, end_date]` 两端都包含
- 字符串格式统一 `YYYY-MM-DD`（如 `'2024-09-30'`）

### 5.4 股票代码格式

A 股代码在不同源里格式不同，**项目内统一用 6 位纯数字字符串**：

| 来源 | 原始格式 | 转换后 |
|---|---|---|
| baostock | `'sh.600519'` / `'sz.000001'` | `'600519'` / `'000001'` |
| 腾讯 | `'sh600519'` / `'sz000001'` | `'600519'` / `'000001'` |
| akshare | `'600519'`（部分接口）/ `'sh600519'`（部分接口） | `'600519'` |
| 项目内部 | — | **`'600519'`** |

`data_layer` 每个 source 适配器**负责在边界做格式转换**，业务层只看到 `'600519'`。

判断市场：
- 6 / 9 开头 → 上海（sh）
- 0 / 3 开头 → 深圳（sz）
- 4 / 8 开头 → 北交所（bj）

### 5.5 缺失数据 / 异常值

| 情况 | 处理 |
|---|---|
| 数据源返回空 | 抛 `DataNotFoundError`，不要返回 None 让上层猜 |
| 字段缺失（如部分老财报无 ROE） | 用 `None`（不要用 0，0 有具体业务含义） |
| 数值为 NaN | 在 data_layer 出口处统一处理：要么补齐、要么显式标注 |
| 负利润 → PE | 返回 `None` 并打日志；UI 显示 "—" 而不是 "-23.5" |
| 停牌期数据 | K 线该日就没有，不要伪造为前值 |
| ST 股 / 退市股 | MVP 阶段直接过滤掉（在 screening 层），不参与估值 |

### 5.6 TTM（Trailing Twelve Months）计算

TTM 净利润不是简单的"过去 4 个季度相加"，正确公式：

```
TTM = 最近 4 个季度财报 - 去年同期 4 个季度财报 + 去年全年财报
     = 当前披露的最新年报 + 最新季报 - 去年同期季报
```

例如：现在是 2024-11，最新季报是 2024Q3：
```
TTM 净利润 = 2024Q3 净利润 - 2023Q3 净利润 + 2023 年报净利润
```

**这个公式必须有单元测试覆盖**，是金融工具最常见的算错点。

---

## 六、数据层规则（重要）

### 6.1 调用边界

**禁止业务代码（valuation / screening / ui）直接 `import baostock` 或 `import akshare`**。

所有数据访问必须通过 `data_layer`：

```python
# ❌ 错误：业务代码直接调用 baostock
import baostock as bs
def my_screening():
    bs.login()
    rs = bs.query_history_k_data_plus(...)

# ✅ 正确：通过 data_layer
from src.data_layer import get_daily_klines
def my_screening():
    df = get_daily_klines('600519', '2024-01-01', '2024-12-31')
```

理由：以后换源（如 baostock 挂了切 akshare）只改一个地方。

### 6.2 缓存策略（MVP）

- 历史财务数据：拉一次后缓存到 `data/financial/` 下 Parquet 文件，每天最多刷新一次
- 历史日线：同样缓存，按股票分文件
- 当日数据 / 实时估值：不缓存
- 缓存文件名规则：`<stock_code>_<data_type>.parquet`（如 `600519_klines.parquet`）

### 6.3 错误处理

- 数据源调用一律包裹 `try/except`
- 网络/连接错误自动重试 **3 次**，间隔 1 秒
- 重试失败抛自定义异常 `DataSourceError`，上层捕获后决定降级或报错给 UI

---

## 七、测试要求

### 7.1 必须测试的部分

| 模块 | 是否要测试 | 备注 |
|---|---|---|
| `src/valuation/*` 所有估值公式 | **必须** | 用手算或经典例子作为预期值 |
| `src/data_layer/*` 数据转换函数 | **必须** | 如股票代码格式转换、TTM 计算 |
| `src/screening/*` 筛选策略 | 建议 | 至少用合成数据测一遍 |
| `src/ui/*` Streamlit 界面 | 不强制 | 手动测就行 |

### 7.2 测试文件命名

- 测试文件：`tests/test_valuation/test_pe_relative.py`（对应 `src/valuation/pe_relative.py`）
- 测试函数：`test_<被测函数名>_<场景>`，如 `test_calculate_pe_ttm_normal_case` / `test_calculate_pe_ttm_negative_profit`

### 7.3 测试要求

- 每个估值公式至少 3 个测试：
  1. **正常案例**（用**构造的合成数据 + 手算预期**，不要用真实公司的实时值）
  2. **边界案例**（如负利润、零值）
  3. **异常案例**（如 None 输入）

> ⚠️ **单测预期值必须用合成数据，禁止绑定真实公司的实时市场数据。**
> 真实公司的 PE/PB/市值会随股价和滚动财报每天变化，写成断言（如 `assert pe == 18.3`）必然过期失败，还会误导人以为这是"正确答案"。
> 正确做法：构造一组数字简单、能心算的输入，断言函数输出等于手算结果。验证工具与真实行情是否一致，应在运行时实时拉取，再与理杏仁/雪球**人工对比**，而不是固化在测试里。

示例：

```python
# tests/test_valuation/test_pe_relative.py
from src.valuation.pe_relative import calculate_pe_ttm

def test_calculate_pe_ttm_normal_case():
    """正常情况：用合成数据验证公式 PE = 市值 / TTM净利润。"""
    # 构造易心算的数据：市值 1000 亿 / 净利润 100 亿 = 10 倍
    pe = calculate_pe_ttm(net_profit_ttm=100e8, market_cap=1000e8)
    assert pe == 10.0

def test_calculate_pe_ttm_negative_profit():
    """亏损公司应返回 None。"""
    assert calculate_pe_ttm(net_profit_ttm=-1e8, market_cap=100e8) is None

def test_calculate_pe_ttm_zero_profit():
    """零利润视同亏损。"""
    assert calculate_pe_ttm(net_profit_ttm=0, market_cap=100e8) is None
```

---

## 八、文档与策略库

### 8.1 估值策略文档

每实现一种估值方法，必须在 `STRATEGIES/<方法名>.md` 里留下知识库条目，包括：
- 适用场景
- 核心公式
- 关键参数
- 数据需求
- 已知陷阱

详见 `开发步骤.md` 里的策略库模板。

### 8.2 代码里引用策略

代码注释里**显式引用**策略文档：

```python
def calculate_pe_relative_percentile(...):
    """计算 PE 相对历史分位。

    详细方法论参见 STRATEGIES/PE_RELATIVE.md
    """
```

### 8.3 提交描述（如果用 git）

- 每次有意义的修改写一句中文 commit message，描述"做了什么 + 为什么"
- 例：`feat: 增加 PE-TTM 计算函数，按 AGENTS.md 5.6 节实现`

---

## 九、AI 行为细则

### 9.1 AI 应该做的

- ✅ 写代码前先读 `AGENTS.md`，识别相关约束
- ✅ 涉及金融公式时主动引用 `STRATEGIES/<对应文档>`
- ✅ 涉及数据源时遵循 `DATA_SOURCES.md` 里的优先级
- ✅ 不确定时**直接问用户**，而不是猜
- ✅ 发现 AGENTS.md 不能覆盖的场景时，建议在文档里补充
- ✅ 生成代码后自查：单位、精度、命名、注释是否符合本文档
- ✅ 涉及估值公式时主动建议补单测

### 9.2 AI 不应做的

- ❌ 引入 AGENTS.md 未列出的库（先问）
- ❌ 在业务代码里直接 import baostock / akshare
- ❌ 把所有功能塞进 `main.py` 或单文件
- ❌ 用 0 表示"缺失"（用 None）
- ❌ 单位混用（"这里用亿那里用万"）
- ❌ 字符串拼接构造日期 / SQL（用 pandas / sqlalchemy 的标准方式）
- ❌ 写"魔法数字"不加常量定义（如 `for i in range(252):` 不如 `for i in range(TRADING_DAYS_PER_YEAR):`）

### 9.3 解决冲突的优先级

当多个文档冲突时，按以下优先级：

1. 用户当前对话中的明确指示
2. `AGENTS.md`（本文件）
3. `PRD.md`（需求边界）
4. `TECH_DESIGN.md`（技术细节）
5. `STRATEGIES/<具体方法>.md`（领域知识）
6. AI 自己的默认行为

---

## 十、文档活化原则

**本文档是活文档**。开发过程中如果发现新的约定值得固化，应主动建议更新本文件。

每次重要更新在底部追加修订日志：

### 修订日志

- 2026-06-07 v1.0：初版，基于 Step 1 数据源选型结论建立。
- 2026-06-09 v1.1：7.3 节单测要求改为"用合成数据 + 手算预期"，禁止把真实公司实时 PE/市值写成断言（会过期失败、误导）。新增 `STRATEGIES/STRATEGY.md`（两步法策略总纲）与 `STRATEGIES/INDEX.md`。
