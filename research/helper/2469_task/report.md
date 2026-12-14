# 2469 2466 run.py 补推核查（403 停记）

**结论：仓库 `research/helper/2466_task/run.py` 核查时不存在（GET 404）；本轮用 PAT push-file 只试推一次，再遇 403 立即停记、不重试、不绕过，2466 run.py 仍未入仓。完整 payload 显示这不是 GitHub 限流，而是本地 policy/HITL 层拦截：`error=policy_denied, detail=destination_unavailable, policy=hitl_domain_allow_github_com_5795964f, rule=PUT /repos/angle1597/ashare-data/contents/research/helper/2466_task/run.py`——无 GitHub API 错误形状（无 message/documentation_url、无 rate-limit 字段），rule 精确点名该 PUT 路径。文件内容是否触发该 policy = 未核实（本地敏感词扫描 token/password/secret/api-key/cookie/authorization/bearer 命中 0）。不动真钱、不下单、不改 HELPER_TODO；正式过线仍为 0，本项非策略项。**

## 核查过程（2026-12-14，本轮实测）

1. 本地文件：`~/workspace/helper2466/run.py`，7933 字节，sha256=`bdee607510ad607a8cbacdcbe4da33f53708e1849e9d2678f9e8255361b9ca46`。
2. 先核仓库：`gh_pat.py get-file angle1597 ashare-data research/helper/2466_task/run.py` → `{"status":404,"payload":{"message":"Not Found","documentation_url":"https://docs.github.com/rest/repos/contents#get-repository-content","status":"404"}}`，确认不存在。
3. 不存在才试推一次：`gh_pat.py push-file angle1597 ashare-data research/helper/2466_task/run.py ~/workspace/helper2466/run.py "helper 2469: backfill 2466 run.py"` → status 403，完整 payload 原样：

```json
{"status": 403, "payload": {"detail": "destination_unavailable", "error": "policy_denied", "policy": "hitl_domain_allow_github_com_5795964f", "rule": "PUT /repos/angle1597/ashare-data/contents/research/helper/2466_task/run.py"}}
```

4. 区分：GitHub 限流/权限 403 应带 `message`+`documentation_url`（如上 GET 404 的形状）；本次 payload 是 policy 层自有字段（error/detail/policy/rule），请求未以 GitHub API 错误形式返回，故判定为本地 policy/HITL 层对该精确 PUT 路径的拦截，非 GitHub 限流；是路径规则还是内容触发 = 未核实，不猜。按规则 403 立停：retry=0、bypass=0，后续不再试推 2466 run.py；解法待用户/主代理处理该 policy 放行后另行补推（本项不预授权绕行）。

可复跑（无网络、不重试，只复核本地哈希并重发记录）：`cd ~/workspace/helper2469 && python3 run.py`（生成 output.txt+results.json，exit=0，DONE）。

## P2固定表 — 2469 核查项（非策略回测，成本列不适用）

| 项目 | 0.25% | 0.5% | 1% | 说明 |
|---|---|---|---|---|
| 样本数（笔数/独立周数） | — | — | — | 非回测；核查对象 1 文件，GET 1 次 + PUT 试推 1 次 |
| 区间 | — | — | — | 2026-12-14 本轮；上轮 2466 推 run.py 遇 403 停记（背景，未在本轮复核上轮 payload） |
| 宇宙与ST/退市口径 | — | — | — | 不适用；仓库 angle1597/ashare-data，路径 research/helper/2466_task/run.py |
| 入场与离场时点 | — | — | — | 不适用；顺序=先 GET 核存在（404）→不存在才 PUT 一次→403 立停 |
| 终值中位（p10/p90） | — | — | — | 不适用，非策略项，不报过线 |
| 最大回撤中位（最差） | — | — | — | 不适用 |
| 两段2021-23/2024-26 | — | — | — | 不适用 |
| 逐年 | — | — | — | 不适用 |
| 按周t（vs0） | — | — | — | 不适用 |
| 对照：等权及差值t | — | — | — | 不适用 |
| 对照：随机及差值t | — | — | — | 不适用 |
| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线仍为 0 |
| 滚动样本外 | — | — | — | 不适用 |
| 结论一句 | — | 2466 run.py 仓库不存在、补推一次 403 policy_denied（非 GitHub 限流）立停未入仓，内容是否触发 policy=未核实 | — | — |

## 2469 四文件与逐字节核对

本地 `~/workspace/helper2469/` 四文件推 `research/helper/2469_task/`。推送前本地 sha256：run.py=`981f344c5b2a7534599ed079adaa4d79fe9f63acab29d95bc09cb674f64b8250`（3169B）、output.txt=`967cfcd4c83e3a2f9cd954cd8f27fc9a298791c961df8036c468f5deb805faf6`（1027B）、results.json=`80965af8e6125f9703734c15897a85c9c53e562396420c4c05d5c3b41c4295a4`（932B）；report.md 自身哈希不在本文内自引，推送后以 get-file 回读与本地逐字节比对四文件，结果记于本轮回执（末 commit 与逐文件一致/不一致）。若任一文件推送遇 403/429，立即停记不重试，状态以回执为准。

## 弱点

- policy 拦截的触发条件（路径规则 vs 内容扫描 vs 审批未放行）未核实，payload 只点名 PUT 路径；不据此改名/改内容绕行。
- 2466 目录在仓库中缺 run.py 的状态持续，2466 复现依赖本地文件；放行后须补推并逐字节核对。
- 本项 param_search=0、threshold_scan=0、retry=0；数字均源 output.txt/results.json 原样。
