# HELPER 6496 548新鲜披露源接通判定

机制：季报 epsTTM 负转正披露后重定价，58.48% 披露在 4 月（先验值，本项未重算）。本项实查本地有无 pubDate>2026-11-02 的 fin_bs 增量源，判定四月窗前纸面能否恢复。

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为本地源实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 本地无pubDate>2026-11-02的fin_bs增量源（可读源0行、两parquet同sha且本地无pyarrow未核实、fetch_fin仅手动workflow_dispatch全量重拉无schedule、本地无baostock/outfin缓存），548纸面四月窗前不能恢复、HOLD 0/30至2027-04并停新鲜度重复项,formal_pass=0（6496_task） |

可复跑：`python3 ~/workspace/6496_task/run.py`（exit=0），输出存同目录 output.txt。

```text
glob_fin_hits 3
candidate /home/hatch/workspace/18w-work/data/fin_bs.csv.gz exists=1 size=3961269 mtime=2026-12-12 01:10 sha256=a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
candidate /home/hatch/workspace/18w-work/data/fin_bs.parquet exists=1 size=4296161 mtime=2026-12-10 20:01 sha256=7804ad7bdcd08cd16ff39950dcd8038238007f97e2805c37df44104117f05476
candidate /home/hatch/workspace/ashare-data/research/data/cache_fin_bs.parquet exists=1 size=4296161 mtime=2026-12-10 19:57 sha256=7804ad7bdcd08cd16ff39950dcd8038238007f97e2805c37df44104117f05476
fin_bs.csv.gz rows 110761 pubDate_max 2026-11-02 rows_pubDate_gt_cutoff 0
fin_bs.parquet pubDate_max 未核实 (parquet unreadable locally: ImportError ) sha256_same_as_other_parquet=see_above
cache_fin_bs.parquet pubDate_max 未核实 (parquet unreadable locally: ImportError ) sha256_same_as_other_parquet=see_above
candidate /home/hatch/workspace/ashare-data/fetch_fin.py exists=1 size=1814 mtime=2026-12-10 19:57 sha256=4fec0c7f54df7cee8f8daf61eaba175f70f086d05fb2ce002aa89eaf9bfc2fb4
candidate /home/hatch/workspace/ashare-data/.github/workflows/fetch-fin.yml exists=1 size=1135 mtime=2026-12-10 19:57 sha256=f59b68dd99d78b05f11937e23446cd1b613b47921a39ff92734bed9f53282c4a
fetch_fin full_refetch_2018_2026 True incremental_pubDate_filter False
workflow triggers workflow_dispatch_only True has_schedule_cron False
baostock_local_installed 0
outfin_cache_exists 0
ashare-data/crawl files ['ann.py', 'auction.py', 'common.py', 'hf_backfill.py', 'zt.py'] fin_crawler_in_crawl 0
data-3y fin files []
asof 2026-12-18 cutoff 2026-11-02 days_to_2027-04-01 104 april_share_pct_prior_58.48 not_recomputed_this_item
rows_with_pubDate_gt_2026-11-02_in_readable_sources 0
verdict: no local incremental fin_bs source with pubDate>2026-11-02 (only stale full snapshot + manual workflow_dispatch full-refetch, no schedule, no baostock locally, no outfin cache); 548 paper cannot resume before April window, HOLD 0/30 until 2027-04, stop freshness repeat items
formal_pass=0
```
formal_pass=0。
