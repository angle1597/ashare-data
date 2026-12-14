#!/usr/bin/env python3
"""2707 sz002717 delisting check + 3446 universe maintenance criteria.
Local evidence only in this script (network_calls=0); external announcement
facts are cited in report.md with source/date, not fetched here.
Checks: 3y panel rows for sz002717 (last row, last volume>0, close<1 streak
2026-09-07..2026-10-12), meta.csv status, 2026-12-14 snapshot presence,
universe membership. Prints criteria; does NOT modify any universe file.
"""
import csv, gzip, os
import pandas as pd

HOME = os.path.expanduser("~")
PANEL = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
META = f"{HOME}/workspace/18w-work/data/meta.csv"
SNAP = f"{HOME}/workspace/2697_task/snapshot/snapshot_20261214.csv.gz"
UNI = f"{HOME}/workspace/data-3y/gap_20261214_done.txt"
SYM = "sz002717"
out = []
def say(s=""):
    print(s, flush=True); out.append(str(s))

say("== 2707 sz002717 delisting check (local, network_calls=0) ==")
uni = [s.strip() for s in open(UNI) if s.strip()]
say(f"universe_n={len(uni)} in_universe={SYM in uni}")

meta = {}
for r in csv.DictReader(open(META)):
    meta[r["code"].replace(".", "")] = r
m = meta.get(SYM, {})
say(f"meta name={m.get('name')} ipoDate={m.get('ipoDate')} outDate={m.get('outDate')!r} status={m.get('status')}")
say(f"meta_status_counts status1={sum(1 for r in meta.values() if r['status']=='1')} status0={sum(1 for r in meta.values() if r['status']=='0')}")

snap = {}
with gzip.open(SNAP, "rt") as f:
    for r in csv.DictReader(f):
        snap[r["symbol"]] = r
say(f"snapshot_20261214 rows={len(snap)} sz002717_in_snapshot={SYM in snap}")

df = pd.read_csv(PANEL, dtype={"date": str, "symbol": str})
say(f"panel_dates={df['date'].min()}..{df['date'].max()} n_days={df['date'].nunique()}")
g = df[df["symbol"] == SYM].copy()
say(f"panel_rows={len(g)} first={g['date'].min()} last={g['date'].max()}")
last = g.iloc[-1]
say(f"panel_last date={last['date']} close={last['close']} volume={last['volume']} isST={last['isST']} source={last.get('source')}")
vol = g[pd.to_numeric(g["volume"], errors="coerce") > 0]
say(f"last_volume_pos date={vol['date'].max()} close={vol.iloc[-1]['close']} volume={vol.iloc[-1]['volume']}")
say(f"rows_after_last_volume_pos={len(g[g['date']>vol['date'].max()])} (frozen/suspended rows to panel end)")
# face-value trigger window cited in announcement: 2026-09-07..2026-10-12 close<1
w = g[(g["date"] >= "2026-09-07") & (g["date"] <= "2026-10-12")]
say(f"trigger_window 2026-09-07..2026-10-12 rows={len(w)} close_lt_1={int((w['close']<1).sum())} close_max={w['close'].max()} close_last={w.iloc[-1]['close']}")
tail = g.tail(8)
for _, r in tail.iterrows():
    say(f"tail {r['date']} close={r['close']} volume={r['volume']} isST={r['isST']}")
# Dec rows: panel extends past delisting decision? show Dec presence
dec = g[g["date"] >= "2026-12-01"]
say(f"panel_dec_rows={len(dec)} dec_dates={list(dec['date'])} dec_closes={list(dec['close'])}")

say("\n== universe maintenance criteria (no file modified) ==")
say("keep_in_3446_historical_universe=True  # incl-delisted superset; deleting = survivorship bias")
say("remove_from_current_listed_set_from=2026-12-14  # delisting date; snapshot 2026-12-14 already absent")
say("point_in_time_eligibility: eligible only while listed & tradable; last tradable day=2026-10-12 close=0.45;")
say("  suspended 2026-10-13..delisting: no fills, do not fabricate exits at frozen 0.45 after 2026-10-12")
say("meta_refresh: set status=0 outDate=2026-12-14 on next meta rebuild (currently status=1 stale)")
say("daily_validation: absent count 253 includes this name as C->A transition; expect absent_meta_status1 1->0 after meta refresh, absent total unchanged")
say("new_universe_rebuild_rule: rebuild as point-in-time superset (listed-ever in window), never current-listed-only;")
say("  drop a code only if never-listed/no-record proven, never merely because delisted")
say("formal_pass=0 network_calls=0")
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "output.txt"), "w") as f:
    f.write("\n".join(out) + "\n")
