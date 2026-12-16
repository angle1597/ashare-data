# 5668 09:32 写入口武装前实证：5663 append_0932() 武装条件/strict_one_per_date 两分支与源路径安全闩解除清单副本干跑（只干跑不武装不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 武装前实证项，无新样本。副本干跑 cases=32，passed=32/32（ACCEPT=11、REJECT=21；武装条件 A 组 19、strict 两分支 B 组 13）；安全闩解除清单 13 项（verified_in_copy=8、open=4、procedure=1）；mock/模拟行计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 模拟当日 2026-12-17 09:31–09:32（Asia/Shanghai）；源账本只读：5611 纸面账本 7 行、5630 滑点模板 5 行 EXAMPLE；未真抓行情、未推仓库、未改 HELPER_TODO/DAILY |
| 宇宙与 ST/退市口径 | 沿 5611/5630/5663：主板、PIT isST、含退市；isST/amount 缺口本项未重查、状态未核实，纸面当日行仍 HOLD、计入 0 |
| 入场与离场时点 | 本项不产生入场/离场，只验武装：armed=True 只解除源路径安全闩，当日且 ≥09:32 等全部守卫仍生效，武装不绕过任一守卫（A09–A15 实测） |
| 成本 0.25%/0.5%/1% | n/a（武装前干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列；副本 mock 值非实测不判读） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（分支对照见下：strict False 同日第二腿 ACCEPT vs True REJECT；未武装 REJECT vs 武装副本 ACCEPT） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 5663 append_0932() 武装前实证副本干跑 32/32：未武装（含默认/False/0/None 与 symlink/../ 别名）写源路径一律 REJECT，armed=True 在登记为源路径的副本上只解除安全闩、不绕过时点/回填/重复/表头/计数/快照窗守卫，strict=False 同日第二腿可落而 True 一律拒（含 INVALID 留痕行），解除清单 13 项中 8 项副本已验、4 项 open（正式滑点账本路径/strict 取值/5648 接线与接口可达性/isST 缺口）归父级，真源从未武装、三源 SHA 干跑前后全等，formal_pass=0 |

可复跑命令：`cd ~/workspace/5668_task && python3 run.py > output.txt`（本地实跑 exit=0，复跑 output 逐字一致已验；全部写入临时副本，真实源账本只以 armed=False 调用、从不传 armed=True，不真抓、不下单）。

formal_pass=0（武装前实证干跑，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 方法（测的是 5663 原函数，不是重写）

- run.py 用 AST 从 `5663_task/run.py` 原样抽取 `append_0932()` 与 `rows_of()` 源码 exec（抽取段 sha256：append_0932 `26f491f5…8b401`、rows_of `29356192…4ff1c`，output.txt EXTRACT 行），逻辑零重写；仅把临时目录副本登记进 `SOURCE_PATHS` 模拟源账本路径，使 armed=True 分支只能作用于副本。
- 真实源账本（5611 `paper_ledger.csv`、5630 `slippage_template.csv`）只在 A18/A19 以未武装调用验证安全闩拒写；5663 run.py 本体亦核 SHA 未漂移。

## 干跑明细（数字原样出自 output.txt）

