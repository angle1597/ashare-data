#!/usr/bin/env python3
"""2702 Sina snapshot 253 absent attribution (offline, no network).

Universe 3446 (data-3y/gap_20261214_done.txt) minus 2697 snapshot
2026-12-14 mainboard rows = 253 absent. Attribute each absent stock with
local evidence only:
  A delisted      : baostock meta.csv status=0 with outDate
                    (~/workspace/18w-work/data/meta.csv; delisted.json is its
                     status=0 subset per 18w-work/03_align_bs.py)
  B no-record     : not in meta AND no valid close/volume in 9y cache
                    (cache_full5_9y.npz 2018-01-02..2026-12-08) AND no row
                    in 3y panel -> never-listed vs pre-2018 delisted cannot
                    be separated locally (unverified)
  C other         : meta status=1 (listed) yet absent from snapshot
  suspended       : no absent stock is attributed to suspension; the 2
                    zero-volume mainboard rows are still IN the snapshot,
                    i.e. suspended-but-listed names stay in the node list
                    (2-stock sample, not a proof for all suspensions).
Cross-checks: present-vs-meta status, panel last row vs outDate.
Also prints proposed daily-dump validation thresholds (single-day baseline,
unverified, to be calibrated over multiple days). No network, no orders.
"""
import csv, gzip, json, os
from collections import Counter

import numpy as np

HOME = os.path.expanduser("~")
UNI = f"{HOME}/workspace/data-3y/gap_20261214_done.txt"
SNAP = f"{HOME}/workspace/2697_task/snapshot/snapshot_20261214.csv.gz"
META = f"{HOME}/workspace/18w-work/data/meta.csv"
PANEL = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
CACHE9Y = f"{HOME}/workspace/18w-work/data/cache_full5_9y.npz"
MB = ("sh600", "sh601", "sh603", "sh605", "sz000", "sz001", "sz002", "sz003")

out = []
def say(s=""):
    print(s, flush=True); out.append(str(s))

uni = [s.strip() for s in open(UNI) if s.strip()]
snap = {}
with gzip.open(SNAP, "rt") as f:
    for r in csv.DictReader(f):
        snap[r["symbol"]] = r
snap_mb = {s for s in snap if s.startswith(MB)}
absent = [s for s in uni if s not in snap]
present = [s for s in uni if s in snap]
meta = {}
for r in csv.DictReader(open(META)):
    meta[r["code"].replace(".", "")] = r

say("== 2702 absent-253 attribution (offline) ==")
say(f"universe_n={len(uni)} snapshot_rows={len(snap)} snapshot_mainboard={len(snap_mb)}")
say(f"present_in_snapshot={len(present)} absent={len(absent)} "
    f"snapshot_mainboard_not_in_universe={len(snap_mb - set(uni))}")
say(f"absent_prefix={dict(sorted(Counter(s[:5] for s in absent).items()))}")
say(f"meta_n={len(meta)} meta_status={dict(Counter(r['status'] for r in meta.values()))}")
say(f"present_meta_status={dict(Counter(meta[s]['status'] if s in meta else 'NOT_IN_META' for s in present))}")
say(f"absent_meta_status={dict(Counter(meta[s]['status'] if s in meta else 'NOT_IN_META' for s in absent))}")

# 9y cache ever-traded evidence
d = np.load(CACHE9Y, allow_pickle=False)
days = [str(x) for x in d["days"]]; syms = [str(x) for x in d["syms"]]
idx = {s: i for i, s in enumerate(syms)}
say(f"cache9y days={days[0]}..{days[-1]} n_days={len(days)} syms_eq_universe={syms == uni}")
ever = {}
Cmat, Vmat = d["C"], d["V"]  # load once: npz member access re-decompresses
for s in absent:
    j = idx[s]
    c, v = Cmat[:, j], Vmat[:, j]
    okc = np.where(np.isfinite(c) & (c > 0))[0]
    okv = np.where(np.isfinite(v) & (v > 0))[0]
    ever[s] = (len(okc), days[okc[-1]] if len(okc) else None,
               len(okv), days[okv[-1]] if len(okv) else None)

# 3y panel rows for absent stocks
panel = {}
import pandas as pd
df = pd.read_csv(PANEL, usecols=["date", "symbol", "close", "volume", "isST"],
                 dtype={"date": str, "symbol": str, "close": str,
                        "volume": str, "isST": str})
panel_dates = set(df["date"])
sub = df[df["symbol"].isin(set(absent))]
for sym, g in sub.groupby("symbol", sort=False):
    last = g.iloc[-1]
    panel[sym] = {"n": len(g), "first": g.iloc[0]["date"], "last": last["date"],
                  "last_close": last["close"], "last_isST": last["isST"],
                  "last_volume": last["volume"]}
del df, sub
say(f"panel_dates={min(panel_dates)}..{max(panel_dates)} n_days={len(panel_dates)}")
say(f"absent_with_panel_rows={len(panel)} absent_without_panel_rows={len(absent) - len(panel)}")

# classify
buckets = {"A_delisted_meta_status0": [], "B_no_record_not_in_meta": [],
           "C_other_meta_status1_absent": [], "suspended": []}
