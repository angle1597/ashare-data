#!/usr/bin/env python3
"""Item 314: correlation matrix + equal-weight / risk-parity combo of all alive
strategies per item 290 (62 cold+gate, W4 limit-up low-open, 41 equity-incentive
draft observation-grade). Daily curves reused from 304 (62 leg = 292 arm A;
41 leg = h20 calendar EW active-event portfolio) and 272/116_deep (W4 leg).
Combos predeclared, no search: EW3 = 1/3 each daily-rebalanced; RP3 =
inverse-volatility weights from trailing 252d seed-mean leg daily returns
(window ends t-1, no lookahead; first 252d EW burn-in), same weights for all
30 seed pairs (62 seed k paired with W4 seed k; 41 deterministic).
Costs 0.25/0.5/1% round-trip per leg; main board, PIT isST, T+1 conventions
inherited from leg engines. Segments/yearly = continuous-curve slices.
"""
import glob, hashlib, math, os, re, datetime as dt
from collections import defaultdict
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
for _f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {_f} {hashlib.sha256(open(_f,'rb').read()).hexdigest()}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

# ---- 62 leg: 292 arm A verbatim ----
def run62(K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, start=S, end=E):
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j] = -1; tl += 1
            if t < end and above[t]:
                cands = cold[t]
                if cands is not None:
                    free = [j for j in range(K) if hold[j] < 0]
                    if free:
                        held = set(h for h in hold if h >= 0)
                        cl = [i for i in cands if i not in held]
                        pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[k] = eq[-1]; ntr[k] = tl; curves.append(eq)
    return dict(fin=fin, ntr=ntr, curves=np.array(curves), cold=cold)

A = run62()
for ci, c in enumerate((0.0025, 0.005, 0.01)):
    f = A["fin"][:, ci]
    print(f"LEG62 cost={c} term_med={np.median(f):.3f} p10={np.percentile(f,10):.3f} "
          f"p90={np.percentile(f,90):.3f} ntr_med={np.median(A['ntr']):.0f} (292 A: 3.119/2.535/1.676)")

# ---- 41 events: 279 verbatim ----
files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
print(f"ANN files={len(files)} {os.path.basename(files[0])}..{os.path.basename(files[-1])}")
raw = pd.concat([pd.read_parquet(f, columns=["code", "title", "type_name", "notice_date",
                                              "display_time", "ei_time"]) for f in files],
                ignore_index=True)
tt_, tn = raw.title.fillna(""), raw.type_name.fillna("")
draft = raw[tn.str.contains("股权激励计划") & tt_.str.contains("草案")].copy()
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
print(f"FUNNEL draft_excl_esop={len(draft)}")
def signal_date(row):
    ts = ""
    for col in ("ei_time", "display_time"):
        v = str(row.get(col) or "").strip().replace("T", " ")
        mm = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if mm: ts = f"{mm.group(1)} {mm.group(2)}"; break
        mm = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if mm: ts = f"{mm.group(1)} 15:00:00"; break
    if not ts:
        nd = str(row.get("notice_date") or "")[:10]
        ts = f"{nd} 15:00:00" if nd else ""
    if not ts: return None, "unknown"
    dd, tm = ts[:10], ts[11:19]
    bucket = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if dd not in di: bucket = "post"
    if bucket == "pre" and dd in di: return dd, bucket
    nxt = [x for x in days if x > dd]
    return (nxt[0] if nxt else None), bucket
