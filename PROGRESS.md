# PROGRESS.md — 开发进度总览

> 这份文档是项目的"导航地图"：7 步流程走到哪、每步产出了什么、关键决策、下一步做什么。
> 每次推进后更新，方便随时回看，也方便新的协作 AI 快速进入状态。
>
> 最后更新：2026-06-11

---

## 一、进度总览

```
Step 1 研究    Step 2 规则   Step 3 PRD   Step 4 设计   Step 5 构建   Step 6 验证   Step 7 迭代
  Research  →  AGENTS.md  →   PRD     →  TechDesign →   Build   →   Verify   →  Iterate
   ✅完成        ✅完成       ✅完成      ✅完成        ✅完成       🔄本地验收    ⬜未开始
```

> MVP v0.1 代码侧已完成（5a~5d 全部审核通过，99 passed）。下一步是用户本地 streamlit 可视化验收 + 与理杏仁/雪球人工对比（Step 6）。

| 步骤 | 状态 | 主要产出 |
|---|---|---|
| Step 1 研究 | ✅ 完成 | `RESEARCH.md` `DATA_SOURCES.md` + `tests/research/` 下 3 套验证脚本和报告 |
| Step 2 AI 规则 | ✅ 完成 | `AGENTS.md` |
| Step 3 PRD | ✅ 完成 | `PRD.md`（配 `PRD融合建议.md` `STRATEGIES/STRATEGY.md`）|
| Step 4 技术设计 | ✅ 完成 | `TECH_DESIGN.md` |
| Step 5 构建 | ✅ 完成 | 5a 骨架 ✅ → 5b-1 估值 ✅ → 5b-2 财务 ✅ → 5c 股价 ✅ → 5d 打磨 ✅（99 passed）|
| Step 6 验证 | 🔄 本地验收中 | pytest 99 passed ✅；待用户 streamlit 可视化验收 + 与理杏仁/雪球人工对比 |
| Step 7 迭代 | ⬜ 未开始 | 回头更新 PRD/设计，加 DCF 等 |

---

## 二、项目是什么

**一个单只股票的研究辅助工具**：输入 A 股代码，自动生成投资前研究所需的客观数据（财务趋势图、资产负债结构图、ROE、PE/PB/PS 历史分位、K线），把定性判断（使命愿景、竞争格局等）留成表单给用户填。

服务一套**价值投资两步法**：第一步 Checklist 研究剔除问题公司，第二步相对估值判断买入时机。详见 `STRATEGIES/STRATEGY.md`。

**定位红线**：是"辅助研究"不是"自动决策"；是"单股研究"不是"全市场打分筛选"。

---

## 三、已落地的关键决策

| 维度 | 决策 | 出处 |
|---|---|---|
| 技术栈 | Python 3.11 (conda env `stock`) + Streamlit + pandas + pytest | AGENTS.md 二 |
| 数据主源 | **baostock**（开关 VPN 都稳定）| DATA_SOURCES.md |
| 财报明细 | **akshare 新浪三表**（科目金额，102 期）| DATA_SOURCES.md |
| 实时估值 | 腾讯 HTTP（PE/PB/市值）| DATA_SOURCES.md |
| 估值方法 | MVP 做 PE/PB/PS 历史分位（**均值±1标准差**，8 年窗口）；DCF/DDM 放 v0.2 | STRATEGY.md 三 |
| 业务范围 | 只做 A 股、仅股票、不含退市、10 年数据深度、当日盘后 | RESEARCH.md |
| 代码风格 | 中文注释 + 英文变量名 + PEP8 + 类型注解 + 行宽 100 | AGENTS.md 三 |
| 测试 | 估值公式必须 pytest 单测；**用合成数据，不绑真实行情** | AGENTS.md 七 |

---

## 四、Step 1 研究阶段的核心收获

### 数据源结论
- **baostock 主源**：行情/财务比率/估值快照/行业/分红/基本信息/10年历史，全稳定
- **akshare 新浪三表**：补 baostock 缺的科目金额明细（结构图刚需），102 期深度
- **腾讯 HTTP**：实时 PE/PB/市值
- 所有 MVP 数据需求**无缺口**

