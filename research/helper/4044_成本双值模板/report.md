# 4044 纸面账本成本口径双值标注模板：P11 未裁定期间双值列与净值暂定标注干跑（只模板不下单）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成示例腿8（SYN01–SYN08，明确合成、非真实纸面）＋空仓示例行1＋成本网格7点；真实纸面腿0/30、平仓0 | 模板干跑日2026-12-15；P11未裁定期间适用（4039建议3079加性式待冻结口径方确认） | 不适用（无选股）；真实账本宇宙/ST口径沿用3079/4021不变，本项不改 | 不适用（无进槽无平仓）；冻结规格T+1收盘买、持10日收盘卖不变 | 0.5%双式：加性net=r-0.005／乘性net=(1+r)(1-0.005)-1，差=0.005r；0.25%/1%影子列不适用（本项只处理0.5%口径之争） | 不适用（合成干跑非回测） | 不适用（合成净值非真实序列） | 不适用 | 不适用 | 不适用 | 不适用（双式互为对照，差值恒等式见下） | 真实纸面0/30不变，合成行永不入真实账本 | 双值模板24列落盘、合成8腿干跑复现差=0.005r（r=+0.10差+0.000500）、裁定回填规则写死，只模板不下单，formal_pass=0。 |

可复跑命令：`cd ~/workspace/4044_task && python3 run.py`（打印并写入 output.txt 与 template_ledger.csv；纯合成计算、不读行情、不下单；表内数字从 output.txt 复制）

## 素材与背景

- 4039：P11 成本公式差源定性——4016 乘性式 net=(1+r)(1-0.005)-1 与 3079 加性式 net=r-0.005 之差恒为 0.005×毛收益 r，r=+10% 时 0.000500（0.094500 vs 0.095000，与 4023 登记一致）；建议裁定采用 3079 加性式，待冻结口径方确认，未裁定前第一笔平仓须双值标注、累计净值写暂定、裁定前不判 E2/E3/E6。本项把该标注规则落成可直接用的模板列定义＋干跑验证，不自行裁定。
- 4016 纸面日报 14 列固定表头（本地无 4016_task 目录，取自 4021 首行真实记账表头）：日期｜信号日｜候选数｜爆发日门(>20不进槽)｜进槽名单(字典序)｜买入价(T+1收盘)｜次日结果｜持仓｜离场｜扣0.5%净收益｜累计净值｜滑点实测｜isST状态｜未核实标注。
- 真实状态：paper 腿 0/30、已平仓 0、净值 1.000000（output.txt：`real_paper_legs=0/30 closed=0 nav_real=1.000000`），当前全为空仓行、双值列本不受影响；模板为裁定前若出现第一笔平仓预备。

## 模板定义（template_ledger.csv，24 列）

原 14 列中「扣0.5%净收益」「累计净值」各展开，其余原样保留；新增毛收益与暂定/裁定列。列序（英文机读名，中文义）：

`date, signal_day, candidates, burst_gate, entries, buy_price_t1close, next_day_result, holdings, exit`（原前 9 列）→ `gross_r`（毛收益 r，裁定后无损重算的原始量，须与买入价/离场价一并完整留档）→ **双值净收益列** `net_add_3079`（加性式 r-0.005）、`net_mul_4016`（乘性式 (1+r)×0.995-1）、**差值列** `net_diff_add_minus_mul`（恒 =0.005r）→ **双值净值列** `nav_add_provisional`、`nav_mul_provisional`、**差值列** `nav_diff_add_minus_mul`、`nav_formal`（裁定前固定写「暂定(未裁定,双值并列)」，不填单值）→ `slippage_measured, isst_status, unverified_note`（原后 3 列；滑点与成本分开记，不得互替，4028/4039）→ **暂定标注列** `provisional`（未裁定期间恒 =1，含空仓行）、`cost_formula_status`（恒 `undecided_P11`）、`ruling_date`、`ruling_choice`（裁定前留空）。

填列规则（写死）：

- 有平仓行：gross_r 与双式净收益、差值三列全填数值（6 位小数），两条暂定净值按 8 槽、每腿权重 1/8 累计（NAV=1+Σnet_i/8，槽间加性记账不复利，与 4039 影响量级估算式 Σ0.005r_i/8 一致）；未核实标注列写「成本公式未裁定(4039建议3079式)」。
- 空仓/无平仓行：gross_r 与净收益三列写「—(无平仓)」，双值净值相等（当前 1.000000）、差值 +0.000000，provisional 仍 =1（口径未裁定与本行有无平仓无关）。
- 裁定前禁止：nav_formal 填任一单式数值、只记一式净收益、据暂定净值判 E2/E3/E6、事后按结果选式。

## 裁定后回填规则（写死）

1. 裁定日：全表每行补填 `ruling_date` 与 `ruling_choice`（`add_3079` 或 `mul_4016`），`cost_formula_status` 改为已裁定标记；此为追加字段，不改任何已记数值。
2. 正式净值切换：`nav_formal` 自裁定日起 = 选定式对应的暂定净值列值；切换前须用留档的 gross_r/买入价/离场价独立重算并与该列逐行核对一致，不一致停切换并报告（防记账错误被裁定掩盖）。
3. 历史双值保留：`net_add_3079`/`net_mul_4016`/`net_diff_*`/`nav_*_provisional`/`nav_diff_*` 永久保留、永不覆盖或删除；历史行 `provisional=1` 保持 as-booked 原样（表示记账当时未裁定），暂定语义解除只体现在 nav_formal 与 ruling 字段上，不回改历史标注。
4. 裁定后新行：双值列可继续并填（成本为零、便于审计），nav_formal 直接填选定式值；E2/E3/E6 只在裁定后以 nav_formal 判定；裁定一经生效不得因后续收益再换式（换式=改冻结规格，时钟清零口径见 3079）。

