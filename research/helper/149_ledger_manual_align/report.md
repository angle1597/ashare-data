# 第149项：纸面台账(127) 与首日手册(139) 字段对齐核对

- 日期：2026-12-11。来源：PAT `get-file`（均 status 200）`research/helper/127_paper_ledger/report.md`、`ledger_template.csv`（20 列空台账）、`validate.py`，及 `research/helper/139_paper_day1_manual/report.md`（09:20 候选→09:25 竞价→09:26 带判定→15:30 回填；63/64/120 三记录器；三硬缺口）。
- 性质：**非回测**，固定表字段核对，样本分割/成本敏感性等回测口径不适用；不改冻结阈值、不改已有文件，只标缺字段。记录器 JSON 实际字段未拉，未核实。

## 结论一句

台账 20 列中对齐 7、部分 9、手册无对应 4；手册另有 13 项字段台账无列承接、2 项仅部分承接——首日能记账，但竞价带判定与单笔净收益凭台账本身不可复算，须靠记录器 JSON 补齐（其字段未核实）。

## 正向映射（台账列 → 手册步骤/记录器，脚本输出原样）

见 `output.txt` 全表。要点：

- **对齐 7**：discrimination_id、candidate_count、gate_state、signal_code、rp60、auction_snapshot_0925、cost_assumption。
- **部分 9**：date（无 signal_date/exit_date 分列）、fill_status（手册无 filled/unfilled/no_signal 枚举）、fill_price（未明示取竞价价还是开盘价）、**open_ratio（口径错位：台账定义=开盘价/前收，手册 09:26 判定=竞价价/昨收且禁开盘价冒充竞价价，同列异义）**、notional_cny（09:25 采集未述按 5 万/20 万档记录）、slippage_bps（无公式/参照价）、net_return_after_0p5pct（无 exit_date/exit_price 不可复算）、max_drawdown（冷门累计回撤与 94 汇总口径是否同列未述）、notes（失败记录结构字段只能挤自由文本）。
- **手册无对应 4**：rule_version（手册无版本标识字段）、pledge_ratio_total 与 terminal_value（94 首日不接入，设计如此）、weekly_t（到期才判，首日无计算步骤）。

## 反向缺口（手册有、台账无列，共 13 项 + 部分 2 项）

signal_date（主键一半）、入选依据、昨收 prev_close、竞价涨幅、快照时点、数据来源/工作流口径、开盘代理标注、覆盖率（应覆盖/实覆盖/缺失清单）、运行日志（输入路径/行数/报错数）、记录器 id（63/64/120）、exit_date/exit_price、在持到期日、累计胜率；部分承接：失败记录结构字段、09:26 判定结果枚举。

后果：① 无昨收+快照时点+数据来源，auction_snapshot_0925 与 open_ratio 无法复算 96–97% 带判定，139 三硬缺口（真实竞价/日线/两工作流口径）在台账无标记位；② 无 exit 字段，92 满 50 笔净均值与 99 累计净收益只能信记录器汇总，台账不可审计；③ 无运行日志/覆盖率列，「候选 0 只」与「没跑」在台账不可区分（139 明示须区分）。

## 建议（只建议，不改冻结表；改表须另开项预注册）

1. 首日先在 notes 固定格式补：`signal_date=; prev_close=; snapshot_time=; source=; proxy=0/1; exit_date=; exit_price=`，判定口径写明 open_ratio 分子是竞价价还是开盘价。
2. 记录器 JSON 作为审计底稿与台账同存，主键代码+信号日与台账 date+signal_code 对照；JSON 字段清单未核实，建议首日前拉 63/64/120 实际输出核对。
3. 94/weekly_t 等到期列首日留空属正常，不填 0 冒充。

## 复跑

```bash
python3 align_check.py   # 输出见 output.txt；断言台账恰 20 列且映射全覆盖
```

数字均原样复制自脚本输出：对齐 7 / 部分 9 / 手册无对应 4；台账无列 13 项、部分承接 2 项。无过线候选（本项为字段核对，不产生候选）。
