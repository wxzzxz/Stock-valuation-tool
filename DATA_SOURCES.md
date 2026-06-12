# DATA_SOURCES.md — 数据源选型决策

> 本文档是 Step 1 研究阶段的最终产物之一，配合 `RESEARCH.md` 一起作为后续 Tech Design 的输入。
>
> 决策依据：`tests/test_report.md`（2026-06-07 初测、2026-06-11 关闭 VPN 后复测）+ `tests/akshare_sina_report.md`（2026-06-11 新浪三表验证）

---

## ⚠️ 重要更正（2026-06-11）：VPN 污染了初测结论

初次测试（2026-06-07）时**开着全局 VPN**，流量被导到海外，导致访问境内数据源失败。这造成了一个**错误归因**：当时把 akshare 的大面积失败判断为"东财对大陆住宅 IP 限流"，并据此把 akshare 降为"后备"。

**关闭 VPN 后复测，真相是**：
1. **akshare 其实基本可用**——日线/财务摘要/10年历史/科创板都 ✅，从初测的 1/5 复活到 4/5（唯一仍失败的 `stock_individual_info_em` 是东财某端点的偶发问题，有 baostock 兜底）
2. **akshare 新浪三表完全可用**——拿到茅台 102 期 × 147 科目，货币资金/应收/应付/存货/合同负债/商誉 13/13 全命中，**资产负债结构图（科目明细版）可以完整做，无需降级**

**方法论教训**：测试环境的隐藏变量（VPN、代理、网络策略）会污染数据源可用性结论。以后做数据源验证前，先确认网络处于"裸连"状态。这条已写入项目经验。

> 即便如此，**baostock 仍是主源**——它在开/关 VPN 两种环境下都 100% 稳定（自有服务器，不走东财/新浪上游），这个"环境无关的稳定性"本身就是主源该有的特质。akshare 的定位则从"后备"上调为"财报明细的正式数据源"。

---

## 一、结论（TL;DR）

**MVP 阶段采用"主 + 辅 + 财报明细 + 实时"四类数据源**：

| 层 | 数据源 | 用途 | 选用理由 |
|---|---|---|---|
| 主 | **baostock** | 日线行情 / 财务比率 / 基本信息 / 行业 / 分红 / 估值快照 / 10 年历史 | 开关 VPN 都 100% 稳定、速度快、API 极简、字段规范 |
| 财报明细 | **akshare 新浪三表** | 资产负债表 / 利润表 **科目金额明细**（结构图、营收）| 102 期深度、科目齐全、关 VPN 后稳定；上游是新浪非东财 |
| 实时 | **腾讯财经 HTTP 直连** | 实时 PE / PB / 总市值 | baostock 是盘后数据，实时估值用腾讯补；零鉴权 |
| 兜底 | **akshare 东财系** | baostock 缺的零散字段（概念板块、研报等）| 关 VPN 后基本可用，但仍非必要不强依赖 |
| 参考 | **a-stock-data SKILL.md** | 架构与字段码学习材料 | 不作为运行时依赖，但数据源分层思路值得吸收 |

---

## 二、为什么这样选

### 2.1 baostock 是隐藏的赢家

测试中 baostock 是**唯一一个所有项目都通过的源**，两轮测试都 5/5：

| 测试项 | baostock 第 1 次 | baostock 第 2 次 |
|---|---|---|
| 2024 年日线行情 | ✅ 0.05s | ✅ 0.20s |
| 财务数据（季度） | ✅ 0.03s | ✅ 0.03s |
| 公司基本信息 | ✅ 0.03s | ✅ 0.02s |
| 10 年历史深度（2187 行 / 9 年） | ✅ 1.57s | ✅ 3.03s |
| 科创板 688981 | ✅ 0.05s | ✅ 0.20s |

