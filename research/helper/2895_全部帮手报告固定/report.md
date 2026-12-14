# 2895 全部帮手报告固定表头合规自查清单（2026-12-14）

## 结论先行

**最近100项（2786–2885）五要素全合规38/100=38.00%，不合规62项、未核实0项；report.md/output.txt/formal_pass标注三要素100/100全过，可复跑命令96/100，唯一系统性短板是P2固定表仅39/100（58项仅缺P2、3项缺P2+复跑命令、1项仅缺复跑命令）。分段合规2786–2800段14/15、2801–2825段12/25、2826–2850段2/25、2851–2875段0/25、2876–2885段10/10——P2缺失集中在2826–2875的验收/台账/DAILY等非策略项，该段TODO交付句未明示须含P2（2876起明示后10/10全合规），故38%是按现行固定表头标准回溯自查的结果，不等同62项当时违规（逐项当时要求未逐条核实）。仓库抽查10/10 report.md存在（status200）。formal_pass=0，纸面only、不报过线。**

## 口径（写死）

- 范围：PAT拉取 angle1597/ashare-data research/HELPER_TODO.md（status200，1250601字节），已打勾编号项2879项，取文件顺序最后100项=2786–2885（连续）。
- 五要素判据：①report.md存在；②P2固定表（报告含「P2固定表」且含「0.5%」与「五线」）；③可复跑命令（报告含 python3 …run.py 命令行，标签可有可无）；④output.txt与report.md同目录存在；⑤formal_pass标注（报告含 formal_pass=<数字>）。合规=五要素全过；合规率分母=可核项，未核实单列（本轮0项）。
- 核查路径：本地可得75项全查本地 ~/workspace/helper*/**/<编号>_*/（report.md+output.txt）；本地缺失25项（2826–2845、2861–2865）用PAT get-file逐项拉仓库 research/helper/<交付目录>/report.md+output.txt全查（顺序拉取、间隔0.2s、失败记未核实不重试，本轮25项均status200）；另每10项抽1项共10项（2786/2796/2806/2816/2826/2836/2846/2856/2866/2876）PAT核仓库report.md存在，10/10 status200。仓库文件缓存/tmp/helper2895_repo_cache，TODO缓存/tmp/HELPER_TODO_2895.md，--refresh强制重拉。
- 局限：判据为文本标记级（P2表内数字逐格正确性、复跑命令实际可执行性、output.txt与report数字一致性未核实）；本地75项以本地副本为准、与仓库逐字节一致性仅抽查存在性未核实；2826–2875段当时交付要求是否含P2未逐条核实，缺P2只记不合规（现行标准）不记违规；试验数=1次自查（100项×5要素+10项仓库抽查），无策略试验、无阈值扫描，累计试验精确数未核实。

## 结果（源于output.txt/results.json）

| 要素 | 通过/100 |
|---|---|
| report.md存在 | 100 |
| P2固定表 | 39 |
| 可复跑命令 | 96 |
| output.txt存在 | 100 |
| formal_pass标注 | 100 |
| 五要素全合规 | 38（38.00%） |

合规38项：2786, 2787, 2788, 2789, 2791, 2792, 2793, 2794, 2795, 2796, 2797, 2798, 2799, 2800, 2801, 2804, 2805, 2806, 2809, 2810, 2811, 2812, 2813, 2818, 2821, 2823, 2829, 2833, 2876, 2877, 2878, 2879, 2880, 2881, 2882, 2883, 2884, 2885。

不合规62项清单（缺失要素：p2_table=P2固定表，rerun_cmd=可复跑命令）：

