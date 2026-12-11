#!/usr/bin/env python3
"""479 cold-pool rule sensitivity. Reuses 62-deep engine formulas verbatim
(D+gate lag1: r20 top40% & amt20 bottom20% & off60 bottom20%, K=8, hold10,
T signal -> T+1 close buy, gate main-board EQW > MA20, seeds 0..29,
flat round-trip cost per slot). Only eligibility / candidate mask changes.

Clean caliber (primary):
 - raw price = bs_aligned_v2 close_bs (panel C is adjusted: C/close_bs median 1,
   p10 0.83 early -> 62's Cf>=3 is an ADJUSTED-price gate, labelled misaligned).
 - mcap = close_bs * totalShare/liqaShare, shares point-in-time pubDate<=T.
 - earnings non-loss point-in-time pubDate<=T (+entry-day recheck), missing=pass
   unless variant says missing=exclude.
Misaligned diagnostics (labelled, never for decisions): adjusted-price gates,
filter-only (percentile denominator not recomputed), statDate<=T (unpublished),
latest-ever financials (future), no entry recheck.
Trials: every variant below counts; prior ~15,000-set selection behind 62 noted.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
      + data/fin_bs.parquet (venv python for pyarrow). Window 2021-01-04..2026-11-30.
"""
import os, datetime as dt
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} C/RAW pct10/50/90="
      f"{np.nanpercentile(C/RAW,[10,50,90]).round(4)}", flush=True)

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
RAWf = RAW.copy()
for t in range(1, T):
    RAWf[t] = np.where(np.isfinite(RAWf[t]) & (RAWf[t] > 0), RAWf[t], RAWf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig_no_price = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def elig_of(price_arr, thr):
    return base_elig_no_price & (price_arr >= thr)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
def cand_of(el):
    return el & (pct(r20, el) > 0.6) & (pct(amt20, el) <= 0.2) & (pct(off60, el) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} {e-s+1} days", flush=True)

# ---------- fin_bs point-in-time grids ----------
fin = pd.read_parquet(f"{W}/data/fin_bs.parquet")
fin["code"] = fin["code"].str.replace(".", "", regex=False)
codes = {x: i for i, x in enumerate(syms)}
fin["si"] = fin["code"].map(codes); fin = fin[fin["si"].notna()].copy()
for c in ["netProfit","epsTTM","roeAvg","npMargin","totalShare","liqaShare"]:
    fin[c] = pd.to_numeric(fin[c], errors="coerce")
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
def grid(field, date_col="pubDate", subset=None):
    f = fin if subset is None else fin[subset]
    eff = np.searchsorted(day_ord, [pd.Timestamp(x).toordinal() for x in f[date_col]])
    si = f["si"].to_numpy(dtype=int); val = f[field].to_numpy(dtype=float)
    ok = (eff < T) & np.isfinite(val)
    eff, si, val = eff[ok], si[ok], val[ok]
    order = np.lexsort((np.arange(len(eff)), eff))  # later rows win same day
    g = np.full((T, N), np.nan); g[eff[order], si[order]] = val[order]
    for t in range(1, T):
        miss = ~np.isfinite(g[t]); g[t, miss] = g[t-1, miss]
    return g
NP = grid("netProfit"); EPS = grid("epsTTM"); ROE = grid("roeAvg"); NPM = grid("npMargin")
TOT = grid("totalShare"); LIQ = grid("liqaShare")
NP_STAT = grid("netProfit", "statDate")                       # misaligned lookahead
NP_ANN = grid("netProfit", subset=fin["statDate"].str[5:7] == "12")
NP_STRICT = np.vstack([np.full((1, N), np.nan), NP[:-1]])    # pubDate<T
NP_EVER = np.tile(np.where(np.isfinite(NP[-1]), NP[-1], np.nan), (T, 1))  # future
print(f"FIN rows={len(fin)} pub {fin.pubDate.min()}..{fin.pubDate.max()} "
      f"NP cover@2021={np.isfinite(NP[s]).mean():.3f} @end={np.isfinite(NP[e]).mean():.3f} "
      f"TOT cover@end={np.isfinite(TOT[e]).mean():.3f}", flush=True)

# ---------- slot engine (62 verbatim + elig_entry) ----------
def run(mask_, elig_entry, start="2021-01-04", end="2026-11-30",
        costs=(0.0025, 0.005, 0.01), nsim=30, K=8, Hd=10):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig_entry[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc))
        tl = 0
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; tl += 1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0:
                    v[j] = cap[j]*(1 + P[t, hold[j]]/P[ent[j], hold[j]]-1)
            eq[t-s0] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk-1).min(0); ntr[k] = tl; curves.append(eq)
    return dict(fin=fin_, mdd=mdd, ntr=ntr, curves=np.array(curves), s=s0, e=e0)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (round(float(np.median(f)),3), round(float(np.percentile(f,10)),3),
            round(float(np.percentile(f,90)),3), round(float(np.median(o["mdd"][:,ci])),3),
            int(np.median(o["ntr"])))
