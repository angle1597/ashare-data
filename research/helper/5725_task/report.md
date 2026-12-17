# 5725 腾讯fetch适配层最小设计副本干跑：接口/非403-429处置/留痕定版（副本层），真抓仍 NO-GO

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 设计干跑，无真抓样本：mock 集成 5 只（sh600000..sh600004）×3 场景（正向/403 熔断续跑/500 停跑续跑）+ 单元正负对照；纸面 62/548/632 各 0/30 不变 |
| 区间 | 本项不联网（socket 封禁）；期望日期 mock 假设 2026-12-09/10/11/14/15/16 共 6 日（未核实为真实缺口对齐口径）；5715 组装版实代码 import 集成 |
| 宇宙与 ST/退市口径 | symbol 严格 `^(sh\|sz)\d{6}$`，bj/坏格式 0 请求停跑；PIT isST 缺口与 HOLD 不变，不回填不解冻 |
| 入场与离场时点 | n/a（设计干跑，无入账） |
| 成本 0.25%/0.5%/1% | n/a（0 笔入账） |
| 终值中位 p10 p90 | n/a/未核实（0 笔） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a/未核实（不跑回测） |
| 逐年 | n/a/未核实 |
| 按周等权 t | n/a/未核实 |
| 对照组及差值 t | n/a；对照为 mock 正负对照机检 41/41：正向 200 校验+留痕、403/429 透传熔断、集成续跑恰成功 1 次；负向构造缺件/301/400/404/408/500/502/超时/断连/异常/坏 symbol/空/畸形/超大/schema 漂移（日期/字段/字符串/bool/负数/NaN/全空）/留痕 sink 失败均 fail-closed 且每只恰 1 次请求不重试 |
| 滚动样本外 | 未核实（HOLD 0/30 未解除） |
| 结论一句 | **5720 两 blocker 在副本设计层闭合、真抓仍 NO-GO**：适配层契约使 5715 `run_merged` 零改动兼容、非 403/429 一律先留痕抛 `FetchHalt` 整跑停（不再靠 assert 崩溃）、每次尝试恰一条无 body/headers/令牌的 `fetch_trace`，mock 干跑 41/41；但真实 transport/parser/端点形态全未核实，未真抓验证前不得开抓，formal_pass=0 |

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0837/5725_task && python3 run.py > output.txt`（exit=0、41/41 PASS、复跑 diff 逐字一致；依赖同目录 `../5715_task/run.py` 实代码 import）。

formal_pass=0（设计干跑项，不涉及过线候选，不跑五线/分半；只写本地 5725_task 三文件，不推仓库、不改 HELPER_TODO/DAILY、不动真钱/不下单）。

## 适配层接口（最小设计，副本）

```python
@dataclass RawResponse: status:int; body:bytes=b""; headers:dict={}; elapsed_s:float=0.0
# transport: Callable[[symbol, timeout_s], RawResponse]，可抛 TimeoutError/ConnectionError/OSError
#            生产 transport 本副本不实现；注入 mock 才可跑（无默认真抓路径）

class FetchHalt(Exception): kind; symbol; status; disposition="halt_no_retry_in_run"

class TencentFetchAdapter:  # VERSION="5725-copy-1"
    def __init__(transport, expected_dates, trace_sink, wall_fn, timeout_s, endpoint_id="tencent-unverified")
    def fetch(run_id, symbol) -> (200, payload) | (403|429, None)   # 或 raise FetchHalt