| 编号 | 缺失要素 | 核查源 |
|---|---|---|
| 2790 | p2_table | local:helper2786_2789/2790_topic/report.md |
| 2802 | p2_table | local:helper2801_2805/2802_纸面对账/report.md |
| 2803 | rerun_cmd | local:helper2801_2805/2803_基准年度表/report.md |
| 2807 | p2_table,rerun_cmd | local:helper2806_2810/2807_数据审计/report.md |
| 2808 | p2_table | local:helper2806_2810/2808_前视审计/report.md |
| 2814 | p2_table | local:helper2811_2815/2814_纸面预检补齐/report.md |
| 2815 | p2_table | local:helper2811_2815/2815_topic/report.md |
| 2816 | p2_table | local:helper2816_2820/2816_isST延段通道/report.md |
| 2817 | p2_table | local:helper2816_2820/2817_纸面时钟/report.md |
| 2819 | p2_table | local:helper2816_2820/2819_证伪清单二更/report.md |
| 2820 | p2_table | local:helper2816_2820/2820_topic/report.md |
| 2822 | p2_table | local:helper2821_2825/2822_纸面时钟顺延/report.md |
| 2824 | p2_table | local:helper2821_2825/2824_isST验收器/report.md |
| 2825 | p2_table | local:helper2821_2825/2825_topic/report.md |
| 2826 | p2_table | repo:research/helper/2826_纸面台账接线 report_status=200 output_status=200 |
| 2827 | p2_table | repo:research/helper/2827_补数落盘规范 report_status=200 output_status=200 |
| 2828 | p2_table | repo:research/helper/2828_判据日历 report_status=200 output_status=200 |
| 2830 | p2_table | repo:research/helper/2830_topic report_status=200 output_status=200 |
| 2831 | p2_table | repo:research/helper/2831_BLOCKED首行预演 report_status=200 output_status=200 |
| 2832 | p2_table | repo:research/helper/2832_验收联调 report_status=200 output_status=200 |
| 2834 | p2_table | repo:research/helper/2834_判据冲突裁定 report_status=200 output_status=200 |
| 2835 | p2_table | repo:research/helper/2835_topic report_status=200 output_status=200 |
| 2836 | p2_table | repo:research/helper/2836_验收负例 report_status=200 output_status=200 |
| 2837 | p2_table | repo:research/helper/2837_判据哈希 report_status=200 output_status=200 |
| 2838 | p2_table | repo:research/helper/2838_强证据入账 report_status=200 output_status=200 |
| 2839 | p2_table | repo:research/helper/2839_明日检查单 report_status=200 output_status=200 |
| 2840 | p2_table | repo:research/helper/2840_topic report_status=200 output_status=200 |
| 2841 | p2_table | repo:research/helper/2841_台账v2接线 report_status=200 output_status=200 |
| 2842 | p2_table | repo:research/helper/2842_哈希仓库对照 report_status=200 output_status=200 |
| 2843 | p2_table | repo:research/helper/2843_验收负例二 report_status=200 output_status=200 |
| 2844 | p2_table | repo:research/helper/2844_BLOCKED干跑 report_status=200 output_status=200 |
| 2845 | p2_table,rerun_cmd | repo:research/helper/2845_topic report_status=200 output_status=200 |
| 2846 | p2_table | local:helper2846_2850/2846_验收器修复/report.md |
| 2847 | p2_table | local:helper2846_2850/2847_台账v2命令/report.md |
| 2848 | p2_table | local:helper2846_2850/2848_BLOCKED守卫/report.md |
| 2849 | p2_table | local:helper2846_2850/2849_首行终检二版/report.md |
| 2850 | p2_table | local:helper2846_2850/2850_topic/report.md |
| 2851 | p2_table | local:helper2851_2855/2851_turnover上限核/report.md |
| 2852 | p2_table | local:helper2851_2855/2852_验收器定版/report.md |
| 2853 | p2_table | local:helper2851_2855/2853_台账定版方案/report.md |
| 2854 | p2_table | local:helper2851_2855/2854_首行命令包/report.md |
| 2855 | p2_table | local:helper2851_2855/2855_topic/report.md |
| 2856 | p2_table | local:helper2856_2860/2856_验收器移植版/report.md |
| 2857 | p2_table | local:helper2856_2860/2857_turnover单位守卫/report.md |
| 2858 | p2_table | local:helper2856_2860/2858_台账定版确认/report.md |
| 2859 | p2_table | local:helper2856_2860/2859_首行演练二版/report.md |
| 2860 | p2_table | local:helper2856_2860/2860_topic/report.md |
| 2861 | p2_table | repo:research/helper/2861_单位守卫联调 report_status=200 output_status=200 |
| 2862 | p2_table | repo:research/helper/2862_定版BLOCKED处置 report_status=200 output_status=200 |
| 2863 | p2_table | repo:research/helper/2863_首行值班时序 report_status=200 output_status=200 |
| 2864 | p2_table | repo:research/helper/2864_乱序判据核 report_status=200 output_status=200 |
| 2865 | p2_table,rerun_cmd | repo:research/helper/2865_topic report_status=200 output_status=200 |
| 2866 | p2_table | local:helper2866_2870/2866_夹具放大重跑/report.md |
| 2867 | p2_table | local:helper2866_2870/2867_单位守卫确认/report.md |
| 2868 | p2_table | local:helper2866_2870/2868_定版首批确认稿/report.md |
| 2869 | p2_table | local:helper2866_2870/2869_排序声明核/report.md |
| 2870 | p2_table | local:helper2866_2870/2870_topic/report.md |
| 2871 | p2_table | local:helper2871_2875/2871_合并门合跑/report.md |
| 2872 | p2_table | local:helper2871_2875/2872_provenance双键/report.md |
| 2873 | p2_table | local:helper2871_2875/2873_定版二批确认稿/report.md |
| 2874 | p2_table | local:helper2871_2875/2874_单位守卫BLOCKED处置/report.md |
| 2875 | p2_table | local:helper2871_2875/2875_topic/report.md |

