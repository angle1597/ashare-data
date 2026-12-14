# 2710 baostock通道复测与替代排序：单次login仍reset（10002007）不可用，替代源无一能单独解2705卡的3项、按项分工排序（诊断非回测）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | baostock login单次复测1次（本run attempts_planned_this_run=1、retry=0）；今日首跑另1次挂起>40s被外部timeout杀（exit124、缓冲丢输出，已在run.py/output明示），合计今日2次、均失败、无重试风暴；trials=1 network_calls=1 |
| 区间 | 复测2026-12-14 18:34 CST（output retest_time=2026-12-14 10:34:40为沙箱UTC）；对照2687探针2026-12-14收盘后、2705八项 |
| 宇宙与 ST/退市口径 | 不适用（通道复测）；卡项承2705：#1 amount/turnover历史段、#3 isST语义（退市整理期）、#7 原通道恢复后交叉核对 |
| 入场与离场时点 | 不适用（不产生信号/持仓） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（非回测） |
| 终值中位 p10 p90 | 不适用（非回测） |
| 最大回撤 | 不适用（非回测） |
| 两段（2021–23／2024–26） | 不适用；对照：2687 login reset×3 vs 本次 login_elapsed_s=1.32、error_code=10002007、login_ok=False，同错 |
| 逐年 | 不适用（非回测） |
| 按周等权 t 值 | 不适用（非回测） |
| 对照组及差值 t 值 | 不适用；一致性：本次[Errno 104] Connection reset by peer与2687完全一致，通道状态未变 |
| 滚动样本外 | 未核实（本项未做） |
| 结论一句 | baostock沙箱login单次复测仍Connection reset（error_code=10002007、1.32s、停不重试），2705卡的3项仍全卡原通道；替代源排序为巨潮公告+PDF（解isST重构侧）＞新浪Market_Center快照（只防今后amount/turnover）＞新浪/腾讯名称双源（只作当前名称集交叉）＞东财push2（沙箱502不可用），无一替代能补历史amount/turnover或替代#7逐值交叉核对，fail-closed维持，formal_pass=0（正式过线0）。 |

可复跑命令：`cd ~/workspace/helper2710 && timeout 30 python3 -u run.py > output.txt 2>&1`（单次login、20s硬超时+15s socket超时、失败即停不重试；依赖/tmp/bs_pkg的baostock，缺失未核实自动装路径）

## 复测结果（output.txt原样要点）

- `login_elapsed_s=1.32`、`login_error_code=10002007`、`login_error_msg=网络接收错误。`、`login_ok=False`、`action=stop_no_retry`；stderr同现`[Errno 104] Connection reset by peer`。
- 与2687完全同错（2687：login两次+独立1次均reset、10002007、TCP public-api.baostock.com:10030可通、login阶段被reset、成因未核实）。本次未再测TCP（只做login单次，成因仍未核实，不编）。
- 今日首跑挂起>40s与本次1.32s reset两种失败形态并存，均不可用；不据此推断服务端/代理成因（未核实）。

## 替代源排序（基于已有报告证据，不编可用性）

| 排名 | 替代源 | 能解哪项 | 已有证据 | 未核实项 |
|---|---|---|---|---|
| 1 | 巨潮hisAnnouncement+static PDF | #3部分（生效日/状态变更语义样本）、#7的isST侧间接重构；不解#1 | 2687 http=200可达；2693两例PDF生效日明示、名称差集新增仅603778、重构集141=名称集141、年成本约1.1–1.3k公告 | 枚举覆盖完整性/column失效漏检率、退市整理期「退市XX」isST取值、历史格式抽取失败率、窗前残留（2705 #2/#5/#6）；与baostock逐值等价未核实，不能替代#7验收 |
| 2 | 新浪Market_Center.getHQNodeData快照 | #1今后段（防再缺）；不补12-09~11历史、不解#3/#7 | 2694分页/字段小样本通过；2697全量56调用无403/429、主板amount/turnover非零3191/3193、close/volume与面板3191只逐值全等；2705记12-14单日已落盘为#1部分进展 | turnoverratio与baostock turn逐值等价、amount等价、payload无日期须自盖戳、253只宇宙内不在快照原因、长期每日限速稳定性 |
| 3 | 新浪hq+腾讯qt名称双源 | #7当前名称集交叉侧、#3当前状态样本；不给逐日PIT、不解#1 | 2687双源http=200、13只名称13/13全等、与面板12-08 isST有值12/12全等；2693全集名称3193/3193、name_ST=141 | 名称ST前缀=baostock isST全市场/历史等价、退市整理期简称语义、历史逐日名称集不可回溯 |
| 4 | 东财push2 | 无（沙箱不可用） | 2687 http=502（前轮RemoteDisconnected），与既往push2/push2his沙箱阻断一致，停不绕过 | 沙箱外可达性、字段是否含PIT isST/历史amount-turn、限速——全部未核实，不排序靠前、不建议绕过 |
| — | baostock可达环境（沙箱外/代理放行） | 唯一能同时解#1历史+#3定义+#7逐值交叉 | 2687路线1验收门已定（覆盖100%、重叠日逐值一致、tradestatus解释无行、prev_close链）；字段口径承fetch_bs.py | 何时/何环境可达未核实；恢复后仍须过2687四道验收门，未过前不解除 |

## 判定

- 3项状态不变：#1历史三日仍无源、#3退市整理期isST仍未核实、#7仍等原通道；替代组合（1+2+3）最多推进isST重构与今后防缺，不能替代历史补数与逐值验收，fail-closed不解除（承2705已清0/8）。
- 建议优先序（只建议）：先做不依赖baostock的2705 #4已知段对账与#6小闭环；快照每日落盘防#1扩大；baostock只在环境变化时单次复测，不做周期重试风暴。

## 边界

- 只新增research/helper/2710_topic/，不改HELPER_TODO.md与research/已有文件（父级统一打勾）。
- 403/429/reset停不重试已执行；未绕过验证、未自动注册；未核实项均明示。
- 纸面only，不动真钱、不下单；无令牌/密码/邮件/持仓；formal_pass=0，正式过线0，不报过线。
