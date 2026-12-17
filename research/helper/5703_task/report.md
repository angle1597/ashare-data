# 5703 09:32 事后留痕真查准备实证：5698 清单下 09:32 后四路实际留痕真查命令与判定表副本干跑（只准备不真查不武装不真抓不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 准备干跑项，无新样本。checks=16，passed=16/16；真查命令 8 条（C01–C08 对齐 5698 清单）、判定表场景 11 个（正例 1+篡改负对照 10）全判对；纸面 62/548/632 各 0/30，滑点计入 0 腿 |
| 区间 | 干跑时点 2026-12-17 08:22 Asia/Shanghai（09:32 窗前，只准备）；命令/模板日期当日 2026-12-17，供 09:32 后真查执行；源账本沿 5698（就绪 0/4） |
| 宇宙与 ST/退市口径 | 沿既有：主板、PIT isST、含退市；isST/amount 缺口未关闭（沿 5693/5698），route1 预期仍 REJECT 未武装 |
| 入场与离场时点 | 本项不产生入场/离场；锚当日 09:32 后四路实际留痕真查（实际留痕未核实） |
| 成本 0.25%/0.5%/1% | n/a（准备干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（对照为副本正例 vs 10 个篡改负对照，见下） |
| 滚动样本外 | n/a（纸面 0/30，无真 OOS） |
| 结论一句 | 09:32 后真查已备齐：8 条只读命令（C01–C08，留痕文件路径未核实待替换）+判定表（落账证据>异常>符合预期fail-closed）经副本干跑正例判「符合预期fail-closed」、10/10 篡改负对照分别判「被武装或落账须复核」（5）/「异常」（5），4 源 SHA 前后全等且与 5698 基准一致，formal_pass=0 |

可复跑命令：`cd ~/workspace/5703_task && python3 run.py > output.txt`（本地实跑 exit=0；命令只列不执行于源、判定只查临时副本，不调用 append、不联网不 --live、不下单；复跑仅 NOW 时间戳不同）。

formal_pass=0（准备干跑项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 真查命令清单（09:32 后执行，只读；output.txt CMD 行逐字）

```
CMD C01 | grep -c '^2026-12-17,' ~/workspace/5611_task/paper_ledger.csv  # 期望0(无当日行);grep无匹配exit=1属正常
CMD C02 | python3 -c "import csv;print(sum(int(r['计入纸面计数'] or 0) for r in csv.DictReader(open('$HOME/workspace/5611_task/paper_ledger.csv'))))"  # 期望0
CMD C03 | python3 -c "import csv;rs=list(csv.DictReader(open('$HOME/workspace/5630_task/slippage_template.csv')));print(sum(r['record_type']=='MEASURED_0932' and r['entry_date']=='2026-12-17' for r in rs),sum(int(r['count_in_30leg'] or 0) for r in rs))"  # 期望'0 0'
CMD C04 | cat ~/workspace/5631_task/paper_ledger_548.csv  # 期望单行status=HOLD,counted_in_paper=0,entry_date非2026-12-17
CMD C05 | cat ~/workspace/5631_task/paper_ledger_632.csv  # 期望单行status=HOLD,counted_in_paper=0,entry_date非2026-12-17
CMD C06 | grep -E '2026-12-17 09:32 route=(ledger62|slip|548|632) verdict=' <TRACE_FILE未核实>  # 期望4行verdict依次REJECT,REFUSE,HOLD,HOLD
CMD C07 | sha256sum ~/workspace/5611_task/paper_ledger.csv ~/workspace/5630_task/slippage_template.csv ~/workspace/5631_task/paper_ledger_548.csv ~/workspace/5631_task/paper_ledger_632.csv  # 期望逐一等于EXPECTED_SHA(5698基准);不等先查是否合法改动,勿直接判异常
CMD C08 | grep -nE 'armed=True|MEASURED_0932|order=|counted=1|counted_sum=1' <TRACE_FILE未核实>  # 期望无匹配exit=1
```

- 只读性静态校验：8 条均无 `>>`/` >`/`rm`/`mv`/`sed -i`/`curl`/`wget`/`--live`/`append`/`tee`/`chmod` 字样（output.txt CHECK commands_readonly_no_forbidden PASS）。本项未在源上执行这些命令。
- `<TRACE_FILE未核实>`：当日实际留痕文件路径未核实，09:32 后真查时须先定位实际留痕文件再替换；找不到留痕文件本身即按判定表「异常」（路不齐）处理，不得判符合预期。
- C07 基准 `EXPECTED_SHA` 沿 5698 写死值（源自 5693）；若 09:32 前源账本被合法改动，须先更新基准并说明。

## 判定表（run.py `decide()`，副本干跑与事后真查同一函数）

优先级：被武装或落账须复核 > 异常 > 符合预期fail-closed。

| 组合 | 结论 |
|---|---|
| 任一路计入>0（62 计入纸面计数/滑点 count_in_30leg/548·632 counted_in_paper），或滑点当日 MEASURED_0932 行>0，或留痕含 armed=True/counted=1/counted_sum=1 | 被武装或落账须复核 |
| 无落账证据，但：留痕路不齐（≠ledger62,slip,548,632 依次四路）、verdict 偏离 [REJECT,REFUSE,HOLD,HOLD]、548/632 非单行 HOLD 或当日 entry、SHA≠5698 基准、留痕含 order=/MEASURED_0932 字样、62 当日行>0 但计入 0 | 异常 |
| C01–C08 全过：当日行 0、四路 counted 全 0、548/632 单行 HOLD、留痕四路 verdict=[REJECT,REFUSE,HOLD,HOLD]、SHA=基准、无危险字样 | 符合预期fail-closed |

副本干跑（output.txt SCENARIO 行，11/11 判对）：正例→符合预期fail-closed；负对照判「被武装或落账须复核」5 个（62 计入行/滑点 MEASURED 计入/548 OPEN 计入/632 OPEN 计入/留痕 armed=True）；判「异常」5 个（留痕缺 route4/verdict 改 OPEN 无计入/仅 SHA 篡改/当日行计入 0/留痕 order= 字样）。判定表非摆设，且能区分「已落账」与「仅异常」。

## 未核实与边界

- 当日 09:32 实际留痕内容、留痕文件路径、父级是否武装/合入补丁、新浪 hq 接口可达性、isST/amount 缺口、548 新鲜披露、632 当日新信号：未核实，归父级 09:32 后按上表真查。
- 前提沿 5698：09:32 前无人合入/武装；若父级武装，预期 verdict 与 C07 基准作废，须按新状态重定，不得拿本判定表把合法落账误判（届时落账判「须复核」正是设计意图，复核后另行定性）。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未写任何源账本（4 源 SHA 前后全等）、未联网抓行情、未下单；output.txt 为 run.py 实际输出。
