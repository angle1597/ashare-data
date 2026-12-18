# 6717 宇宙陈旧代码保留口径: 164从未有行+92长停/退市类代码段构成
import gzip, csv, os, collections
base=os.path.expanduser("~/workspace/data-3y")
universe={l.strip() for l in open(base+"/gap_20261218_done.txt") if l.strip()}
seen=set(); last={}
with gzip.open(base+"/ashare_mainboard_daily_20231212_20261211.csv.gz","rt") as f:
    for r in csv.DictReader(f):
        seen.add(r["symbol"])
        if r["date"]>last.get(r["symbol"],""): last[r["symbol"]]=r["date"]
never=sorted(universe-seen)
stale=sorted(s for s in universe&seen if last[s]<"2026-12-17")
print("universe",len(universe),"never_in_main",len(never),"stale_before_1217",len(stale))
print("never_prefix",dict(collections.Counter(s[:5] for s in never)))
print("stale_prefix",dict(collections.Counter(s[:5] for s in stale)))
print("never_sample",never[:15])
print("main_coverage_note rows_from_20231212")
print("formal_pass=0")
