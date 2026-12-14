# 2419 纸面日更源最小接通方案核查（2415 五缺口逐项找本地已有爬虫/脚本，2026-12-14）

**结论一句：最小接通主源本地已有——baostock `fetch_bs.py` 一源齐 amount/isST/官方 preclose/turn（包 0.9.4 已装、原始产出 `daily_bs.parquet` 已落盘到 2026-12-09：rows=3194、amount 非空 3192、isST 非空 3194、ST=141、preclose 非空 3194），只缺增量日更包装与对齐时保留 preclose/turn；竞价源脚本在但沙箱 TDX 7709 阻断零产出、费用费率无源须填表、复权因子可由 preclose 链推导待对账，故接通 baostock 增量+填费率表+竞价源沙箱外验证三件齐前仍不可计日。** 本项只核查本地、不联网（无单探针，network=0）、不改规则、不扫阈值（试验数=核查 1 份，参数搜索=0，回测=0）；纸面 only，不动真钱、不下单；只写本地，未推 GitHub，未改 HELPER_TODO。

**对 2415 的一处修正（证据在 output.txt）**：2415 查的是对齐后面板（到 12-08）与 data-3y csv（12-09~11 amount/isST 非空=0），未查原始 `18w-work/data/daily_bs.parquet`；该文件实际到 **2026-12-09** 且当日 amount/isST/preclose/turn 齐全（见下表）。即 12-09 一天的缺口本地原始数据里已有、只是没对齐进面板/csv；12-10/11/14 仍无。2415「五缺口本地一个都补不齐」对 12-10 起成立，对 12-09 不成立。

## 五缺口逐项（本地可产脚本 / 字段 / 最近产出 / 阻塞证据）

| 缺口 | 本地脚本与可产字段 | 最近产出证据 | 阻塞/未核实 |
|---|---|---|---|
| ① amount/isST 日更 | `ashare-data/fetch_bs.py`（3601 字节）：`FIELDS="date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg"`，baostock `query_history_k_data_plus(adjustflag="3")`；包 baostock-0.9.4 已装 `~/.local`（须 PYTHONPATH，root 默认不启用 user site） | `18w-work/data/daily_bs.parquet` 194,997,967 字节、6,648,798 行、3397 只、2018-01-02..**2026-12-09**；12-09 rows=3194、amount=3192、isST=3194、ST=141、turn=3192 | 脚本是全历史分片（START 默认 2018-01-01、逐股 query、shard+merge），**无增量日更入口**；宇宙口径差：fetch_bs 前缀 sh.60/sz.000/001/002/003 共 3397 只 ≠ v2 宇宙 3446 只，接通须映射并报缺失数；12-10 起未产，baostock 当日数据何时可得（收盘后时滞）未核实 |
| ② 官方 preclose | 同上 fetch_bs.py 的 `preclose` 字段，一源同产 | daily_bs 12-01..09 preclose 非空=3194/3194 每日；2026 年 preclose≠昨收（>0.005）2895/721,923、max_abs_diff=103.8100，证明是官方除权调整值非推导昨收 | 面板/csv 无此字段的直接原因：`18w-work/03_align_bs.py` 只取 `columns=['date','code','close','amount','isST']`，preclose/turn 对齐时被丢弃；接通须改对齐保留两列（改脚本不在本项授权内，只指明） |
| ③ 盘口/竞价快照 | `ashare-data/crawl/auction.py`（4213 字节，eltdx 3.3.8 已装）：`opening_match_history` 产 09:25 撮合 auc_price/auc_vol_lots/auc_orders，`auctions.series` 产竞价过程 matched/unmatched 量（2025-07-22 起）；**无五档盘口脚本**（crawl+crawl_draft grep bid/ask/五档/盘口 hits=0） | 本地产出=0：`.crawl-tmp/run/auction/data` files=[] | 阻塞证据：`auction.log` connection_reset=True、tdx7709=True（TDX TCP 7709 沙箱内 reset，crawler-lane-A.md 同记）；沙箱外/GitHub Actions 是否通=未核实。2409 规则 8 滑点须竞价/盘口依据，此源不通则滑点=未核实、判停第 11 条不得宣称通过 |
| ④ 费用费率 | 无本地脚本/费率表可产（grep 佣金/印花税/过户费：helper2409 hits=6 为待填表、helper2407 hits=2 为最低佣金未建模） | 无产出 | 阻塞：费率是用户券商口径，爬虫产不出；2409 规则 8 明示未填=未核实、不得开跑计日。须用户填佣金率/最低佣金/印花/过户四项后才算齐 |
| ⑤ 复权因子 | 无现成因子文件；fetch_bs.py docstring 明示「preclose（可自算后复权）」，因子可由逐股 preclose 链推导；腾讯 qfq 脚本 `research/scripts/fetch_qfq.py` 只产前复权 OHLC 无因子、本地无 q_*.json 产出 | daily_bs preclose 链到 12-09 可作推导输入（除权日差异 2895 处/年量级，见②） | 推导公式本项未实算对账=未核实；验收须抽除权股与已知复权价对账后才算可产。akshare/tushare 本地未装（dist_info=NONE），不作备选 |

