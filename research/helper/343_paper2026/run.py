#!/usr/bin/env python3
"""343: rule62 paper simulation 2026-01..data-end, daily NAV (0.5% cost) vs random baseline.
Rule verified from repo reports 334_permutation and 264_2026_segment:
 signal t-1: r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 among eligible;
 entry t close (eligible/traded/not sealed limit-up, main-EW level>20d MA gate open);
 8 slots equal weight, hold 10 trading days, exit close (sealed limit-down/suspension deferred).
Paper account starts fresh NAV=1 at 2026 first trading day close base (2025-12-31 NAV=1 row in csv);
positions still open at data end are force-closed at final close with cost (engine t==e rule).
Random baseline: same engine/gate/slots/hold/cost, candidates = all eligible (no 3 gates), 30 seeds.
Engine identical to helper-264 run62. No parameter search. T+1-executable: signal t-1, buy t close.
"""
import os, json, hashlib, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
for p in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(f"INPUT {p} sha256={h}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} DATA_END={days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig62 = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
         & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct_mat(x, elig):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask62 = elig62 & (pct_mat(r20, elig62) > 0.6) & (pct_mat(amt20, elig62) <= 0.2) \
         & (pct_mat(off60, elig62) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

COSTS = (0.0025, 0.005, 0.01)
def run62(mask_, elig, start, end, nsim=30, K=8, Hd=10, lag=1):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc))
    ntr = np.zeros(nsim); curves = []; entries = []; occ = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); oc = np.zeros(e-s+1); ntl = 0; ent_list = []
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; ent_list.append(t)
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0); oc[t-s] = sum(1 for h in hold if h >= 0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl; curves.append(eq); entries.append(ent_list); occ.append(oc)
    return dict(fin=fin_, mdd=mdd, ntr=ntr, s=s, e=e, curves=np.array(curves),
                cands=cands, entries=entries, occ=np.array(occ))

def summ(o, ci):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)),4), p10=round(float(np.percentile(f,10)),4),
                p90=round(float(np.percentile(f,90)),4),
                mdd_med=round(float(np.median(o["mdd"][:,ci])),4),
                mdd_p10=round(float(np.percentile(o["mdd"][:,ci],10)),4),
                ntr_med=int(np.median(o["ntr"])))

# full-history baseline reproduction check
full = run62(mask62, elig62, "2021-01-04", "2026-11-30")
print("FULL62 2021-01-04..2026-11-30", json.dumps({f"cost{c}": summ(full,ci) for ci,c in enumerate(COSTS)}),
      "(334/264 med 3.119/2.535/1.676)")
print("FULL62 seg2021_23 0.5%", json.dumps(summ(run62(mask62,elig62,"2021-01-04","2023-12-29"),1)),
      "seg2024_26 0.5%", json.dumps(summ(run62(mask62,elig62,"2024-01-02","2026-11-30"),1)),
      "(264: 1.175 / 2.247)")
curf = full["curves"][:,:,1]; dtsf = days[full["s"]:full["e"]+1]; yr={}
for y in range(2021,2027):
    idx=[i for i,x in enumerate(dtsf) if x[:4]==str(y)]
    rr = curf[:,idx[-1]]/curf[:,idx[0]-1]-1 if y>2021 else curf[:,idx[-1]]-1
    yr[y]=(round(float(np.median(rr)),4), round(float(np.percentile(rr,10)),4))
print("FULL62 yearly_0.5% med/p10 (continuous curve slice):", yr)
print(f"BENCH mainEQW full lvl ratio={lvl[full['e']]/lvl[full['s']]:.4f}")

# 2026 paper account, fresh start
END = days[-1]
o = run62(mask62, elig62, "2026-01-01", END)
ornd = run62(elig62, elig62, "2026-01-01", END)
s, e = o["s"], o["e"]; dts = days[s:e+1]
print(f"PAPER2026 window {dts[0]}..{dts[-1]} ndays={len(dts)} gate_open_days={int(above[s:e+1].sum())}")
cand_counts = [0 if o["cands"][t] is None else len(o["cands"][t]) for t in range(s,e+1)]
print(f"PAPER2026 entry_candidates total={sum(cand_counts)} per_day_mean={np.mean(cand_counts):.2f} "
      f"days_with_cand={sum(1 for c in cand_counts if c>0)} signal_mask_per_day={mask62[s:e+1].sum(1).mean():.2f}")
print("PAPER2026 62", json.dumps({f"cost{c}": summ(o,ci) for ci,c in enumerate(COSTS)}))
print("PAPER2026 RANDOM same-shape", json.dumps({f"cost{c}": summ(ornd,ci) for ci,c in enumerate(COSTS)}))
print(f"PAPER2026 occ_mean_slots 62={o['occ'].mean():.2f} random={ornd['occ'].mean():.2f} (of 8)")
# subperiod to 2026-11-30 (complete months) from same curves, and H1/H2 slices, monthly
cur = o["curves"][:,:,1]; curr = ornd["curves"][:,:,1]
def slice_stats(curves, d0, d1):
    idx=[i for i,x in enumerate(dts) if d0<=x<=d1]
    base = curves[:,idx[0]-1] if idx[0]>0 else np.ones(curves.shape[0])
    ret = curves[:,idx[-1]]/base-1
    seg = np.column_stack([base, curves[:,idx]]); pk=np.maximum.accumulate(seg,1)
    return dict(ret_med=round(float(np.median(ret)),4), ret_p10=round(float(np.percentile(ret,10)),4),
                ret_p90=round(float(np.percentile(ret,90)),4),
                mdd_med=round(float(np.median((seg/pk-1).min(1))),4))
