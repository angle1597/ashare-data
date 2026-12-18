# 6715 12-18无行256只构成核查: 与12-17集合对账 + 无行股最后有行日分布
import gzip, csv, os, collections
base = os.path.expanduser("~/workspace/data-3y")
universe = {l.strip() for l in open(base + "/gap_20261218_done.txt") if l.strip()}
sets = {}; last = {}
with gzip.open(base + "/ashare_mainboard_daily_20231212_20261211.csv.gz", "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] in ("2026-12-17", "2026-12-18"):
            sets.setdefault(r["date"], set()).add(r["symbol"])
        if r["date"] > last.get(r["symbol"], ""):
            last[r["symbol"]] = r["date"]
print("universe", len(universe))
for d in sorted(sets): print(d, len(sets[d]))
print("1218_minus_1217", sorted(sets["2026-12-18"] - sets["2026-12-17"]))
print("1217_minus_1218", sorted(sets["2026-12-17"] - sets["2026-12-18"]))
missing = universe - sets["2026-12-18"]
print("missing_1218", len(missing))
print("missing_last_date_dist", dict(sorted(collections.Counter(last.get(s, "never") for s in missing).items())))
print("missing_sample", sorted(missing)[:10])
print("formal_pass=0")
