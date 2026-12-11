# 148 SUMMARY_3 与 WEEKLY_1 更新预备稿一致性核对

## 任务与口径
141 项 `research/helper/SUMMARY_3.md` 与 145 项 WEEKLY_1 更新预备稿逐项对账，差异标出，不改原稿。预备稿文件名先由 `research/helper/145_weekly1_update/report.md` 确认为 `WEEKLY_1_updated.md`（同目录），未猜。非回测，固定表不适用；不改 HELPER_TODO。

## 依据（PAT get-file，status 均为 200）
- `research/helper/SUMMARY_3.md` sha `b33af2cc8494e0f1ecbc70b6e3b7c28447c5b14b`
- `research/helper/145_weekly1_update/report.md` sha `abec180cdf17ea9138939140ce7f4903af57b989`
- `research/helper/145_weekly1_update/WEEKLY_1_updated.md` sha `cc81aec1aa0d6fae1d20fa66161fdd470ff91340`
- `research/HELPER_TODO.md`（当前）sha `58dceb014f51d157f7d68e3eae24807d5a36a2f2`
- 两稿共同快照：2026-12-11 23:28 拉取的 TODO，sha `8a58f719cdd300ac86afde9a400a3f60727867b1`（脚本提取三处一致）。

## 对账结果（check.py，见 output.txt，数字原样复制）
| 项 | SUMMARY_3（141） | WEEKLY 更新稿（145） | 判定 |
|---|---|---|---|
| 1–140 计数 | 打勾128 / 未打勾12 | 打勾 128 / 未打勾 12 | 一致；128+12 = 140 |
| 未打勾 12 编号 | 3/5/17/39/41/51/92/94/96/99/100/124 | 3、5、17、39、41、51、92、94、96、99、100、124 | 一致（脚本 exact_list_present 三处均 True） |
| 121–140 段 | 共20项：打勾19，未打勾1（124） | 未单列此段计数 | 无冲突，属范围差异；19+1 = 20；当前 TODO 机械计数同为 checked=19 unchecked=[124] |
| 136 勾稽（1–135） | 打勾123 / 未打勾12 | 打勾 123 / 未打勾 12 | 一致；123+5 = 128 |
| 136–140 | 共5项：全部打勾 | 五项全打勾 | 一致；当前 TODO checked=5 unchecked=0 |
| 136–140 结论原文 | 五条核心句全在 | 五条核心句全在 | 一致（脚本 core_in_SUMMARY / core_in_WEEKLY 五项均 True，与当前 TODO 打勾行逐字核对） |
| 141–145 快照 | 均未打勾（全文件145项打勾128未打勾17） | 单列打勾 0 / 未打勾 5 | 一致；128+0 = 128，12+5 = 17 |
| 未打勾构成 | 卡点6 / 纸面4 / 定期1 / 定时1 | 数据卡点 6 / 纸面等待 4 / 定期 1 / 定时 1 | 一致；6+4+1+1 = 12，编号构成相同 |
| 正式过线 | 正式过线候选：无 | 正式过线（扣 0.5% 终值中位 ≥2、两段都赚、滚动样本外成立）：无 | 一致，均明说无；145 report 亦「正式过线无」 |
| 136–140 升级 | 无一升级 | 无一升级 | 一致 |

当前 TODO 机械复核（非快照）：1-140 total=140 checked=128 unchecked=12，unchecked_list=[3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]，与两稿完全相同。

## 差异清单（均为范围/表述差异，无数字冲突）
1. **范围不同**：SUMMARY_3 主段 121–140 逐项表（19/1 仅此稿单列）；WEEKLY 更新稿主段 1–140 全局 + 136–140 收尾表，未单列 121–140 的 19/1——不构成矛盾，当前 TODO 复核 19/1 成立。
2. **过线判据表述**：WEEKLY 写明判据「扣 0.5% 终值中位 ≥2、两段都赚、滚动样本外成立」；SUMMARY_3 只写「正式过线候选：无」及 121–140 无新增，未复述判据（脚本 SUMMARY defines criteria: False）。
3. **K1/K2 口径**：WEEKLY 单列 K1、K2 均已打勾、不混入 140 分母，并说明与初版 122 项口径区别；SUMMARY_3 未提 K1/K2（脚本 False）。
4. **下一步日期侧重**：SUMMARY_3 列 2026-12-13 dry-run / 2026-12-14 纸面期 / 2026-12-31 数据截止；WEEKLY 侧重 2026-12-17 前定稿。互补不冲突（124 的 12-13、100 的 12-17 前两稿构成段均有）。
5. **WEEKLY 保留初版过期段**：§5/§6 初版正文保留、加 2 处「更新注记（145）」标明过期（83/85 已关闭、92–100 自定建议编号与正式编号不同）；SUMMARY_3 无此类保留段。引用 WEEKLY §5/§6 数字须看注记，定稿时应清理——已在该稿 §7 定稿说明中预告。
6. **sha 写法**：WEEKLY 附录快照 sha 缩写 `8a58f719`（8 位），正文头注与 SUMMARY_3 均为全长 `8a58f719cdd300ac86afde9a400a3f60727867b1`，同一快照。
7. **时点差（非两稿差异）**：两稿快照时 141–145 打勾 0/未打勾 5；当前 TODO 141-145 checked=5 unchecked=0、146-148 已续写未打勾。系快照后推进，不回改两稿计数。

## 结论
两稿计数与结论一致：1–140 打勾128/未打勾12、121–140 打勾19/未打勾仅124、136–140 全打勾且结论原文一致、正式过线无；差异仅范围与表述（上列 7 条），无数字冲突。无过线候选，不打扰用户。

## 可复跑命令
```bash
# 1) 拉四文件（PAT helper，content 字段即原文，存为同名 .md）
python3 ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py get-file angle1597 ashare-data research/helper/SUMMARY_3.md
python3 ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py get-file angle1597 ashare-data research/helper/145_weekly1_update/report.md
python3 ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py get-file angle1597 ashare-data research/helper/145_weekly1_update/WEEKLY_1_updated.md
python3 ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py get-file angle1597 ashare-data research/HELPER_TODO.md
# 2) 四文件分别存 summary3.md / report145.md / weekly.md / todo.md 后：
python3 check.py .
```
