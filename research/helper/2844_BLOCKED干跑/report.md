# 2844 明日BLOCKED行干跑演练（2026-12-14晚，目标日2026-12-15）

## 结论先行
**2839三条命令在临时副本干跑全部可执行：CMD1验收器实跑exit=1、0/6 fail-closed（与2839一致）；CMD2逐字追加代码exit=0、双轨BLOCKED行2行（COLD62/2821-v1＋W4_MID/2743-v1.1）写入临时副本；CMD3 `tail -n 2` exit=0、尾行12项核对全True、errors=[]。干跑产物只在临时目录（退出即删）且输出逐行标注DRYRUN，未写正式台账、signals=0、formal_pass=0、纸面0/30；复跑output逐字一致。**

## 干跑过程（output.txt实测，run.py约20秒，含CMD1验收器实跑）
1. 素材核对：2826模板19字段表头吻合、0数据行；2831 SAMPLE 2行全BLOCKED/code空（仅格式参照，未入干跑副本）；2839 output候选行2行、各19字段、CMD1/2/3齐全。
2. CMD1：`cd ~/workspace/helper2821_2825/2824_isST验收器 && python3 run.py` 实跑 exit=1，`OVERALL FAIL items_pass=0/6 fail_closed=1`——今晚状态与2839预检一致，BLOCKED行路径成立（明日须当日复跑，若exit=0则停、不得写BLOCKED行）。
3. CMD2：临时目录以2826表头建 `DRYRUN_ledger_copy.csv`（0数据行），逐字执行2839的python csv追加代码（仅LEDGER指向临时副本），exit=0、无stderr。
4. CMD3：`tail -n 2` exit=0，尾行2行（output中以`DRYRUN_TAIL`标注，非正式记录）与2839候选行逐字相同；逐字段核对12项全True：总数据行=2、双轨顺序/版本、row_type与verdict=BLOCKED、date=2026-12-15、code与signal/entry/exit全空、NAV/净均/胜率/回撤全空、settled_n=0、acceptance=0/6、blocked_reason已填、note为正式标注无SAMPLE、表头完好。

## 实测隐患（明日执行须守，均为临时副本实测）
- **无去重**：CMD2重跑一次exit仍0、行数2→4。明日追加前须先`tail`查2026-12-15双轨行是否已存在，只跑一次。
- **无表头不报错**：LEDGER路径不存在时追加exit=0但建无表头文件。明日必须先确认正式台账路径、不存在则先以2826模板表头新建，再追加（2839 C7）。
- 守卫有效：2831 SAMPLE行喂给CMD2被其assert拦截（exit=1），SAMPLE不得冒充正式行。

## 纪律/未核实
只干跑判可执行性：formal_ledger_written=0、临时目录已删（复跑后核对无残留）、未推仓库未改HELPER_TODO、不动真钱不下单。2026-12-15当日验收/补数状态、正式台账路径未核实，须明日开盘前按2839顺序复核；acceptance_items_pass须填当日实测值，非0/6不得照抄本干跑行。累计试验精确数未核实。
复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-2227-1214/work/out/2844_BLOCKED干跑 && python3 run.py > output.txt 2>&1`