### 两个重要技术发现
1. **估值快照现成**：baostock 日线自带 `peTTM/pbMRQ/psTTM`，分位图不用自己拼时间序列（最复杂的部分被省掉）
2. **科目名要模糊匹配**："应收账款"在新浪接口里实际叫"应收票据及应收账款"

### 一个踩过的坑（已记入经验）
- **VPN 污染测试**：初测开着全局 VPN，akshare 大面积失败，曾错误归因为"东财限流"。关 VPN 后 akshare 复活。**测境内数据源前必须关 VPN。**

---

## 五、文档地图

```
F:\金融\估值分析\
├── PROGRESS.md          # 本文件 - 进度总览
├── 开发步骤.md           # 7 步流程方法论
├── RESEARCH.md          # Step1 业务需求调研
├── DATA_SOURCES.md      # Step1 数据源选型（含 VPN 更正、字段映射表）
├── AGENTS.md            # Step2 AI 协作规则（代码宪法）
├── PRD.md               # Step3 产品需求（功能边界）
├── PRD融合建议.md        # Step3 过渡文档（策略→PRD 的对接分析）
├── STRATEGIES\
│   ├── INDEX.md         # 策略索引
│   └── STRATEGY.md      # 投资策略总纲（业务真相源）
└── tests\
    └── research\        # Step1 数据源验证脚本 + 报告（见该目录 README）
        ├── README.md
        ├── test_data_sources.py / test_report.md
        ├── verify_baostock_fields.py / baostock_fields_report.md
        └── verify_akshare_sina.py / akshare_sina_report.md
```

文档优先级（冲突时）：用户当前指令 > AGENTS.md > PRD.md > TECH_DESIGN.md > STRATEGY.md > AI 默认。

---

## 六、Step 5 Build 进度

TECH_DESIGN.md 第九节的构建顺序：

| 子阶段 | 做什么 | 状态 |
|---|---|---|
| 5a 骨架 | 项目骨架 + config/exceptions/codes + 占位 Streamlit 页 | ✅ 完成 |
| 5b-1 估值闭环 | **首个端到端**：输入代码→baostock 日线 peTTM→分位图 | ✅ 完成 |
| 5b-2 财务图 | akshare 新浪三表 + 财务 4 图 | ✅ 完成（ROE 累计口径已修正复审通过）|
| 5c 股价完整 | 腾讯实时估值 + 指标推荐 + K线 | ✅ 完成（实时不缓存/负值处理已审核通过）|
| 5d 打磨 | 定性表单 + 缓存 + 错误处理 + VPN 提示 | ✅ 完成（缓存/表单隔离测试通过，实时仍不缓存）|

### 5a 已完成产物
- `src/config.py`（全局常量）/ `src/exceptions.py`（含 VPN 提示异常）
- `src/data_layer/codes.py`（代码转换，29 单测全过）
- `pytest.ini` / `requirements.txt` + 完整 src/ 包结构

### 5b-1 已完成产物（首个端到端闭环 ✅）
- `src/valuation/relative.py`（均值±标准差分位 + 温度标签 + 指标推荐，**21 单测**）
- `src/data_layer/sources/baostock_source.py`（日线/基本信息/行业/ST过滤，含重试+VPN提示）
- `src/data_layer/__init__.py`（统一入口，业务层只 import 这里）
- `src/ui/components/valuation_chart.py`（Plotly 分位图，招商银行图样式）
- `src/ui/app.py`（接入基本信息 + 估值面板，PE/PB/PS 三 tab）
- **端到端验证**：茅台 8 年 1938 交易日，当前 PE19.28/PB5.89/PS9.1 三项均"偏低"
- **全部单测 53 passed**

### 5b-2 已完成产物（财务面板，✅ 复审通过）
- `src/data_layer/sources/akshare_sina_source.py`（新浪三表接入：资产负债表/利润表/现金流量表，字段标准化 + 科目模糊匹配 + 重试/VPN 提示）
- `src/data_layer/cleaning.py`（`cumulative_to_quarterly` 累计转单季差分 + safe_float/分红"或"字/负值估值清洗）
- `src/data_layer/__init__.py`（新增 get_balance_sheet / get_income_statement / get_cash_flow_statement 入口）
- `src/screening/financial_charts.py`（4 张图 DataFrame 准备：营收趋势/利润现金流/资产负债结构/ROE）
- `src/ui/components/`（4 个 Plotly 图组件，元→亿元/小数→百分数换算）+ `src/ui/app.py`（接入"③ 财务面板"四 tab）
- 单测 `tests/test_screening/test_financial_charts.py` + `tests/test_data_layer/test_cleaning.py`
- **全部单测 86 passed**；compileall + import app 通过