## 合成干跑结果（output.txt 原样，合成腿非真实纸面）

网格复现差随 r 线性、同号：

```
GRID r=-0.50 net_add=-0.505000 net_mul=-0.502500 diff=-0.002500 expected=-0.002500
GRID r=-0.10 net_add=-0.105000 net_mul=-0.104500 diff=-0.000500 expected=-0.000500
GRID r=+0.00 net_add=-0.005000 net_mul=-0.005000 diff=+0.000000 expected=+0.000000
GRID r=+0.02 net_add=+0.015000 net_mul=+0.014900 diff=+0.000100 expected=+0.000100
GRID r=+0.10 net_add=+0.095000 net_mul=+0.094500 diff=+0.000500 expected=+0.000500
GRID r=+0.50 net_add=+0.495000 net_mul=+0.492500 diff=+0.002500 expected=+0.002500
GRID r=+1.00 net_add=+0.995000 net_mul=+0.990000 diff=+0.005000 expected=+0.005000
CHECK r=+0.10 diff=+0.000500 matches 4023/4039 registration OK
```

合成 8 腿逐腿双值与累计暂定净值（每腿 1/8 槽；净值 6 位小数显示，内部断言用全精度，如 SYN01 nav_diff 精确值 0.0003125 显示 +0.000312）：

```
LEG SYN01 r=+0.500000 net_add=+0.495000 net_mul=+0.492500 net_diff=+0.002500 nav_add_prov=1.061875 nav_mul_prov=1.061562 nav_diff=+0.000312 provisional=1
LEG SYN02 r=+0.100000 net_add=+0.095000 net_mul=+0.094500 net_diff=+0.000500 nav_add_prov=1.073750 nav_mul_prov=1.073375 nav_diff=+0.000375 provisional=1
LEG SYN03 r=+0.020000 net_add=+0.015000 net_mul=+0.014900 net_diff=+0.000100 nav_add_prov=1.075625 nav_mul_prov=1.075238 nav_diff=+0.000387 provisional=1
LEG SYN04 r=+0.000000 net_add=-0.005000 net_mul=-0.005000 net_diff=+0.000000 nav_add_prov=1.075000 nav_mul_prov=1.074612 nav_diff=+0.000387 provisional=1
LEG SYN05 r=-0.100000 net_add=-0.105000 net_mul=-0.104500 net_diff=-0.000500 nav_add_prov=1.061875 nav_mul_prov=1.061550 nav_diff=+0.000325 provisional=1
LEG SYN06 r=-0.300000 net_add=-0.305000 net_mul=-0.303500 net_diff=-0.001500 nav_add_prov=1.023750 nav_mul_prov=1.023613 nav_diff=+0.000137 provisional=1
LEG SYN07 r=+1.000000 net_add=+0.995000 net_mul=+0.990000 net_diff=+0.005000 nav_add_prov=1.148125 nav_mul_prov=1.147363 nav_diff=+0.000762 provisional=1
LEG SYN08 r=-0.500000 net_add=-0.505000 net_mul=-0.502500 net_diff=-0.002500 nav_add_prov=1.085000 nav_mul_prov=1.084550 nav_diff=+0.000450 provisional=1
```

- 合计：`TOTAL synthetic_legs=8 sum_gross_r=+0.720000 nav_add_prov=1.085000 nav_mul_prov=1.084550 nav_diff=+0.000450 expected_nav_diff=+0.000450`；恒等式 `nav_diff == 0.005*sum(r)/8` 断言通过——净值差只取决于各腿毛收益之和、符号随之，亏损腿使差收窄（SYN05/SYN06/SYN08 均缩小 nav_diff），与 4039「亏损时乘性式少扣」一致。
- 空仓行：`EMPTY_ROW nav_add_prov=1.000000 nav_mul_prov=1.000000 nav_diff=+0.000000 provisional=1`。
- 裁定模拟（两式各一遍、不预设结果）：`RULING_SIM choice=add_3079 nav_formal=1.085000`／`choice=mul_4016 nav_formal=1.084550`，均 `provisional_formal=0 history_dual_values_retained=1 net_columns_unchanged=1`；两裁定下正式净值差即 nav_diff +0.000450（合成口径，量级示意非真实）。
- 校验断言全过：`ASSERTIONS all_pass=1 (grid diff=0.005r, r=0.10 diff=0.000500, per-leg diff, nav_diff identity)`；`CSV template_ledger.csv rows=9 cols=24`（8 合成行＋1 空仓示例行，合成行 entries=SYN01–SYN08、日期列写 SYNTHETIC 防误入真实账本）。

## 结论与保留

- 模板可用：裁定前任一平仓行按 24 列双值记账、provisional=1、nav_formal 只写暂定标注；裁定后按上节四条回填，历史双值永久保留、正式净值单点切换且须重算核对。
- 未核实：冻结口径方对 4039「采用 3079 加性式」建议的裁定结果与时点；真实第一笔平仓时点（真实纸面 0/30）。
- 本项只模板干跑：不下单、不改冻结规格、不产生信号与样本、不做五线/分半；试验计数=0。**formal_pass=0**。

formal_pass=0
