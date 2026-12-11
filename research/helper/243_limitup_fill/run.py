#!/usr/bin/env python3
"""Item 243: limit-up unfillable handling check for 62 (cold D+gate lag1) and W4.

Criteria (daily bars, main board 10% limit, threshold 9.5% for tick rounding):
  sealed_close : R>=9.5% and C>=H*0.999          (62's existing luS exclusion)
  one_word_lu  : R>=9.5% and H<=L*1.001          (H~=L, essentially no trade below limit)
  one_word_strict: R>=9.5% and H==L exactly
  open_lu      : O/prevC-1>=9.5%                 (opened at limit)
Fill variants, entry day = signal+1 ("next day"):
  62: close (excl sealed, baseline) / open (excl open_lu) / VWAP (excl one_word_lu)
      + allow-sealed-close (unrealistic upper bound) / excl-open_lu-close /
        excl-one_word-only-close / defer sealed candidates to next day open or VWAP
        (re-defer while still unfillable, max 5 days, then drop; deferred compete
         with fresh candidates for free slots, dedup by stock preferring deferred)
  W4: open (baseline, band -3..-4% so limit-up entry structurally impossible) /
      entry-day VWAP / delay-1-day open & VWAP sensitivity (NOT original strategy)
VWAP: amt/(V*100) is real-price VWAP (V in lots); converted to adjusted-price scale
  by *(C_adj/close_bs). Verified inside [L,H] on panel (printed below).
Engines: 62 as helper-236/62 run.py (8 slots, hold 10d, gate, 30 seeds);
  W4 as 116_deep (rp60<=0.5, open band [0.96,0.97], exit en+1 close, 1万 lot, 30 seeds).
Costs are roundtrip fractions. No parameter search; variants fixed ex ante.
"""
import os, json, math, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter, defaultdict

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); amt = bs["amt"].astype(float); close_bs = bs["close_bs"].astype(float)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz", "data/daily_bs.parquet"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
Of = np.where(np.isfinite(O), O, Cf)
sealed = traded & (R >= 0.095) & (Cf >= Hf*0.999)          # 62 luS
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
oneword_lu = traded & np.isfinite(H) & np.isfinite(L) & (R >= 0.095) & (H <= L*1.001)
oneword_strict = traded & np.isfinite(H) & np.isfinite(L) & (R >= 0.095) & (H == L)
oneword_any = traded & np.isfinite(H) & np.isfinite(L) & (H <= L*1.001)
open_ret = np.zeros_like(C); open_ret[1:] = Of[1:]/Cf[:-1]-1
open_lu = traded & np.isfinite(O) & (open_ret >= 0.095)
# VWAP in adjusted scale
with np.errstate(invalid="ignore", divide="ignore"):
    vwap = np.where(traded & (amt > 0) & (close_bs > 0), amt/(np.nan_to_num(V)*100.0)*(Cf/close_bs), np.nan)
vm = np.isfinite(vwap) & np.isfinite(H) & np.isfinite(L)
print(f"VWAP fields: amt+V present frac of traded={float(np.isfinite(vwap[traded]).mean()):.4f} "
      f"vwap inside [L,H]*(0.999,1.001) frac={float(((vwap>=L*0.999)&(vwap<=H*1.001))[vm].mean()):.4f} "
      f"median vwap/C={float(np.median((vwap/Cf)[vm])):.4f}")

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig62 = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) \
         & main & (Cf >= 3) & (~ISST)

def pct_rank(x, elig):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask62 = elig62 & (pct_rank(r20, elig62) > 0.6) & (pct_rank(amt20, elig62) <= 0.2) & (pct_rank(off60, elig62) <= 0.2)

P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")

# ---------- 62 exclusion stats ----------
opp = np.zeros((T, N), bool)   # candidate-entry opportunities before limit-up exclusion
for t in range(s0, e0):
    if above[t]: opp[t] = mask62[t-1] & traded[t] & elig62[t]
n_opp = int(opp.sum())
def share(name, flag, denom_mask=opp):
    n = int((flag & denom_mask).sum()); dn = int(denom_mask.sum())
    print(f"62_EXCL {name}: n={n} denom={dn} share={n/dn if dn else float('nan'):.4%}")
    return n
print(f"62 candidate-entry opportunities (gate-open days, before LU exclusion)={n_opp} "
      f"gate_days={int(above[s0:e0].sum())}/{e0-s0}")