## 自查清单（后续报告固定表头，逐项打勾）

- [ ] report.md存在且结论先行含formal_pass标注
- [ ] P2固定表（全宇宙/奇半/偶半×成本0.25%/0.5%/1%，含样本数/终值中位p10p90/回撤/两段/逐年/周t/对照组/五线分半/滚动样本外/结论一句；非策略项亦须附基线表并注来源，不得省略）
- [ ] 可复跑命令（python3 …run.py 一行，含工作目录与output.txt重定向）
- [ ] output.txt与run.py/results.json同目录落盘，报告数字源于output.txt
- [ ] formal_pass=<数字>标注（无过线候选时=0；五线全过须先奇偶分半两半同过才可报过线，292门槛）
- [ ] 试验数、口径写死、未核实清单齐全

## P2固定表（基线数字，源于output.txt；30种子）

### 全宇宙单槽（等权终值1.3631、等权回撤-0.3080）

| 项目 | 成本0.25% | 成本0.5%（主判） | 成本1% |
|---|---|---|---|
| 样本数 | 98笔中位/302周 | 98笔/302周 | 98笔/302周（同交易） |
| 成本0.25%/0.5%/1%中位 | 2.9899/2.3442/1.4380 | 同左 | 同左 |
| 终值中位（p10/p90） | 2.9899（1.4304/5.1810） | 2.3442（1.1194/4.0664） | 1.4380（0.6843/2.5003） |
| 最大回撤中位（最差） | -0.4010（-0.5651） | -0.4215（-0.6058） | -0.4675（-0.7252） |
| 两段2021-23/2024-26 | 1.5472/1.8977 | 1.3698/1.6807 | 1.0726/1.3170 |
| 逐年2021..2026 | 1.0029/1.0882/1.2926/1.2603/1.3702/0.9836 | 0.9682/1.0379/1.2426/1.2143/1.3006/0.9520 | 0.9023/0.9438/1.1479/1.1269/1.1716/0.8915 |
| 按周t（302周，中位） | vs等权1.361、vs0 2.079 | vs等权1.006、vs0 1.795 | vs等权0.343、vs0 1.157 |
| 对照组及差值 | 随机0.8832增量+2.1067；重抽p10 1.4424 | 随机0.6852增量+1.6590；重抽p10 1.1290 | 随机0.4116增量+1.0263；重抽p10 0.6904 |
| 五线/分半 | 5/5（奇5/5、偶5/5） | 5/5（奇5/5、偶5/5） | 2/5（奇1/5、偶1/5） |
| 滚动样本外 | 冻结参数无重估，逐年为伪滚动（真OOS未核实） | 同左 | 同左 |
| 结论一句 | 中位2.9899五线5/5 | 锚点2.3442五线5/5 | 中位1.4380五线2/5 |

### 奇半（等权终值1.3569、等权回撤-0.3073）

