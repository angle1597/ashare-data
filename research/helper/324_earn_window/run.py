#!/usr/bin/env python3
"""Item 324: strategy 62 + earnings-disclosure-window avoidance (no buy in the
5 trading days before disclosure). Engine/data identical to items 62/292/310
(cache_full5_v2 + bs_aligned_v2 point-in-time isST; cold r20 pct>0.6 &
amt20 pct<=0.2 & off60 pct<=0.2, gate main EQW>20d MA, 8 slots, T signal /
T+1 close buy, hold 10d close sell defer sealed-limit-down/suspension,
costs 0.25/0.5/1% round-trip, 30 paired seeds rng seed=k).

Disclosure dates: LOCAL data available = fin_bs.parquet pubDate (actual
publication date, 110761 rows, 3397 codes, 2018-04-04..2026-11-02).
CRITICAL point-in-time caveat, frozen before running: the ACTUAL future
pubDate is NOT knowable 5 days ahead from this file (no scheduled/
appointment disclosure date field exists locally; whether an appointment
date was public is 未核实). Hence three arms, labelled honestly:
  base          : 62 unchanged.
  oracle5       : exclude candidate if a disclosure trading-day index d
                  (first trading day >= pubDate) satisfies 1<=d-entry<=5.
                  LOOKAHEAD diagnostic / upper bound only, NOT tradable
                  as specified from local data.
  pit_pred5     : tradable PIT proxy. Predicted disclosure date = same
                  fiscal quarter (statDate month-day) prior-year pubDate
                  shifted +1 calendar year, mapped to first trading day
                  >= that date; exclude if 1<=pred_idx-entry<=5. Uses only
                  information known at entry (prior-year pubDate). No
                  actual current-quarter pubDate is consulted.
  oracle_shift30: placebo, exclude if 26<=d-entry<=30 (same width, oracle).
Avoidance = candidate removed from that day's cold pool before the random
pick (slot fills from remaining pool; cash if pool empty), same seeds.
Trials: 1 rule x 4 arms, no parameter search (window 5d as tasked).
"""
import os, hashlib, datetime as dt, math
import numpy as np, pandas as pd

def _betacf(a, b, x):
    qab, qap, qam = a+b, a+1, a-1
    c, d = 1.0, 1-qab*x/qap
    d = 1/max(d, 1e-300); h = d
    for m in range(1, 200):
        m2 = 2*m
        for aa in (m*(b-m)*x/((qam+m2)*(a+m2)), -(a+m)*(qab+m)*x/((a+m2)*(qap+m2))):
            d = 1+aa*d; d = 1/max(d, 1e-300) if d != 0 else 1e300
            c = 1+aa/c; c = c if c != 0 else 1e-300
            de = d*c; h *= de
        if abs(de-1) < 3e-12: break
    return h
def ttest_1samp(x):
    x = np.asarray(x, float); n = len(x)
    t = x.mean()/(x.std(ddof=1)/np.sqrt(n)); df = n-1
    xb = df/(df+t*t)
    bt = math.exp(math.lgamma(df/2+0.5)-math.lgamma(df/2)-math.lgamma(0.5)
                  + (df/2)*math.log(xb) + 0.5*math.log(1-xb))
    p = bt*_betacf(df/2, 0.5, xb)/(df/2) if xb < (df/2+1)/(df/2+2.5) else 1-bt*_betacf(0.5, df/2, 1-xb)/0.5
    return float(t), float(min(max(p, 0.0), 1.0))

W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/fin_bs.parquet"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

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
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_entry_days={int(above[S:E].sum())}/{(E-S)}")

# ---- disclosure windows ----
fin = pd.read_parquet(f"{W}/data/fin_bs.parquet")
fin["sym"] = fin["code"].str.replace(".", "", regex=False)  # sh.600000 -> sh600000
sidx = {s: i for i, s in enumerate(syms)}
fin = fin[fin["sym"].isin(sidx)].copy()
print(f"FIN rows={len(fin)} codes={fin['code'].nunique()} pubDate {fin['pubDate'].min()}..{fin['pubDate'].max()} "
      f"syms_covered={fin['sym'].nunique()}/{N} main_syms_covered={len(set(fin['sym']) & set(np.array(syms)[main]))}/{int(main.sum())}")
day_arr = np.array(days)
def to_tidx(datestr):
    """first trading day >= datestr, or None if beyond sample"""
    j = int(np.searchsorted(day_arr, datestr))
    return j if j < T else None

def build_avoid(pairs, lo, hi):
    """pairs: list of (disclosure_tidx, sym_idx). avoid[t,i]=True if lo<=d-t<=hi."""
    avoid = np.zeros((T, N), bool)
    for dd, i in pairs:
        a, b = max(dd-hi, 0), dd-lo
        if b >= 0:
            avoid[a:b+1, i] = True
    return avoid

oracle_pairs, seen = [], set()
for sym, pub in zip(fin["sym"], fin["pubDate"]):
    j = to_tidx(str(pub)[:10])
    if j is not None and (j, sidx[sym]) not in seen:
        seen.add((j, sidx[sym])); oracle_pairs.append((j, sidx[sym]))
# PIT predicted: prior-year same-quarter pubDate + 1 calendar year.
# A prediction for year Y uses only the year Y-1 row (known at entry in Y).
pred_pairs, seenp = [], set()
for sym, pub, stat in zip(fin["sym"], fin["pubDate"], fin["statDate"]):
    pub_d = dt.date.fromisoformat(str(pub)[:10])
    try:
        pred_d = pub_d.replace(year=pub_d.year+1)
    except ValueError:  # Feb 29
        pred_d = pub_d.replace(year=pub_d.year+1, day=28)
    j = to_tidx(pred_d.isoformat())
    if j is not None and (j, sidx[sym]) not in seenp:
        seenp.add((j, sidx[sym])); pred_pairs.append((j, sidx[sym]))