share("sealed_close(current luS)", sealed)
share("one_word_lu H<=L*1.001", oneword_lu)
share("one_word_strict H==L", oneword_strict)
share("open_lu", open_lu)
share("open_lu_and_sealed", open_lu & sealed)
share("open_lu_not_sealed(opened intraday)", open_lu & ~sealed)
share("sealed_not_one_word(traded below limit intraday)", sealed & ~oneword_lu)
share("one_word_any_return", oneword_any)
elig_traded = elig62.copy(); elig_traded[:s0] = False; elig_traded[e0:] = False
share("sealed among all elig traded stock-days (context)", sealed, elig_traded)
share("one_word_lu among all elig traded (context)", oneword_lu, elig_traded)
share("open_lu among all elig traded (context)", open_lu, elig_traded)

for nm, mat in [("open/close", Of/Cf), ("vwap/close", vwap/Cf)]:
    vals = mat[opp & np.isfinite(mat)]
    print(f"62_ENTRY_PRICE {nm} on candidate opps: mean={vals.mean():.4f} median={np.median(vals):.4f}")
# ---------- 62 engine with entry-price modes ----------
def cands62(mode):
    """dict t -> list of (i, entry_price_ratio_vs_close_t)."""
    out = {}
    defer = defaultdict(list)  # arrival day -> list of (i, origin_day, tries)
    n_deferred = n_dropped = n_dup = 0
    for t in range(s0, e0):
        lst = []
        gate_ok = above[t-1] if mode in ("open_gate_lag", "vwap_gate_lag") else above[t]
        if gate_ok:
            base = mask62[t-1] & traded[t] & elig62[t]
            if mode == "close_excl_sealed": keep = base & ~sealed[t]; pr = lambda i: 1.0
            elif mode == "close_allow_sealed": keep = base; pr = lambda i: 1.0
            elif mode == "close_excl_openlu": keep = base & ~sealed[t] & ~open_lu[t]; pr = lambda i: 1.0
            elif mode == "close_excl_oneword": keep = base & ~oneword_lu[t]; pr = lambda i: 1.0
            elif mode in ("open_excl_openlu", "open_gate_lag"):
                keep = base & ~open_lu[t] & np.isfinite(O[t]); pr = lambda i, t=t: Of[t, i]/Cf[t, i]
            elif mode in ("vwap_excl_oneword", "vwap_gate_lag"):
                keep = base & ~oneword_lu[t] & np.isfinite(vwap[t]); pr = lambda i, t=t: vwap[t, i]/Cf[t, i]
            elif mode in ("defer_sealed_open", "defer_sealed_vwap"):
                keep = base & ~sealed[t]; pr = lambda i: 1.0
                for i in np.where(base & sealed[t])[0]:
                    defer[t+1].append((int(i), t, 1)); n_deferred += 1
            else: raise ValueError(mode)
            lst = [(int(i), float(pr(i))) for i in np.where(keep)[0]]
        if mode in ("defer_sealed_open", "defer_sealed_vwap") and t in defer:
            have = {i for i, _ in lst}
            for i, origin, tries in defer.pop(t):
                unfillable = (open_lu[t, i] or oneword_lu[t, i]) if mode == "defer_sealed_open" else oneword_lu[t, i]
                price_ok = np.isfinite(O[t, i]) if mode == "defer_sealed_open" else np.isfinite(vwap[t, i])
                if not traded[t, i] or unfillable or not price_ok:
                    if tries < 5 and t+1 < e0: defer[t+1].append((i, origin, tries+1))
                    else: n_dropped += 1
                    continue
                if i in have: n_dup += 1; continue
                ratio = (Of[t, i] if mode == "defer_sealed_open" else vwap[t, i]) / Cf[t, i]
                lst.append((i, float(ratio))); have.add(i)
        if lst: out[t] = lst
    if mode.startswith("defer"):
        print(f"62_DEFER {mode}: sealed candidates deferred={n_deferred} dropped_after_5={n_dropped} dup_with_fresh={n_dup}")
    return out

