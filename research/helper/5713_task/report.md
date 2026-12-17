# 5713 09:32 留痕命名规范定版清单实证：5708 未找到当日留痕后定版路径/命名/四路字段与事后真查替换清单副本干跑（只清单不武装不真抓不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 清单干跑项，无新样本。checks=26，passed=26/26（正例 5：canonical 副本/替换无占位/替换含定版路径/只读 grep/源账本 SHA 不变；负对照 21）；纸面 62/548/632 各 0/30，滑点计入 0 腿 |
| 区间 | 干跑样本日 2026-12-17 09:32（Asia/Shanghai，模板日）；前置 5708（当日留痕本地限定范围+仓库试探均未找到）、5703 C06/C08 `<TRACE_FILE未核实>` 占位、5698 四路模板 |
| 宇宙与 ST/退市口径 | 沿既有：主板、PIT isST、含退市；isST/amount 缺口未关闭（沿 5698/5703/5708），route1 预期仍 REJECT 未武装 |
| 入场与离场时点 | 本项不产生入场/离场；锚当日 09:32 四路留痕定版路径（待父级武装，实际文件是否存在未核实） |
| 成本 0.25%/0.5%/1% | n/a（清单干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（对照为副本正例 vs 21 个负对照，见下） |
| 滚动样本外 | n/a（纸面 0/30，无真 OOS） |
| 结论一句 | 定版清单（待父级武装、本项未武装）：唯一 canonical 路径 `research/helper/trace/trace_<YYYY-MM-DD>_0932.log`、四路顺序 ledger62/slip/548/632 与 verdict REJECT/REFUSE/HOLD/HOLD 及各路必填字段定版，5703 C06/C08 占位事后真查按此替换；副本干跑 26/26，正例判「符合预期fail-closed」，旧日期冒充（文件名/内容）/缺路/字段缺失/危险字样/占位残留等负对照全判「异常」或「未核实/NO-GO」，源账本 SHA 前后不变，formal_pass=0 |

可复跑命令：`cd research/helper/5713_task && python3 run.py > output.txt`（本地实跑 exit=0；run.py 只写临时副本、源账本仅读 SHA，不联网、不写源文件、不武装、不真抓、不下单；输出确定性，无当前时间戳）。

formal_pass=0（清单干跑项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 定版清单（待父级武装，未武装）

| 项 | 定版 |
|---|---|
| 路径/命名 | `research/helper/trace/trace_<YYYY-MM-DD>_0932.log`（一日一文件；日期须=留痕当日；旧单路名 `paper62_<日期>_0932.log` 与无 `_0932` 名 `trace_<日期>.log` 均判异常，不再沿用） |
| 行格式 | 每行 `<YYYY-MM-DD> 09:32 route=<路> verdict=<判定> reason=<原因> <路字段> note=<备注>`，恰 4 行、顺序固定、无额外路/重复路 |
| 四路 verdict | ledger62=REJECT、slip=REFUSE、548=HOLD、632=HOLD（沿 5698/5703 模板；武装状态变化须先改定版清单再改期望，不得事后迁就实际输出） |
| ledger62 必填 | verdict, reason, appended=0, today_row=0, counted_sum=0, paper=0/30, note |
| slip 必填 | verdict, reason, exit, measured_today=0, counted_sum=0, note |
| 548/632 必填 | verdict, reason, appended=0, counted=0, paper=0/30, note |
| 危险字样（任一出现判异常） | `armed=True`、`MEASURED_0932`、`order=`、`counted=1`、`counted_sum=1`、占位残留 `<TRACE_FILE` |

## 事后真查替换清单（5703 C06/C08 占位替换，run.py REPLACE 行）

1. 先确认父级已武装并按定版路径落文件；文件不存在/占位未替换/空路径 → 「未核实/NO-GO」（按 5703 判定表即异常：路不齐），不得判符合预期。
2. C06 替换：`grep -E '<当日> 09:32 route=(ledger62|slip|548|632) verdict=' research/helper/trace/trace_<当日>_0932.log`，期望恰 4 行、verdict 依次 REJECT,REFUSE,HOLD,HOLD。
3. C08 替换：`grep -nE 'armed=True|MEASURED_0932|order=|counted=1|counted_sum=1' research/helper/trace/trace_<当日>_0932.log`，期望无匹配 exit=1。
4. 再逐行核必填字段与 counted/paper 全零（run.py `validate()` 同口径）；任一不符判「异常」，落账证据优先于符合预期（沿 5703 判定表）。

## 副本干跑结果（output.txt SCENARIO 行，26/26）

- 正例：canonical 临时副本（5698 四路模板行）判「符合预期fail-closed」；替换清单无占位残留、两条命令均含定版路径、只读 grep（无重定向写）；四源账本（5611/5630/5631，5708 路径）SHA 前后不变。
- 负对照判「异常」（19）：旧日期文件名冒充、旧日期内容、缺路（3 路）、缺 reason、缺 counted、危险 `armed=True`、危险 `order=`、占位残留、空文件、路序交换、重复路、时间 09:33、无 `_0932` 名、旧单路名、路径穿越 `../`、counted_sum=2、paper=1/30、额外路、替换清单错日期。
- 负对照判「未核实/NO-GO」（2）：占位路径原样、空路径。

## 未核实与边界

- 当日 09:32 实际留痕文件是否已按定版路径生成、父级是否武装/合入、09:32 实际留痕内容、isST/amount 缺口、548 新鲜披露、632 当日新信号：未核实。本定版为清单建议，未武装前不得据此判当日符合预期；找不到定版文件本身即按判定表「异常」处理。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未写任何源账本、未联网抓行情、未下单；output.txt 为 run.py 实际输出。
