# 2572 09:32记录格式dry-run（schema校验器+1只真实入场回填样例，只dry-run不改cron）

## P2固定表

| 项目 | 内容 |
|---|---|
| 样本数 | 真实入场样例1只（20261211-1-002197）+空仓护栏日样例1行；校验测试12项 |
| 区间 | 样例信号2026-12-11、空仓样例2026-12-14；记录价日期2026-12-08 |
| 宇宙/ST/退市 | 不适用（记录格式dry-run，非回测）；未核实 |
| 入场/离场 | 002197记录价11.36@2026-12-08、开盘10.60、偏差-6.69%、陈旧2交易日、价带10.31–12.44、离场规则回撤3%/最长10交易日；fill_*/exit_*未核实（null+unverified_fields共10项），status=unverified |
| 成本三列（0.1%/0.5%/1%） | 不适用（非回测，未计成本） |
| 终值中位 | 不适用 |
| 最大回撤 | 不适用 |
| 两段（奇偶分半） | 不适用（n=1，不分半、不外推） |
| 逐年 | 不适用 |
| 周收益t | 不适用 |
| 对照 | 2567字段表为schema依据；空仓日行验分母完整（交易日无行被拦截） |
| 滚动样本外 | 不适用；只dry-run，未改cron、未下单 |
| 结论一句 | 按2567字段表建的校验器12/12测试通过（合法样例放行、缺字段/坏枚举/重复id/日期乱序/股数非100/敏感邮箱/交易日无行全拦截），总账ledger.csv生成2行31列，正式过线仍0 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1327/2572_topic && python3 run.py`（写output.txt+results.json+样例json+ledger.csv，exit0；数字只从output.txt复制）

## 交付与校验范围

- `run.py`：`validate_daily()`按2567顶层/funnel/signals字段表校验——必填键、signal_type/status/exit_reason枚举、signal_id格式`YYYYMMDD-seq-code`与唯一性、入场/强制票条件必填、价带与not_in_band一致性、日期单调（record_price_date≤data_through≤entry≤exit）、fill_shares为100整数倍、ret_gross复算、null字段必须逐项列入unverified_fields且已填字段不得仍列未核实、funnel null须有funnel_gap、敏感邮箱/令牌样式扫描命中拒绝、交易日必须≥1行（空仓也落行保分母）。
- `sample_2026-12-11.json`：已有1只真实入场回填样例，只用代码/日期/价格/排名/价带/离场规则等信号字段（2567/2543锚点+日志信号字段），未抄邮箱/持仓等敏感信息；成交与离场无据，fill_price/fill_shares/fill_amount/slippage_bps/planned_exit_date/exit_date_actual/exit_price_actual/cost_assumed_pct/ret_gross_pct/ret_net_pct共10项null+unverified_fields，记录价不冒充成交价；rules_version_id与funnel计数源日志未结构化，null+未核实标记，不填0冒充。
- `sample_empty_2026-12-14.json`：≥80%护栏纸面空仓日分母行样例（2567锚点），code=null、status=empty。
- `ledger.csv`：由两份每日样例生成的总账，一行一信号，2行31列（date+30信号字段），可重建。
- 测试结果（output.txt原样要点）：sample/empty合法放行；missing_signal_id、null_record_price、missing_funnel_key、bad_status_enum、duplicate_signal_id、date_order、fill_shares_not_100、null_unverified_mismatch、sensitive_email、trading_day_no_rows共10项拦截均PASS；合计12/12。

## 边界

只dry-run：未改任何cron、未改选股/护栏/离场规则、未动真钱未下单；正式落盘（09:32任务顺带写或独立补写）仍待批准。正式过线0；n=1不外推、不判五线。未核实不编。