def run62(cands, costs=(0.0025, 0.005, 0.01), start=s0, end=e0, nsim=30, curve=False, K=8, Hd=10):
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; entry_flags = Counter()
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; entP = [1.0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); ntl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/entP[j]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
            if t < end and t in cands:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [(i, ratio) for i, ratio in cands[t] if i not in held]
                    if len(cl) > len(free):
                        pick = [cl[x] for x in rng.choice(len(cl), len(free), replace=False)]
                    else: pick = cl
                    for j, (i, ratio) in zip(free, pick):
                        hold[j] = i; entP[j] = P[t, i]*ratio; exd[j] = t+Hd
                        if k == 0:
                            entry_flags["n"] += 1
                            entry_flags["sealed"] += bool(sealed[t, i])
                            entry_flags["oneword_lu"] += bool(oneword_lu[t, i])
                            entry_flags["open_lu"] += bool(open_lu[t, i])
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/entP[j]
            eq[t-start] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, entry_flags_seed0=dict(entry_flags))
    if curve: out["curves"] = np.array(curves)
    return out

def summ62(o, ci):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 3), ntr=int(np.median(o["ntr"])))

MODES62 = ["close_excl_sealed", "open_excl_openlu", "open_gate_lag", "vwap_excl_oneword", "vwap_gate_lag",
           "defer_sealed_open", "defer_sealed_vwap",
           "close_allow_sealed", "close_excl_openlu", "close_excl_oneword"]
