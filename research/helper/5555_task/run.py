#!/usr/bin/env python3
"""5555 纸面HOLD解冻条件复核(续5550): 只读本地 data-3y/面板/fin_bs, 不联网不推仓."""
import csv, gzip, os, sys
from collections import defaultdict
from datetime import datetime

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
print("file", DATA)
st = os.stat(DATA)
print("size_bytes", st.st_size, "mtime", datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"))

total = 0; max_date = ""; min_date = "9999"
per = defaultdict(lambda: [0,0,0,0])  # rows,isST_empty,amount_empty,turnover_empty (date>=2026-12-01)
pre_amt_empty = pre_isst_empty = 0  # date<2026-12-09
gap_rows = gap_isst = gap_amt = gap_turn = 0
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    print("header", r.fieldnames)
    for row in r:
        total += 1; d = row["date"]
        max_date = max(max_date, d); min_date = min(min_date, d)
        e_isst = row["isST"].strip() == ""; e_amt = row["amount"].strip() == ""; e_turn = row["turnover"].strip() == ""
        if d >= "2026-12-01":
            p = per[d]; p[0]+=1; p[1]+=e_isst; p[2]+=e_amt; p[3]+=e_turn
        if d < "2026-12-09":
            pre_amt_empty += e_amt; pre_isst_empty += e_isst
        else:
            gap_rows += 1; gap_isst += e_isst; gap_amt += e_amt; gap_turn += e_turn
print("total_rows", total, "date_range", min_date, max_date)
for d in sorted(per):
    p = per[d]; print(f"day {d} rows={p[0]} isST_empty={p[1]} amount_empty={p[2]} turnover_empty={p[3]}")
print(f"gap_2026-12-09..{max_date} rows={gap_rows} isST_empty={gap_isst} amount_empty={gap_amt} turnover_empty={gap_turn}")
print(f"pre_gap(<2026-12-09) amount_empty={pre_amt_empty} isST_empty={pre_isst_empty}")
assert total == 2322809, total
assert gap_rows == gap_isst == gap_amt == gap_turn == 19146, (gap_rows, gap_isst, gap_amt, gap_turn)
assert max_date == "2026-12-16", max_date
assert pre_amt_empty == 2128 and pre_isst_empty == 0, (pre_amt_empty, pre_isst_empty)
print("assertions_vs_5550_5418 OK: total=2322809 gap=19146 all-empty max=2026-12-16 pre_gap_amount_empty=2128")

# gap source header (sina incremental has no isST/amount)
gapf = os.path.expanduser("~/workspace/data-3y/gap_20261216.csv")
with open(gapf, newline="") as f:
    print("gap_20261216_header", next(csv.reader(f)))

# panels: end date via numpy if available
try:
    import numpy as np
    for name in ["bs_aligned_9y.npz", "bs_aligned_v2.npz"]:
        p = os.path.expanduser(f"~/workspace/18w-work/{name}")
        z = np.load(p, allow_pickle=True)
        print(name, "keys", list(z.files))
        for k in z.files:
            a = z[k]
            print(" ", k, a.shape, a.dtype)
            if k.lower() in ("dates","date","days") and a.size:
                vals = [str(x) for x in a.flat]
                print("  days_first", vals[0], "days_last", vals[-1], "days_max", max(vals))
except Exception as e:
    print("panel_check_unverified", type(e).__name__, e)

# fin_bs freshness (csv.gz readable without pyarrow)
fin = os.path.expanduser("~/workspace/18w-work/data/fin_bs.csv.gz")
try:
    mx = ""; n = 0; col = None
    with gzip.open(fin, "rt", newline="") as f:
        r = csv.DictReader(f); print("fin_bs_header", r.fieldnames)
        col = next((c for c in r.fieldnames if "pub" in c.lower()), None)
        for row in r:
            n += 1
            if col: mx = max(mx, row[col])
    print("fin_bs_rows", n, "pub_col", col, "max_pubDate", mx)
except Exception as e:
    print("fin_bs_unverified", type(e).__name__, e)

for mod in ["baostock", "pyarrow"]:
    try:
        __import__(mod); print(mod, "installed")
    except Exception as e:
        print(mod, "NOT_installed", type(e).__name__)

print("unfreeze_conditions: 1_isST_PIT_0empty=FAIL 2_amount_0empty=FAIL 3_panel_beyond_2026-12-08=FAIL(see panel max) 4_feed_fresh=FAIL(fin_bs max above; ann unverified) 5_paper_ledger_started=FAIL(0/30 per 5417/5550)")
print("formal_pass=0 HOLD_maintained")