| 项目 | 成本0.25% | 成本0.5%（主判） | 成本1% |
|---|---|---|---|
| 样本数 | 97笔中位/302周 | 97笔/302周 | 97笔/302周（同交易） |
| 成本0.25%/0.5%/1%中位 | 2.5930/2.0377/1.2560 | 同左 | 同左 |
| 终值中位（p10/p90） | 2.5930（1.6272/4.8005） | 2.0377（1.2773/3.7763） | 1.2560（0.7855/2.3327） |
| 最大回撤中位（最差） | -0.4679（-0.6667） | -0.5099（-0.7044） | -0.5968（-0.7676） |
| 两段2021-23/2024-26 | 1.1531/2.2206 | 1.0176/1.9774 | 0.7917/1.5666 |
| 逐年2021..2026 | 1.1603/0.9068/1.1093/1.0722/1.4852/1.2771 | 1.1205/0.8644/1.0633/1.0326/1.4140/1.2398 | 1.0449/0.7852/0.9765/0.9576/1.2813/1.1683 |
| 按周t（302周，中位） | vs等权1.390、vs0 1.955 | vs等权1.083、vs0 1.704 | vs等权0.299、vs0 1.174 |
| 对照组及差值 | 随机1.0659增量+1.5272；重抽p10 1.9046 | 随机0.8251增量+1.2126；重抽p10 1.4951 | 随机0.4935增量+0.7625；重抽p10 0.9196 |
| 五线/分半 | 5/5 | 5/5 | 1/5（仅L4） |
| 滚动样本外 | 冻结参数无重估，逐年为伪滚动（真OOS未核实） | 同左 | 同左 |
| 结论一句 | 中位2.5930五线5/5 | 锚点2.0377五线5/5 | 中位1.2560五线1/5 |

### 偶半（等权终值1.3691、等权回撤-0.3088）

| 项目 | 成本0.25% | 成本0.5%（主判） | 成本1% |
|---|---|---|---|
| 样本数 | 93笔中位/302周 | 93笔/302周 | 93笔/302周（同交易） |
| 成本0.25%/0.5%/1%中位 | 2.0015/1.5890/0.9998 | 同左 | 同左 |
| 终值中位（p10/p90） | 2.0015（1.4567/3.1793） | 1.5890（1.1571/2.5241） | 0.9998（0.7287/1.5882） |
| 最大回撤中位（最差） | -0.4072（-0.5988） | -0.4463（-0.6368） | -0.5227（-0.7027） |
| 两段2021-23/2024-26 | 1.3526/1.6593 | 1.2108/1.4723 | 0.9694/1.1582 |
| 逐年2021..2026 | 1.0412/1.3130/0.9606/0.8928/1.7297/1.0322 | 1.0079/1.2560/0.9274/0.8594/1.6471/0.9991 | 0.9440/1.1490/0.8642/0.7961/1.4930/0.9358 |
| 按周t（302周，中位） | vs等权1.010、vs0 1.484 | vs等权0.671、vs0 1.253 | vs等权-0.155、vs0 0.784 |
| 对照组及差值 | 随机1.2606增量+0.7409；重抽p10 1.4939 | 随机0.9799增量+0.6091；重抽p10 1.1867 | 随机0.5910增量+0.4088；重抽p10 0.7476 |
| 五线/分半 | 5/5 | 5/5 | 1/5（仅L4） |
| 滚动样本外 | 冻结参数无重估，逐年为伪滚动（真OOS未核实） | 同左 | 同左 |
| 结论一句 | 中位2.0015五线5/5 | 锚点1.5890五线5/5 | 中位0.9998五线1/5 |


（上表基线照2885 report.md P2固定表逐字复制，来源：~/workspace/helper2881_2885/2885_冷门池退市股票前/report.md，30种子冻结62单票基线；本项未重跑策略、未改数字。）

可复跑命令：`cd ~/workspace/helper2891_2895/2895_全部帮手报告固定 && python3 run.py > output.txt 2>&1`（读/tmp缓存TODO与仓库文件，缺失时PAT拉取；--refresh强制重拉；写output.txt/results.json）

## 解读与未核实清单

- 回答本项问题：固定表头合规的短板不在文件齐全性（report/output/formal_pass三要素100%），而在P2固定表覆盖（39%）——且与TODO交付句是否明示「须含P2」强相关：明示段2876–2885为10/10，未明示的验收/台账/DAILY段2826–2875仅2/50。后续批次交付句继续明示五要素、非策略项附基线P2表注来源，即可把合规率拉回近100%（建议，未执行回补）。
- 可复跑命令缺失4项（2803仅缺此项，2807/2845/2865同时缺P2），回补成本低（各加一行命令），但本项只自查不改既有文件。
- 未核实：P2表内数字逐格正确性、复跑命令实际执行、output与report一致性、本地与仓库逐字节一致性（仅抽查存在）、逐项当时交付要求、累计试验精确数。
- 纸面only，不动真钱、不下单；只写本地~/workspace/helper2891_2895/2895_全部帮手报告固定/，不推GitHub、不改HELPER_TODO；formal_pass=0。