#### 审核记录（2026-06-11，按 REVIEW_GUIDE 第二部分静态审查）
- **结论：有问题需改**。差分逻辑、单位约定、数据层边界、单测质量均通过。
- ✅ 做对：累计转单季跨年 Q1 正确重置（手核 2024-03 营收=100 非 100−700）；单位全程底层"元/小数"、仅 UI 层换算，无混用；业务层零 import akshare/baostock；科目名模糊匹配不硬编码；缺失留 None、负现金流不被清洗；单测全合成数据、含 index 歧义回归测试。
- ⚠️ **必须改（阻塞）**：`prepare_roe` 把 baostock `roeAvg`（**年内累计 ROE**：Q1单季/Q2半年/Q3前三季/Q4全年）当季度序列 `tail(20)` 画图，会产生"每年 Q1 低 Q4 高"的累计假锯齿。应**只取每年年报(Q4/12-31)的全年 ROE**，画近 5 年 5 个点。ROE 是比率**不能差分**，只能取年报值。这与营收"必须差分"是同一累计坑、方向相反（金额差分、比率取年报）。
- 💡 建议（非阻塞）：①`_other_balance_row` 在关键科目缺失时"其他资产"会失真，宜标注数据不全；②`_choose_best_subject_column` 多列命中只取一列，"应收"等可能漏计，需写明取舍或改合计；③结构图只取最新一期，未校验完整性，可留 5d。
- 验证建议：ROE 改完本地跑 `prepare_roe("600519")`，确认输出 5 行（非 20 行）、ROE ~30%、无锯齿，贴回复审。其余三图已端到端验证，不重跑。

#### 复审记录（2026-06-11，ROE 修改后）
- **结论：通过**。改了 financial_charts.py / roe_chart.py / 测试 3 文件，87 passed。
- ROE 现只取 12-31 年报值（`is_annual` 判月日），`tail(5)` 取近 5 年，累计锯齿根源切除。
- 年报未发布时追加最新累计点并标 `is_annual=False`，图上用菱形 marker 区分，不与完整年度混淆。
- 茅台实跑 5 行：2022~2025 年报 ROE 32.4%/36.2%/38.4%/34.5% + 2026Q1 临时点 10.6%(is_annual=False)，落在合理区间、无锯齿。
- 边界：若整段无任何年报（极端新股）降级为只画最新一点，不崩，MVP 可接受。
- **5b-2 财务面板里程碑闭环，可进入 5c。**

### 5c 已完成产物（股价面板，✅ 审核通过）
- `src/data_layer/sources/tencent_source.py`（新建：腾讯 HTTP 实时估值，重试 + VPN 提示 + 字段标准化 + 负值清洗 + 返回代码串号校验）
- `src/data_layer/__init__.py`（新增 get_realtime_valuation 入口）
- `src/ui/components/kline_chart.py`（新建：Plotly K线 + 成交量，涨红跌绿）
- `src/ui/app.py`（新增"③ 股价面板"：实时 PE/PB/市值/股价 + recommend_metric 推荐标签 + 近一年 K线）
- 单测 `tests/test_data_layer/test_tencent_source.py`（合成腾讯字符串，正常/负值/缺失/格式异常/串号五类）
- **全部单测 94 passed**

#### 审核记录（2026-06-11，5c 静态审查）
- **结论：通过**，无阻塞项。
- ✅ 关键红线守住：实时估值 `get_realtime_valuation` 在 UI 裸调【不套 @st.cache_data】，每次 rerun 拉最新值（TECH_DESIGN 3.5）；K线/估值/财务等历史数据才挂 1h 缓存。
- ✅ 负值 PE/PB 走 clean_valuation 转 None、UI 显"—"；市值在 source 层亿元转元、UI 层才换回亿，单位无混用。
- ✅ recommend_metric 复用未重写；K线用现成 get_daily_klines 未另拼数据源（提示词叮嘱已执行）。
- ✅ 边界干净：仅 tencent_source import requests；UI 只 from data_layer。多做了返回代码串号校验（加分）。
- ✅ 实跑茅台 PE19.33/PB5.97/市值1.6万亿，与估值面板 baostock 口径(PE19.28)交叉一致，证明字段下标取对。
- 💡 非阻塞建议（留 5d）：实时 PE 与历史分位 PE 可并排做一致性自检；其余配色/重复调用均可接受。