**优点**：
- 自有服务器基础设施，**不依赖东方财富的 push2 接口**（这是 akshare 大半失败的根因）
- API 风格统一：`bs.query_xxx_data()` + `rs.next()` 遍历，新手友好
- 字段命名规范（`code` / `code_name` / `ipoDate` 等），不需要查字典
- 10 年历史能完整拉到（2187 行 ≈ 9 年交易日，符合预期）
- 科创板 / 创业板代码无差别支持

**缺点（已知，可接受）**：
- 不提供实时数据（盘后更新），符合我们 RESEARCH.md 里"当日盘后"的需求
- 需要 `bs.login()` / `bs.logout()` 包装，比纯 import 略繁琐
- 财务字段没有 akshare 多（如分红送转、北向资金、龙虎榜等高级数据），但 MVP 不需要

### 2.2 akshare 的定位（已根据关 VPN 复测修正）

> 见文档顶部"重要更正"。初测时 akshare 大面积失败是 **VPN 导致**，不是东财限流。这里记录修正后的真实情况。

**关 VPN 复测（2026-06-11）akshare 表现 4/5**：

| 测试项 | 初测(开VPN) | 复测(关VPN) | 走哪个上游 |
|---|---|---|---|
| 2024 年日线 | ❌ | ✅ | 东财 |
| 财务摘要 | ✅ | ✅ | — |
| 基本信息 `stock_individual_info_em` | ❌ | ❌ | 东财（仍偶发失败）|
| 10 年历史 | ✅/❌ | ✅ | 东财 |
| 科创板 | ❌ | ✅ | 东财 |

**新浪三表专项验证全部通过**（`tests/akshare_sina_report.md`）：
- 资产负债表：102 期 × 147 科目，13/13 关键科目全命中
- 利润表：102 期，营收科目齐全
- 季度摘要：可用

**为什么 baostock 仍是主源、akshare 不做主源**：
- baostock 在开/关 VPN 两种环境都 100% 稳定（自有服务器，不经东财/新浪上游），这种"环境无关性"是主源最该有的特质
- akshare 依赖第三方上游（东财、新浪），对网络环境敏感——一旦用户开了 VPN/代理，东财系就可能挂
- 但 akshare 新浪三表是**唯一能拿到科目金额明细的免费源**（baostock 只有比率），所以它在"财报明细"这一项上是**正式数据源**，不再只是"后备"

**唯一仍失败的 `stock_individual_info_em`（东财基本信息）**：无所谓——基本信息 baostock 的 `query_stock_basic` 能提供，a-stock-data 风格的东财 push2 直连也能拿到（复测中成功："白酒Ⅱ"）。三重兜底。

### 2.2bis 重要技术发现：估值快照不用自己拼

baostock 日线接口（`query_history_k_data_plus`）**自带 `peTTM / pbMRQ / psTTM / pcfNcfTTM` 字段**，22 个交易日全有值。

这是个重大简化：**8 年 PE/PB/PS 历史分位图可以直接用这些现成的估值列，不需要自己拼"日市值 × 季度 TTM 财务"的时间序列**——而那本来是估值模块最复杂、最容易错的部分。

> ⚠️ 但 TTM 公式（AGENTS.md 5.6）仍要自己实现一份，用于：①交叉验证 baostock 的现成值是否可信；②学习目的。分位图主路径走现成字段，自算结果作为旁路对照。

### 2.3 为什么不用 a-stock-data 风格做主力

通过分页修复，mootdx 已经能拉 4000 根 K 线（16.5 年），技术上完全可用。但综合权衡：

**a-stock-data 直连风格的优势**：
- 通达信 mootdx 不封 IP（TCP 协议），适合高频拉数据
- 腾讯 HTTP 拿 PE/PB/市值 又快又准（0.1s 拿到 PE=19.24, PB=5.94, 市值=15911.79 亿）
- 架构透明，每个字段从哪个源拿一目了然

