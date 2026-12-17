# 5721 632的5711字节级补核：5711/5701六文件拉取hash/差异/回滚复核18/18，A5清、A6未清，只核对不dispatch不回填

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 核对项，不新增回测样本。仓库六文件全status 200拉取；机检18/18（output.txt）；纸面0/30，独立周n/a |
| 区间 | 沿5701/5711/5716：回填窗2026-12-01~07，核查日2026-12-17 |
| 宇宙与 ST/退市口径 | 沿632冻结口径，不筛股、不改定义；PIT isST/amount缺口未解，fail-closed |
| 入场与离场时点 | n/a（只核对，未dispatch、未回填） |
| 成本 0.25%/0.5%/1% | n/a（核对项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（未核实） |
| 滚动样本外 | 无真OOS；632纸面HOLD 0/30不变 |
| 结论一句 | 5711三文件字节级落地已核实（拉取200、双rerun输出与仓库output逐字节全等、回滚恢复5701三hash全等），5716的A5清零；但A6未核实四项未清，采纳替换仍NO-GO、dispatch仍NO-GO，formal_pass=0 |

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0837/5721_task && python3 run.py > output.txt`（exit=0，不联网；fixture为2026-12-17实拉六文件hash/大小/差异/标记计数，来源注明于run.py头）。

## 来源与字节证据（实拉，output.txt FILE/DIFF行）
- `gh_pat.py get-file angle1597 ashare-data research/helper/{5711_task,5701_task}/{report.md,run.py,output.txt}`六文件全200：5711=5555/25559/9667字节，5701=3777/11839/5816字节，sha256逐文件见output.txt。
- 本地`5711_report.md`与仓库5711 report.md `cmp`逐字节全等（5716时「本地无5711_task」已不成立）。
- 双rerun：5701与5711的run.py本地复跑均exit=0，输出与仓库output.txt逐字节全等（sha256 4e4ef16f…/5db62d72…）；5711 SUMMARY=14/14、gaps12→0、neg12/12、rows12/subfields59/trace13；5701=16/16、rows11。
- 差异5701→5711：report +1778字节（+27/-17行）、run.py +13720字节（214→411行，+355/-158）、output +3851字节（+44/-30）；修复标记P12/source_ref/actual_subfields/approver/strictness_ack/E03+E04/art_code/19:00在5711 run.py均>0、5701全0。5711 run.py内16643/「RB恢复11月」仅出现在原行负基线、校验器与负对照中，FIXED_ROWS无残留（C07原文）。

## 回滚复核
- 正向三文件hash全异（C11）；恢复5701字节→三hash与原5701全等（C12）；再应用5711→三hash全等（C13，往返可逆）。负对照：篡改hash、删P12标记均可检出（C14/C15）。

## 采纳判定更新（对5716）
- A1差异12/12、A2回滚、A3空白pending、A4 retry=False/无16643残留：GO（不变）。
- **A5 5711字节落地可复跑：NO-GO→GO**（本项补核清零）。
- **A6未核实清零：仍NO-GO**——5691原文、12-06「0~数行」上限、北京19:00窗长、线上当前行数/逐日表，5711 output UNVERIFIED行明示，本项未联网核线上、未清。
- 判定：**采纳替换5701模板=NO-GO（仅剩A6：逐项清零或显式接受后可转GO）**；**dispatch=NO-GO**（5711空白副本12/12 pending）。

## 未核实与边界
- **未核实**：A6四项（上）；仓库当前HEAD之后是否又有新提交未核实（fixture为本次拉取时点）；线上数据状态未核实。
- 只写5721_task三文件；只核对，未dispatch、未回填、未推仓库、未改HELPER_TODO/DAILY、未动真钱/未下单。

formal_pass=0（核对项，不涉及过线候选，不跑五线/分半，不报过线；632 HOLD 0/30）。
