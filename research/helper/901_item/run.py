#!/usr/bin/env python3
"""901: 896 funnel late-stage conversion decomposition by year/segment.
Descriptive only, trials=0, no param change, no new rule, paper only.
Signal build / funnel copied verbatim from 896 run.py (894 A95):
LU R>=0.095, prev-day LU, no LU in prior 2nd day, main-board valid non-ST
price>=3, rp60<=0.5, open band [0.96,0.97]. Anchors total 247,
yearly 27/64/12/33/26/85. Window entry days t in [2021-01-04, 2026-11-27]
(loop range of 896); 2026 incomplete.
Decomposition: sig/day = (lu_prev/day) * c_no_lu_prev2 * c_main * c_rp60 * c_open
where c_X = stage_X / previous stage. Ratio 2026 vs 2021-25 pool factored
into the 5 factor ratios; log shares sum to 100%."""
import os, hashlib, math
from collections import Counter, defaultdict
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
stage_names = ["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"]
stages = dict.fromkeys(stage_names, 0); sig = {}
ystage = defaultdict(lambda: dict.fromkeys(stage_names, 0))
yday = Counter()
for t in range(max(2, s0), e0):
    y = days[t][:4]; yday[y] += 1
    a = LU[t-1]; stages["lu_prev"] += int(a.sum()); ystage[y]["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum()); ystage[y]["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); stages["main_valid_nonST_price3"] += int(a.sum()); ystage[y]["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); stages["rp60_le05"] += int(a.sum()); ystage[y]["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        stages["open_band_9697"] += int(len(keep)); ystage[y]["open_band_9697"] += int(len(keep))
        if len(keep): sig[t] = keep.astype(int)
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items()))
total = sum(len(v) for v in sig.values())
yc = Counter()
for t, idx in sig.items(): yc[days[t][:4]] += len(idx)
print(f"ANCHOR A95 signals={total} days={len(sig)} orig=247/186 match={total==247 and len(sig)==186}")
assert total == 247 and len(sig) == 186
assert [yc[str(y)] for y in range(2021,2027)] == [27,64,12,33,26,85], "yearly anchor mismatch vs 894/896"
print(f"ANCHOR yearly signals={[yc[str(y)] for y in range(2021,2027)]} orig=[27,64,12,33,26,85] match=True")
win = list(range(max(2, s0), e0))
print(f"WINDOW entry_days {days[win[0]]}..{days[win[-1]]} n={len(win)} (2026 incomplete, Dec out of window)")

def agg(years):
    st = {k: sum(ystage[str(y)][k] for y in years) for k in stage_names}
    nd = sum(yday[str(y)] for y in years)
    return nd, st

def factors(nd, st):
    # f0 = lu_prev/day; f1..f4 = stage/prev stage
    return [st["lu_prev"]/nd,
            st["no_lu_prev2"]/st["lu_prev"],
            st["main_valid_nonST_price3"]/st["no_lu_prev2"],
            st["rp60_le05"]/st["main_valid_nonST_price3"],
            st["open_band_9697"]/st["rp60_le05"]]

factor_names = ["lu_prev_per_day","c_no_lu_prev2","c_main_valid_nonST_price3","c_rp60_le05","c_open_band_9697"]
periods = [(str(y), [y]) for y in range(2021,2027)] + [
    ("2021-23", [2021,2022,2023]), ("2024-26", [2024,2025,2026]),
    ("2021-25pool", [2021,2022,2023,2024,2025]), ("2026_vs_pool", [2026])]
data = {}
for label, years in periods:
    nd, st = agg(years); f = factors(nd, st); data[label] = (nd, st, f)
    prod = math.prod(f); rate = st["open_band_9697"]/nd
    tag = " *incomplete" if label == "2026" else ""
    print(f"PERIOD {label}{tag} entry_days={nd} " + " ".join(f"{k}={st[k]}" for k in stage_names)
          + f" sig_rate_per_day={rate:.4f}")
    print(f"  FACTORS {label} " + " ".join(f"{n}={v:.4f}" for n, v in zip(factor_names, f))
          + f" product={prod:.4f} check_prod_eq_rate={abs(prod-rate)<1e-12}")
    print(f"  PERDAY {label} " + " ".join(f"{k}={st[k]/nd:.3f}/day" for k in stage_names))

# ratio decomposition: 2026 vs 2021-25 pool; also 2024-26 vs 2021-23; 2026 vs each segment
for num_label, den_label in [("2026","2021-25pool"), ("2024-26","2021-23"), ("2026","2021-23"), ("2026","2024-26")]:
    ndn, stn, fn = data[num_label]; ndd, std_, fd = data[den_label]
    ratios = [a/b for a, b in zip(fn, fd)]
    rate_ratio = (stn["open_band_9697"]/ndn)/(std_["open_band_9697"]/ndd)
    prod_ratio = math.prod(ratios)
    print(f"DECOMP {num_label}/{den_label} sig_rate_ratio={rate_ratio:.4f} product_of_factor_ratios={prod_ratio:.4f} "
          f"check_match={abs(prod_ratio-rate_ratio)<1e-9}")
    ln_total = math.log(rate_ratio)
    for n, r in zip(factor_names, ratios):
        print(f"  FACTOR_RATIO {num_label}/{den_label} {n}={r:.4f} log_share_pct={100*math.log(r)/ln_total:.2f}")
    # late-stage combined (rp60 x open) vs front (lu/day x no_lu x main)
    front = math.prod(ratios[:3]); late = math.prod(ratios[3:])
    print(f"  GROUP_RATIO {num_label}/{den_label} front3(lu_per_day*no_lu*main)={front:.4f} "
          f"late2(rp60*open)={late:.4f} front_log_share_pct={100*math.log(front)/ln_total:.2f} "
          f"late_log_share_pct={100*math.log(late)/ln_total:.2f} check_front_x_late={front*late:.4f}")

# yearly ranges for the two late conversions (context: is 2026 outside 2021-25 range?)
for i, n in enumerate(factor_names):
    vals = [data[str(y)][2][i] for y in range(2021,2026)]
    v26 = data["2026"][2][i]
    print(f"RANGE 2021-25 {n} min={min(vals):.4f} median={np.median(vals):.4f} max={max(vals):.4f} "
          f"2026={v26:.4f} ratio_vs_median={v26/np.median(vals):.4f} ratio_vs_max={v26/max(vals):.4f} "
          f"2026_above_2021-25_max={v26>max(vals)}")
print("DONE trials=0 descriptive only, no param change, no new rule, paper only")