```

- 构造 fail-closed：无 transport / expected_dates 空·重复·乱序·格式坏 / 无 trace_sink / timeout 非 (0,60] 显式值 → `ValueError`，0 请求。期望日期由调用方绑定传入（与 run_start 选样绑定同理，trace 记其 sha256），适配层不自猜缺口日期。
- 三出口契约（与 5715 零改动兼容的关键）：只回 `(200, 已校验payload)` 或 `(403|429, None)` 交 5715 写 `circuit_open`；其余一切抛 `FetchHalt`。故 5715 的 `assert status==200` 永不被非 200 触发——5720 指出的「assert 崩溃、无熔断留痕」在适配层闭合，不改 5715。
- payload 校验（mock 形状假设，真实形态未核实）：JSON list、每行键恰 `{date,amount,turnover}`、日期序列恰等于 expected_dates、amount/turnover 为有限非负数值或 `None`（拒字符串/bool/负数/NaN）、两者各至少 1 个非空（全空疑字段错位）；部分空接受且计数留痕（停牌日假设，未核实）。不做任何单位换算（amount 元/万元、turnover %/小数未核实）。
- 每次 fetch 恰调用 transport 一次，无重试循环；串行/批50/令牌桶/冷却仍归 5715，适配层不自加并发与节拍。

## 非 403/429 处置表（定版：先留痕、整跑停、不重试、不跳过）

| 情形 | kind | 处置 | 理由 |
|---|---|---|---|
| 200 且校验过 | — | 回 `(200,payload)`，5715 落 payload+success | 唯一成功出口 |
| 403 / 429 | `http_403/429`（trace outcome=circuit） | 回 `(status,None)`，5715 全局熔断+冷却120s | 沿用 5715 定版；Retry-After 整数秒只留痕，**不缩短**冷却（>120s 时人工延长，自动延长未设计） |
| 404 / 400 / 其余 4xx | `http_<status>` | `FetchHalt` 整跑停 | 跳过会掩盖选样/端点系统性错误；退市/错码须人工核后改选样重绑 run_start |
| 301/302 等 3xx | `http_<status>` | `FetchHalt` 整跑停 | 重定向=端点变更/登录墙嫌疑，不自动跟随 |
| 408 / 5xx | `http_<status>` | `FetchHalt` 整跑停，本 run 不重试 | 限流阈值未核实下自动重试有放大封禁风险；人工复核后新 run 续跑重试该只（集成机检：500 后续跑完成、success 恰 1 次/只） |
| 超时 / 断连 / OSError | `timeout` / `transport` | `FetchHalt` 整跑停 | 同上；详情只记异常类名 |
| 其他异常 | `transport_unexpected` | `FetchHalt` 整跑停 | 异常消息可能带 URL/令牌，不入 trace |
| 200 空 body / 畸形 / 超 1MB | `empty_body` / `malformed` / `oversize` | `FetchHalt` 整跑停 | 疑登录页/风控页/形态变更，不入 success |
| 200 schema 漂移（日期不符/多缺字段/类型坏/全空） | `schema_dates/fields/value/all_empty` | `FetchHalt` 整跑停 | 字段映射未核实，漂移必须人工对齐后改版适配层，不静默容忍 |
| 坏 symbol | `bad_symbol` | 0 请求留痕后停 | 选样污染在请求前拦截 |
| trace sink 写失败 | `trace_sink` | 不回 payload、整跑停 | 无留痕不成功；生产 sink 须 append+fsync（本副本 mock list，未核实断电语义） |

停跑后状态：故障只不入 done、无 circuit（非 403/429 不冒充熔断）、锁由 `run_merged` finally 释放（集成机检续跑可入）、已完成只续跑跳过前仍由 5715 verify payload。

## 留痕字段（每次尝试恰一条 `fetch_trace`，先于返回/抛出落 sink）

`event=fetch_trace, adapter_version, endpoint_id, run, symbol, attempt, wall, timeout_s, outcome(success|circuit|halt), disposition, http_status, elapsed_s, body_bytes, body_sha256, rows, amount_nonempty, turnover_nonempty, retry_after_s, error_kind, error_detail(≤80字, 仅类名/kind), expected_dates_sha256`

- 刻意不含：body 本体、headers、URL、查询参数、令牌（机检植入 `X-Secret: tok123` 与异常消息内 token 均未入 trace）。
- 与 5715 manifest 分工：manifest 记 run_start/success/circuit（状态重建），fetch_trace 记每次尝试全貌（含失败）；生产落盘位置（独立 `fetch_trace.jsonl` append+fsync）为设计建议，本副本只验字段与恰一条语义，未落真实检查点目录。
- attempt 为适配层实例内计数；跨进程尝试总数须由 trace 文件重建（未设计计数器持久化，靠 trace 行数，续跑新实例 attempt 从 1 起——读 trace 时以 run+symbol 分组，勿单看 attempt）。

## 开抓判定更新：仍 NO-GO（blocker 从「无设计」变为「真实形态未验」）

5720 GO 门五项中「真抓适配层」「非403/429处置」两项本项在**副本设计层**闭合（41/41）；但真实 transport（端点/参数/请求头/编码）、真实 parser（返回结构/字段名/单位/分页/复权口径）、真实 403/429 与 Retry-After 形态、限流阈值、timeout 取值（干跑用 10s 占位）**全部未核实**，mock 形状不得当真实形状开抓。条件 GO 路径不变且须另行放行：真实端点离线 fixture 对齐 parser + 本适配层契约复验全过后，仅首批50、串行、批50、冷却120s、403/429 全局熔断；全量/回填仍不在放行内。本项不执行真抓。

## 未核实 / 边界

- 真实腾讯端点/参数/编码（UTF-8/GBK/JSONP 包装）、返回行结构、amount/turnover 字段来源与单位、缺口 6 日对齐方式、停牌日空值语义、限流/封禁阈值、403/429 真实形态、Retry-After 形态（HTTP-date 未解析）、冷却 120s 是否足够、timeout 合理值、trace sink 生产 fsync 断电语义、kill-switch（5720 残项，本项未含）——均未核实。
- 本项只副本设计干跑：未真抓、未全量、未回填、未解冻、未合入源、未推仓库、未改 HELPER_TODO；62/548/632 纸面 HOLD 0/30 维持。设计闭合不构成真抓放行。
