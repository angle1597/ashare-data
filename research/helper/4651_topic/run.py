#!/usr/bin/env python3
"""4651 isST gap source check. Snapshot lists retrieved 2026-12-16 00:47 CST via PAT Contents API
(GET research/data, research/data/v2, research/helper). Helper listing caps at 1000 entries
(alphabetical), so helper scope is explicitly incomplete; data/ and v2/ are complete listings."""
import csv, os
DATA = ['README.md','auction','cache_bk_members.pkl','cache_bkflow_hist.pkl','cache_cyq5.npz',
 'cache_events5.pkl','cache_fin_bs.parquet','cache_float.pkl','cache_full5.npz.part00',
 'cache_full5.npz.part01','cache_full5.npz.part02','cache_full5.npz.part03','cache_full5.npz.part04',
 'cache_gdhs_res.pkl','cache_inst_res.pkl','cache_pre_top.pkl.part00','cache_pre_top.pkl.part01',
 'r18w_dragon_sentiment.npz','v2']
V2 = ['MANIFEST.json','README.md','bs_aligned_9y.npz.part00','bs_aligned_v2.npz.part00',
 'cache_full5_9y.npz.part00a','cache_full5_9y.npz.part00b','cache_full5_9y.npz.part01a',
 'cache_full5_9y.npz.part01b','cache_full5_9y.npz.part02','cache_full5_v2.npz.part00a',
 'cache_full5_v2.npz.part00b','cache_full5_v2.npz.part01','turn_aligned_v2.npz.part00']
HELPER_ISST_LIKE_FIRST1000 = ['1174_1211-amount-isst-gap-local-sources','1359_isst-placeholder-impact',
 '1369_isst-backfill-register','1376_isst-backfill-channel-plan','1380_isst-channel-a-dryrun',
 '1383_isst-1209-register','1387_candidates-isst-recheck','1391_isst-channel-b-runbook']
def hits(names): return [n for n in names if 'isst' in n.lower() or 'is_st' in n.lower()]
print("retrieved=2026-12-16 00:47 CST via PAT Contents API (read-only)")
print(f"funnel research/data entries={len(DATA)} isST_named={hits(DATA)}")
print(f"funnel research/data/v2 entries={len(V2)} isST_named={hits(V2)}")
print(f"funnel research/helper entries_returned=1000 (API cap, alphabetical, INCOMPLETE) isST_named={HELPER_ISST_LIKE_FIRST1000}")
print("helper_isST_dirs_are_old_topics=1174/1359/1369/1376/1380/1383/1387/1391 (no 46xx in returned scope)")
for d in ("20261214","20261215"):
    p=os.path.expanduser(f"~/workspace/data-3y/gap_{d}.csv")
    if os.path.exists(p):
        with open(p,newline="") as f:
            r=csv.reader(f); h=next(r); rows=sum(1 for _ in r)
        print(f"local gap_{d}.csv rows={rows} header={h} has_isST={'isST' in h}")
    else:
        print(f"local gap_{d}.csv absent (unverified in this environment)")
print("new_point_in_time_isST_file_in_data_or_v2=NONE")
print("conclusion=HOLD isST gap not closed by any new file in complete data/v2 listings; helper beyond first1000 unverified")
print("trial_count_this_run=0 formal_pass=0 paper_62_548=0/30")
