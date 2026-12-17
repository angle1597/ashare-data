# 5740 腾讯双端点 max_requests 裁决设计实证：物理 HTTP 计数为准，探活改 1 只/1 逻辑/2 物理，只设计不真抓

| 项 | 内容 |
|---|---|
| 结论一句 | 5735 单只 2 次 HTTP 与 5730 max_requests=1 的冲突裁决为**物理 HTTP 计数为准**：探活计划改 `max_symbols=1, max_logical_fetch=1, max_physical_requests=2`（weekTrends→kline 固定序）、令牌桶按物理请求计、任一端点 403/429 全局熔断且后续端点不发，副本 mock 干跑机检 23/23，探活/真抓仍 NO-GO，formal_pass=0 |
| 裁决 | 否决「逻辑请求计数」（会把真实源站负载少报一半）；否决现阶段「直调 kline 跳过 weekTrends」（params/`r` 值出处未核实，属 5730 A2 未补）；采纳「修订探活形状为 1 只 2 物理请求并重过形状校验」（5735 两条路之②） |
| 机检计数 | 23/23 PASS（旧计划拒 1 + 新计划正 1 + 计划负对照 9 + 成功/留痕 2 + 熔断/续跑 3 + 非 403/429 整停 2 + 超额负对照 1 + 令牌桶 2 + 续跑语义 2）；复跑 diff 逐字一致，socket 封禁全 mock |
| 未核实 | 腾讯官方限流阈值/服务条款、官方文档出处、直调 kline 的 params 构造与 `r` 值语义、冷却 120s 是否足够、403/429 与 Retry-After 真实形态、端点今日有效性——均未核实（本项不联网不真抓） |
| 真抓仍 NO-GO 与否 | 仍 NO-GO：本项只裁决计数口径，5730 段A 其余项（A2 请求构造、A3 头、A4 TLS、A5 超时、A8 trace 落盘、A9 kill-switch、A10 隔离目录、A11 日期、A12 选样、A13 时点）与 A14 人工放行未过前不得探活；62/548/632 纸面 HOLD 0/30 不变 |
| formal_pass | 0（设计裁决项，不涉及过线候选，不跑五线/分半；只新增 research/helper/5740_task/，不动真钱/不下单/不推秘密） |

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-loop/5740_task && python3 run.py > output.txt`（exit=0、23/23 PASS、复跑 diff 逐字一致；纯 mock，无外部依赖）。

## 冲突复述（以原文为准）

- 5735：akshare 1.20.76 `stock_zh_a_hist_tx` 内部先调 `get_tx_start_year`（weekTrends 端点）再调 kline 端点，**单只调用实为 2 次 HTTP**（5670 逐次记录双 host 各 10 次全 200）；5735 只摆证据不裁决，给两条路：①直调 kline 1 次（须另核 params 与 `r` 出处，属 A2）；②修订探活计划为 1 只 2 请求并重过形状校验。
- 5730：段A「全过才可申请单只探活（1 只、恰 1 请求）」，A6「恰 1 次请求…计数断言每 fetch 恰 1 次」（design，承 5725），单只探活计划形状含 `max_requests=1`，A14 放行范围=「1 只 1 请求」；计划负对照 18 类违规全拒绝。
- 5725：适配层每次 fetch 恰调用 transport 一次、无重试，三出口 `(200,payload)/(403|429,None)/FetchHalt`，每次尝试恰一条 `fetch_trace`；串行/批50/令牌桶/冷却归 5715。
- 5690：两批 20 只实跑每只 2 次 HTTP（40/40 次 200、403/429 零命中），定版批 50 只/并发 1/**令牌桶 1 次 5s 容量 1（按符号启动计）**/批间冷却 120s/403-429 全局熔断立停不重试；限流阈值未核实（零命中不证明安全速率）。

冲突本质：5730/5725 的「1 请求」是按**逻辑 fetch** 定义的形状，5735/5690 的实证形状是**每逻辑 fetch = 2 次物理 HTTP**。若不裁决，探活要么违规发第 2 次、要么为凑 1 次改走未核实的直调路径。

## 裁决方案（哪条改、改成什么）

原则：**计数口径跟源站实际承受的负载走，不跟本地抽象走。** 限流/封禁是源站按物理 HTTP 计的（阈值未核实），逻辑计数会系统性少报一半，探活预算、令牌桶、熔断判定全失真。

| # | 改动对象 | 原口径 | 裁决后 |
|---|---|---|---|
| 1 | 5730 探活计划字段 | `max_requests=1`（单字段，口径含糊） | 拆三字段：`max_symbols=1, max_logical_fetch=1, max_physical_requests=2` + `counting="physical_http"`；旧单字段计划校验直接拒（机检 old_plan_rejected_ambiguous） |
| 2 | 5730 A6 | 每 fetch 恰 1 次请求 | 每逻辑 fetch 恰 2 次物理请求、固定序 weekTrends→kline；第 3 次物理在**发送前**被预算守卫拦（机检 neg_third_physical_blocked_presend，transport 不被调用） |
| 3 | 5730 A14 放行范围 | 1 只 1 请求 | 1 只 / 1 逻辑 fetch / 2 物理请求，放行记录须写明三数；本裁决不构成放行 |
| 4 | 5725 适配层内部 | fetch 调 transport 一次 | fetch 内串行调 transport 两次（按 endpoint_id 区分），**外契约不变**：仍只回 `(200,payload)/(403|429,None)` 或抛 FetchHalt，5715 零改动兼容性不破 |
| 5 | 5725 fetch_trace | 每次尝试恰一条 | 每**物理**请求恰一条（探活成功=2 条），字段加 `endpoint_id`+`physical_seq`，仍无 body/URL/头/令牌（机检 trace_no_body_url_secret） |
| 6 | 5690 令牌桶 | 1 次/5s 容量 1，按符号启动计 | 同参数、改**按物理 HTTP 计**（每只扣 2 令牌，批 50 只=100 物理/100 令牌）；5690 串行约 24.00s/只下桶仍不绑定，改口径只更保守、不加速 |
| 7 | 熔断（5690/5725/5730） | 403/429 全局熔断 | 明确到端点级：**任一**端点 403/429 即全局熔断、后续端点不发、不重试不换端点；第一端点 403 时物理计数=1（机检 first_403_circuit_second_not_sent），第二端点 429 时部分成功不入 payload、不计 success（second_429_circuit_no_payload） |
| 8 | 非 403/429（5725） | FetchHalt 整停 | 不变并明确序贯语义：第一端点 500/超时等整停且第二端点不发（first_500_halt_second_not_sent）；第二端点畸形整停、物理=2（second_malformed_halt） |
| 9 | 续跑（5690/5725） | manifest 已 ok 只跳过 | 不变并明确部分成功语义：只过 weekTrends 的只**不在 done 集**，新 run 重做两端点且物理计数从新 run 预算重新扣（resume_partial_redo_counts_2）；熔断状态持久化时续跑 0 请求（resume_circuit_open_zero_requests）；探活本身无续跑——熔断/整停后须人工复核另行放行，不得在同一放行内补发 |

不变项：并发 1、retries=0、批 50、批间冷却 120s、kill-switch、隔离目录、收盘后探活、TLS 校验开、不跟重定向、头无令牌、timeout/body 上限、探活不计入 batch success、段间不自动放行。

## 否决方案与理由

- **逻辑计数（max_requests=1 按逻辑 fetch 解读）**：计划表面合规，但源站实际收到 2 倍请求；令牌桶按符号计同理少扣一半。5690 已明示限流阈值未核实、零命中不证明安全——在阈值未知时少报负载是最危险的方向。机检 neg_plan_logical_counting / neg_plan_bucket_per_symbol 均拒。
- **直调 kline 1 次（5735 路①）**：能保住 max_requests=1 字面，但 kline params 键 `_var/param/r` 的值语义与 `r` 硬编码出处未核实（5735 原文），跳过 start_year 后日期范围如何确定亦未核实；为凑计数去走未核实构造，风险高于如实报 2 次。留作 A2 补齐后的可选优化：若将来离线核实直调构造，可再裁决回 1 物理并重过校验，本项不预支。
- **两端点并发/预取 weekTrends 缓存跨只复用**：并发违 5690 定版；weekTrends 结果能否跨只复用未核实（是否含 symbol 相关量未知），不设计。

## 改后风险

- 探活真实负载从字面 1 次变 2 次：这是**如实化**而非新增负载——实证路径本来就发 2 次（5690 40/40、5670 20/20 均双端点）；但放行人须按 2 次知情批准，不能沿用旧「1 请求」放行措辞。
- 双 host 暴露面：任一 host 403/429 都熔断，探活失败概率面比单端点大；处置已定版为停+人工，不自动降级单端点。
- 部分成功浪费：第二端点失败时第一端点的请求已消耗且无 payload 可用，续跑重做再扣 2 物理——预算按 run 计、不跨 run 抵扣，防「补发」绕预算。
- 令牌桶改物理计后，若将来并发阶梯门放行，桶仍全局共用（5690 原定版），每 worker 一份桶属违规形状（校验 token_bucket_per 字段守此口径，机检覆盖）。
- 官方限流阈值未核实这一根本风险不变：2 物理/只、批 50=100 物理只是运营守卫值，不证明源站可承受。

## output 摘要

```
checks=23/23
adjudication=physical_http_counting max_symbols=1 max_logical_fetch=1 max_physical_requests=2 order=weekTrends>kline bucket=per_physical circuit=any_endpoint_403_429 retries=0
probe_still=NO-GO (段A其余项+A14人工放行未过,本项只裁决计数口径)
formal_pass=0
```

负对照覆盖：旧含糊字段、2 只、3 物理、1 物理（凑数）、重试、并发 2、端点逆序、逻辑计数、桶按符号、无放行——9/9 拒；超额第 3 次物理发送前拦、熔断后续跑 0 请求。

## 未核实 / 边界

- 腾讯官方文档出处、限流/封禁阈值、服务条款、直调 kline params 与 `r` 值语义、weekTrends 跨只复用性、冷却 120s 足够性、403/429 与 Retry-After 真实形态、端点今日有效性——均未核实。
- 本项只设计裁决+副本 mock 干跑：未真抓、未探活、未全量、未回填、未解冻、不改已有文件/HELPER_TODO（父级统一打勾）；62/548/632 纸面 HOLD 0/30 维持。裁决落地须由后续项改 5730 清单/5725 适配层副本并重过机检，本项不擅自改前置文件。