def weekly_t(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    dd = days[o["s"]:o["e"]+1]; lr = np.diff(np.log(cur)); wk, bw = {}, {}
    br = mret[o["s"]+1:o["e"]+1]
    for i, ds in enumerate(dd[1:]):
        key = dt.date.fromisoformat(ds).isocalendar()[:2]
        wk[key] = wk.get(key, 0)+lr[i]; bw[key] = bw.get(key, 0)+br[i]
    keys = sorted(wk); a = np.array([wk[k] for k in keys]); b = np.array([bw[k] for k in keys])
    dif = a-b; t = dif.mean()/(dif.std(ddof=1)/np.sqrt(len(dif)))
    from math import erf, sqrt
    p = 2*(1-0.5*(1+erf(abs(t)/sqrt(2))))  # normal approx, n~303wk
    return round(float(t),2), round(float(p),4), len(keys)

# ---------- variants ----------
elig_adj3, elig_raw3 = elig_of(Cf, 3), elig_of(RAWf, 3)
cand_adj3, cand_raw3 = cand_of(elig_adj3), cand_of(elig_raw3)
r20p_raw = pct(r20, elig_raw3); amtp_raw = pct(amt20, elig_raw3); offp_raw = pct(off60, elig_raw3)
mcap_tot = RAWf*TOT; mcap_liq = RAWf*LIQ
mct_p = pct(np.where(np.isfinite(mcap_tot), mcap_tot, np.nan), elig_raw3)
mcl_p = pct(np.where(np.isfinite(mcap_liq), mcap_liq, np.nan), elig_raw3)
def nonloss(g, missing_pass=True):
    return (g >= 0) | (~np.isfinite(g) if missing_pass else False)
VARIANTS = []  # (name, caliber, mask, elig_entry)
def add(name, cal, mask_, elig_entry): VARIANTS.append((name, cal, mask_, elig_entry))
add("base62_adjP3", "错位(62原口径)", cand_adj3, elig_adj3)
add("rawP3_anchor", "干净", cand_raw3, elig_raw3)
for thr in (4, 5):
    el = elig_of(RAWf, thr); add(f"rawP{thr}", "干净", cand_of(el), el)
for thr in (4, 5):
    el = elig_of(Cf, thr); add(f"adjP{thr}", "错位-复权价", cand_of(el), el)
for thr in (4, 5):
    add(f"filteronly_adjP{thr}", "错位-仅过滤不重算分位",
        cand_adj3 & (Cf >= thr), elig_adj3 & (Cf >= thr))
# mcap quantile on rawP3 universe: replace amt20-bottom20 or add cap
for q in (0.10, 0.20, 0.30):
    add(f"mcapTot_replace_q{int(q*100)}", "干净",
        elig_raw3 & (r20p_raw > 0.6) & (mct_p <= q) & (offp_raw <= 0.2), elig_raw3)
add("mcapFloat_replace_q20", "干净",
    elig_raw3 & (r20p_raw > 0.6) & (mcl_p <= 0.2) & (offp_raw <= 0.2), elig_raw3)
for q in (0.30, 0.50):
    add(f"mcapTot_add_q{int(q*100)}", "干净", cand_raw3 & (mct_p <= q), elig_raw3)
add("mcapFloat_add_q30", "干净", cand_raw3 & (mcl_p <= 0.30), elig_raw3)
# earnings non-loss on rawP3
for name, g, mp in [("earn_NP_pub", NP, True), ("earn_NP_pub_missExcl", NP, False),
                    ("earn_EPS_pub", EPS, True), ("earn_ROE_pub", ROE, True),
                    ("earn_NPMargin_pub", NPM, True), ("earn_NPannual_pub", NP_ANN, True),
                    ("earn_NP_pubStrictLag", NP_STRICT, True)]:
    nl = nonloss(g, mp); add(name, "干净", cand_raw3 & nl, elig_raw3 & nl)
nl = nonloss(NP) & nonloss(EPS)
add("earn_NP_and_EPS_pub", "干净", cand_raw3 & nl, elig_raw3 & nl)
el_np = elig_raw3 & nonloss(NP)
add("earn_NP_eligRecompute", "干净", cand_of(el_np), el_np)
nl = nonloss(NP_STAT); add("earn_NP_statDate", "错位-未披露前视", cand_raw3 & nl, elig_raw3 & nl)
nl = nonloss(NP_EVER); add("earn_NP_latestEver", "错位-未来财报", cand_raw3 & nl, elig_raw3 & nl)
add("earn_NP_noEntryRecheck", "错位-入场不复核", cand_raw3 & nonloss(NP), elig_raw3)

print(f"TRIALS this run={len(VARIANTS)} (incl base reproduction; costs/segments not new trials; "
      f"prior selection ~15000 sets behind 62, see 62-deep)", flush=True)
anchor = cand_raw3[s:e]
rows = []
for name, cal, mask_, elig_entry in VARIANTS:
    o = run(mask_, elig_entry)
    seg1 = summ(run(mask_, elig_entry, end="2023-12-29", costs=(0.005,)), 0)
    seg2 = summ(run(mask_, elig_entry, start="2024-01-02", costs=(0.005,)), 0)
    c05, c025, c10 = summ(o, 1), summ(o, 0), summ(o, 2)
    cand_day = mask_[s:e].sum(1); elig_day = elig_entry[s:e].sum(1)
    inter = (mask_[s:e] & anchor).sum(); union = (mask_[s:e] | anchor).sum()
    wt = weekly_t(o)
    row = dict(name=name, cal=cal, med=c05[0], p10=c05[1], p90=c05[2], mdd=c05[3], ntr=c05[4],
               med025=c025[0], med10=c10[0], seg1=seg1[0], seg1p10=seg1[1],
               seg2=seg2[0], seg2p10=seg2[1], cand_med=float(np.median(cand_day)),
               cand_mean=round(float(cand_day.mean()),1), elig_med=float(np.median(elig_day)),
               jaccard=round(float(inter/union),3) if union else None,
               wt=wt[0], wp=wt[1])
    rows.append(row); print("VAR", row, flush=True)

# bench
lv = np.cumprod(1+mret[s+1:e+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH mainEQW fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}", flush=True)
import json; print("JSON", json.dumps(rows, ensure_ascii=False))