print(f"DISCLOSURE_EVENTS oracle={len(oracle_pairs)} pit_predicted={len(pred_pairs)}")
# prediction accuracy diagnostic (uses actuals only to REPORT error, not to trade)
fin["stat_y"] = fin["statDate"].str[:4].astype(int); fin["stat_md"] = fin["statDate"].str[5:]
key = {(r.sym, r.stat_y, r.stat_md): r.pubDate for r in fin.itertuples()}
errs = []
for r in fin.itertuples():
    prev = key.get((r.sym, r.stat_y-1, r.stat_md))
    if prev is not None:
        pd_ = dt.date.fromisoformat(str(prev)[:10])
        try: pd_ = pd_.replace(year=pd_.year+1)
        except ValueError: pd_ = pd_.replace(year=pd_.year+1, day=28)
        errs.append((dt.date.fromisoformat(str(r.pubDate)[:10]) - pd_).days)
errs = np.array(errs)
print(f"PRED_ERROR actual-predicted calendar days: n={len(errs)} med={np.median(errs):.0f} "
      f"p10={np.percentile(errs,10):.0f} p90={np.percentile(errs,90):.0f} share_|err|<=7={np.mean(np.abs(errs)<=7):.4f}")

AVOID = {
    "base": None,
    "oracle5_LOOKAHEAD": build_avoid(oracle_pairs, 1, 5),
    "pit_pred5": build_avoid(pred_pairs, 1, 5),
    "oracle_shift30_placebo": build_avoid(oracle_pairs, 26, 30),
}
# funnel: gate-open cold candidates excluded by each arm
for tag, av in AVOID.items():
    if av is None: continue
    tot = exc = 0
    for t in range(S, E):
        if above[t]:
            idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            tot += len(idx); exc += int(av[t, idx].sum())
    print(f"FUNNEL {tag}: gate-open cold candidates={tot} excluded={exc} share={exc/max(tot,1):.4f}")

def run(avoid=None, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, start=S, end=E):
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if avoid is not None and len(idx):
            idx = idx[~avoid[t, idx]]
        if len(idx): cold[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, end-start+1)); trades = []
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
                    if start == S: trades.append((ent[j], i, r))
            if t < end and above[t] and cold[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cold[t] if i not in held]
                    if cl:
                        pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0); occ[k, t-start] = sum(1 for h in hold if h >= 0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = tl
        curves.append(eq)
    return dict(fin=fin_, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, trades=trades)

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), mdd_med=round(float(np.median(o["mdd"][:, ci])), 3),
                ntr=int(np.median(o["ntr"])))

res = {}
for tag, av in AVOID.items():
    o = run(av); res[tag] = o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} occ_mean={o['occ'].mean():.2f}", flush=True)

base = res["base"]
for tag in AVOID:
    if tag == "base": continue
    o = res[tag]
    for ci, cl in ((0, '0.25%'), (1, '0.5%'), (2, '1%')):
        dd_ = o['fin'][:, ci]-base['fin'][:, ci]
        print(f"PAIRED {tag}-base cost {cl}: diff_med={np.median(dd_):.3f} ratio_med={np.median(o['fin'][:,ci]/base['fin'][:,ci]):.3f} "
              f"share_seeds_above_base={np.mean(dd_>0):.3f}")

# event layer: baseline filled trades inside each window vs outside (gross, pooled seeds)
tr = base["trades"]
print(f"BASE_TRADES pooled={len(tr)}")
for tag, av in AVOID.items():
    if av is None: continue
    inw = np.array([av[e, i] for e, i, r in tr]); rr = np.array([r for e, i, r in tr])
    print(f"EVENT {tag}: in_window n={int(inw.sum())} share={inw.mean():.4f} gross_mean_in={rr[inw].mean():.4f} "
          f"gross_med_in={np.median(rr[inw]):.4f} win_in={np.mean(rr[inw]>0):.4f} | out n={int((~inw).sum())} "
          f"gross_mean_out={rr[~inw].mean():.4f} gross_med_out={np.median(rr[~inw]):.4f} win_out={np.mean(rr[~inw]>0):.4f}")

dd = np.array(days[S:E+1])
for tag in AVOID:
    cur = res[tag]['curves'][:, :, 1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, av in AVOID.items():
        o = run(av, start=s0, end=e0)
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(o,1)}", flush=True)

def weekly(o, ci=1):
    cur = o['curves'][:, :, ci]; out = {}
    lr = np.diff(np.log(cur), axis=1)
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0)+lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wb = weekly(base); wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0)+mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
for tag in AVOID:
    w = weekly(res[tag])
    t1, p1 = ttest_1samp(w.mean(1)-br)
    line = f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag != "base":
        t2, p2 = ttest_1samp(w.mean(1)-wb.mean(1))
        line += f" | vs base: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    print(line)
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print("NOTE: oracle5 uses future actual pubDate = LOOKAHEAD upper bound only; pit_pred5 is the tradable PIT proxy; "
      "scheduled/appointment disclosure dates not in local data (未核实); pubDate mapped to first trading day >= pubDate; "
      "disclosure-day itself (d-entry=0) not excluded; pooled trades overlap seeds, not independent; paper only.")
print("TRIALS 1 rule x 4 arms (base/oracle5/pit_pred5/placebo), window 5d as tasked, no search")