res62 = {}
seg_end = max(i for i, x in enumerate(days) if x <= "2023-12-29")
seg_start = days.index("2024-01-02")
for mode in MODES62:
    cands = cands62(mode)
    o = run62(cands, curve=(mode == "close_excl_sealed"))
    r = {f"cost{c}": summ62(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
    r["seg2021_23_0.5"] = summ62(run62(cands, start=s0, end=seg_end), 1)
    r["seg2024_26_0.5"] = summ62(run62(cands, start=seg_start, end=e0), 1)
    r["cand_entries_total"] = int(sum(len(v) for v in cands.values()))
    r["entry_flags_seed0"] = o["entry_flags_seed0"]
    res62[mode] = r
    print(f"62_VARIANT {mode}: {json.dumps(r)}", flush=True)
    if mode == "close_excl_sealed": base_o = o

# baseline P2 extras
cur = base_o["curves"][:, :, 1]; dts = days[s0:e0+1]; yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    i0, i1 = max(idx[0]-1, 0), idx[-1]
    rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
print(f"62_BASELINE yearly_0.5% med/p10: {yr}")
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[s0+1:e0+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
tt, pp = stats.ttest_rel(a, b)
print(f"62_BASELINE weekly t vs mainEQW: n_weeks={len(a)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench = float(lvl[e0]/lvl[s0]); bpk = np.maximum.accumulate(lvl[s0:e0+1])
print(f"BENCH mainEQW lvl[e]/lvl[s]={bench:.3f} mdd={float((lvl[s0:e0+1]/bpk-1).min()):.3f}")
# random control: gated random from elig pool, close entry excl sealed
rand_cands = {}
for t in range(s0, e0):
    if above[t]:
        idx = np.where(elig62[t-1] & elig62[t] & ~sealed[t])[0]
        if len(idx): rand_cands[t] = [(int(i), 1.0) for i in idx]
o_rc = run62(rand_cands)
print(f"62_RANDOM gated: {{ {', '.join(f'cost{c}: {summ62(o_rc, ci)}' for ci, c in enumerate((0.0025,0.005,0.01)))} }}")
print(f"62_SELECTION 0.5% med diff vs random: {res62['close_excl_sealed']['cost0.005']['med']-summ62(o_rc,1)['med']:.3f}")
cum = 1.0; parts = {}
base_cands = cands62("close_excl_sealed")
for y in range(2023, 2027):
    ys = days.index(next(x for x in days if x >= f"{y}-01-01"))
    ye = max(i for i, x in enumerate(days) if x <= (f"{y}-12-31" if y < 2026 else "2026-11-30"))
    sy = summ62(run62(base_cands, start=ys, end=ye), 1); parts[y] = sy; cum *= sy["med"]
print(f"62_ROLLING fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")

# ---------- W4 ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
pre_cand = {}   # t -> idx passing signal-day filters, before open band
for t in range(max(2, s0), e0):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand): pre_cand[t] = cand
sig = {}
for t, cand in pre_cand.items():
    op = O[t, cand]/Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): sig[t] = [int(i) for i in keep]
def flag_stats(label, pairs):
    n = len(pairs)
    for name, flag in [("sealed_close", sealed), ("one_word_lu", oneword_lu),
                       ("one_word_strict", oneword_strict), ("open_lu", open_lu)]:
        k = sum(bool(flag[t, i]) for t, i in pairs)
        print(f"W4_EXCL {label} {name}: n={k} denom={n} share={k/n if n else float('nan'):.4%}")
pre_pairs = [(t, int(i)) for t, cand in pre_cand.items() for i in cand]
sig_pairs = [(t, i) for t, idxs in sig.items() for i in idxs]
print(f"W4 pre-band candidates={len(pre_pairs)} final signals={len(sig_pairs)} signal_days={len(sig)}")
flag_stats("pre-band entry-day", pre_pairs)
flag_stats("final-signal entry-day", sig_pairs)
# signal day (t-1) one-word share, info only (no buy that day)
k = sum(bool(oneword_lu[t-1, i]) for t, i in sig_pairs)
print(f"W4_INFO final signals whose signal-day(t-1) was one_word_lu: n={k}/{len(sig_pairs)} share={k/len(sig_pairs):.4%}")
k = sum(bool(sealed[t-1, i]) for t, i in sig_pairs)
print(f"W4_INFO final signals whose signal-day(t-1) was sealed_close: n={k}/{len(sig_pairs)} share={k/len(sig_pairs):.4%}")

def exit_day(en, i, hold):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def run_w4(mode, costs=(0.0025, 0.005, 0.01), start=s0, end=e0, seeds=range(30), sig_in=None):
    """mode: open / vwap (entry day en, exit en+1) / delay_open / delay_vwap (entry en+1, exit en+2).
    Two-pass selection verbatim from 116_deep run_single (amendment A)."""
    sig_use = sig if sig_in is None else sig_in
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = start
        for en in sorted(sig_use):
            if en < start or en >= end or en < free: continue
            idx = [i for i in sig_use[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx))
            ent = en+1 if mode.startswith("delay") else en
            if ent >= T: continue
            x = exit_day(ent, i, 1)
            if x is None or x <= ent: continue
            tl.append(dict(en=en, ent=ent, ex=x, i=i)); free = x+1
        taken = []; free2 = start
        for tr in tl:
            en, ent, x, i = tr["en"], tr["ent"], tr["ex"], tr["i"]
            if en < free2: continue
            price = (vwap[ent, i] if "vwap" in mode else O[ent, i])
            if not np.isfinite(price) or price <= 0: continue
            if "vwap" in mode and oneword_lu[ent, i]: continue
            if mode == "delay_open" and (open_lu[ent, i] or oneword_lu[ent, i]): continue
            sh = int(10000//(price*100))*100
            if sh <= 0: continue
            taken.append(dict(en=en, ent=ent, ex=x, i=i, yr=int(days[en][:4]),
                              r=float(C[x, i]/price-1), f=float(sh*price/10000)))
            free2 = x+1
        runs.append(taken)
    out = {}
    for c in costs:
        terms = [float(np.prod([1+t["f"]*(t["r"]-c) for t in tr])) if tr else 1.0 for tr in runs]
        seg1 = [float(np.prod([1+t["f"]*(t["r"]-c) for t in tr if t["yr"] <= 2023])) if any(t["yr"] <= 2023 for t in tr) else 1.0 for tr in runs]
        seg2 = [float(np.prod([1+t["f"]*(t["r"]-c) for t in tr if t["yr"] >= 2024])) if any(t["yr"] >= 2024 for t in tr) else 1.0 for tr in runs]
        med_i = int(np.argsort(terms)[len(terms)//2])
        eq = peak = 1.0; mdd = 0.0
        for t in runs[med_i]:
            eq *= 1+t["f"]*(t["r"]-c); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        per_year = {}
        for y in range(2021, 2027):
            vals = [float(np.prod([1+t["f"]*(t["r"]-c) for t in tr if t["yr"] == y])) if any(t["yr"] == y for t in tr) else 1.0 for tr in runs]
            per_year[y] = round(float(np.median(vals)), 4)
        out[f"cost{c}"] = dict(med=round(float(np.median(terms)), 4), p10=round(float(np.percentile(terms, 10)), 4),
                               p90=round(float(np.percentile(terms, 90)), 4), mdd_medseed=round(float(mdd), 4),
                               seg21_23=round(float(np.median(seg1)), 4), seg24_26=round(float(np.median(seg2)), 4),
                               per_year=per_year, ntr_med=int(np.median([len(tr) for tr in runs])))
    out["_runs"] = runs
    return out

res_w4 = {}
for mode in ["open", "vwap", "delay_open", "delay_vwap"]:
    r = run_w4(mode); runs = r.pop("_runs"); res_w4[mode] = r
    print(f"W4_VARIANT {mode}: {json.dumps(r)}", flush=True)
    if mode == "open":
        taken_pairs = [(t["ent"], t["i"]) for tr in runs for t in tr]
        flag_stats("taken-trades(all seeds) entry-day", taken_pairs)
        ev = [float(C[exit_day(en, i, 1), i]/O[en, i]-1) for en, i in sig_pairs if exit_day(en, i, 1)]
        ev = np.array(ev)
        print(f"W4_EVENT n={len(ev)} mean={ev.mean():.4f} median={np.median(ev):.4f} win={float((ev>0).mean()):.3f} "
              f"t={float(ev.mean()/(ev.std(ddof=1)/math.sqrt(len(ev)))):.2f}")
# W4 random control + weekly t vs EW (median seed, 0.5%)
pool_sig = {}
for t in sig:
    U = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]
    pool_sig[t] = [int(i) for i in U]
# random: same entry days, random stock from pool (seed offset like 116)
def run_w4_random():
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(1000+sd); tl = []; free = s0
        for en in sorted(sig):
            if en < free: continue
            idx = [i for i in pool_sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append(dict(en=en, ex=x, i=i)); free = x+1
        taken = []; free2 = s0
        for tr in tl:
            en, x, i = tr["en"], tr["ex"], tr["i"]
            if en < free2: continue
            price = O[en, i]; sh = int(10000//(price*100))*100
            if sh <= 0: continue
            taken.append(dict(en=en, ent=en, ex=x, i=i, yr=int(days[en][:4]),
                              r=float(C[x, i]/price-1), f=float(sh*price/10000)))
            free2 = x+1
        runs.append(taken)
    terms = [float(np.prod([1+t["f"]*(t["r"]-0.005) for t in tr])) for tr in runs]
    return round(float(np.median(terms)), 4), int(np.median([len(tr) for tr in runs])), runs
_rm, _rn, _rruns = run_w4_random()
print(f"W4_RANDOM 0.5% median/ntr: {(_rm, _rn)}")
# weekly t: W4 median-seed (open, 0.5%) vs EW and vs random median-seed, ISO week of entry
def _wk(trades):
    out = {}
    for t in trades:
        k = dt.date.fromisoformat(days[t["en"]]).isocalendar()[:2]
        out[k] = out.get(k, 0.0) + math.log(max(1e-12, 1+t["f"]*(t["r"]-0.005)))
    return out
def _med_run(runs):
    terms = [float(np.prod([1+t["f"]*(t["r"]-0.005) for t in tr])) for tr in runs]
    return runs[int(np.argsort(terms)[len(terms)//2])]
_base_runs = run_w4("open", costs=(0.005,))["_runs"]
A = _wk(_med_run(_base_runs)); B = _wk(_med_run(_rruns))
E = {}
for t in range(s0, e0):
    k = dt.date.fromisoformat(days[t]).isocalendar()[:2]
    E[k] = E.get(k, 0.0) + math.log1p(mret[t])
for nm, other in [("EW", E), ("random", B)]:
    ks = sorted(set(A) & set(other)); diff = np.array([A[k]-other[k] for k in ks])
    print(f"W4_WEEKLY_T vs {nm}: weeks={len(ks)} mean_diff={diff.mean():.4f} "
          f"t={float(diff.mean()/(diff.std(ddof=1)/math.sqrt(len(diff)))):.2f}")
vals = np.array([vwap[en, i]/O[en, i] for en, i in sig_pairs if np.isfinite(vwap[en, i])])
print(f"W4_ENTRY_PRICE vwap/open on final signals: mean={vals.mean():.4f} median={np.median(vals):.4f} n={len(vals)}")
# rolling fixed-param yearly standalone (W4 open)
parts = {}; cum = 1.0
for y in range(2023, 2027):
    ys = days.index(next(x for x in days if x >= f"{y}-01-01"))
    ye = max(i for i, x in enumerate(days) if x <= (f"{y}-12-31" if y < 2026 else "2026-11-30"))
    r = run_w4("open", costs=(0.005,), start=ys, end=ye); r.pop("_runs")
    parts[y] = r["cost0.005"]; cum *= r["cost0.005"]["med"]
print(f"W4_ROLLING fixed-param yearly standalone 0.5%: {json.dumps(parts)} cum_product_of_medians={cum:.4f}")
print("TRIALS: 62 10 fill variants + W4 4 fill variants, fixed ex ante, 30 seeds x 3 costs; no parameter search")
print("DONE 243")
