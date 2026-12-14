# 2836 验收器负例测试

## 结论

负例测试 **PASS**：未篡改对照 6/6（exit 0）；四类篡改逐一均被 2824 验收器判 FAIL（exit 1、items_pass<6），无一漏检。合成夹具为 SYNTHETIC、非真实补数，不解除 BLOCKED，`formal_pass=0`，`trials=0_new`，paper-only、不联网。

## 方法

- 验收器：`~/workspace/helper2821_2825/2824_isST验收器/run.py`，以 `--supp-dir <临时目录>` 调用（补数约定：`ext_fields.csv` + `provenance.json`，六项 fail-closed）。
- 合成全覆盖夹具复用 2832 构造法：延段行取合并 csv（`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`）中 >2026-12-08 的行，isST 抄 2026-12-08 锚点值（无锚点填 0），cf=close_bs=延段 close，amount=close×volume（有限非负占位），turnover=0.01 常数占位；逐行 source 与 provenance 均标注 `SYNTHETIC_FIXTURE_NOT_REAL_2836`。
- 本次实跑基线：合成 12766 行，延段日 2026-12-09 / 12-10 / 12-11 / 12-14，每日 3192 / 3192 / 3191 / 3191 行。
- 每例单独临时目录、测后删除（`temp_dirs_deleted=1`、`no_fixture_in_delivery_dir=1`，夹具绝不入交付目录）。篡改取最小改动以测灵敏度：源标注与 isST 越界各只改 1 行（2026-12-09, sh600000），provenance 只改 1 个承诺，覆盖缺日删首个延段日全部 3192 行。
- 判定标准：对照须 6/6 且 exit 0；负例须 exit≠0、items_pass<6 且对应主项 FAIL。任一不符则本测试整体 FAIL（exit 1）。

## 逐例结果（实跑，见 output.txt）

| 例 | 篡改 | 期望 | 实测 items_pass | exit | FAIL 项 | 关键证据 |
|---|---|---|---|---|---|---|
| 0_control | 无 | 6/6 | 6/6 | 0 | 无 | isST_valid=isST_with_source=12766/12766；合格宇宙/日 2823/2834/2834/2844 |
| 1_source_empty | 1 行 isST_source 清空 | FAIL | 4/6 | 1 | ITEM1、ITEM5 | isST_valid=12766 但 isST_with_source=12765/12766；ITEM5 因前置 ITEM1 未过不可构建（级联） |
| 2_isst_out_of_range | 1 行 isST=2 | FAIL | 4/6 | 1 | ITEM1、ITEM5 | isST_valid=isST_with_source=12765/12766；ITEM5 级联不可构建 |
| 3_provenance_false | provenance.no_new_data_no_commit=false | FAIL | 5/6 | 1 | ITEM6 | detail 中仅 no_new_data_no_commit=False，其余五项检查为 True |
| 4_coverage_missing_day | 删 2026-12-09 全部 3192 行（写 9574 行） | FAIL | 1/6 | 1 | ITEM1–5 | isST/amount/turnover/cf/close_bs 有效均 9574/12766，缺 3192；仅 ITEM6（provenance）PASS |

## 说明

- 单行级篡改（12766 行中 1 行）即触发 FAIL，说明验收器无容差漏检；ITEM5 对 ITEM1 的级联 FAIL 是 2824 既定前置门（`results[1] and results[3] and results[4]`），非误报。
- 本项只验验收器负例行为，不产生真实补数、不解除 BLOCKED、不涉及策略过线判定；`formal_pass=0`。

## 复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-2217-1214/work/out/2836_验收负例
python3 run.py > output.txt; echo exit=$?
```

预期末行：`OVERALL negative_test=PASS 0_control=6/6(exit0) 1_source_empty=4/6(exit1) 2_isst_out_of_range=4/6(exit1) 3_provenance_false=5/6(exit1) 4_coverage_missing_day=1/6(exit1) ... formal_pass=0 ...`，exit=0。
