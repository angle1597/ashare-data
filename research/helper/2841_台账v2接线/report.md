# 2841 台账 v2 模板接线核（2026-12-14）

## 结论先行
**2838 的 26 字段模板与 2826 原 19 字段、2831 SAMPLE 行、2839 生成命令字段对照兼容：前 19 字段顺序/命名逐字一致、新 7 字段纯尾追加全可空，旧 19 列行补 7 空后过 2838 校验器 0 错；但有 3 个接线缺口须在首行正式入账前处理（2839 命令仍是 19 字段 writer、flag-only STRONG 可绕过校验、正式台账用 v1 还是 v2 表头未定），formal_pass=0、纸面 0/30。**

## 字段对照（run.py 实测，素材为本地四目录原件）
| 对照 | 结果 |
|---|---|
| 2838 `ledger_template_v2.csv` | 26 字段、0 数据行；前 19 == 2826 模板逐字同序（`prefix19_identical_order_name=True`），重名字段 0 |
| 新增 7 字段 | `strong_evidence_n/net_mean/net_mean_line/wins/wins_line/sd_assumption/flag`，全 `strong_evidence_` 前缀、尾部追加 |
| 2826 `ledger_template.csv` | 19 字段、0 数据行 |
| 2838 校验器字段表 | 与 v2 模板、原 19 均一致（`validator2838_fields_match_template=True`，本项直接 import 复用其 `validate`，非重写） |
| 2831 SAMPLE | 表头 == v1；2 行（COLD62/W4_MID）各 19 列 |
| 2839 生成命令 | `FORMAL_FIELDS` 19 == v1 == v2 前缀；`CMD_TOMORROW_2` 的 writer `F` 19 字段 == v1；候选行 2 行各 19 列、与命令内嵌行逐字一致；**不写新 7 字段**（`cmd2839_writes_new7=False`） |

## 旧行兼容（内存模拟实测）
- 2831 旧行补 7 空升 26 列：前 19 不变、新 7 全空，2838 校验 `[]`；旧 dict 新键完全缺失时校验亦 `[]`（校验器 `.get` 兜底）。
- 2839 的 19 列行追加到 v2 表头下：前 19 读值正常、新 7 读出 `None`×7、校验 `[]`（None 按空处理）；但物理列数 19≠26，严格列数检查会判短行。
- v2 26 列行（SAMPLE 里程碑、强证据已填）被旧 19-fieldname 读法读：前 19 正常，多出 7 值落入 `None` 键，不丢前 19。
- 旧 19 字段 `DictWriter` 喂 v2 dict：直接 `ValueError`（7 个新字段不在 fieldnames）——旧 writer 不能原样写 v2 行，须先升 fieldnames 或过滤键。

## 新字段可空自检（2838 校验器）
- BLOCKED / MILESTONE@30 / SETTLED 三类行新 7 全空：均 `errors=[]`。
- MILESTONE@50 半填（仅 n+flag=NA）：`[]`；BLOCKED 行填强证据：被拦截（`strong fields only on MILESTONE`）。
- **漏洞：MILESTONE@30 只填 `strong_evidence_flag=STRONG`、其余 6 空，校验 `[]`**——flag 无 n/净均/胜场可核对却放行。

## 缺口与处置建议（未执行，待首行正式入账前定）
- G1：2839 明日追加命令仍 19 字段。若正式台账采用 v2 表头，须先把命令 `F` 升 26 字段（行尾补 7 空）再执行，否则首批正式行即短行、新 7 为 None；若采用 v1 表头，里程碑强证据无处落账。
- G2：校验器收紧——flag∈{STRONG,NOT_STRONG} 时须要求 `strong_evidence_n`∈{30,50} 且净均/胜场至少一有值，否则报错。
- G3：正式台账文件路径与表头版本未核实（沿 2839 C7），本项未定、未建文件。

## 纪律/未核实
只做本地交付：未推仓库、未改 HELPER_TODO、未建正式台账；SAMPLE 夹具仅验格式非纸面记录；纸面 only、不动真钱不下单；仓库侧对应文件与本地素材是否一致未核实（本项按任务以本地素材为准）；累计试验精确数未核实。
可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-2227-1214/work/out/2841_台账v2接线 && python3 run.py > output.txt 2>&1`