for lab,d0,d1 in [("2026-01-05..2026-11-30","2026-01-01","2026-11-30"),
                  ("H1 2026-01..06","2026-01-01","2026-06-30"),
                  ("H2 2026-07..12-08","2026-07-01",END),
                  ("Dec partial 12-01..12-08","2026-12-01",END)]:
    print(f"SLICE62 {lab}", json.dumps(slice_stats(cur,d0,d1)),
          "RANDOM", json.dumps(slice_stats(curr,d0,d1)))
for mon in sorted(set(x[:7] for x in dts)):
    print(f"MONTH62 {mon}", json.dumps(slice_stats(cur,mon+"-01",mon+"-31")),
          "RANDOM_med", slice_stats(curr,mon+"-01",mon+"-31")["ret_med"],
          "gate_open", int(above[[t for t in range(s,e+1) if days[t][:7]==mon]].sum()),
          "entry_cand", int(sum(c for c,t in zip(cand_counts,range(s,e+1)) if days[t][:7]==mon)))
bench26 = lvl[e]/lvl[s-1]
print(f"BENCH2026 mainEQW {days[s-1]}..{END} ratio={bench26:.4f} ret={bench26-1:.4f} "
      f"to2026-11-30 ret={lvl[days.index('2026-11-30')]/lvl[s-1]-1:.4f}")
# daily NAV csv (0.5%)
med=np.median(cur,0); p10=np.percentile(cur,10,axis=0); p90=np.percentile(cur,90,axis=0)
rmed=np.median(curr,0); rp10=np.percentile(curr,10,axis=0); rp90=np.percentile(curr,90,axis=0)
ew = lvl[s:e+1]/lvl[s-1]
rows=[dict(date=days[s-1], nav62_med=1.0, nav62_p10=1.0, nav62_p90=1.0,
           nav_random_med=1.0, nav_random_p10=1.0, nav_random_p90=1.0, nav_mainEW=1.0,
           gate_open="", entry_candidates="", occ62_mean="")]
for i,x in enumerate(dts):
    rows.append(dict(date=x, nav62_med=round(float(med[i]),6), nav62_p10=round(float(p10[i]),6),
                     nav62_p90=round(float(p90[i]),6), nav_random_med=round(float(rmed[i]),6),
                     nav_random_p10=round(float(rp10[i]),6), nav_random_p90=round(float(rp90[i]),6),
                     nav_mainEW=round(float(ew[i]),6), gate_open=int(above[s+i]),
                     entry_candidates=int(cand_counts[i]), occ62_mean=round(float(o["occ"][:,i].mean()),3)))
pd.DataFrame(rows).to_csv(f"{OUT}/nav2026_daily.csv", index=False)
print(f"CSV nav2026_daily.csv rows={len(rows)} first={rows[0]['date']} last={rows[-1]['date']}")
print("NAV62 checkpoints med/p10/p90 random_med mainEW:")
for x in ["2026-01-30","2026-02-27","2026-03-31","2026-04-30","2026-05-29","2026-06-30",
          "2026-07-31","2026-08-31","2026-09-30","2026-10-30","2026-11-30",END]:
    cand=[i for i,dd in enumerate(dts) if dd<=x]
    if not cand: continue
    i=cand[-1]
    print(f"  {dts[i]} med={med[i]:.4f} p10={p10[i]:.4f} p90={p90[i]:.4f} rand_med={rmed[i]:.4f} ew={ew[i]:.4f}")
# weekly t: median-curve weekly log returns, paired
def weekly(nav):
    lr=np.diff(np.log(nav)); wk={}
    for i,dd in enumerate(dts[1:]):
        k=dt.date.fromisoformat(dd).isocalendar()[:2]; wk[k]=wk.get(k,0.0)+lr[i]
    return wk
# include first day return from base 1.0
def weekly2(nav):
    full_nav=np.concatenate([[1.0],nav]); lr=np.diff(np.log(full_nav)); wk={}
    for i,dd in enumerate(dts):
        k=dt.date.fromisoformat(dd).isocalendar()[:2]; wk[k]=wk.get(k,0.0)+lr[i]
    return wk
A=weekly2(med)
for lab,other in [("random_med",weekly2(rmed)),("mainEW",weekly2(ew))]:
    ks=sorted(set(A)&set(other)); diff=np.array([A[k]-other[k] for k in ks])
    tt,pp=stats.ttest_1samp(diff,0)
    print(f"WEEKLY_T 62 vs {lab}: weeks={len(ks)} mean_diff_log={diff.mean():.5f} t={tt:.3f} p={pp:.4f}")
# seed-level terminal comparison (unpaired, descriptive)
f62=o["fin"][:,1]; fr=ornd["fin"][:,1]
print(f"TERMINAL seed-level 62>random_median share={float((f62>np.median(fr)).mean()):.3f} "
      f"62_med_minus_random_med={np.median(f62)-np.median(fr):.4f}")
# rolling fixed-param yearly standalone
parts={}; cum=1.0
for y in range(2023,2027):
    oy=run62(mask62,elig62,f"{y}-01-01", f"{y}-12-31" if y<2026 else END)
    parts[y]=summ(oy,1)["med"]; cum*=parts[y]
print("ROLLING fixed-param yearly standalone 0.5% medians", parts, f"cum_product_of_medians={cum:.4f}")
print("TRIALS: no parameter search; 1 fixed rule + 1 random baseline x 30 seeds x 3 costs; 2026 slice only")
print("DONE 343")