- **A 武装条件（A01–A19，ACCEPT=4/REJECT=15）**：A01–A04 armed 省略/False/0/None 写副本源路径均 REJECT `source_write_not_armed`；A05 symlink、A06 `sub/../` 别名经 `resolve()` 归一仍 REJECT；A07 滑点副本源未武装 REJECT。A08/A12 armed=True 合法当日行在副本 ACCEPT（paper 7→8、slip 5→6、旧字节精确前缀）；A09 重复、A10 回填 2026-12-07、A11 当日 09:31、A13 EXAMPLE 计 1、A14 过期快照 VALID_MEASURED、A15 表头不符在 armed=True 下仍全部 REJECT 且字节零改动——**武装只解除安全闩，不绕过任何守卫**。A16 armed=1（真值非 True）亦解除安全闩 ACCEPT：类型未强制，属风险标注（清单 C08）。A17 非源路径副本未武装 ACCEPT（闩只管登记源路径）。A18/A19 真源未武装 REJECT、源字节不变。
- **B strict 两分支（B01–B13，ACCEPT=7/REJECT=6）**：strict=False 首腿/同日第二腿（异 code/side）均 ACCEPT（B01/B02），但重复 leg_id（B03）、重复 (entry_date,code,side)（B04）仍 REJECT；strict 省略=默认 False，同日第二腿 ACCEPT（B05/B06）。strict=True 首腿 ACCEPT（B07）、同日第二腿 REJECT `date_already_in_ledger_strict_one_per_date`（B08），且同日 INVALID 留痕行亦被拒（B09）——严格口径与「缺字段留痕落账」（5641 S5/5663 S7）冲突，取值前须先定留痕去向；同一 INVALID 行在 strict=False 下 ACCEPT 计 0（B10）。paper9 两取值同为一日一行、重复均 REJECT 同一 reason（B11–B13），strict 只影响 slip37。
- **汇总**：`FUNNEL cases=32 passed=32/32 arming_cases=19 strict_cases=13 checklist_items=13`；ACCEPT=11、REJECT=21，全部 REJECT 副本 SHA 不变、全部 ACCEPT 旧字节精确前缀且行数恰+1。
- **源未动**：三源 SHA 干跑前后全等——5611 账本 `119bcbc0…082e4c`（1201B、7 行）、5630 模板 `1a7b42bd…a453`（2624B、5 行 EXAMPLE）、5663 run.py `63b1dc32…7b9e`。

## 源路径安全闩解除清单（C01–C13，output.txt CHECKLIST 行）

| 编号 | 状态 | 内容 |
|---|---|---|
| C01 | verified_in_copy | armed 默认 False，省略/False/0/None 写源路径一律 REJECT（A01–A04/A07/A18/A19） |
| C02 | verified_in_copy | 别名路径（symlink/../）经 resolve() 归一，未武装仍被闩（A05/A06） |
| C03 | verified_in_copy | armed=True 只解除安全闩，时点/回填/重复/表头/计数/快照窗守卫全部仍生效（A08–A15） |
| C04 | verified_in_copy | ACCEPT 单行 append 前缀/行数+1/末行复读一致，REJECT 字节零改动（全部用例断言） |
| C05 | verified_in_copy | strict=False（默认）同日多腿可落，leg_id 与 (entry_date,code,side) 唯一仍守（B01–B06/B10） |
| C06 | verified_in_copy | strict=True 同日第二腿一律拒，含 INVALID 留痕行，留痕冲突须先定（B07–B09） |
| C07 | verified_in_copy | paper9 两 strict 取值同为一日一行，strict 只影响 slip37（B11–B13） |
| C08 | verified_in_copy_risk | armed 类型未强制：真值 1 亦解除安全闩（A16）；调用方必须显式传字面 True，或父级先补 `armed is True` 校验 |
| C09 | open_parent | 正式滑点账本路径未定：武装前父级定新账本路径并登记 SOURCE_PATHS（5630 模板为示例账） |
| C10 | open_parent_未核实 | 同日双腿是否真实出现未核实，决定 strict_one_per_date 取值，武装前父级确认口径 |
| C11 | open_未核实 | 5648 补丁合入与 37 列行→dict 接线未发生；新浪 hq 接口可达性/字段序未核实（本项未真抓） |
| C12 | open_未核实 | isST/amount 缺口未解（本项未重查）：武装后纸面当日行仍只能 HOLD、计入 0，不得填码回填 |
| C13 | procedure_from_copy | 武装纪律：仅父级真写时显式 armed=True，干跑/定时任务默认不得武装；武装前快照源 SHA、武装后复核前缀与行数+1，REJECT 记录 reason 停当日追加不重试 |

## 未核实与边界

- 正式滑点账本路径、strict 取值（同日双腿真实性）、5648 补丁合入、armed 武装时点：未定/未发生，归父级，未核实；本项不武装、不替父级定口径。
- 新浪单票 hq 接口可达性、响应字段序、09:32 耗时：**未核实**（本项未真抓，沿 5638/5648/5658/5663）；干跑通过只证明武装条件与守卫力学，不证明真抓行能产生。
- isST/amount 缺口 HOLD、bid1_vol/ask1_vol/open_vol 本地不可得：沿既有记录，本项未重查、未关闭。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未改任何源文件、未联网抓行情、未下单。
