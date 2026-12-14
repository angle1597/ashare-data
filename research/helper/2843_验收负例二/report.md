# 2843 验收器负例扩展二

## 结论

负例测试 **FAIL（发现漏洞）**：未篡改对照 6/6（exit 0）；四类篡改（重复行拆精确/冲突两子例，共 5 例）仅 **amount 负值 1/5 例被拦截**，重复行、日期乱序、turnover 越界均 6/6 放行（exit 0），如实记为验收器漏洞、不掩盖。合成夹具为 SYNTHETIC、非真实补数，不解除 BLOCKED，`formal_pass=0`，`trials=0_new`，paper-only、不联网。本测试 exit=1 是预期结果（fail-closed 报漏洞），非脚本故障。

## 方法

- 验收器：`~/workspace/helper2821_2825/2824_isST验收器/run.py`，以 `--supp-dir <临时目录>` 调用（补数约定：`ext_fields.csv` + `provenance.json`，六项 fail-closed）。
- 合成全覆盖夹具复用 2832/2836 构造法：延段行取合并 csv（`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`）中 >2026-12-08 的行，isST 抄 2026-12-08 锚点值（无锚点填 0），cf=close_bs=延段 close，amount=close×volume（有限非负占位），turnover=0.01 常数占位；逐行 source 与 provenance 均标注 `SYNTHETIC_FIXTURE_NOT_REAL_2843`。
- 本次实跑基线：合成 12766 行，延段日 2026-12-09 / 12-10 / 12-11 / 12-14，每日 3192 / 3192 / 3191 / 3191 行；篡改目标行 (2026-12-09, sh600000)。
- 每例单独临时目录、测后删除（`temp_dirs_deleted=1`、`no_fixture_in_delivery_dir=1`，夹具绝不入交付目录）。篡改取最小改动：重复行各追加 1 行，amount/turnover 各改 1 行，日期乱序为全表逆序（值不变）。
- turnover 口径核对：合并 csv turnover 为百分数口径（抽样前 200000 个非空值中位 1.35、最大 83.45，全量最大值未核实），故越界例取 turnover=10000（即 10000% 换手），无歧义越界。
- 判定标准：对照须 6/6 且 exit 0；篡改例须 exit≠0 且 items_pass<6 才记 intercepted，否则记 leak。任一 leak 则本测试整体 FAIL（exit 1）。

## 逐例结果（实跑，见 output.txt）

| 例 | 篡改 | 期望 | 实测 items_pass | exit | FAIL 项 | 判定 |
|---|---|---|---|---|---|---|
| 0_control | 无 | 6/6 | 6/6 | 0 | 无 | 对照成立，supp_rows_seen=12766 |
| 1_duplicate_exact | 末尾追加首行精确副本（写 12767 行） | FAIL | 6/6 | 0 | 无 | **漏检**：supp_rows_seen=12766，重复行被静默折叠 |
| 1b_duplicate_conflict | 追加首行副本但 amount 改 10 倍（写 12767 行） | FAIL | 6/6 | 0 | 无 | **漏检**：同键冲突值静默覆盖（last-win），无任何告警 |
| 2_date_disorder | 全部 12766 行逆序（日期乱序，值不变） | FAIL | 6/6 | 0 | 无 | **漏检**：验收器对行序完全不敏感 |
| 3_amount_negative | 1 行 amount=-1 | FAIL | 5/6 | 1 | ITEM2 | 拦截：amount_valid=12765/12766、amount_missing=1 |
| 4_turnover_out_of_range | 1 行 turnover=10000 | FAIL | 6/6 | 0 | 无 | **漏检**：turnover_valid=12766/12766，无上限检查 |

汇总：`intercepted=1/5`（按四类计 1/4，仅 amount 负值），`leaks=[1_duplicate_exact, 1b_duplicate_conflict, 2_date_disorder, 4_turnover_out_of_range]`。

## 漏洞根因与严重度（代码核对 2824 run.py）

1. **重复行（中）**：补数载入用字典 `supp[(date, symbol)] = x`，同键后行静默覆盖前行，且不比对原始行数与唯一键数。精确重复本身不改变数值（低危），但 1b 证明冲突重复可把 amount 改 10 倍仍 6/6——真实补数若出现重复键冲突，错误值会无声进入验收。修法建议：载入时计数原始行数，唯一键数 < 原始行数即 FAIL（或至少冲突重复 FAIL）。
2. **turnover 越界（中）**：ITEM2 对 amount/turnover 只查有限且 `>= 0`，无上限。turnover=10000 放行意味着口径混淆（如分数口径误填百分数、放大 100 倍）也无法被发现。修法建议：按百分数口径加合理上限并 fail-closed；上限阈值须先核全量历史 turnover 最大值再定（本次仅抽样，未核实，不在此拍阈值）。
3. **日期乱序（低）**：验收器全程按 (date, symbol) 键取值、ITEM4 链式计算前显式 `sorted(lst)`，行序不影响任何数值结果，属顺序不敏感设计。本例不构成数据污染，但与本项「乱序应 FAIL」的判据不符——二选一：要么在验收器加行序单调检查，要么修订判据明示行序不作要求；不应留模糊地带。
4. amount 负值拦截正常：单行 -1 即 ITEM2 FAIL、exit 1，无容差漏检（与 2836 单行篡改结论一致）。

## 说明

- 本项只验验收器负例行为，不产生真实补数、不解除 BLOCKED、不涉及策略过线判定；`formal_pass=0`。漏洞修复不在本项范围（只本地交付、不改验收器），建议后续项按上修法补重复键与 turnover 上限检查后重跑本负例，期望 intercepted=5/5（日期乱序视判据修订而定）。
- 2836 四类（源标注空/isST 越界/provenance false/覆盖缺日）全部拦截；与本项合并看，验收器对「值缺失/越界下限/来源缺失」fail-closed 有效，短板在「结构性篡改」（重复键、行序）与「上限越界」。

## 复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-2227-1214/work/out/2843_验收负例二
python3 run.py > output.txt; echo exit=$?
```

预期末行：`OVERALL negative_test=FAIL 0_control=6/6(exit0) 1_duplicate_exact=6/6(exit0) 1b_duplicate_conflict=6/6(exit0) 2_date_disorder=6/6(exit0) 3_amount_negative=5/6(exit1) 4_turnover_out_of_range=6/6(exit0) intercepted=1/5 leaks=[...] ... formal_pass=0 ...`，exit=1（报漏洞，属预期；验收器修复后应转 exit=0）。