**为什么不当主力**：
- mootdx 单次 800 行上限需要手动分页，**对学习项目是认知负担**
- 一份代码同时维护 mootdx (K线) + 腾讯 (估值) + 东财 (基本信息) + 新浪 (财报) **集成成本高**
- 仍然依赖东财处理基本信息和财务数据，遇到同样的限流问题
- baostock 一行 `bs.query_xxx` 解决的事情，a-stock-data 风格要 30 行

**决策**：把 a-stock-data 的 SKILL.md 当作"架构参考书"——它把每个数据源的真实可用接口都写清楚了，这本身就是巨大的价值。但运行时依赖以 baostock 为主，腾讯 HTTP 作为实时估值的补充。

### 2.4 已排除的候选

| 数据源 | 排除理由 |
|---|---|
| Tushare | GitHub 6 年未更新、官网信息不透明、免费版限制大、付费要积分门槛 |
| efinance | 三个月未维护、依赖东财（同 akshare 痛点）、覆盖窄 |
| 聚宽 jqdatasdk | 价格超出 100 元/月 预算，且产品偏 B 端 |

---

## 三、最终架构

```
┌──────────────────────────────────────────────────────────────────────┐
│                        估值工具数据获取层 (data_layer)                 │
└──────────────────────────────────────────────────────────────────────┘
      │                 │                  │                   │
      ▼                 ▼                  ▼                   ▼
┌──────────┐   ┌────────────────┐  ┌──────────────┐   ┌──────────────┐
│ baostock │   │ akshare 新浪三表│  │ 腾讯财经 HTTP │   │ akshare 东财 │
│  (主源)  │   │  (财报明细)    │  │  (实时估值)   │   │  (兜底)      │
└──────────┘   └────────────────┘  └──────────────┘   └──────────────┘
      │                 │                  │                   │
 ┌────┴─────┐      ┌────┴────┐         ┌───┴───┐         ┌─────┴─────┐
 │ 日线行情  │      │ 资产负债 │         │ PE_TTM │         │ 概念板块   │
 │ 财务比率  │      │ 科目明细 │         │ PB     │         │ 研报数据   │
 │ 估值快照  │      │ 利润表   │         │ 总市值  │         │ (非必要)   │
 │ peTTM等   │      │ 季度营收 │         │ 流通市值│         └───────────┘
 │ 行业/分红 │      │ 商誉等   │         └────────┘
 │ 基本信息  │      └─────────┘
 │ 10年历史  │
 └──────────┘
```

### MVP 功能 → 数据源字段映射（Tech Design 直接用）

| MVP 功能 | 数据来源 | 关键字段/接口 |
|---|---|---|
| 业绩趋势图（季度营收+经营现金流）| akshare 新浪利润表 + baostock | 营业总收入 / 经营现金流 |
| 利润现金流图 | baostock `netProfit` + `CFOToNP` 反推经营现金流 | netProfit, CFOToNP |
| **资产负债结构图（科目明细）** | **akshare 新浪资产负债表** | 货币资金/应收/应付/存货/合同负债/商誉/资产总计/负债合计 |
| ROE 图 + 杜邦拆解 | baostock | `query_profit_data.roeAvg` / `query_dupont_data` |
| 市值归档 | 腾讯 HTTP | 总市值 |
| PE/PB/PS 历史分位图 | **baostock 日线现成字段** | `peTTM` / `pbMRQ` / `psTTM`（8 年）|
| 当前实时 PE/PB | 腾讯 HTTP | 实时估值 |
| K 线趋势 | baostock | 日线 OHLCV |
| 分红分析 | baostock | `query_dividend_data`（注意"或"字脏数据）|
| 行业分类 | baostock | `query_stock_industry` |
| 基本信息 | baostock | `query_stock_basic`（akshare 东财失败有此兜底）|

### 接口契约（落到代码时这么定）