### 5d 已完成产物（打磨 + 定性表单，✅ 审核通过 · MVP v0.1 代码侧完成）
- `src/data_layer/cache.py`（新建：Parquet 缓存 cache_path/read_cache/write_cache，mtime 过期判断，空表不写）
- `src/data_layer/__init__.py`（历史日线 + 财务四函数接入缓存；日线做区间覆盖判断；`get_realtime_valuation` 保持不缓存）
- `src/research/qualitative_form.py` + `__init__.py`（新建：empty_template/load_research/save_research，深合并兜底，存 data/research/<code>.json）
- `src/ui/app.py`（"⑤ 定性研究表单"占位换成 st.form 真表单，加载回显 + 保存 + updated_at）
- 单测 `tests/test_data_layer/test_cache.py` + `tests/test_research/test_qualitative_form.py`（均用 tmp_path/monkeypatch 隔离真实目录）+ pytest.ini 纳入 test_research
- `requirements.txt` 加 pyarrow>=14.0
- **全部单测 99 passed**

#### 审核记录（2026-06-11，5d 静态审查）
- **结论：通过**，无阻塞项，MVP v0.1 代码侧完成。
- ✅ 红线没回退：缓存打磨后 `get_realtime_valuation` 函数体仍无 read/write_cache，纯透传，实时估值继续不缓存。
- ✅ 测试不写脏：表单和缓存单测都 monkeypatch 到 tmp_path，真实 data/ 不被污染（本轮重点核查项）。
- ✅ 缓存稳健：mtime 过期返回 None 重拉、读取失败降级 None、空表不写避免固化异常、日线 `_cache_covers_start` 区间覆盖判断防短缓存取错 8 年窗口。
- ✅ load_research 深合并兜底（缺字段/损坏 JSON/非 dict 均回退空模板），面向用户手改 JSON 的正确防御。
- ✅ pyarrow 已在 requirements 注明，非擅自引入；各面板独立 try/except 不连累整页。
- 💡 v0.2 待办：财务表缓存补 use_cache 开关；UI 加"强制刷新"按钮（当天财报更新时绕过 24h 缓存）。
- ⚠️ 外部 AI 的浏览器后台启动被系统拒绝，未完成可视化实测 → **可视化验收转用户本地做**（streamlit run，关 VPN + activate stock）。

### 已确定的技术选型（TECH_DESIGN 第〇节）
- data_layer：一组独立函数（`get_valuation_series()` 等）
- 定性表单：每只股一个 `data/research/<code>.json`
- 估值分位走 baostock 日线现成 peTTM，不自己拼 TTM

### 仍欠的策略文档（不阻塞 Build，可并行补）
- `STRATEGIES/RELATIVE_VALUATION.md`（PE/PB/PS 分位法细节）
- `STRATEGIES/CHECKLIST_RESEARCH.md`（四维 18 项研究清单）
- `STRATEGIES/DCF.md`（v0.2 占位）

---

## 修订日志
- 2026-06-11：建立本文档。Step 1-3 完成，数据验证闭环（含 VPN 更正），tests 归档到 research/ 子目录。
- 2026-06-11：5b-2 财务面板外部 AI 开发完成（86 passed），Claude 静态审核 → 需改 ROE 累计口径（误当季度序列画锯齿图），其余通过。
- 2026-06-11：ROE 改为只取年报口径（87 passed），Claude 复审通过，5b-2 闭环，下一步 5c。
- 2026-06-11：5c 股价面板外部 AI 开发完成（94 passed），Claude 静态审核通过（实时估值不缓存、腾讯负值处理、复用 recommend_metric/K线均正确），下一步 5d。
- 2026-06-11：5d 打磨 + 定性表单完成（99 passed），Claude 静态审核通过，**MVP v0.1 代码侧收口**。实时估值仍不缓存、测试用 tmp_path 隔离。下一步：用户本地 streamlit 可视化验收（Step 6）。