draft[["signal_date", "bucket"]] = draft.apply(lambda r: pd.Series(signal_date(r)), axis=1)
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
print(f"FUNNEL dedup={len(draft)}")
ci_map = {s[-6:]: i for i, s in enumerate(syms)}
ev = []  # (t0, i, code)
skips = defaultdict(int)
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci_map: skips["not_in_cal_univ"] += 1; continue
    t, i = di[sd], ci_map[r.code6]
    if t-21 < 0 or t+20 >= T: skips["incomplete20"] += 1; continue
    if not (S <= t <= E): skips["outside"] += 1; continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3: skips["prev_lt3"] += 1; continue
    if ISST[t-1, i]: skips["st"] += 1; continue
    if not main[i]: skips["non_main"] += 1; continue
    gap = O[t, i]/prev-1 if np.isfinite(O[t, i]) else np.nan
    if not (np.isfinite(gap) and -0.095 < gap < 0.095): skips["not_buyable"] += 1; continue
    if not np.isfinite(C[t+20, i]): skips["trunc_no_exit"] += 1; continue
    ev.append((t, i, r.code6))
print(f"EVENTS41 h20 buyable_computable={len(ev)} skips={dict(skips)} (279: 1846, trunc 2)")

# ---- 41 leg daily returns (calendar EW active, h=20) ----
COSTS = (0.0025, 0.005, 0.01)
def leg41(cost):
    ssum = np.zeros(T); cnt = np.zeros(T)
    for t0, i, _ in ev:
        ssum[t0] += C[t0, i]/O[t0, i]-1; cnt[t0] += 1
        seg = Cf[t0+1:t0+21, i]/Cf[t0:t0+20, i]-1
        seg = np.where(np.isfinite(seg), seg, 0.0); seg[-1] -= cost
        ssum[t0+1:t0+21] += seg; cnt[t0+1:t0+21] += 1
    r = np.where(cnt > 0, ssum/np.maximum(cnt, 1), 0.0)
    return r, cnt
r41 = {}; cnt41 = None
for c in COSTS:
    r41[c], cnt41 = leg41(c)
act = cnt41[S+1:E+1]
print(f"LEG41 active/day mean={act.mean():.2f} med={np.median(act):.0f} p90={np.quantile(act,.9):.0f} "
      f"max={act.max():.0f} zero_days={int((act==0).sum())}/{len(act)}")

# aligned daily returns t=S+1..E
# ---- W4 leg: 272/116_deep verbatim construction ----
# prev-day LU>=9.5% & day-before not, rp60<=0.5, main, PIT non-ST, prev close>=3;
# entry open in [0.96,0.97]*prevclose, exit en+1 close (defer missing/limit-down),
# single stock 1w 100-share lot, two-pass, 30 seeds; MTM curve, cost at exit.
from numpy.lib.stride_tricks import sliding_window_view as sw2
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw2(H, 60, axis=0), axis=2)
L60[59:] = np.nanmin(sw2(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60b)/(H60b-L60b)
w4_sig = {}
for t in range(2, T):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): w4_sig[t] = [int(i) for i in keep]
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed):
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(w4_sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in w4_sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1)))
        free2 = x+1
    return taken
def w4_curve(trades, s, e, cost):
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else:
                eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else:
            eq[t-s] = cur
    return eq
w4tr = [w4_trades(S, E, k) for k in range(30)]
print(f"W4 signals={sum(len(v) for t,v in w4_sig.items() if S<=t<E)} "
      f"signal_days={sum(1 for t in w4_sig if S<=t<E)} trades_med={int(np.median([len(t) for t in w4tr]))} (272: 247/186/150)")

dd = days[S+1:E+1]; bench_r = mret[S+1:E+1]
def mdd(eq):
    pk = np.maximum.accumulate(eq, axis=-1); return (eq/pk-1).min(axis=-1)
def seg_year(eq_full):
    idx = {y: [k for k, x in enumerate(dd) if x[:4] == str(y)] for y in range(2021, 2027)}
    out = {y: eq_full[idx[y][-1]+1]/eq_full[idx[y][0]]-1 for y in range(2021, 2027)}
    e23 = idx[2023][-1]+1
    return (eq_full[e23]-1, eq_full[-1]/eq_full[e23]-1), out
def weekly(r):
    lr = np.log1p(r); out = {}
    for k, x in enumerate(dd):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0.0)+lr[k]
    return np.array([out[k] for k in sorted(out)])
