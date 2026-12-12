#!/usr/bin/env python3
"""532 cold pool x listing age (<1y / 1-3y / >=3y).
Listing date source: data/meta.csv ipoDate (baostock-style snapshot, code/name/
ipoDate/outDate/type/status), joined by 6-digit code; panels cache_full5_v2/
bs_aligned_v2 have NO listing-date field. Age at signal day s = calendar days
(s - ipoDate); bands LT1 <365, Y1_3 [365,1095), GE3 >=1095 (predefined by task,
no threshold search). Missing ipoDate -> band -1, excluded from band arms,
counted and reported (unverified). elig requires nhist>=120 traded days, so
LT1 effectively ~0.5-1y. Clean calibre 478/501/518: elig[s]
r20>0.6 & amt20<=0.2 & off60<=0.2, gate above[s], t=s+1 close buy skip
sealed-limit/susp, hold10 close sell defer sealed-down/susp, K=8 slot-equal,
seeds0..29, baseline must reproduce 1.9264 @0.5%. Paper only, no orders."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
         f"{W}/data/meta.csv"]
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
print(f"ENV numpy={np.__version__} pandas={pd.__version__} scipy={stats.__name__}")
d = np.load(FILES[0], allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]; T, N = C.shape
bs = np.load(FILES[1], allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)} -> no listing-date field in panels; meta.csv ipoDate used (see IPO lines)")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}; S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
base_n = int(elig[S-1:E-1].sum()); print(f"FUNNEL elig_signal_stockdays={base_n} per_day={base_n/(E-S-1):.1f}")
print(f"FUNNEL mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} "
      f"zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1); gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())}/{int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")

# ---------- listing age from meta.csv ipoDate ----------
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str, keep_default_na=False)
meta["code6"] = meta["code"].str.replace(".", "", regex=False).str[-6:]
ipo_of = dict(zip(meta.code6, meta.ipoDate)); out_of = dict(zip(meta.code6, meta.outDate))
ipo_ord = np.full(N, np.nan)
for j, s in enumerate(syms):
    v = ipo_of.get(s[-6:], "")
    if v: ipo_ord[j] = dt.date.fromisoformat(v[:10]).toordinal()
missing = np.isnan(ipo_ord)
print(f"IPO_SOURCE meta.csv rows={len(meta)} cols={list(meta.columns)} panel_syms={N} covered={int((~missing).sum())} "
      f"missing={int(missing.sum())} missing_traded_cells={int(traded[:, missing].sum())} "
      f"ipo_range={meta.ipoDate[meta.ipoDate!=''].min()}..{meta.ipoDate.max()} "
      f"outDate_nonempty={int((meta.outDate!='').sum())} dup_code6={int(meta.code6.duplicated().sum())}")
ord_days = np.array([dt.date.fromisoformat(x).toordinal() for x in days], dtype=float)
AGE = ord_days[:, None] - ipo_ord[None, :]  # calendar days since IPO at each day, NaN unknown
BAND = np.full((T, N), -1, dtype=int)
BAND[np.isfinite(AGE) & (AGE < 365)] = 0
BAND[np.isfinite(AGE) & (AGE >= 365) & (AGE < 1095)] = 1
BAND[np.isfinite(AGE) & (AGE >= 1095)] = 2
BAND_NAMES = ["LT1", "Y1_3", "GE3"]
for k in range(3):
    e = elig[S-1:E-1] & (BAND[S-1:E-1] == k); mk = mask[S-1:E-1] & (BAND[S-1:E-1] == k)
    print(f"AGE_SUPPLY {BAND_NAMES[k]} elig_stockdays={int(e.sum())} share_elig={e.sum()/base_n:.4f} "
          f"mask_cells={int(mk.sum())} share_mask={mk.sum()/max(int(mask[S-1:E-1].sum()),1):.4f}")
print(f"AGE_SUPPLY UNKNOWN elig_stockdays={int((elig[S-1:E-1] & (BAND[S-1:E-1]==-1)).sum())} "
      f"mask_cells={int((mask[S-1:E-1] & (BAND[S-1:E-1]==-1)).sum())} (missing ipoDate, unverified)")
# cross-check: first traded day in panel vs ipoDate (left-truncation diagnostic only)
first_tr = np.where(traded.any(0), np.argmax(traded, 0), -1)
sel = (~missing) & (first_tr >= 0) & (ipo_ord >= ord_days[0])
print(f"AGE_XCHECK ipo_within_panel={int(sel.sum())} first_traded_minus_ipo_days_med="
      f"{float(np.median(ord_days[first_tr[sel]] - ipo_ord[sel])):.1f} "
      f"share_first_trade_>30d_after_ipo={float((ord_days[first_tr[sel]] - ipo_ord[sel] > 30).mean()):.4f}")

# ---------- candidates ----------
gate = np.zeros(T, bool); gate[S:E] = above[S-1:E-1]
def build_cand(sig_mask):
    cand = [None]*T; skip = 0; denom = 0
    for t in range(S, E):
        if above[t-1]:
            b = sig_mask[t-1] & traded[t]; denom += int(b.sum())
            idx = np.where(b & ~luS[t])[0]; skip += int(b.sum() - len(idx))
            if len(idx): cand[t] = idx
    return cand, skip, denom
cand_all, skip, denom = build_cand(mask)
tot = sum(len(c) for c in cand_all if c is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip_lu_or_susp={skip} skip_rate={skip/max(denom,1):.4f} "
      f"cand_from_gone={sum(int(gone[c].sum()) for c in cand_all if c is not None)} cand_days={sum(1 for c in cand_all[S:E] if c is not None)}")
cand_band = {}
for k in range(3):
    cand_band[k], sk, dn = build_cand(mask & (BAND == k))
    n = sum(len(c) for c in cand_band[k] if c is not None)
    ages = np.concatenate([AGE[t-1, cand_band[k][t]]/365.25 for t in range(S, E) if cand_band[k][t] is not None]) if n else np.array([np.nan])
    yrs_c = {}
    for t in range(S, E):
        if cand_band[k][t] is not None: yrs_c[days[t][:4]] = yrs_c.get(days[t][:4], 0) + len(cand_band[k][t])
    print(f"BAND {BAND_NAMES[k]} cand={n} share_of_clean={n/tot:.4f} cand_days={sum(1 for c in cand_band[k][S:E] if c is not None)} "
          f"skip={sk}/{dn} age_yrs p10={np.nanpercentile(ages,10):.3f} med={np.nanmedian(ages):.3f} p90={np.nanpercentile(ages,90):.3f} "
          f"cand_by_entry_year={yrs_c}")
n_missing = tot - sum(sum(len(c) for c in cand_band[k] if c is not None) for k in range(3))
ages_all = np.concatenate([AGE[t-1, cand_all[t]]/365.25 for t in range(S, E) if cand_all[t] is not None])
print(f"BAND UNKNOWN_AGE cand={n_missing} share={n_missing/tot:.4f}; ALL cand age_yrs p10={np.nanpercentile(ages_all,10):.3f} "
      f"med={np.nanmedian(ages_all):.3f} p90={np.nanpercentile(ages_all,90):.3f} finite={int(np.isfinite(ages_all).sum())}/{len(ages_all)}")
cand_rand, _, _ = build_cand(elig)

def run_port(cand, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; alloc = [None]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    gross = P[t, i]/P[ent[j], i]
                    cap[j] = alloc[j]*(gross - costs); tl += 1; hold[j] = -1; alloc[j] = None
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; alloc[j] = cap[j].copy()
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = alloc[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk - 1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)
COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
# 472 baseline
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1); r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months = {}
for t in range(S, E):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq = np.ones(E-S+1); v = 1.0
    for i, t in enumerate(range(S, E+1)):
        v *= (1 + r_b[t])
        if t == E or days[t+1][:7] != days[t][:7]: v *= (1 - rate*months.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate); pk = np.maximum.accumulate(eq); s1 = eq[di["2023-12-29"]-S]
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f}")
def weekly_vals(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0) + v
    return np.array(list(out.values()))
dd = days[S+1:E+1]
wb_gross = weekly_vals(dd, np.diff(np.log(base_curve(0.0))))
def wk_of(o):
    curves = o["curves"][:, :, 2]; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    return np.array([weekly_vals(dd, lr[i]) for i in range(lr.shape[0])]).mean(0)
def weekly_report(label, o, refs):
    wk = wk_of(o)
    for ref_wk, lab in refs:
        ex = wk - ref_wk; tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY {label}@0.5% vs {lab}: n={len(wk)} excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
    return wk
def seg_year(label, cand):
    for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
        s0 = di[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
        o = run_port(cand, range(30), start=s0, end=e0)
        print(f"SEGMENT {seg} {label} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)), flush=True)
    for y in range(2021, 2027):
        s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
        e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
        o = run_port(cand, range(30), start=s0, end=e0)
        print(f"YEAR {y} {days[s0]}..{days[e0]} {label}: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS))
              + f" occ={o['occ'].mean():.2f}", flush=True)

print("TRIALS 532: 3 listing-age bands (task-predefined <1/1-3/>=3y, no threshold search) + BASE + RAND = 5 arms x 3 costs(+gross); "
      "prior family ~15000 sets and item77 tested age priority on old calibre; banding descriptive, picking best band post hoc is selection")
arms = [("BASE_all", cand_all, range(30))] + \
       [(f"BAND_{BAND_NAMES[k]}", cand_band[k], range(30)) for k in range(3)] + \
       [("RAND_elig", cand_rand, range(1000, 1030))]
wks = {}
for lab, cand, seeds in arms:
    o = run_port(cand, seeds)
    for ci, c in enumerate(COSTS):
        print(f"FULL {lab} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
    wks[lab] = wk_of(o)
for lab, cand, seeds in arms:
    refs = [(wb_gross, "BASE472_gross")]
    if lab != "BASE_all": refs.append((wks["BASE_all"], "BASE_all"))
    if lab != "RAND_elig": refs.append((wks["RAND_elig"], "RAND_elig"))
    wk = wks[lab]
    for ref_wk, rlab in refs:
        ex = wk - ref_wk; tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY {lab}@0.5% vs {rlab}: n={len(wk)} excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
for a_, b_ in [("BAND_LT1", "BAND_Y1_3"), ("BAND_LT1", "BAND_GE3"), ("BAND_Y1_3", "BAND_GE3")]:
    ex = wks[a_] - wks[b_]; tt, pp = stats.ttest_1samp(ex, 0)
    print(f"WEEKLY_DIFF {a_}-{b_}@0.5%: excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")

# event basket per band (all clean candidates, overlapping, not independent)
def event(cand, label):
    rows = []
    for t in range(S, E):
        if cand[t] is None: continue
        for i in cand[t]:
            x = t + 10
            while x < E and not (traded[x, i] and not dnS[x, i]): x += 1
            if x >= E: continue
            rows.append((days[t], P[x, i]/P[t, i] - 1))
    g = np.array([r[1] for r in rows]); yrs = np.array([int(r[0][:4]) for r in rows])
    for cost in (0.0025, 0.005, 0.01):
        net = g - cost
        print(f"EVENT {label} cost={cost:.4f} n={len(g)} net_mean={net.mean()*100:.4f}% net_med={np.median(net)*100:.4f}% win={float((net>0).mean()):.4f}")
    net = g - 0.005
    k = int(np.ceil(0.05*len(net))); ex_top = np.sort(net)[:-k] if k else net
    print(f"EVENT {label} ex_top5pct@0.5% n={len(ex_top)} net_mean={ex_top.mean()*100:.4f}%")
    for seg, sel in [("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024)] + [(str(y), yrs == y) for y in range(2021, 2027)]:
        if sel.sum():
            print(f"EVENT_SEG {label} {seg} n={int(sel.sum())} net_mean@0.5%={net[sel].mean()*100:.4f}% win={float((net[sel]>0).mean()):.4f}")
for lab, cand, seeds in arms[:4]:
    event(cand, lab)
for lab, cand, seeds in arms[:4]:
    seg_year(lab, cand)
print("NOTE age = signal day s minus meta.csv ipoDate (calendar days); meta.csv snapshot vintage and ipoDate accuracy vs exchange records unverified; "
      "missing ipoDate counted above (band arms exclude unknown, BASE includes all); elig nhist>=120 traded days truncates LT1 to ~0.5-1y; "
      "segment/year standalone=pseudo-OOS, no true rolling OOS; slippage beyond cost unverified; Cf split-only dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s")
print("DONE")
