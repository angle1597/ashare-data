# 2856 验收器移植版草案：2824 骨架 + 2846 三守卫，负例全集复测

## 结论一句

**移植版草案成立但不替换正式版：以 2824 为骨架（合并 csv 期望宇宙分母、补数>合并 csv>面板回填、liqa PIT、`--supp-dir`）移植 2846 三守卫并按 2852 P4 扩围后，合成对照 6/6、负例 12/12 全拦截（2836 四类+2843 五例+P4 扩围三例）、当前真实数据自检 0/6，BLOCKED 维持，formal_pass=0；唯一与 2852 P4 字面不同的修正是合并 csv 日期乱序按每 symbol 行序判而非全局单调（真实合并 csv 追加块布局全局回退 3191 处、每 symbol 乱序 0，全局判会永久误杀）。**

合成夹具为 SYNTHETIC 非真实补数（40 股×4 延段日=160 行，临时目录测后删，交付目录无夹具文件）；真实自检只读本地数据。六项判据数值未改（|R|>0.25、锚点 |r−1|<0.001 占比=1.0、合格宇宙≥30/日、provenance 六键）；turnover≤100 百分数上限依据 2851 已核历史最大 91.6783（见 2852 report，本项未复核全量）。

## 负例全集矩阵（run.py 实测，exit=0）

| 例 | 篡改 | items_pass | FAIL 项 | 拦截 |
|---|---|---|---|---|
| 0_control 对照 | 无（合成全覆盖） | 6/6 | — | 期望 6/6 ✓ |
| 2836a 源空 | 全字段 *_source 置空 | 2/6 | 1,2,3,5 | ✓ |
| 2836b isST=2 | 1 行 isST=2 | 4/6 | 1,5 | ✓ |
| 2836c provenance 承诺 false | no_new_data_no_commit=false | 5/6 | 6 | ✓ |
| 2836d 覆盖缺日 | 补数缺末日（120 行，分母仍 160） | 1/6 | 1,2,3,4,5 | ✓ 不缩分母 |
| 2843a 重复精确 | ext_fields 首行副本 | 5/6 | 6（dup_ext=1） | ✓ |
| 2843b 重复冲突 | ext_fields 首行副本 amount×10 | 5/6 | 6（dup_ext=1） | ✓ |
| 2843c 日期乱序 | ext_fields 全表逆序 | 5/6 | 6（viol_ext=3） | ✓ |
| 2843d amount 负 | 1 行 amount=−1 | 5/6 | 2 | ✓ |
| 2843e turnover=10000 | 1 行 turnover=10000 | 5/6 | 2（over_cap） | ✓ |
| P4a 重复合并 csv | 合并载入行首行副本 | 5/6 | 6（dup_merged=1） | ✓ 扩围 |
| P4b 日期乱序合并 csv | 合并载入行全表逆序 | 5/6 | 6（viol_merged_per_symbol=160） | ✓ 扩围 |
| P4c turnover 面板回退越界 | 补数 turnover 全空、面板 turn 1 值=10000 | 5/6 | 2（over_cap） | ✓ 扩围 |

intercepted=12/12，leaks=[]，temp_dirs_deleted=1，no_fixture_in_delivery_dir=1。

## 真实数据自检（当前，未合成）

merged/panel/bs/turn 均 OK，supplement/ext_fields.csv 与 provenance.json 均 MISSING；面板/bs/turn 末日均为锚点 2026-12-08；合并 csv 载入（≥锚点）15958 行，延段期望 12766 行（2026-12-09/10/11/14），dup_merged=0、viol_merged_per_symbol=0（全局回退诊断值 3191，追加块布局所致，不判 FAIL）；延段 isST/amount/turnover/cf/close_bs 有效值均为 0，锚点 C/close_bs n=3192、|r−1|<0.001 占比=1.0。**REAL_OVERALL 0/6 FAIL**，与 2824 当前真实 0/6 一致，BLOCKED 不解除。

## 与 2824 / 2846 差异

| 维度 | 2824 正式版 | 2846 草案 | 2856 移植版（本草案） |
|---|---|---|---|
| 分母 | 合并 csv 延段行（期望宇宙） | 补数自身键（缺日缩分母，回归风险） | 同 2824，缺日 1/6 实测拦截 |
| 取值面 | 补数>合并 csv>面板回填 | 仅补数行 | 同 2824，面板回退 turnover 亦受上限 |
| liqa | PIT（pubDate≤信号日） | 静态 dict 无 PIT | 同 2824 PIT（合成含未来 pubDate 行验证不用） |
| G1 重复键 | 无（dict 静默覆盖） | 仅 ext_fields | ext_fields+合并 csv 载入行 |
| G2 turnover 上限 | 无 | ≤100 仅补数值 | ≤100 含合并 csv/面板回退值 |
| G3 日期乱序 | 无 | ext_fields 全局单调 | ext_fields 全局单调+合并 csv 每 symbol 单调（修正见结论） |
| CLI/exit | `--supp-dir`，exit0=6/6 | 无 CLI，exit=负例期望 | `--supp-dir`（真实自检），exit0=对照 6/6+负例全拦截（草案语义，定版时须改回 2824 语义） |
| 真实数据 | 可跑，当前 0/6 | 未跑 | 可跑，当前 0/6 |

定版前置（2852 P1–P5 对照）：P1 已由 2851 核（最大 91.6783<100，误杀 0，引 2852）；P2 移植骨架✓；P3 负例全集复跑✓（12/12+对照 6/6+真实 0/6）；P4 守卫扩围✓（合并乱序口径修正如上）；P5 未替换正式版、未改六项数值，替换动作另行确认。

## 未核实

- turnover 全量历史最大值本项未复核（引 2851/2852 的 91.6783）；分数口径误填百分数（如 0.0135 误作 1.35 或反之）上限拦不住，靠源标注口径声明，未测。
- ext_fields 全局单调假设补数按日期主序排列；若真实补数按 symbol 主序交付，G3 会误杀，定版前须与补数约定对齐（或改每 symbol 口径），未核实。
- 补数含分母外额外键（合并 csv 无此行）时除重复/乱序外不校验其值，继承 2824 行为，未新增守卫。
- 真实补数到位后三守卫误报率、面板延段延长路径（路径 A）实测均未核实（当前无补数、面板未延长）。
- 草案 exit 语义与正式版不同，定版替换时须改回 exit0=真实 6/6 并复跑全集，未做。

trials=0_new，paper-only，不联网，只写本地未推仓库、未改 TODO。

## 复跑命令

```bash
python3 ~/workspace/helper2856_2860/2856_验收器移植版/run.py; echo exit=$?
# 预期: 0_control=6/6, intercepted=12/12, real_items_pass=0/6, formal_pass=0, exit=0
```