def report(tag, eqs):
    # eqs: (nsim, len+1) or (len+1,)
    eqs = np.atleast_2d(eqs); fin = eqs[:, -1]; md = mdd(eqs)
    print(f"{tag} term_med={np.median(fin):.3f} p10={np.percentile(fin,10):.3f} "
          f"p90={np.percentile(fin,90):.3f} mdd_med={np.median(md):.3f} mdd_p10={np.percentile(md,10):.3f}")
    segs = np.array([seg_year(e)[0] for e in eqs]); yrs = [seg_year(e)[1] for e in eqs]
    print(f"SEG {tag} 2021-23 med={np.median(segs[:,0]):.3f} p10={np.percentile(segs[:,0],10):.3f} "
          f"2024-26 med={np.median(segs[:,1]):.3f} p10={np.percentile(segs[:,1],10):.3f}")
    print(f"YEARLY {tag} med: " + " ".join(f"{y}={np.median([d_[y] for d_ in yrs]):.3f}" for y in range(2021, 2027)))

EST = 252  # risk-parity estimation window (trading days), trailing, no lookahead
for ci, c in enumerate(COSTS):
    cur62 = A["curves"][:, :, ci]
    r62 = cur62[:, 1:]/cur62[:, :-1]-1                       # seeds x len(dd)
    curW4 = np.array([w4_curve(w4tr[k], S, E, c) for k in range(30)])
    rW4 = curW4[:, 1:]/curW4[:, :-1]-1
    r41c = r41[c][S+1:E+1]
    # inverse-vol weights from seed-mean leg returns, trailing EST days ending t-1;
    # first EST days equal weight (burn-in, disclosed). Same weights all seed pairs.
    legs_mean = np.vstack([r62.mean(0), rW4.mean(0), r41c])  # 3 x len
    Wts = np.full((3, len(dd)), 1/3)
    for t in range(EST, len(dd)):
        vol = legs_mean[:, t-EST:t].std(axis=1, ddof=1)
        iv = 1.0/np.maximum(vol, 1e-9); Wts[:, t] = iv/iv.sum()
    r_ew = (r62 + rW4 + r41c[None, :])/3.0
    r_rp = Wts[0][None, :]*r62 + Wts[1][None, :]*rW4 + Wts[2][None, :]*r41c[None, :]
    def eq_of(r): return np.concatenate([np.ones((r.shape[0], 1)), np.cumprod(1+r, axis=1)], axis=1)
    eq62, eqW4 = eq_of(r62), eq_of(rW4)
    eq41 = np.concatenate([[1.0], np.cumprod(1+r41c)])
    print(f"=== COST {c} ===")
    report(f"LEG62 cost={c}", eq62)
    report(f"LEGW4 cost={c} (aligned S+1.., full-curve term_med={np.median(curW4[:,-1]):.3f})", eqW4)
    report(f"LEG41 cost={c}", eq41)
    report(f"EW3 cost={c}", eq_of(r_ew))
    report(f"RP3 cost={c}", eq_of(r_rp))
    if c == 0.005:
        names = ["62", "W4", "41", "bench"]
        series = [r62.mean(0), rW4.mean(0), r41c, bench_r]
        for freq, ss in (("daily", series), ("weekly", [weekly(s) for s in series])):
            M = np.corrcoef(np.vstack(ss))
            print(f"CORR {freq} n={len(ss[0])} order=62,W4,41,bench")
            for i, nm in enumerate(names):
                print(f"CORR {freq} {nm}: " + " ".join(f"{M[i,j]:.4f}" for j in range(4)))
        for a, b, ra, rb in (("62","W4",r62,rW4), ("62","41",r62,None), ("W4","41",rW4,None)):
            if rb is None:
                pc = np.array([np.corrcoef(ra[k], r41c)[0,1] for k in range(30)])
            else:
                pc = np.array([np.corrcoef(ra[k], rb[k])[0,1] for k in range(30)])
            print(f"CORR daily per-seed {a}_vs_{b} med={np.median(pc):.4f} p10={np.percentile(pc,10):.4f} p90={np.percentile(pc,90):.4f}")
        print("VOL daily std seedmean: " + " ".join(
            f"{nm}={s.std():.5f}" for nm, s in zip(names, series)) +
            f" EW3={r_ew.mean(0).std():.5f} RP3={r_rp.mean(0).std():.5f}")
        print("MEAN daily seedmean: " + " ".join(
            f"{nm}={s.mean():.6f}" for nm, s in zip(names, series)) +
            f" EW3={r_ew.mean():.6f} RP3={r_rp.mean():.6f}")
        print(f"RP weights est={EST}d trailing seedmean-vol, first {EST}d EW burn-in; "
              f"post-burnin mean 62={Wts[0,EST:].mean():.3f} W4={Wts[1,EST:].mean():.3f} 41={Wts[2,EST:].mean():.3f}; "
              f"med 62={np.median(Wts[0,EST:]):.3f} W4={np.median(Wts[1,EST:]):.3f} 41={np.median(Wts[2,EST:]):.3f}; "
              f"range62=[{Wts[0,EST:].min():.3f},{Wts[0,EST:].max():.3f}] "
              f"rangeW4=[{Wts[1,EST:].min():.3f},{Wts[1,EST:].max():.3f}] "
              f"range41=[{Wts[2,EST:].min():.3f},{Wts[2,EST:].max():.3f}]; "
              f"last 62={Wts[0,-1]:.3f} W4={Wts[1,-1]:.3f} 41={Wts[2,-1]:.3f}")
        wk = {nm: weekly(s) for nm, s in zip(names, series)}
        wk["EW3"] = weekly(r_ew.mean(0)); wk["RP3"] = weekly(r_rp.mean(0))
        for a in ("EW3", "RP3", "62", "W4", "41"):
            for b in ("bench", "62", "W4", "41"):
                if a == b: continue
                if a in ("62","W4","41") and b != "bench": continue
                diff = wk[a]-wk[b]; t, p = stats.ttest_1samp(diff, 0)
                print(f"WEEKLY {a}_vs_{b} n={len(diff)} mean_diff={diff.mean():.5f} t={t:.2f} p={p:.4f}")
        for tag, rcb in (("EW3", r_ew), ("RP3", r_rp)):
            fin = eq_of(rcb)[:, -1]
            print(f"PAIRED {tag} share>62={np.mean(fin>eq62[:,-1]):.3f} share>W4={np.mean(fin>eqW4[:,-1]):.3f} "
                  f"share>41term={np.mean(fin>eq41[-1]):.3f} med_diff_vs62={np.median(fin-eq62[:,-1]):.3f} "
                  f"med_diff_vsW4={np.median(fin-eqW4[:,-1]):.3f}")

lv = np.cumprod(1+bench_r); pk = np.maximum.accumulate(lv)
print(f"BENCH EW term={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f} (304: 1.346/-0.308)")
print("NOTE legs aligned returns t=S+1..E (2021-01-05..2026-11-30), equity=1 at S=2021-01-04; "
      "W4 day-S MTM excluded by alignment (full-curve terminal printed per cost).")
print("NOTE 41 leg daily-rebalanced EW active portfolio, rebalance friction beyond per-trade cost not charged 未核实; "
      "combo daily-rebalance friction also not charged 未核实; W4 mostly cash (single stock, ~150 trades).")
print("NOTE segments/yearly are continuous-curve slices, not standalone reruns.")
print("TRIALS: 3 alive legs (62,W4,41 per 290) x 2 combo schemes (EW, inv-vol RP est252) x 3 costs predeclared, no search; "
      "corr/weekly-t on seed-mean curves (62,W4) + deterministic 41.")
print("DONE 314")