```python
# src/data_layer/sources/baostock_source.py
class BaostockSource:
    def get_daily_klines(code: str, start: str, end: str) -> pd.DataFrame: ...
    def get_quarterly_financial(code: str, year: int, quarter: int) -> dict: ...
    def get_stock_basic(code: str) -> dict: ...

# src/data_layer/sources/tencent_source.py
class TencentSource:
    def get_valuation_snapshot(code: str) -> dict:
        # 返回 {pe_ttm, pb, market_cap, float_cap, turnover}
        ...

# src/data_layer/sources/akshare_source.py（后备，按需启用）
class AkshareSource:
    def get_dividend_history(code: str) -> pd.DataFrame: ...
    # ... 其他 baostock 没有的字段
```

`data_layer` 对上层暴露一个统一接口（如 `get_stock_data(code, ...)`），内部决定调用哪个源。**MVP 阶段先把 baostock 跑通，腾讯 / akshare 等真需要时再加。**

---

## 四、已知风险与对策

| 风险 | 对策 |
|---|---|
| **用户开了 VPN/代理 → akshare（东财+新浪）全连不上** | data_layer 捕获连接异常后给**明确提示**"检测到数据获取失败，请确认是否关闭 VPN"，而不是静默报错 |
| baostock 服务器某天挂了 | 上层加 `try/except`；baostock 不依赖第三方上游，挂的概率最低 |
| akshare 新浪三表科目名变动（如"应收账款"→"应收票据及应收账款"）| data_layer 用**模糊匹配**科目名（`if "应收" in col`），不硬编码全名 |
| 分红字段脏数据（`dividCashPsAfterTax='23.3199或25.911'`）| data_layer 解析时专门处理"或"字、空字符串，不直接 `float()` |
| baostock `MBRevenue` 部分股票为空（含茅台）| 营收改用 akshare 新浪利润表"营业总收入"，不依赖 baostock 该字段 |
| baostock / akshare 字段命名不一致 | data_layer 内部统一成自己的命名规范，业务层看不到 vendor 差异 |
| 负值估值指标（如茅台 `pcfNcfTTM=-461`）| 按 AGENTS.md 5.5，UI 显示 "—"；适用范围比想象广 |

---

## 五、后续可能的演进

- **短期（MVP 完成后）**：把腾讯 HTTP 拿到的实时 PE/PB 与 baostock 拉的盘后数据做差异性测试，确认数据一致性
- **中期（横向扩展时）**：如果 DCF 需要的财务字段 baostock 不够，引入 akshare 的财报详细字段作为补充
- **长期（如果项目持续）**：考虑写一层缓存（SQLite / Parquet），减少对在线源的依赖、加速回测

---

## 六、引用

- 数据源对比测试：[`tests/test_report.md`](./tests/test_report.md)（含关 VPN 复测）
- baostock 字段验证：[`tests/baostock_fields_report.md`](./tests/baostock_fields_report.md)
- akshare 新浪三表验证：[`tests/akshare_sina_report.md`](./tests/akshare_sina_report.md)
- 测试脚本：[`tests/test_data_sources.py`](./tests/test_data_sources.py) / [`tests/verify_baostock_fields.py`](./tests/verify_baostock_fields.py) / [`tests/verify_akshare_sina.py`](./tests/verify_akshare_sina.py)
- 业务需求：[`RESEARCH.md`](./RESEARCH.md)
- a-stock-data 项目（架构参考）：https://github.com/simonlin1212/a-stock-data

---

## 修订日志

- 2026-06-07 v1.0：初版。基于首轮数据源对比，选 baostock 主源 + 腾讯辅 + akshare 后备。
- 2026-06-11 v2.0：**重大修正**。发现初测开着 VPN 污染了结论——akshare 失败实为 VPN 导致非东财限流。关 VPN 复测后：akshare 4/5 可用；新浪三表完全可用（102 期科目明细）。新增"财报明细"数据线（akshare 新浪三表），用于资产负债结构图。补充估值快照现成字段、MVP 字段映射表、VPN/脏数据风险对策。
