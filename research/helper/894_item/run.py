#!/usr/bin/env python3
"""894: 889 A95 2026 signal concentration - monthly distribution, descriptive only.
Signal build copied verbatim from research/helper/882_item/run.py 438 engine
(A95 arm only); no param change, trials=0. Anchors: total 247, 2026 85 (34.41%),
yearly 27/64/12/33/26/85. Month = entry month (t). Paper only."""
import os, hashlib
from collections import Counter
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace/18w-work")
EXP = {"cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
       "bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    print(f"MANIFEST {os.path.basename(f)} sha256={h} match_original={h == EXP[os.path.basename(f)]}")
    assert h == EXP[os.path.basename(f)]
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)  # A95 arm, verbatim
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
stages = dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"], 0); sig = {}
for t in range(max(2, s0), e0):
    a = LU[t-1]; stages["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); stages["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); stages["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        stages["open_band_9697"] += int(len(keep))
        if len(keep): sig[t] = keep.astype(int)
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items()))
total = sum(len(v) for v in sig.values())
yc = Counter(); mc = Counter(); dc = Counter()
for t, idx in sig.items():
    yc[days[t][:4]] += len(idx); mc[days[t][:7]] += len(idx); dc[days[t][:4]] += 1
print(f"ANCHOR A95 signals={total} days={len(sig)} orig=247/186 match={total==247 and len(sig)==186}")
for y in sorted(yc): print(f"YEAR {y} signals={yc[y]} share_total={yc[y]/total:.4f} entry_days={dc[y]} sig_per_day={yc[y]/dc[y]:.3f}")
assert [yc[str(y)] for y in range(2021,2027)] == [27,64,12,33,26,85], "yearly anchor mismatch vs 882"
n26 = yc["2026"]; print(f"2026 share={n26}/{total}={n26/total:.4f} (889: 0.3441)")
m26 = [(f"2026-{m:02d}", mc.get(f"2026-{m:02d}",0)) for m in range(1,13)]
cum = 0
for k, v in m26:
    cum += v
    print(f"MONTH {k} signals={v} share_2026={v/n26:.4f} share_total={v/total:.4f} cum_2026={cum} cum_share_2026={cum/n26:.4f}")
mx = max(m26, key=lambda x: x[1]); srt = sorted([v for _,v in m26], reverse=True)
print(f"2026 max_month={mx[0]} n={mx[1]} share_2026={mx[1]/n26:.4f} share_total={mx[1]/total:.4f}")
print(f"2026 top2={sum(srt[:2])} share_2026={sum(srt[:2])/n26:.4f} top3={sum(srt[:3])} share_2026={sum(srt[:3])/n26:.4f} nonzero_months={sum(v>0 for _,v in m26)}/12 (Dec incomplete: entry<=2026-11-27)")
hhi26 = sum((v/n26)**2 for _,v in m26)
print(f"2026 monthly HHI={hhi26:.4f} eff_months={1/hhi26:.2f} (uniform11mo HHI={1/11:.4f})")
# full-period monthly对照
allm = sorted(mc.items()); mxa = max(allm, key=lambda x: x[1])
print(f"FULL months_with_signal={len(allm)} max_month={mxa[0]} n={mxa[1]} share_total={mxa[1]/total:.4f}")
for y in range(2021,2027):
    ms = [(f"{y}-{m:02d}", mc.get(f"{y}-{m:02d}",0)) for m in range(1,13)]
    my = max(ms, key=lambda x: x[1]); ny = yc[str(y)]
    hh = sum((v/ny)**2 for _,v in ms) if ny else 0
    print(f"YEARMAX {y} max_month={my[0]} n={my[1]} share_year={my[1]/ny:.4f} share_total={my[1]/total:.4f} HHI={hh:.4f} eff_months={1/hh:.2f} nonzero={sum(v>0 for _,v in ms)}/12")
print("DONE trials=0 descriptive only, no param change, paper only")
