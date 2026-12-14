# 2846 验收器漏洞修复版（草案 + 负例复测）

## 结论一句

**2843 三漏洞已出修复版验收器草案（`run.py` 内 `validate()`，基于 2824 六项逻辑、不改六项判据数值，只新增三道守卫）：合成对照 6/6，三类负例（重复行拆精确/冲突两子例共 4 例）全部被拦截（各 5/6，`intercepted=4/4`、`leaks=[]`、exit 0），合成夹具临时测后已删，不解除 BLOCKED，`formal_pass=0`，不报过线。**

## 方法

- 六项判据原样保留 2824 数值：ITEM1 isST∈{0,1}+逐行源+锚点变更有源；ITEM2 amount/turnover 有限非负+逐行源；ITEM3 cf>0+源且锚点 `|r-1|<0.001` 占比=1.0；ITEM4 valid=finite(Cf) 且 `|R|<=0.25`；ITEM5 close_bs>0+源且合格宇宙（valid&非ST&Cf≥3&CAP 有限>0）≥30/日；ITEM6 provenance 六键齐全且两项承诺为 true。任一 FAIL 总体 FAIL（fail-closed）。
- 新增守卫（非改六项数值，草案待并入正式验收器）：
  - **G1 重复行**：校验前按原始行序计数，`duplicate_keys = raw_rows - unique_keys > 0` 即 FAIL，挂 ITEM6（过程/漏斗完整性），不再 dict 静默覆盖（保留首行仅供其余项计数，守卫已 FAIL）。精确重复与冲突重复同等拦截。
  - **G2 turnover 上限**：`turnover > TURNOVER_MAX_PCT=100.0` 即 ITEM2 FAIL。口径依据 2843 报告：合并 csv turnover 为百分数口径（抽样中位 1.35、最大 83.45），100.0 为百分数名义上限。此为**新增守卫草案值**，不是六项原判据；全量历史 turnover 最大值本脚本未核实（自包含合成测不读真实数据），定稿并入前须先核全量最大值再确认阈值，未核实前不宣称阈值已定稿。局限：上限只拦数量级越界（如 10000），拦不住分数/百分数口径混淆的温和放大。
  - **G3 日期乱序**：`ext_fields.csv` 原始行序日期须单调不减，相邻日期下降计 `date_order_violations`，>0 即 FAIL，挂 ITEM6。同日内 symbol 顺序不作要求。
- 合成夹具自包含构造（不读真实数据、非真实补数）：40 只合成股 × 4 延段日（2026-12-09/10/11/14）=160 行，isST 锚点一致、cf=close_bs≈10、amount=1e7、turnover=1.35、逐行源与 provenance 均标 `SYNTHETIC_FIXTURE_NOT_REAL_2846`；每例写临时目录 `ext_fields.csv`+`provenance.json`、按原始行序读回校验、测后删除（`temp_dirs_deleted=1`、`no_fixture_in_delivery_dir=1`）。
- 篡改最小化且隔离变量：重复两子例为首行副本（精确/amount×10）紧邻插入（不引入乱序，单测 G1）；乱序例全表逆序、值不变（同 2843）；turnover 例单行改 10000（同 2843）。判定：对照须 6/6；负例须 items_pass<6 且预定主项 FAIL 才记 intercepted。

## 结果（实跑 output.txt 原样）

| 例 | 篡改 | items_pass | FAIL 项 | 守卫证据 |
|---|---|---|---|---|
| 0_control | 无 | 6/6 | 无 | raw_rows=160、unique_keys=160、duplicate_keys=0、date_order_violations=0；合格宇宙 38/日 |
| 1_duplicate_exact | 首行精确副本 +1 行 | 5/6 | ITEM6 | raw_rows=161、unique_keys=160、duplicate_keys=1 |
| 1b_duplicate_conflict | 首行副本 amount×10 +1 行 | 5/6 | ITEM6 | raw_rows=161、unique_keys=160、duplicate_keys=1 |
| 2_date_disorder | 全表逆序 | 5/6 | ITEM6 | date_order_violations=3（相邻日期下降次数） |
| 3_turnover_out_of_range | 1 行 turnover=10000 | 5/6 | ITEM2 | turnover_valid=159、turnover_over_cap=1、turnover_max_pct=100.0 |

汇总行：`OVERALL negative_retest=PASS 0_control=6/6 1_duplicate_exact=5/6 1b_duplicate_conflict=5/6 2_date_disorder=5/6 3_turnover_out_of_range=5/6 intercepted=4/4 leaks=[] expected=control_6/6,all_tampered_FAIL synthetic_not_real_supplement=1 blocked_maintained=1 formal_pass=0 fail_closed=0 trials=0_new paper_only=1 no_network=1`，exit=0。对照 2843 同类负例在旧验收器下 intercepted=1/5（仅 amount 负值），本草案三类漏洞 4/4 全拦。

## 说明与未核实

- 本项为验收器草案+合成复测，不产生真实补数、不解除 BLOCKED、不涉及策略过线判定，`formal_pass=0`，不报过线；正式验收器（2824）未改动，草案并入与否待后续项决定。
- 未核实：turnover 全量历史最大值（阈值 100.0 定稿前须核）；真实补数下三守卫的误报率（合成夹具不代表真实数据）；2827 规范原文不在本次输入内，turnover 口径以上述 2843 报告为准。
- trials=0_new（无新回测），paper-only，不联网。

## 复跑命令

```bash
python3 ~/workspace/helper2846_2850/2846_验收器修复/run.py; echo exit=$?
# 任意 cwd 均可; 输出打印并写同目录 output.txt; 预期末行 OVERALL negative_retest=PASS ... intercepted=4/4 ... formal_pass=0, exit=0
```
