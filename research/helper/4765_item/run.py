# HELPER 4765: ei_time semantics check (continuation of 4760).
# Local classified CSV only. No network, no return test, no parameter scan,
# no pickle.load (4754 98.8603% midnight figure cited as predecessor number).
import collections, csv, glob, os, re
from datetime import date

HOME = os.path.expanduser("~")
ANN_DIR = os.path.join(HOME, "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")

def pct(a, b):
    return f"{a/b:.4%}" if b else "NA"

def d(s):
    return date.fromisoformat(s[:10])

rows = []
for f in sorted(glob.glob(os.path.join(ANN_DIR, "classified/ann_classified_????.csv"))):
    with open(f, encoding="utf-8") as fh:
        rows += list(csv.DictReader(fh))
sub = [r for r in rows if r["category"] in ("buyback", "increase")]
print(f"[funnel] classified_all={len(rows)} buyback+increase={len(sub)} "
      f"buyback={sum(r['category']=='buyback' for r in sub)} increase={sum(r['category']=='increase' for r in sub)}")
print(f"[funnel] source={dict(collections.Counter(r['source'] for r in sub))} "
      f"time_quality={dict(collections.Counter(r['time_quality'] for r in sub))}")

# disclose_ts == ei_time when time_quality=ei_time (classify.py parse_ts order)
for label, s in (("all9050", sub),
                 ("buyback", [r for r in sub if r["category"] == "buyback"]),
                 ("increase", [r for r in sub if r["category"] == "increase"])):
    n = len(s)
    hours = collections.Counter(r["disclose_ts"][11:13] for r in s)
    print(f"\n[{label}] n={n} disclose_range={min(r['disclose_ts'] for r in s)}..{max(r['disclose_ts'] for r in s)}")
    print(f"[{label}] hour_hist={dict(sorted(hours.items()))}")
    midnight = sum(r["disclose_ts"][11:19] == "00:00:00" for r in s)
    sec00 = sum(r["disclose_ts"][17:19] == "00" for r in s)
    minsec00 = sum(r["disclose_ts"][14:19] == "00:00" for r in s)
    print(f"[{label}] midnight_000000={midnight}/{n}={pct(midnight,n)} second_eq_00={sec00}/{n}={pct(sec00,n)} "
          f"minute_second_0000={minsec00}/{n}={pct(minsec00,n)}")
    bk = collections.Counter(r["bucket"] for r in s)
    print(f"[{label}] bucket=" + " ".join(f"{k}={bk[k]}({pct(bk[k],n)})" for k in ("pre", "intra", "post")))
    # clock-time bands independent of trading-day override
    def band(tm):
        if tm < "09:15:00": return "lt0915"
        if tm < "09:30:00": return "0915_0930_gap"
        if tm < "11:30:00": return "0930_1130"
        if tm < "13:00:00": return "1130_1300_lunch"
        if tm < "15:00:00": return "1300_1500"
        if tm < "18:00:00": return "1500_1800"
        if tm < "21:00:00": return "1800_2100"
        return "ge2100"
    bands = collections.Counter(band(r["disclose_ts"][11:19]) for r in s)
    print(f"[{label}] clock_bands=" + " ".join(f"{k}={bands[k]}({pct(bands[k],n)})" for k in
          ("lt0915", "0915_0930_gap", "0930_1130", "1130_1300_lunch", "1300_1500", "1500_1800", "1800_2100", "ge2100")))
    wd = collections.Counter(d(r["disclose_ts"]).weekday() for r in s)  # Mon=0
    print(f"[{label}] disclose_weekday_mon0={dict(sorted(wd.items()))} weekend={wd[5]+wd[6]}({pct(wd[5]+wd[6],n)})")
    # relations among the three dates
    da = collections.Counter((d(r["announce_date"]) - d(r["disclose_ts"])).days for r in s)
    ds = collections.Counter((d(r["signal_date"]) - d(r["disclose_ts"])).days for r in s)
    sa = collections.Counter((d(r["signal_date"]) - d(r["announce_date"])).days for r in s)
    print(f"[{label}] announce_minus_disclose_days={dict(sorted(da.items()))}")
    print(f"[{label}] signal_minus_disclose_days={dict(sorted(ds.items()))}")
    print(f"[{label}] signal_minus_announce_days={dict(sorted(sa.items()))}")
    swd = collections.Counter(d(r["signal_date"]).weekday() for r in s)
    print(f"[{label}] signal_weekday_mon0={dict(sorted(swd.items()))} signal_weekend={swd[5]+swd[6]}")

# bucket x clock-band cross-tab: exposes classify.py gap 09:15-09:30 -> post,
# and non-trading-day override (pre/intra clock but bucket=post)
print("\n[crosstab] bucket x clock_band (all9050)")
def band2(tm):
    if tm < "09:15:00": return "lt0915"
    if tm < "09:30:00": return "0915_0930"
    if tm < "15:00:00": return "0930_1500"
    return "ge1500"
