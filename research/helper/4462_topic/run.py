#!/usr/bin/env python3
"""4462: 548 (续4457) paper ledger / new disclosure scan. Read-only local check, no fabrication."""
import os, glob, hashlib, datetime
import pandas as pd

FIN = '/home/hatch/workspace/18w-work/data/fin_bs.csv.gz'  # source used by 548 script
ANN_DIR = '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
CUTOFF = '2026-11-02'

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

for p in [FIN,
          '/home/hatch/workspace/18w-work/data/fin_bs.parquet',
          '/home/hatch/workspace/ashare-data/research/data/cache_fin_bs.parquet']:
    if os.path.exists(p):
        st = os.stat(p)
        print(f"FILE {p} size={st.st_size} mtime={datetime.datetime.fromtimestamp(st.st_mtime).isoformat()} sha256={sha(p)}")
    else:
        print(f"FILE {p} MISSING")

fin = pd.read_csv(FIN, dtype={'code': str})
print(f"fin_rows={len(fin)} cols={list(fin.columns)}")
fin['pubDate'] = pd.to_datetime(fin['pubDate'], errors='coerce')
fin['statDate'] = pd.to_datetime(fin['statDate'], errors='coerce')
print(f"pubDate_min={fin.pubDate.min()} pubDate_max={fin.pubDate.max()}")
print(f"statDate_min={fin.statDate.min()} statDate_max={fin.statDate.max()}")
print(f"pubDate_null={int(fin.pubDate.isna().sum())} codes={fin.code.nunique()}")
cut = pd.Timestamp(CUTOFF)
new = fin[fin.pubDate > cut]
print(f"rows_pubDate_gt_{CUTOFF}={len(new)}")
print("pub_month_tail:")
print(fin.pubDate.dt.strftime('%Y-%m').value_counts().sort_index().tail(8).to_string())
print("stat_month_tail:")
print(fin.statDate.dt.strftime('%Y-%m').value_counts().sort_index().tail(8).to_string())

# 548 signal definition, frozen: stat month in {3,6,9}, epsTTM prev<0 -> curr>0,
# earliest pubDate per code+statDate
f = fin.dropna(subset=['epsTTM', 'pubDate', 'statDate']).sort_values(['code', 'statDate', 'pubDate'])
f = f.drop_duplicates(subset=['code', 'statDate'], keep='first')
f['eps_prev'] = f.groupby('code').epsTTM.shift(1)
m = f[(f.statDate.dt.month.isin([3, 6, 9])) & (f.epsTTM > 0) & (f.eps_prev < 0)]
print(f"qturn_events_all={len(m)} qturn_pubDate_max={m.pubDate.max() if len(m) else 'NA'}")
print(f"qturn_events_pubDate_gt_{CUTOFF}={int((m.pubDate > cut).sum())}")
if len(m):
    print("qturn_pub_month_tail:")
    print(m.pubDate.dt.strftime('%Y-%m').value_counts().sort_index().tail(8).to_string())

# announcement classified files present (names only; parquet engine unavailable locally)
if os.path.isdir(ANN_DIR):
    names = sorted(os.listdir(ANN_DIR))
    print(f"ann_classified_files={names}")
else:
    print("ann_classified_dir=MISSING")

# vs 4457 baseline (copied from 4457 output.txt)
BASE_4457 = dict(fin_sha256='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e',
                 fin_rows=110761, codes=3397, pubDate_max='2026-11-02',
                 qturn_events_all=837, qturn_pubDate_max='2026-10-31')
print(f"vs4457_fin_sha256_match={int(sha(FIN)==BASE_4457['fin_sha256'])}")
print(f"vs4457_fin_rows_delta={len(fin)-BASE_4457['fin_rows']}")
print(f"vs4457_codes_delta={int(fin.code.nunique())-BASE_4457['codes']}")
print(f"vs4457_pubDate_max_4457={BASE_4457['pubDate_max']} pubDate_max_now={fin.pubDate.max().date()}")
print(f"vs4457_qturn_events_delta={len(m)-BASE_4457['qturn_events_all']}")
print(f"vs4457_qturn_pubDate_max_4457={BASE_4457['qturn_pubDate_max']} qturn_pubDate_max_now={m.pubDate.max().date() if len(m) else 'NA'}")

print("paper_ledger_rows_new=0" if len(new) == 0 else f"paper_ledger_rows_new=UNVERIFIED_new_rows={len(new)}")
print("paper_status=HOLD_0/30" if len(new) == 0 else "paper_status=REVIEW_NEW_DISCLOSURE")
print("formal_pass=0")
print("conclusion=no_new_disclosure_HOLD" if len(new) == 0 else "conclusion=new_rows_present_review")