备选源为何不作主源：新浪 `data-3y/collect_3y.py` 已接 16:30 日更 cron 第 7 条、产出 gap_sina.csv 到 12-11，但字段只有 OHLCV（2415 实测 amount/isST 非空=0）；东财 push2 clist 有 f6=amount（fflow.py/board.py 字段表）但无 isST/preclose，且 crawler-lane-A.md 记 push2 沙箱 502、push2his 断连。

## 最小接通方案（只方案，不执行联网）

1. baostock 增量包装：复用 fetch_bs.py 的 FIELDS/adjustflag="3"，START 设缺口首日（2026-12-10）逐股增量拉取后 append daily_bs 口径新文件（不覆盖历史），PYTHONPATH 含 `~/.local/lib/python3.12/site-packages`；403/429/登录失败停并记录，不重试风暴。先小闭环 5 只核字段与时滞，再全宇宙。
2. 对齐保留 preclose/turn：03_align_bs.py 的 columns 加 preclose/turn（或新对齐脚本），映射到 v2 宇宙 3446 只并打印漏斗（映射成功/缺失/多余）。
3. 竞价源二选一验证：auction.py 在沙箱外/Actions 单日小闭环（LIMIT 小样本）验证 TDX 7709 可达与 auc 字段齐全；不通则滑点继续标未核实（2409 规则 8），不得用开盘价冒充成交价宣称滑点通过。
4. 费用表填入 2409 附注（用户券商口径）；复权因子由 preclose 链推导并抽样对账。

## 接通后首日可计日验收清单（全过才算第 1 日，任一不过按 2409 规则 14 不产生候选）

- [ ] 信号日 s 的 amount/isST/preclose/turn 同日齐全：traded 行非空率打印漏斗，amount 缺失只许停牌/无量行且逐只可解释（对照 12-09 基准 rows=3194、amount=3192、isST=3194、preclose=3194）。
- [ ] amt_raw 20 日窗口连续无洞：历史 amount 到 12-09 已在 daily_bs，增量从 12-10 起逐日补齐则窗口天然完整，不需等 20 天；若中间任一日缺失，该日及随后 19 个信号日 amt_raw 不完整、不计日。
- [ ] 重叠对账：增量首日与新浪 OHLCV 逐值对账（close/open/high/low exact 率打印，2415 基准 12-08 全 exact），isST 与前一日翻转数打印（异常翻转>历史日均量级须人工核，2415 基准 last60d per_day_mean=0.237）。
- [ ] 官方 preclose 入台账：入场跳空<9.5% 对 preclose 算（不再对昨收），除权股（preclose≠昨收）当日清单留痕。
- [ ] 竞价快照 t 日 09:25 撮合价/量落盘且候选股全覆盖；缺失股滑点标未核实不填 0。
- [ ] 费用四项已填表且台账每腿可算佣金/印花/过户；复权因子对账通过或 r20/off60 除权污染逐候选股标记。
- [ ] 输入快照存档（信号日原始行+抓取时间+脚本版本），台账只追加；连续 5 个信号日字段不齐暂停计日（2409 规则 14）。

## P2 固定表（核查版，非回测：样本/区间/宇宙/入场离场/成本三列/终值中位 p10 p90/回撤/两段/逐年/周 t/对照/滚动 OOS 均不适用；数字从 output.txt 原样复制）

| 项目 | 结果 | 说明 |
|---|---|---|
| 样本数（核查对象） | 脚本 5 份（fetch_bs/03_align_bs/collect_3y/auction/fflow+board）+ daily_bs 6,648,798 行/3397 只 | 参数搜索=0、回测=0、阈值扫描=0、network=0 |
| 区间 | daily_bs 2018-01-02..2026-12-09；gap_sina 到 2026-12-11；面板到 2026-12-08（2415） | 12-10/11/14 amount/isST/preclose 本地无 |
| 宇宙与 ST 口径 | fetch_bs 3397 只（sh.60/sz.000/001/002/003）≠ v2 3446 只；12-09 ST=141（面板 12-08 ST=140） | 接通须映射报漏斗 |
| 入场与离场时点 | 不适用（非回测）；竞价源产 09:25 撮合、本地产出 files=[] | TDX 7709 reset 阻塞 |
| 字段非空（daily_bs 12-09） | rows=3194、preclose=3194、amount=3192、isST=3194、turn=3192 | 12-01..08 同量级（output.txt 逐日） |
| 官方 preclose 证据 | 2026 n=721,923、≠昨收 2895、max_abs_diff=103.8100 | 非推导值 |
| 包可用性 | baostock-0.9.4、eltdx-3.3.8、pyarrow 已装 ~/.local；akshare/tushare=NONE | 须 PYTHONPATH |
| 费用/复权 | 费率表无（2409 hits=6 待填）；因子无现成文件、preclose 链可推导未对账 | 均未核实 |
| 结论一句 | 主源 baostock 本地已有且产到 12-09，缺增量包装+对齐保留 preclose/turn；竞价沙箱阻断、费用须填表、因子待对账，三件齐前不可计日 | 验收清单见上 |

可复跑命令：`cd ~/workspace/helper2419 && python3 run.py`（写 output.txt+results.json，约 10 秒；只读本地脚本与 daily_bs.parquet，不联网）
