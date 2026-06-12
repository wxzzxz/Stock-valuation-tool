# tests/research — 数据源调研脚本与报告

> 这里存放 **Step 1 研究阶段** 的一次性数据源验证脚本和它们的运行报告。
>
> 它们**不是** pytest 单元测试（那些将来放在 `tests/test_valuation/` 等目录）。
> 这里的脚本是"动手前先验证数据能不能拿到"的探针，结论已沉淀进 `DATA_SOURCES.md`。

---

## 文件清单

| 脚本 | 报告 | 作用 | 核心结论 |
|---|---|---|---|
| `test_data_sources.py` | `test_report.md` | 对比 baostock / akshare / a-stock-data 直连风格 | baostock 全稳定；akshare 关 VPN 后 4/5 可用 |
| `verify_baostock_fields.py` | `baostock_fields_report.md` | 摸清 baostock 8 个财务接口的字段覆盖 | 财务数据齐全，但**只有比率没有科目金额**；分红数据有 |
| `verify_akshare_sina.py` | `akshare_sina_report.md` | 验证 akshare 新浪三表能否补科目明细 | ✅ 102 期 × 147 科目，资产负债结构图可做 |

---

## 关键发现（详见 DATA_SOURCES.md）

1. **baostock 是主源**——开/关 VPN 都 100% 稳定（自有服务器）。
2. **akshare 新浪三表补科目明细**——货币资金/应收/应付/存货/商誉等全有，102 期深度。
3. **估值快照现成**——baostock 日线自带 `peTTM/pbMRQ/psTTM`，分位图不用自己拼。
4. **⚠️ VPN 教训**——初测开着全局 VPN，导致 akshare 大面积失败，曾错误归因为"东财限流"。
   **测境内数据源前务必关闭 VPN。**

---

## 如何重跑

```bash
# 前提：关闭全局 VPN！否则 akshare 会连不上境内数据源
conda activate stock
cd F:\金融\估值分析

python tests/research/test_data_sources.py      # 生成 test_report.md
python tests/research/verify_baostock_fields.py # 生成 baostock_fields_report.md
python tests/research/verify_akshare_sina.py    # 生成 akshare_sina_report.md
```

报告会自动生成在本目录（脚本用 `Path(__file__).parent` 定位输出）。

---

## 已知的脚本小瑕疵（不影响结论，重跑时知道即可）

- `test_data_sources.py` 的覆盖检查有接口名匹配 bug，会把 `YOYEquity/YOYAsset/YOYNI` 误报为 ❌，但这些字段实际存在（见 `baostock_fields_report.md` D 节原始返回）。
- `verify_baostock_fields.py` 里 `cashToLiability` 标 ❌，实际用 `cashRatio` 替代即可。
