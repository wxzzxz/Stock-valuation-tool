# baostock 数据可得性验证报告

运行时间: 2026-06-11 10:35:33

测试股票: sh.600519　探测期: 2024Q3

> 目的：进入 Build 前确认 baostock 字段覆盖，缺失项决定用 akshare 补。
> 对应 PRD.md 第十节、STRATEGY.md 第五节。

---

### 利润表 query_profit_data

- 字段数: 11
- 返回记录数: 1
- 全部字段: `code, pubDate, statDate, roeAvg, npMargin, gpMargin, netProfit, epsTTM, MBRevenue, totalShare, liqaShare`
- 示例值: `{'code': 'sh.600519', 'pubDate': '2024-10-26', 'statDate': '2024-09-30', 'roeAvg': '0.268330', 'npMargin': '0.521887', 'gpMargin': '0.915314', 'netProfit': '63031462239.550000', 'epsTTM': '65.821964', 'MBRevenue': '', 'totalShare': '1256197800.00', 'liqaShare': '1256197800.00'}`

---

### 资产负债表 query_balance_data

- 字段数: 9
- 返回记录数: 1
- 全部字段: `code, pubDate, statDate, currentRatio, quickRatio, cashRatio, YOYLiability, liabilityToAsset, assetToEquity`
- 示例值: `{'code': 'sh.600519', 'pubDate': '2024-10-26', 'statDate': '2024-09-30', 'currentRatio': '6.156912', 'quickRatio': '4.911560', 'cashRatio': '1.556805', 'YOYLiability': '0.054643', 'liabilityToAsset': '0.001363', 'assetToEquity': '1.157789'}`

---

### 现金流量表 query_cash_flow_data

- 字段数: 10
- 返回记录数: 1
- 全部字段: `code, pubDate, statDate, CAToAsset, NCAToAsset, tangibleAssetToAsset, ebitToInterest, CFOToOR, CFOToNP, CFOToGr`
- 示例值: `{'code': 'sh.600519', 'pubDate': '2024-10-26', 'statDate': '2024-09-30', 'CAToAsset': '0.831394', 'NCAToAsset': '0.168606', 'tangibleAssetToAsset': '0.776988', 'ebitToInterest': '', 'CFOToOR': '0.367799', 'CFOToNP': '0.704749', 'CFOToGr': '0.360790'}`

---

### 成长能力 query_growth_data

- 字段数: 8
- 返回记录数: 1
- 全部字段: `code, pubDate, statDate, YOYEquity, YOYAsset, YOYNI, YOYEPSBasic, YOYPNI`
- 示例值: `{'code': 'sh.600519', 'pubDate': '2024-10-26', 'statDate': '2024-09-30', 'YOYEquity': '0.091368', 'YOYAsset': '0.094226', 'YOYNI': '0.149639', 'YOYEPSBasic': '0.150392', 'YOYPNI': '0.150376'}`

---

### 杜邦指数 query_dupont_data

- 字段数: 11
- 返回记录数: 1
- 全部字段: `code, pubDate, statDate, dupontROE, dupontAssetStoEquity, dupontAssetTurn, dupontPnitoni, dupontNitogr, dupontTaxBurden, dupontIntburden, dupontEbittogr`
- 示例值: `{'code': 'sh.600519', 'pubDate': '2024-10-26', 'statDate': '2024-09-30', 'dupontROE': '0.268330', 'dupontAssetStoEquity': '1.234004', 'dupontAssetTurn': '0.440140', 'dupontPnitoni': '0.965035', 'dupontNitogr': '0.511941', 'dupontTaxBurden': '0.749938', 'dupontIntburden': '1.014035', 'dupontEbittogr': '0.673196'}`

---

### 分红数据 query_dividend_data

**结论**: ✅ 有分红数据，1 条记录

- 字段数: 14
- 返回记录数: 1
- 全部字段: `code, dividPreNoticeDate, dividAgmPumDate, dividPlanAnnounceDate, dividPlanDate, dividRegistDate, dividOperateDate, dividPayDate, dividStockMarketDate, dividCashPsBeforeTax, dividCashPsAfterTax, dividStocksPs, dividCashStock, dividReserveToStockPs`
- 示例值: `{'code': 'sh.600519', 'dividPreNoticeDate': '', 'dividAgmPumDate': '2023-06-14', 'dividPlanAnnounceDate': '2023-03-31', 'dividPlanDate': '2023-06-26', 'dividRegistDate': '2023-06-29', 'dividOperateDate': '2023-06-30', 'dividPayDate': '2023-06-30', 'dividStockMarketDate': '', 'dividCashPsBeforeTax': '25.911', 'dividCashPsAfterTax': '23.3199或25.911', 'dividStocksPs': '0.000000', 'dividCashStock': '10派259.11元（含税，扣税后233.199或259.11元）', 'dividReserveToStockPs': ''}`

