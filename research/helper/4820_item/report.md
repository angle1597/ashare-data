# 4820 公告催化窄门增量扫描（只查增量，不测收益）

## 首表（P2 固定列）

|样本数|区间|宇宙与ST/退市|入场离场|成本0.25/0.5/1%|终值中位p10p90|最大回撤|两段|逐年|按周等权t|对照组及差值t|滚动样本外|结论|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|fin_bs 110761行；ann classified 2026年6127行；ann raw 202612共14682行|fin pubDate 2018-04-04..2026-11-02；ann classified announce 2026-01-01..2026-11-30；ann raw notice 2026-12-07..2026-12-16|未核实（本项不建宇宙）|未测（不测收益）|未测|未测/HOLD|未测|未测|未测|未测|未测|未测|fin与classified增量均为0=HOLD；raw有12月增量但未分类，窄门新事件数未核实，formal_pass=0|

## 机制/为何只扫增量

公告催化窄门（ctrl_change/earn_up/buyback/increase/restructure/contract 等已分类类别，及 548 季报 epsTTM 负转正这类 fin 披露事件）的纸面跟踪与新一轮验证，前提是披露源有新事件。没有新 pubDate/announce_date 就重跑收益，只是在同一批样本上换口径，属重复试验、抬高多重检验负担。故本项只核最新披露日与基准日后增量数：无增量明说 HOLD，有 raw 增量但未分类则明说窄门数未核实，不测收益、不扫参。

## 数据源与增量（output.txt，run.py 可复跑）

|数据源|路径|行数|最新日期|基准日|基准后增量|
|---|---|---|---|---|---|
|fin_bs（18w）|`~/workspace/18w-work/data/fin_bs.parquet`|110761|pubDate 2026-11-02（statDate 最大 2026-09-30，3397 只）|2026-11-02（548 已报最新）|0|
|fin_bs（cache 副本）|`~/workspace/ashare-data/research/data/cache_fin_bs.parquet`|110761|pubDate 2026-11-02|2026-11-02|0（与 18w 版行数/最新日一致）|
|ann classified 2026|`~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_2026.parquet`|6127|announce_date 2026-11-30（signal_date 最大 2026-12-01）|2026-11-30|0|
|ann raw 202612（爬虫）|`~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet`|14682|notice_date 2026-12-16|2026-11-30|14682（raw 全量，未分类）|

- classified 2026 类别构成：restructure 2831、buyback 793、contract 747、increase 703、ctrl_change 699、earn_up 354。
- raw 202612 按 notice_date：12-07 共106、12-08 共1996、12-09 共2032、12-10 共2074、12-11 共1756、12-12 共2965、12-13 共1、12-14 共189、12-15 共3312、12-16 共251；1794 只，art_code 重复 0。
- 缺口明示：raw 最早 notice_date 为 2026-12-07，2026-12-01..12-06 公告在本地 raw/classified 均未见，是否漏爬未核实；raw 未跑 classify，窄门类别增量数未核实，不得把 14682 当窄门事件数。
- fin 侧：2026-11-02 后新披露 0 条，548 等 fin 披露型候选纸面台账继续 HOLD（与既有记录一致，下一个季报披露窗前无新事件可计）。

## 结论

HOLD（分类口径）：fin 最新 pubDate 2026-11-02、ann classified 最新 2026-11-30，两者基准后增量均为 0，本轮不测收益、不扫参；唯一新数据是 raw 公告 14682 条（2026-12-07..12-16，未分类且 12-01..12-06 缺口未核实），须先补齐缺口并跑 classify 后才能报窄门增量数。formal_pass=0，未推仓库。