for s in absent:
    if s in meta and meta[s]["status"] == "0":
        buckets["A_delisted_meta_status0"].append(s)
    elif s not in meta:
        buckets["B_no_record_not_in_meta"].append(s)
    else:
        buckets["C_other_meta_status1_absent"].append(s)
for k, v in buckets.items():
    say(f"bucket {k} n={len(v)}")
assert sum(len(v) for v in buckets.values()) == len(absent)

b = buckets["B_no_record_not_in_meta"]
say(f"B_check ever_valid_close_9y={sum(1 for s in b if ever[s][0])}/{len(b)} "
    f"ever_volume_pos_9y={sum(1 for s in b if ever[s][2])}/{len(b)} "
    f"panel_rows={sum(1 for s in b if s in panel)}/{len(b)}")
a = buckets["A_delisted_meta_status0"]
say(f"A_check ever_volume_pos_9y={sum(1 for s in a if ever[s][2])}/{len(a)} "
    f"outDate_year={dict(sorted(Counter(meta[s]['outDate'][:4] for s in a).items()))} "
    f"outDate_range={min(meta[s]['outDate'] for s in a)}..{max(meta[s]['outDate'] for s in a)}")
say(f"A_panel with_rows={sum(1 for s in a if s in panel)} without={sum(1 for s in a if s not in panel)} "
    f"last_row_year={dict(sorted(Counter(panel[s]['last'][:4] for s in a if s in panel).items()))}")
both = [(s, meta[s]["outDate"], panel[s]["last"]) for s in a if s in panel]
say(f"A_outDate_vs_panel_last n={len(both)} last_lt_out={sum(1 for _, o, l in both if l < o)} "
    f"last_eq_out={sum(1 for _, o, l in both if l == o)} "
    f"last_gt_out={sum(1 for _, o, l in both if l > o)}")
for s in buckets["C_other_meta_status1_absent"]:
    say(f"C_detail {s} name={meta[s]['name']} ipoDate={meta[s]['ipoDate']} "
        f"outDate={meta[s]['outDate']!r} status={meta[s]['status']} panel={panel.get(s)} "
        f"cache9y_close_n={ever[s][0]} last_close_day={ever[s][1]} "
        f"volume_pos_n={ever[s][2]} last_volume_pos_day={ever[s][3]}")

zero_vol = [(s, snap[s]["name"], snap[s]["trade"]) for s in present
            if not float(snap[s]["volume"] or 0)]
say(f"snapshot_mainboard_zero_volume_in_snapshot={zero_vol} "
    f"(suspended-but-listed stay in node list; n=2 sample)")
say(f"meta_status1_total={sum(1 for r in meta.values() if r['status'] == '1')} "
    f"= present {len(present)} + C {len(buckets['C_other_meta_status1_absent'])}")
say(f"meta_status0_total={sum(1 for r in meta.values() if r['status'] == '0')} "
    f"all_absent={all(s in absent for s in meta if meta[s]['status'] == '0')}")

say("\n== per-stock attribution (253) ==")
say("symbol,bucket,name,ipoDate,outDate,panel_rows,panel_last,panel_last_close,cache9y_last_volume_pos")
for s in absent:
    bucket = next(k for k, v in buckets.items() if s in v)
    m = meta.get(s, {})
    p = panel.get(s, {})
    say(f"{s},{bucket},{m.get('name','')},{m.get('ipoDate','')},{m.get('outDate','')},"
        f"{p.get('n',0)},{p.get('last','')},{p.get('last_close','')},{ever[s][3] or ''}")

say("\n== coverage boundary + proposed daily validation thresholds (single-day baseline, unverified) ==")
say("boundary: snapshot mainboard = currently-listed names (meta status=1 minus 1 recent removal);")
say("  universe 3446 is a historical superset (incl. 203 delisted + 49 no-record codes);")
say("  absent=253 is structural, not a fetch gap; it should only grow by new delistings")
say("  and shrink only if universe is rebuilt; new IPOs appear as snapshot_not_in_universe>0.")
say("hard_fail: counts_sum!=fetched or dedup!=fetched or dup>0 or stopped_403_429 (2697 usable rule)")
say("warn_list_names: any present->absent transition (expect delisting, verify per name);")
say("  any absent->present transition (resumption/code reuse/universe error, verify per name);")
say("  snapshot_mainboard_not_in_universe>0 (new IPO -> queue universe update, do not drop rows)")
say("warn_thresholds_unverified: mainboard_rows day delta <=-10 fail-closed, -9..-1 warn;")
say("  absent count delta outside [0,+5] warn (baseline absent=253, mainboard=3193);")
say("  zero_volume_mainboard >20 warn (baseline 2); absent intersect meta_status1 >5 warn (meta stale, baseline 1)")
say("formal_pass=0 network_calls=0")

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "output.txt"), "w") as f:
    f.write("\n".join(out) + "\n")
with open(os.path.join(here, "results.json"), "w") as f:
    json.dump({"absent": len(absent),
               "buckets": {k: len(v) for k, v in buckets.items()},
               "C": buckets["C_other_meta_status1_absent"],
               "formal_pass": 0}, f, ensure_ascii=False, indent=1)
