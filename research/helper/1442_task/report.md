# 1442 12-14竞价源字段映射预检（按1437三分支冻结真实源字段名/类型/时间戳口径与缺字段处置；只预检不实抓）

## P2 固定表（预检项，数字原样复制 output.txt；0新策略参数、0搜索、0新回测、0实抓）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用-预检：映射表17行（必填目标8）、三分支4条处置；成交0笔、不计数 |
| 区间 | 不适用-预检：目标实填日2026-12-14（未到，真实值0填，real_fetch=0） |
| 宇宙与ST/退市口径 | 不适用-预检：沿1432 W4账20只规模做字段处置；12-14 isST未核实，本项不断言非ST |
| 入场与离场时点 | 不适用-预检：不入场不离场；只冻结1432 S1源就绪→S2竞价原始→S3派生的字段来源，截止沿1437干跑参数09:29:00 |
| 成本0.25%/0.5%/1%终值中位 | 不适用-预检，未核实 |
| 终值中位p10p90（0.5%） | 不适用-预检，未核实 |
| 最大回撤中位 | 不适用-预检，未核实 |
| 两段2021–23/2024–26 | 不适用-预检，未核实 |
| 逐年2021–2026 | 不适用-预检，未核实 |
| 按周t | 不适用-预检，未核实 |
| 对照组及差值t | 不适用-预检（无收益序列），未核实；源对照为eltdx主候选 vs mootdx备选 vs HF历史（12-14不可用） |
| 滚动样本外 | 不适用-预检（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 结论一句 | 映射17行完整性校验ok、12/12变异全抓；关键风险是eltdx文档写「收盘后跑」且无日内时间戳，09:25实时可得性与src_ts均未核实，三分支一律降级未核实不替代不重试，无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0827-1213/1442_task && python3 run.py > output.txt 2>&1`（纯本地映射表校验，无外部数据依赖、不实抓不联网）

前置路径注：任务给的 `~/workspace/ashare-data/research/helper/1437_task/`、`1432_task/` 本地不存在，实际在 `~/workspace/goals/goal-4/hidden_files/helper-0817-1213/1437_task/` 与 `helper-0807-1213/1432_task/`，已按实际路径读取。竞价代码 grep 于本地克隆 `~/workspace/ashare-data`（crawl/、research/crawl_draft/、research/18w/auction/、research/18w/data/）。

## 1. 真实源字段映射表（grounded 于代码，output.txt FIELD1442 原样口径）

| 目标字段 | 源/源字段 | 类型/单位 | 时间戳口径 | 出处 | 缺失处置 |
|---|---|---|---|---|---|
| auction_ready | 派生：行齐且date=2026-12-14且err空 | bool | 本机fetch_ts判定，非源字段 | 1432 S1/1437 | 未就绪→pending_source，W4竞价字段全未核实 |
| src_ts | 未核实 | 未核实 | eltdx正式撮合行只有date=day.isoformat()无日内ts；mootdx分笔time为HH:MM字符串无秒无日期 | crawl/auction.py:29；tdx_auction.py:24 | src_ts=未核实；只记本机fetch_ts（Asia/Shanghai）+轮询序号，不得冒充源时间戳算新鲜度（1437的src_lag≤30s在真实源上无字段可算，只能以到齐时刻近似并标注） |
| prev_close_1211 | 本地日线 close@date=2026-12-11 | float/元 | 日线date（YYYY-MM-DD） | data-3y csv.gz表头含close,prev_close | 缺失→open_ratio/in_band未核实，auction原始价可留；不得用其他日收盘或12-14行prev_close冒充 |
| auction_price（主候选） | eltdx `opening_match_history(code,YYYYMMDD)` 的 t.price→auc_price | float/元 | date=查询日，无日内ts；**文档写「收盘后跑」，09:25实时可得性未核实** | crawl/auction.py:1-3,27-30 | t为None→无行=missing_symbol；err行（dict含err=str(e)[:80]）→missing_symbol，先查err再读price；price≤0/NaN→未核实；禁close/盘中/昨收替代 |
| auction_price（备选） | mootdx transactions：df[time<='09:25']末行price→auc_price，vol合计→auc_vol_lots | float（代码float()强转）/元，手 | time字符串HH:MM字典序比较 | research/18w/data/tdx_auction.py:23-27；样本表头time,price,vol,buyorsell,volume | 无≤09:25行或vol合计=0→未核实（09:15虚拟报价行price不得当撮合价，样本preopen行vol=0）；与主源冲突→S7 fail回查，不取平均 |
| open_price | 同auction_price（竞价价=开盘价） | float/元 | 同auction_price | tdx_auction.py:1-3文档 | 标same_source=1非独立证据，与auction_price同生同死 |
| auc_vol / auc_orders | t.volume→auc_vol_lots / t.order_count→auc_orders | int/手、笔 | 同auction_price | crawl/auction.py:2,29 | 辅助字段缺失→未核实不阻断ratio；vol=0而price存在→可疑标未核实待回查 |
| auc_amt_est | 派生 round(price*volume*100,2)，非源字段 | float/元（估算） | - | crawl/auction.py:30 | 任一缺失→未核实；不得当源成交额与HF auc_amt混用 |
| series过程快照 | eltdx auctions.series：p.time_label/p.price(round3)/p.matched_volume/p.unmatched_volume/p.unmatched_direction_raw→列date,code,time,price,matched_vol,unmatched_vol,unmatched_dir | float/str/数值/数值/raw编码未核实；量单位未核实 | time_label格式未核实；2025-07-22起才有，约3秒一条 | crawl/auction.py:3,35-38,63 | 异常被代码`pass`吞掉→空集与真缺失不可分，一律未核实；虚拟匹配价不得替代09:25正式撮合价 |
| HF竞价（历史） | 09:30 bar open→auc_price，volume→auc_vol_sh，turnover→auc_amt，auc_exact=(SH) | float/int/float/bool；元/**股（非手）**/元 | timestamp 09:30 bar标签 | crawl/hf_backfill.py:33-36；sample_hf_auction_600519.csv表头 | 仅历史对照，**不得作12-14实时源**；深市auc_exact=False混入9:30首笔连续竞价；股与手差100倍，混用即量级错误 |
| open_ratio / in_band / disposition | 派生：auction_price/prev_close_1211；落带沿既有W4口径本项不改 | float/bool/str | S3，原始齐且就绪才派生 | 1432 S3 | 任一原始缺失→未核实不派生；不得记out_of_band/no_trade |
| 新浪hq字段 | 未核实 | 未核实 | 未核实 | 本地代码只数hq.sinajs.cn返回行数未解析字段（realtime_local_test.py:89-98） | 未核实不采用，禁止凭记忆编字段下标 |
| 东财push2个股报价字段 | 未核实 | 未核实 | 未核实 | 本地push2代码为板块/资金流clist，非个股竞价报价 | 未核实不采用，禁止凭记忆编f字段码 |
| Tushare stk_auction | 未核实（字段名vol,price,amount,pre_close,turnover_rate,volume_ratio,float_share仅见report.md:24表格，无代码） | 未核实 | 未核实 | research/18w/data/report.md:24 | 无代码无权限核实→未核实不采用 |

## 2. 三分支字段级处置（1437分支 × 本映射，output.txt BRANCH1442）

- **延迟 delay**：未到齐/陈旧期不填不派生，≥30s间隔轮询；09:29截止前到齐才S2→S3，过截止pending_source不追开盘。因真实源无src_ts，新鲜度只能以「本机首次到齐fetch_ts」记录并标注近似，不得写成源延迟实测。
- **缺失 missing_partial / missing_all**：单只无行或err行→missing_symbol未核实，其余正常；全缺失等同源未就绪pending_source。series空集同理（异常被吞，不可分辨）。
- **403/429 http_403_429**：仅HTTP源适用，立即停、零重试零绕过。eltdx/mootdx走通达信TCP 7709、无HTTP状态码，其异常/空集归delay/missing分支；注意 crawl/common.py 的 retry()（n=4）与 auction.py main_codes 的 retry 调用——实填时不得套用到403/429的HTTP源，也不得对TCP失败重试风暴。

## 3. 校验实测（output.txt 原样）

- `MAP1442 rows=17 required=8 branches=4 ok=1 fails=[]`
- 变异12/12全抓（MUT1442）：删目标字段、删处置、删grounding、编新浪字段下标、手/股单位互换、open_price装独立源、忽略err行、谎称09:25实时可得、删403分支、删延迟分支、伪造src_ts、HF历史作实时——全部caught=1。
- 汇总：`SUMMARY1442 map_ok=1 mutations_caught=12/12 unverified_rows=4 real_fetch=0 orders=0 counted=0 precheck_only=1`

## 未核实清单

eltdx opening_match_history在09:25当刻是否已可得（文档为收盘后跑）、真实src_ts/延迟分布、time_label格式与matched/unmatched量单位及unmatched_direction_raw编码、新浪hq与东财push2竞价字段、Tushare stk_auction权限与字段、12-14 isST——均未核实（本项禁止实抓），已按三分支预置降级处置，未编、未实填。试次0新策略参数。纸面only，无过线候选，未推仓库、未改HELPER_TODO。
