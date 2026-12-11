# 168 DAILY_20261212 计数更新至 165 并补 161–165 收尾

| 项 | 内容 |
|---|---|
| 样本数 | HELPER_TODO.md 编号项 1–165 共 165 项（非回测，无交易样本） |
| 区间 | 计数口径 1–165；161–165 结论时间为 2026-12-12 00:09–00:10（原文） |
| 宇宙与 ST/退市口径 | 不适用（计数核对，不跑回测） |
| 入场与离场时点 | 不适用 |
| 成本 0.25%/0.5%/1% | 不适用 |
| 终值中位 p10 p90 / 最大回撤 / 两段 / 逐年 / t 值 / 对照组 / 滚动样本外 | 不适用（未跑回测，不编数字） |
| 结论一句 | 1–165 复算打勾 153、未打勾 12，与预告计数一致；161–165 已 5/5 打勾收尾；正式过线候选：无。 |

可复跑命令：`python3 research/helper/168_daily_20261212_update/count.py research/HELPER_TODO.md`（输出存同目录 output.txt，数字从脚本输出原样复制）

## 方法

- 用 PAT helper `get-file` 拉取 `research/helper/DAILY_20261212.md`（164 骨架，页首 1–160 打勾 148 / 未打勾 12）与 `research/HELPER_TODO.md`。
- `count.py` 按行首 `编号.` 解析编号项，含 ✅ 计打勾；分别统计 1–160、161–165、1–165，并查缺号与重复号。
- 只更新既有 `research/helper/DAILY_20261212.md` 并新增本目录；未改 `research/HELPER_TODO.md`，未动 research/helper/ 以外文件。

## 结果（源于 output.txt）

- 1–160：total=160 checked=148 unchecked=12，未打勾 [3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]，与 164 骨架页首一致。
- 161–165：total=5 checked=5 unchecked=0。
- 1–165：total=165 checked=153 unchecked=12；missing=[]，duplicate=[]；与预告计数（打勾 153 / 未打勾 12）match=True，无不符需标注。
- 161–165 结论已逐项原文摘入 DAILY「161–165 收尾」节：161 日线未落地无过线候选；162 索引核查 5/5、确切总量未核实；163 SUMMARY_4 预备稿、正式过线无；164 DAILY 骨架、正式过线无；165 首日风险 6 条、无过线候选。
- 正式过线候选：无（明说无）。

## 交付

- 更新 `research/helper/DAILY_20261212.md`：页首计数更新至 1–165（打勾 153 / 未打勾 12）、补 161–165 收尾节、保留 22:00 前续写占位（166 以后当日进展）。
- 新增 `research/helper/168_daily_20261212_update/`：report.md、count.py、output.txt。