ct = collections.Counter((r["bucket"], band2(r["disclose_ts"][11:19])) for r in sub)
for b in ("pre", "intra", "post"):
    print(f"[crosstab] {b}: " + " ".join(f"{k}={ct[(b,k)]}" for k in ("lt0915", "0915_0930", "0930_1500", "ge1500")))

# bucket x signal-disclose delta
print("[crosstab] bucket x signal_minus_disclose_days (all9050)")
for b in ("pre", "intra", "post"):
    c = collections.Counter((d(r["signal_date"]) - d(r["disclose_ts"])).days for r in sub if r["bucket"] == b)
    print(f"[crosstab] {b}: {dict(sorted(c.items()))}")

# pre-bucket clock detail: how early?
pre = [r for r in sub if r["bucket"] == "pre"]
print(f"\n[pre] n={len(pre)} hour_hist={dict(sorted(collections.Counter(r['disclose_ts'][11:13] for r in pre).items()))} "
      f"signal_eq_disclose={sum(r['signal_date']==r['disclose_ts'][:10] for r in pre)}/{len(pre)}")
intra = [r for r in sub if r["bucket"] == "intra"]
print(f"[intra] n={len(intra)} hour_hist={dict(sorted(collections.Counter(r['disclose_ts'][11:13] for r in intra).items()))} "
      f"lunch_1130_1300={sum('11:30:00'<=r['disclose_ts'][11:19]<'13:00:00' for r in intra)}")

# art_code embedded date vs disclose/announce date (semantics cross-check)
art = [r for r in sub if re.match(r"AN\d{8}", r["art_code"] or "")]
same_dis = sum(r["art_code"][2:10] == r["disclose_ts"][:10].replace("-", "") for r in art)
same_ann = sum(r["art_code"][2:10] == r["announce_date"].replace("-", "") for r in art)
print(f"\n[art_code] AN+8digit={len(art)}/{len(sub)} artdate_eq_disclose_date={same_dis}/{len(art)}={pct(same_dis,len(art))} "
      f"artdate_eq_announce_date={same_ann}/{len(art)}={pct(same_ann,len(art))}")

# duplicates: same art_code+code should be deduped in classify; same code+ts clusters
print(f"[dup] distinct_art_code={len(set(r['art_code'] for r in sub))} rows={len(sub)} "
      f"distinct_code_signal={len(set((r['code'],r['signal_date']) for r in sub))} "
      f"distinct_code_disclose={len(set((r['code'],r['disclose_ts']) for r in sub))}")

# yearly bucket shares (stability of semantics over time)
print("\n[by_year] disclose_year n pre intra post midnight")
for y in sorted(set(r["disclose_ts"][:4] for r in sub)):
    s = [r for r in sub if r["disclose_ts"][:4] == y]
    bk = collections.Counter(r["bucket"] for r in s)
    print(f"[by_year] {y} n={len(s)} pre={bk['pre']}({pct(bk['pre'],len(s))}) intra={bk['intra']}({pct(bk['intra'],len(s))}) "
          f"post={bk['post']}({pct(bk['post'],len(s))}) midnight={sum(r['disclose_ts'][11:19]=='00:00:00' for r in s)}")

# 4754 comparison window (counts only; 4754 ts itself not reloaded this round)
post4754 = [r for r in sub if "2023-01-03" <= r["announce_date"] <= "2026-12-07"]
print(f"\n[vs4754] classified announce 2023-01-03..2026-12-07 rows={len(post4754)} "
      f"code_dates={len(set((r['code'],r['announce_date']) for r in post4754))} "
      f"(4754 cache_events5 same window code_dates=5370, midnight_share=98.8603% predecessor figure, not recomputed)")
print(f"[vs4754] classified disclose_max={max(r['disclose_ts'] for r in sub)} announce_max={max(r['announce_date'] for r in sub)} "
      f"signal_max={max(r['signal_date'] for r in sub)} (4754 cache max date 2026-12-07 predecessor figure)")

ann1 = sum((d(r["announce_date"]) - d(r["disclose_ts"])).days == 1 for r in sub)
post_intra = sum(r["bucket"] in ("post", "intra") for r in sub)
print(f"[summary] announce_eq_disclose_plus1={ann1}/{len(sub)}={pct(ann1,len(sub))} "
      f"bucket_post_or_intra_next_tday_signal={post_intra}/{len(sub)}={pct(post_intra,len(sub))} "
      f"bucket_pre_same_day_signal={len(sub)-post_intra}/{len(sub)}={pct(len(sub)-post_intra,len(sub))}")

print("\nreturns_tested=0 parameter_scan=0 network_calls=0 pickle_loaded=0 formal_pass=0")
