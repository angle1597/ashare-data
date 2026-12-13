# 2140 记录器实抓验收清单定版：09:25竞价+09:31首分钟（2026-12-14开盘前，只清单不真抓取）

## P2固定表（口径：按2122/2127/2115/2134定版验收字段/失败处置/回退，干跑模拟三种失败；不真抓取、不装工作流、不联网、不下单；核对不了标未核实）

| 格 | 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周t | 对照组差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 本项验收清单干跑 | 真实纸面样本0笔；构造干跑：基线1腿+失败一2例+失败二4例+失败三5例 | 构造leg_date未设（模拟）；前置样本锚2021-01-04（2122） | 不适用（验收清单，无回测无选股）；记录器不做ST/退市过滤，沿2115 | 验收时点：09:25竞价价、09:31首分钟价（bar_close end/last_trade） | 不适用（无回测、无成交） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无对照组） | 不适用（构造干跑非样本外） | 清单定版+三种失败干跑checks 15/15；实时可达性/实抓仍未核实，只记录不判定、不报过线 |

可复跑命令：`cd research/helper/2140_任务 && python3 run.py > output.txt 2>&1`（纯标准库，构造干跑；不联网、不抓取）

机检结果（output.txt原样）：`SUMMARY checks=15 pass=15 fail=0`；`VERDICT checklist_finalized dry_run_3_failures_simulated no_fetch live_reachability_unverified record_only`。

## 开盘前验收清单（定版）

### 事前（开盘前核完才许实抓）
- [ ] 源标识已声明（`auction_source`/`first_min_source`含源+定义+`bar_label`）；HF源`bar_label=end`（2122实测：end标记连续bar+09:30特殊竞价bar），`start`硬拒、即使`bar_label_verified=true`仍拒（2127）。
- [ ] 非HF源若用`start`，须已有该源真实样本按2122方法（时间戳集合+竞价bar身份）核对并显式`bar_label_verified=true`；新浪/东财/baostock/Tushare标记方式未核实（2122），不得套用HF结论。未知源默认`end`须警告并在`first_min_source`留痕`source_label_unverified`（2127）。
- [ ] 20字段表头原样（2115）：`trade_id,leg_id,strategy_id,signal_date,leg_date,side,code,signal_price,auction_price,auction_source,first_min_price,first_min_source,close_price,price_source,dev_auction_signal_pct,dev_close_first_pct,slippage_pct,valid_flag,missing_reason,notes`；`code`6位、`side` buy/sell、`leg_id`防重，不合格抛错不记录。
- [ ] 首分钟定义二选一并逐腿标注、不混用：`bar_close`=09:31 bar收盘（end）；`last_trade`=09:30:00≤t<09:31:00最后一笔（TDX分笔无秒、精确验证未核实，2122）。深市09:30 bar量混入首笔连续成交、不可当纯竞价量（2122）。
- [ ] 采集时刻留痕：记录实际抓取时刻（清单字段`capture_ts_auction`，落`notes`或采集日志）；迟抓/补抓须标明，不得冒充09:25实时快照（实抓未核实，2134）。

### 09:25竞价验收
- [ ] `auction_price`有限且>0、`auction_source`非空、抓取时刻已记；三者缺一该腿不验收为有效腿。
- [ ] `signal_price`（前收）可缺：只使`dev_auction_signal_pct`留空+notes，不使滑点腿失效（2115）。

### 09:31首分钟验收
- [ ] `first_min_price`有限且>0，取数与声明定义一致（end取09:31 bar、不误取09:30竞价bar；误取会把滑点压到约0，2122/2127）。
- [ ] `close_price/price_source`收盘后补，可缺（只`dev_close_first_pct`留空，2115）。
- [ ] 滑点买`(first_min-auction)/auction*100`、卖反向，带符号不截断（2115）；汇总只记录不判定，W4判死线未核实（2115/2134）。

## 三种失败处置（干跑已模拟，output.txt原样）
1. **09:25竞价源失败（403/429或竞价价缺失）**：403/429立停该源当日采集并记录，不绕过、不重试风暴、不换源冒充同源；本腿`valid_flag=0, missing_reason=missing_auction, slippage_pct`留空；不用日线open/close冒充竞价价。换源回退前，新源须先按2122核`bar_label`。
2. **09:31首分钟缺失/口径误标**：无09:31 bar记`missing_first_min`，不拿09:30竞价bar/相邻分钟冒充；HF`start`（含直给价格自述HF+start绕闸）抛`ValueError`、CLI exit2零落盘，不降级为缺失、不静默改end（2127）；非HF`start`未verified同样拒绝；未知源`end`允许但警告留痕。
3. **封板/停牌/未执行/异常价**：`status`显式传入优先，优先级`sealed_limit/suspended/not_executed > missing_auction > missing_first_min > anomaly_price`（任一价≤0/非有限，2115）；一律`valid_flag=0`、滑点留空、不插补，异常原始值留供审计。

## 回退口径（统一）
- 任一失败只记缺失腿+原因，不插补、不冒充、只记录不判定；有效腿才入滑点汇总。
- HF历史回补：本地样本止于2026-08-07 10:21，其后覆盖未核实（2122），不得默认HF已更新；2026-08-07后须另找已核实来源。
- 实抓验收通过前（2134：记录器实时可达性未核实），纸面腿只记构造/缺失状态，不宣称数据源就绪。

## 缺口（未核实，不编）
- 实时可达性（HF/TDX 7709/新浪/东财分钟接口）、2026-08-07后HF覆盖、TDX秒级`last_trade`、其他源bar标记、W4判死线：沿2115/2122/2134全部未核实，本项只清单不真抓取，未新增核实。
- `capture_ts_auction`为本清单新增留痕要求，尚未落入2115/2127记录器字段（20字段未改）；落法（notes vs 新字段）未核实/待后续编号定版。

## 结论
09:25+09:31实抓验收字段、三种失败处置与回退口径已定版并干跑通过（15/15）；只清单不真抓取，实时可达性仍未核实，不宣称就绪、不报过线。
