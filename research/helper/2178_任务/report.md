# 2178 首日记录最小集执行卡：2169可记集+2171限定名+2173判据合成一页开盘前执行卡（只判据不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；构造干跑三情形+负例，checks 17，trials=0 |
| 区间 | 2026-12-14开盘前执行卡；源2169/2171/2173 PAT拉取status 200核实 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股；isST留空=G1，两腿口径未核实（2169） |
| 入场离场时点 | 不适用：责任时点09:25/09:31/盘后，不改腿规则、不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用：不算收益 |
| 终值中位p10p90 | 不适用/未核实：无收益样本 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 不适用/未核实：三情形结论互比，非收益对照 |
| 滚动样本外 | 不适用/未核实；真OOS为纸面采集 |
| 结论一句 | 执行卡：只记身份5字段+三限定分母、身份外与裸分母一律不记、2173有序矩阵首命中定唯一动作，三情形干跑落GO_PAPER_MAIN/GO_RECORD_ONLY/NO_GO_REFUSE_DENOM，checks 17/17，不下单、不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0317-1214/2178 && python3 run.py > output.txt 2>&1`（纯本地构造，不联网不下单；`SUMMARY checks=17 pass=17 fail=0`）

## 来源（PAT status 200）
- 2169 report `c006925`/output `a378ee9`：正式/恐慌probe-v0仅身份5字段，与48-v2150交集仅leg，12维规格缺口未核实/缺。
- 2171 report `2ef22c9`/output `1f784b0`：分母同名三物，须限定名分开报，裸称判停/主判分母禁用。
- 2173 report `b7a9b5b`/output `adfe089`：有序6行判据矩阵，全组合132枚举唯一结论，GAP8与责任时点。

## 一页执行卡（开盘前照此执行）

### 记什么（最小集，缺一不记该行）
| 项 | 内容 | 时点/规则 |
|---|---|---|
| 身份行 | 恰5字段 `signal_id/date/code/leg/terminal`，terminal非空（仅验存在性，枚举未核实），leg与账匹配，版本账级`probe-v0` | 信号出现时；任一额外字段→`EXTRA_FIELD`拒，缺字段→`MISSING`拒，错账→`LEG_MISMATCH`，未定版升v1→`R1_VERSION_MISMATCH` |
| GAP触发 | G1 isST留空/G2记录器可达性/G3 `capture_ts_auction`未落盘（09:25）；G4首分钟bar源未verified（09:31）；G5 `primary_ledger`未定/G6未填充计分子递补未裁定/G7补账冲减未实现/G8校验器语义盲区枚举占位（盘后） | 按责任时点逐项记触发/未触发，未核实写未核实 |
| 对账结果 | 对账器PASS/FAIL（R1版本/R2跨账唯一/R3逐腿守恒/R4总行守恒全过才PASS） | S8守恒验后；无PASS分母记None |
| 三限定分母 | `denom_issued`、`denom_attempts`（2166式，如6/3）、`denom_main_filled_verified`（2167式，如0）三者并列分开报；逐腿cum与总分母分层报 | 盘后汇总；判据矩阵中的分母只指`denom_main_filled_verified`，issued/attempts不得代入 |

### 不记什么
- 身份5外任一字段：`net_ret/nav/counted/data_status/notes/row_kind`等48字段不可借给probe两腿；收益、回撤、判定结论不记。
- 裸称「判停分母/主判分母」不记；×4污染值（如24/12）不记；降级filled不计入`denom_main_filled_verified`。
- terminal合法性不判定（任意字符串只能验存在性）；leg码FORMAL/PANIC为未核实干跑标签，不当定版枚举；两腿行不进收益/判定证据。

### 何时停（2173有序矩阵，首命中即唯一动作）
| 序 | 条件 | 唯一动作 |
|---|---|---|
| 1 | S8守恒破 | `NO_GO_STOP_BOOKING`：停入账排查，不宣称完成 |
| 2 | 对账器FAIL/无PASS/`denom_main_filled_verified`=None | `NO_GO_REFUSE_DENOM`：停官方汇总/分母/判停，待重对账 |
| 3 | GAP任一触发且`denom_main_filled_verified`>0 | `NO_GO_INCONSISTENT`：停，纠正降级误计后重对账 |
| 4 | GAP任一触发且该分母=0 | `GO_RECORD_ONLY`：只记身份5与限定分母原值，不计主判 |
| 5 | 无GAP+PASS+该分母>0 | `GO_PAPER_MAIN`：纸面主判计数资格（非下单）；cum未达30/43/97/385不判停不偷看 |
| 6 | 无GAP+PASS+该分母=0 | `GO_PAPER_EMPTY_RECORD`：空账记录，不判停 |

## 三情形干跑（构造，非真实发生；output.txt原样）
- A全就绪假设：无GAP+PASS+`denom_main_filled_verified`=2（构造值，非2166的attempts=3）→`GO_PAPER_MAIN`；现实GAP8仍在，不可宣称全就绪。
- B组合B降级{G1,G2,G4,G5}：PASS+该分母0→`GO_RECORD_ONLY`，只记录不计主判。
- C对账器FAIL：无GAP+分母None→`NO_GO_REFUSE_DENOM`，停汇总/分母/判停。
- 三结论互异唯一；负例：额外字段/缺terminal/错账/抢升v1/裸分母/attempts冒充主判均拒，S8守恒破优先停、GAP+正分母不一致、空账记录均捕获。checks 17/17。

## 边界与未核实
只判据不下单、不改HELPER_TODO/已有文件；12-14真实GAP触发、记录器可达性、primary_ledger、对账结果与三限定分母真实值均未核实，须开盘实测后套本卡。GO仅纸面记录/计数资格，非真钱非策略过线；正式过线0，292分半门槛不变，不报过线。