---

### 估值快照 (日线 peTTM/pbMRQ/psTTM)

**结论**: ✅ 日线自带估值快照，22 个交易日

- 字段数: 7
- 返回记录数: 22
- 全部字段: `date, code, close, peTTM, pbMRQ, psTTM, pcfNcfTTM`
- 示例值: `{'date': '2024-12-02', 'code': 'sh.600519', 'close': '1525.0000', 'peTTM': '23.168558', 'pbMRQ': '8.059005', 'psTTM': '11.378132', 'pcfNcfTTM': '-461.233144'}`

---

### 行业分类 query_stock_industry

**结论**: ✅ 有行业分类

- 字段数: 5
- 返回记录数: 1
- 全部字段: `updateDate, code, code_name, industry, industryClassification`
- 示例值: `{'updateDate': '2026-06-08', 'code': 'sh.600519', 'code_name': '贵州茅台', 'industry': 'C15酒、饮料和精制茶制造业', 'industryClassification': '证监会行业分类'}`

---

### MVP 关键字段覆盖表

| 接口 | 字段 | 用途 | 是否命中 |
|---|---|---|---|
| 利润表 (query_profit_data) | `MBRevenue` | 主营营业收入 → 业绩趋势图 / PS | ✅ |
| 利润表 (query_profit_data) | `netProfit` | 净利润 → 利润现金流图 / PE | ✅ |
| 利润表 (query_profit_data) | `roeAvg` | 净资产收益率(平均) → ROE 图 | ✅ |
| 利润表 (query_profit_data) | `npMargin` | 销售净利率 → 杜邦拆解 | ✅ |
| 利润表 (query_profit_data) | `gpMargin` | 销售毛利率 → 定价权判断 | ✅ |
| 利润表 (query_profit_data) | `totalShare` | 总股本 → 市值反算 | ✅ |
| 利润表 (query_profit_data) | `liqaShare` | 流通股本 → 流通市值 | ✅ |
| 资产负债表 (query_balance_data) | `currentRatio` | 流动比率 | ✅ |
| 资产负债表 (query_balance_data) | `liabilityToAsset` | 资产负债率 → 资产负债结构图 | ✅ |
| 资产负债表 (query_balance_data) | `assetToEquity` | 权益乘数 → 杜邦拆解 | ✅ |
| 现金流量表 (query_cash_flow_data) | `CAToAsset` | 流动资产/总资产 | ✅ |
| 现金流量表 (query_cash_flow_data) | `cashToLiability` | 现金/流动负债 | ❌ 缺失 |
| 现金流量表 (query_cash_flow_data) | `CFOToNP` | 经营现金流/净利润 → 利润含金量 | ✅ |
| 盈利能力 (query_growth_data / 杜邦) | `YOYEquity` | 净资产同比增长 | ❌ 缺失 |
| 盈利能力 (query_growth_data / 杜邦) | `YOYAsset` | 总资产同比增长 | ❌ 缺失 |
| 盈利能力 (query_growth_data / 杜邦) | `YOYNI` | 净利润同比增长 → 成长性 | ❌ 缺失 |
| 估值快照 (query_history_k_data_plus) | `peTTM` | 滚动市盈率 → 交叉验证自算 PE | ✅ |
| 估值快照 (query_history_k_data_plus) | `pbMRQ` | 市净率 → 交叉验证自算 PB | ✅ |
| 估值快照 (query_history_k_data_plus) | `psTTM` | 滚动市销率 → 交叉验证自算 PS | ✅ |

---

## 下一步建议（人工填写）

- [ ] 标 ❌ 的字段，确认是否真的缺，还是只是字段名猜错了
- [ ] 真缺的字段，决定用 akshare 哪个接口补
- [ ] 更新 DATA_SOURCES.md，记录最终的字段来源映射
- [ ] 商誉字段：query_balance_data 没有明细科目，若资产负债结构图需要商誉，需用 akshare 财报明细补
