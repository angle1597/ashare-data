# HELPER_TODO 4861：62台账v2与28列对齐缺口修复清单（续4856，只列清单不入账）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 真实腿0（62/548/632纸面均0/30）；缺口清单27项/8组 | 无真实区间（清单项） | N/A/HOLD（不测收益；点时isST为G1 P0修复项） | 无真实入场/离场，未入账 | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | 4856缺口27项（62独有9＋28列独有17＋candidate枚举冲突1）已逐项归入G1–G8并给出修复动作/负责脚本/验收条件，P0为G1+G2共3项，只列清单不入账、纸面0/30、formal_pass=0 |

数字全部取 `output.txt`（`python3 run.py` 真实运行，exit=0，`ALL_ASSERTIONS=PASS`）；脚本解析4856报告G1–G8原文行并断言缺口数与4856一致（共享11、覆盖11/20=0.5500与11/28=0.3929、62独有9/28列独有17/冲突1、NONE=17/PARTIAL=9/CONFLICT=1）。统一标准（主板/含退市/点时isST fail-closed/T+1/涨跌停/成本三档/按周t/两段/对照组）本项只作修复验收口径、不测收益，收益相关项全部N/A/HOLD；无策略结论，未做五线/代码末位奇偶分半，`formal_pass=0`。负责脚本均为拟建、本项不创建不运行（`all_status=NOT_CREATED_NOT_RUN`），未创建任何台账文件冒充入账。

## 逐组修复清单（27项逐字段明细见 output.txt）

| 组 | 优先级 | 项数 | 负责脚本（拟建） | 修复动作（组原则） | 验收要点 |
|---|---|---|---|---|---|
| G1 点时isST | P0-入账前必解 | 1 | fix_g1_28col_append_isst.py | 28列尾部追加 `point_in_time_isST`，不重排既有28列，新表头版本另项冻结 | 缺失/非0/1或=1时校验器拒入账（fail-closed） |
| G2 candidate枚举＋表头版本 | P0-入账前必解 | 2 | fix_g2_candidate_enum_version.py | 枚举统一冻结62\|548\|632且模板互斥校验；28列尾部追加 `ledger_header_version` 并与表头sha256绑定 | 跨候选填值被拒；任一行可机检区分20/28列版本 |
| G3 fill代理/来源结构化 | P1 | 3 | fix_g3_fill_structured.py | 28列尾部追加 `fill_time/fill_source/fill_is_proxy`，note只作补充 | 代理=1/真实=0可机检；note-only样例被拒 |
| G4 时点/来源标签 | P1 | 4 | fix_g4_quote_time_source.py | 28列尾部追加 p0927/p0932 的 time/source 四列，窗口与来源枚举冻结 | 窗外时点被标记；自由文本来源被拒 |
| G5 往返配对键 | P1 | 7 | fix_g5_roundtrip_key.py | 62v2尾部追加 `buy_date/exit_date_paper/shares_paper/net_ret` 并声明 prev_close/open_paper/exit_close_paper 映射；股数与收益口径先冻结 | candidate+code+buy_date唯一配对；口径未冻结前HOLD不入账 |
| G6 bps双存 | P2 | 2 | fix_g6_slippage_pct_recompute.py | 不向62搬运bps，滑点用 `slippage_pct` 百分点按冻结公式重算，禁止bps/100直入 | 重算一致；bps/100直入样例被拒 |
| G7 548专属审计列 | P3-声明不适用 | 6 | fix_g7_candidate_specific_na.py | signal_pub_date/stat_date/eps_prev/eps_ttm/pos60_prev/ret20_prev 对62声明N/A不借名；62自身信号/门字段另项核实 | 62模板不存在或恒N/A；未核实前写未核实/HOLD |
| G8 status/note | P2 | 2 | fix_g8_status_state_machine.py | 冻结跨候选status枚举，62尾部追加 status/note 或声明 sealed_deferred 等价映射 | open/closed/deferred可机检；note不替代结构化列 |

注：4856原文G7称「共7列」，逐项枚举实为6项（signal_pub_date/stat_date/eps_prev/eps_ttm/pos60_prev/ret20_prev）；本清单按6项计入27总数（9+17+1），不凑数，该口径差已在 output.txt 标注。

## 边界

只列清单不入账：未改4851/4836/4856任何规格、未建/未改真实台账、负责脚本未创建未运行，`booked_real=0 paper_62=0/30 paper_548=0/30 paper_632=0/30 list_only=1 formal_pass=0`；不改HELPER_TODO（由父任务处理）。所有补列一律尾部追加并另项冻结，不得重排既有列序；P0（G1+G2共3项）未解前548/632/62合并台账与首笔入账保持HOLD。

## 结论

一句：62台账v2与28列对齐缺口修复清单完成（27项逐项归入G1–G8、每项含修复动作＋负责脚本＋验收条件，P0为G1点时isST与G2枚举/版本共3项），只列清单未入账、纸面0/30、formal_pass=0。
