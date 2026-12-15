# 4704 公告催化指纹变化复查（续4664）

机制：公告催化为何可能10日+50%——信息差+资金追逐，但本地4684已证公告后开盘买负期望，故只作窄门观察不作买信号。

本项只做已分类缓存指纹对比基线：变化才触发窄门复核、无变化 HOLD；不新增扫参，trial=0，formal_pass=0。复用 4664 `run.py` 指纹算法（同 roots、同 glob `*_ann_*`/`*anncatalyst*`/`cache_events5.pkl`、同 `size/mtime(%Y-%m-%d %H:%M)` 行格式、sorted 后 sha256），与基线 `~/workspace/goals/goal-4/hidden_files/helper-0107-1216/4664_topic/output.txt` 逐文件对比。

## P2 固定表头

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 21文件（非交易样本） | 不适用（指纹复查） | 不适用 | 不适用（无入场离场） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 基线4664指纹对照，差值不适用 | 不适用 | HOLD：指纹同基线，不触发窄门复核；formal_pass=0，trial=0 |

审计项说明：最新样本日期未核实（本项只 stat size/mtime，未读缓存内容）；ST/退市、成本、回撤、t 值等回测审计项均为不适用，未做回测。

## 脚本输出（output.txt 原样复制）

```
baseline_files=21
baseline_fingerprint_sha256_size_mtime=39973b805aed59117d64ec1f07e5cc1b448b50038025229ea6b2a8d0881f4dd1
baseline_fingerprint_matches_task=True
~/workspace/18w-work/422_anncatalyst_lowfirst.json size=2147 mtime=2026-12-14 00:10
~/workspace/18w-work/422_anncatalyst_lowfirst.log size=1625 mtime=2026-12-14 00:10
~/workspace/18w-work/422_anncatalyst_lowfirst.py size=8255 mtime=2026-12-14 00:10
~/workspace/18w-work/422_anncatalyst_lowfirst_prereg.md size=2164 mtime=2026-12-14 00:09
~/workspace/18w-work/443_scoreA_ann_lowfirst.json size=2165 mtime=2026-12-14 03:38
~/workspace/18w-work/443_scoreA_ann_lowfirst.log size=1633 mtime=2026-12-14 03:38
~/workspace/18w-work/443_scoreA_ann_lowfirst.py size=10386 mtime=2026-12-14 03:38
~/workspace/18w-work/443_scoreA_ann_lowfirst_prereg.md size=1864 mtime=2026-12-14 03:38
~/workspace/18w-work/46_ann_narrow.json size=3123 mtime=2026-12-11 09:24
~/workspace/18w-work/46_ann_narrow.py size=7433 mtime=2026-12-11 09:01
~/workspace/18w-work/46_ann_narrow_output.txt size=3190 mtime=2026-12-11 09:24
~/workspace/18w-work/46_ann_narrow_prereg.md size=2721 mtime=2026-12-11 09:01
~/workspace/18w-work/48_ann_buyback_increase.json size=3093 mtime=2026-12-11 09:30
~/workspace/18w-work/48_ann_buyback_increase.py size=7447 mtime=2026-12-11 09:27
~/workspace/18w-work/48_ann_buyback_increase_output.txt size=3149 mtime=2026-12-11 09:30
~/workspace/18w-work/48_ann_buyback_increase_prereg.md size=2125 mtime=2026-12-11 09:27
~/workspace/18w-work/49_ann_restructure_contract.json size=3193 mtime=2026-12-11 09:39
~/workspace/18w-work/49_ann_restructure_contract.py size=7463 mtime=2026-12-11 09:37
~/workspace/18w-work/49_ann_restructure_contract_output.txt size=3302 mtime=2026-12-11 09:39
~/workspace/18w-work/49_ann_restructure_contract_prereg.md size=2196 mtime=2026-12-11 09:37
~/workspace/ashare-data/research/data/cache_events5.pkl size=5937629 mtime=2026-12-10 19:57
files_inventoried= 21
fingerprint_sha256_size_mtime=39973b805aed59117d64ec1f07e5cc1b448b50038025229ea6b2a8d0881f4dd1
fingerprint_same_as_baseline=True
added_count=0
deleted_count=0
changed_count=0
unchanged_count=21
verdict=HOLD_no_change_no_narrow_gate_recheck trial_count_this_run=0 formal_pass=0
```

## 结论

HOLD：21 文件 added=0、deleted=0、changed=0、unchanged=21，指纹 `39973b805aed59117d64ec1f07e5cc1b448b50038025229ea6b2a8d0881f4dd1` 与 4664 基线相同，不触发窄门复核；formal_pass=0，trial=0。
