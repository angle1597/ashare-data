# 01_v2数据 report — 2026-12-11

## 结论

v2 数据 5 个文件已推到仓库 `research/data/v2/`，40MB 分块共 8 块，本地重组 SHA 与原件一致。

## 推了什么

| 文件 | 大小（字节） | 日期范围 | 形状 | SHA256 |
|---|---|---|---|---|
| cache_full5_v2.npz | 83,061,558 | 2020-09-28 → 2026-12-08 | 1500×3446 | d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605 |
| cache_full5_9y.npz | 122,883,988 | 2018-01-02 → 2026-12-08 | 2167×3446 | 840f6d2f053aa328fdd2838d7b8adc2e88f3dc45d116a59dc11b21c7c79f0942 |
| bs_aligned_v2.npz | 28,960,007 | 2020-09-28 → 2026-12-08 | 1500×3446 | 9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf |
| bs_aligned_9y.npz | 40,545,077 | 2018-01-02 → 2026-12-08 | 2167×3446 | e4eeb1bd576f029e14f7da06f435e61f722bcea1661bfea59ca7978706018fdb |
| turn_aligned_v2.npz | 16,213,104 | 2020-09-28 → 2026-12-08 | 1500×3446 | 43e4695b4dceeec8d3c37cf305648aac585d636d52299904c5605fa40f403eec |

分块：cache_full5_v2 3 块（part00a/part00b/part01）、cache_full5_9y 5 块（part00a/part00b/part01a/part01b/part02）、其余各 1 块，共 11 块，每块 ≤ 41,185,518 字节。
注意：GitHub Contents API 对 41,943,040 字节的文件返回 422「file is too large」，40,545,077 字节可通过；原 40MB 整块已改为 38,000,000 字节子块（part00a/part00b 等），重组顺序见清单。
清单与重组方法：`research/data/v2/MANIFEST.json`、`research/data/v2/README.md`。

## 校验

- 本地 `cat *.part* | sha256sum`：v2 与 9y 重组 SHA 与原件逐字一致。
- 键：full5 为 O/C/H/L/V/days/syms；bs 为 isST/amt/close_bs/days/syms；turn 为 turn/days/syms。
- 口径：v2 规范宇宙 3446 只主板股，时点 isST，含退市历史；旧 ST 过滤版已作废。

## 未推 / 未核实

- 无。5 个文件全部已推；不含令牌、密码、邮件、持仓。
- 数据截止 2026-12-08（未核实 12-09/10 是否已补进仓库，本地面板当时缺失）。

## 下一项

HELPER_TODO.md 第 2 项：每日自动采集 9:25 集合竞价存 parquet，建工作流每个交易日 9:30 跑。
