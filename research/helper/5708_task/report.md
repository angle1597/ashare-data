# 5708 09:32 留痕文件路径定位实证：5703 未核实项留痕文件实际路径/命名本地与仓库只读定位 + 判定表路径占位替换副本干跑（只定位不武装不真抓）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 定位干跑项，无新样本。checks=6，passed=6/6；本地四源账本 4/4 存在、当日命名留痕文件 0 个（限定范围）；仓库试探 6 路径（200×5、404×1）；占位替换场景 6 个（正例 1+负对照 5）全判对；纸面 62/548/632 各 0/30，滑点计入 0 腿 |
| 区间 | 干跑时点 2026-12-17 08:30 Asia/Shanghai（09:32 窗前，只定位）；前置 5703（08:22，C06/C08 含 `<TRACE_FILE未核实>` 占位）、5698 四路模板 |
| 宇宙与 ST/退市口径 | 沿既有：主板、PIT isST、含退市；isST/amount 缺口未关闭（沿 5698/5703），route1 预期仍 REJECT 未武装 |
| 入场与离场时点 | 本项不产生入场/离场；锚当日 09:32 四路留痕文件路径（实际路径未核实，见下） |
| 成本 0.25%/0.5%/1% | n/a（定位干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（对照为副本正例 vs 5 个负对照，见下） |
| 滚动样本外 | n/a（纸面 0/30，无真 OOS） |
| 结论一句 | 5703 未核实项 `<TRACE_FILE>` 当日实际路径本地（限定范围）与仓库试探均未找到、明说未核实：四源账本本地 4/4 与仓库 4/4 均在，但当日四路留痕文件无实际路径/命名可替换，09:32 后真查前须由父级先定留痕落点，否则按 5703 判定表判「异常（路不齐）」不得判符合预期；占位替换副本干跑正例判「符合预期fail-closed」、不存在/未替换/空路径 3/3 判「未核实/NO-GO」、缺路与旧日志冒充 2/2 判「异常」，formal_pass=0 |

可复跑命令：`cd research/helper/5708_task && python3 run.py > output.txt`（本地实跑 exit=0；run.py 只读本地限定目录+临时副本，不联网、不写源账本、不 --live、不下单；仓库试探为外层 PAT 只读 get-file，结果记录于下，复跑仅 NOW 时间戳与临时目录名不同）。

formal_pass=0（定位干跑项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 本地只读定位（output.txt LOCATE 行）

四源账本（5703 C01–C05/C07 路径）本地全部存在：

| 路 | 本地路径 | 存在 | 大小 |
|---|---|---|---|
| ledger62 | `~/workspace/5611_task/paper_ledger.csv` | 是 | 1201 |
| slip | `~/workspace/5630_task/slippage_template.csv` | 是 | 2624 |
| 548 | `~/workspace/5631_task/paper_ledger_548.csv` | 是 | 802 |
| 632 | `~/workspace/5631_task/paper_ledger_632.csv` | 是 | 839 |

当日四路留痕文件（`<TRACE_FILE未核实>`）：**未找到，未核实**。

- 限定范围（5611/5630/5631/5698/5703 任务目录 + `goals/goal-4/hidden_files/helper-286/paper/`）按文件名含 `0932`/`trace`/`留痕` 搜：候选共 1 个，为旧日志 `helper-286/paper/paper62_2026-12-08_0932.log`（2026-12-08、单路旧命名），当日（2026-12-17）命名文件 0 个。
- `route=ledger62 verdict=` 字样只出现在 5698/5703 的模板文件（5698 output/report/run、5703 output/run），是预期模板不是当日实际留痕；5611/5630/5631 源目录无此字样。
- 命名推断（未核实）：旧样本命名形如 `paper62_<日期>_0932.log`，但那是单路旧日志，四路合并留痕的落点/命名无任何文件给出，不得据此编造当日路径。

## 仓库只读试探（PAT get-file，angle1597/ashare-data）

| 路径 | 结果 |
|---|---|
| `research/helper/5703_task/report.md` / `run.py` / `output.txt` | 200（前置报告，C06/C08 占位未核实） |
| `research/helper/5698_task/report.md` | 200（四路模板） |
| `research/helper/5611_task/paper_ledger.csv` | 200 |
| `research/helper/5630_task/slippage_template.csv` | 200 |
| `research/helper/5631_task/paper_ledger_548.csv` | 200 |
| `research/helper/5631_task/paper_ledger_632.csv` | 200 |
| `research/helper/trace_2026-12-17.log`（试探猜测名） | **404，找不到** |

仓库侧同样只有账本与模板报告，无当日四路留痕文件路径；5703 报告本身亦未给出任何候选路径（只有占位符）。

## 判定表路径占位替换副本干跑（run.py `substitute()`/`decide()`，output.txt SCENARIO 行）

规则：占位未替换、空路径、或替换后文件不存在 → 「未核实/NO-GO」（按 5703 判定表即异常：路不齐）；文件存在再按四路 routes/verdicts=[REJECT,REFUSE,HOLD,HOLD] 与危险字样判定。

| 场景 | 路径 | 判定 |
|---|---|---|
| pos_fixture_copy（临时副本，5698 四路模板行） | 临时文件 | 符合预期fail-closed |
| neg_nonexistent_path | 不存在的当日留痕路径 | 未核实/NO-GO |
| neg_placeholder_unreplaced | `<TRACE_FILE未核实>` 原样 | 未核实/NO-GO |
| neg_empty_path | 空 | 未核实/NO-GO |
| neg_partial_routes | 副本仅 1 路 | 异常 |
| neg_old_date_log_as_today | 2026-12-08 旧日志冒充当日 | 异常（routes=[]） |

6/6 判对；正例替换后 C06/C08 无占位残留且只读性静态校验 PASS（无 `>>`/` > `/rm/mv/sed -i/curl/wget/--live/append/tee）。

## 未核实与边界

- 当日 09:32 四路留痕文件的实际落点/命名、09:32 实际留痕内容、父级是否武装/合入补丁、isST/amount 缺口、548 新鲜披露、632 当日新信号：未核实。09:32 后真查第一步须先由父级定留痕落点并替换占位；找不到留痕文件本身即按判定表「异常」处理，不得判符合预期。
- 本地定位限合理范围（上列目录+文件名模式），未全盘扫描大文件内容；范围外是否存在留痕文件未核实。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未写任何源账本、未联网抓行情、未下单；output.txt 为 run.py 实际输出。
