#!/usr/bin/env python3
"""Item 273: decompose item-62 cold pool near-zero 2021 return.
Gate-closed days, candidates, monthly path. Base = item 62 D+gate lag1,
engine identical to items 239/240. Diagnostics only, no rule change:
 2x2 counterfactual for 2021 = {gate,no-gate} x {nhist>=120, warmup-hybrid}
 where warmup-hybrid uses nhist>=60 only before 2021-04-01 (panel starts
 2020-09-28, so nhist>=120 counted from panel start forces 2021Q1 cash;
 true pre-panel listing age is not in panel -> labelled diagnostic).
Rules: main-board prefixes, real per-day isST excluded, incl delisted,
listed>=120d (panel-counted), price>=3, no |R|>25% in prior 60d; cold
3 conditions r20p>0.6, amtp<=0.2, offp<=0.2 within eligible; T signal,
T+1 close buy if entry-day eligible/traded/not limit-up-sealed AND
main-board EQW level above 20d MA on entry day (gate, as in 62);
8 slots, hold 10d, sell close, defer if limit-down-sealed/not traded;
|R|>25% days zeroed (Rc). Costs round-trip per slot capital. Seeds 0..29.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
"""
import os, datetime as dt, warnings
warnings.filterwarnings('ignore', message='All-NaN slice encountered')
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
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
def make_elig(minhist):
    return main & traded & (nhist >= minhist) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
def make_mask(el):
    return el & (pct(r20, el) > 0.6) & (pct(amt20, el) <= 0.2) & (pct(off60, el) <= 0.2)
elig = make_elig(120); mask = make_mask(elig)
elig60 = make_elig(60); mask60 = make_mask(elig60)
# warmup-hybrid: nhist>=60 only before 2021-04-01, base rule thereafter
cut = days.index(next(x for x in days if x >= "2021-04-01"))
elig_h = elig.copy(); mask_h = mask.copy()
elig_h[:cut] = elig60[:cut]; mask_h[:cut] = mask60[:cut]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
lu_cnt = (main & ~ISST & luS).sum(1); dn_cnt = (main & ~ISST & dnS).sum(1)

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

COSTS = (0.0, 0.0025, 0.005, 0.01)  # ci: 0=zero-cost diag, 1/2/3 = P2 three
def run(mask_, elig_=None, gate=True, K=8, Hd=10, nsim=30, start=S, end=E):
    if elig_ is None: elig_ = elig
    cands = [None]*T
    for t in range(start, end):
        if gate and not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig_[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []; all_trades = []; occ = np.zeros((nsim, end-start+1))
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold = [-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((end-start+1,nc)); tl=[]
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t,i] and not dnS[t,i]) or t == end):
                    r = P[t,i]/P[ent[j],i]-1
                    cap[j] *= (1+r-np.array(COSTS)); hold[j]=-1; tl.append((ent[j],t,i,r))
            if t < end and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        curves.append(eq); all_trades.append(tl)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),trades=all_trades,occ=occ,start=start,end=end)

def summ(o,ci=2):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))

sel = run(mask, gate=True)
nogate = run(mask, gate=False)
rand = run(elig, gate=True)
hyb = run(mask_h, elig_h, gate=True)
hyb_ng = run(mask_h, elig_h, gate=False)
for tag,o in (("D+gate lag1 (62 selected)",sel),("D no-gate lag1 (counterfactual)",nogate),
              ("random-control gated",rand),("warmup-hybrid gated (diag)",hyb),
              ("warmup-hybrid no-gate (diag)",hyb_ng)):
    print(f"FULL {tag}: 0%={summ(o,0)} 0.25%={summ(o,1)} 0.5%={summ(o,2)} 1%={summ(o,3)}",flush=True)

dd = np.array(days[S:E+1])
def slice_ret(o, a, b, ci=2):
    """return med/p10/p90 over [a,b] from continuous curve, base = close before a (1.0 if a==start)."""
    idx=[t for t in range(o["start"],o["end"]+1) if a<=days[t]<=b]
    c=o["curves"][:,:,ci]; i1=idx[-1]-o["start"]; i0=idx[0]-o["start"]-1
    rr=c[:,i1]/c[:,i0]-1 if i0>=0 else c[:,i1]-1
    seg=c[:,max(i0,0):i1+1]; pk=np.maximum.accumulate(seg,axis=1); mdd=(seg/pk-1).min(1)
    return dict(ret_med=round(float(np.median(rr)),4),ret_p10=round(float(np.percentile(rr,10)),4),
                ret_p90=round(float(np.percentile(rr,90)),4),mdd_med=round(float(np.median(mdd)),4))
def bench_ret(a,b):
    idx=[t for t in range(T) if a<=days[t]<=b and t>S]; r=mret[idx]  # excl 2021-01-04: strategy curve starts at that close
    lv=np.cumprod(1+r); seg=np.concatenate([[1.0],lv]); pk=np.maximum.accumulate(seg)
    return dict(ret=round(float(lv[-1]-1),4),mdd=round(float((seg/pk-1).min()),4),days=len(idx))

yr={}
for y in range(2021,2027):
    a,b=f"{y}-01-01",("2026-11-30" if y==2026 else f"{y}-12-31")
    s=slice_ret(sel,a,b); yr[y]=(s["ret_med"],s["ret_p10"])
print(f"YEARLY 0.5% med/p10: {yr}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    o=run(mask,gate=True,start=s0,end=e0); print(f"SEGMENT {seg} standalone 0.5%: {summ(o,2)}")
cur = sel["curves"][:,:,2]; med_curve=np.median(cur,axis=0)
lr=np.diff(np.log(med_curve)); br=mret[S+1:E+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]
    wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
t,p=stats.ttest_rel(a,b)
print(f"WEEKLY paired t vs main-board EQW: n={len(a)} mean_excess={np.mean(a-b):.4f} t={t:.2f} p={p:.4f}")
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print(f"SELECTION contribution 0.5% (sel med - random med): {summ(sel,2)['med']-summ(rand,2)['med']:.3f}")
fy={}
for y in (2023,2024,2025,2026):
    s0=days.index(next(x for x in days if x>=f"{y}-01-01")); e0=max(i for i,x in enumerate(days) if x<=("2026-11-30" if y==2026 else f"{y}-12-31"))
    fy[y]=summ(run(mask,gate=True,start=s0,end=e0),2)["med"]
print(f"FIXED-PARAM yearly standalone med 0.5% (params full-sample-chosen, NOT rolling OOS): {fy} cum={np.prod(list(fy.values())):.3f}")

# ---------- 2021 decomposition ----------
print("\n=== 2021 HEADLINE (continuous curve slice, 0.5% unless noted) ===")
for tag,o in (("base62",sel),("no-gate",nogate),("random-gated",rand),
              ("warmup-hybrid-gated",hyb),("warmup-hybrid-no-gate",hyb_ng)):
    print(f"2021 {tag}: 0%={slice_ret(o,'2021-01-01','2021-12-31',0)} "
          f"0.25%={slice_ret(o,'2021-01-01','2021-12-31',1)} 0.5%={slice_ret(o,'2021-01-01','2021-12-31',2)} "
          f"1%={slice_ret(o,'2021-01-01','2021-12-31',3)}")
print(f"2021 bench EQW: {bench_ret('2021-01-01','2021-12-31')}")
for q,a,b in (("2021Q1","2021-01-01","2021-03-31"),("2021Q2","2021-04-01","2021-06-30"),
              ("2021Q3","2021-07-01","2021-09-30"),("2021Q4","2021-10-01","2021-12-31"),
              ("2021-04..12","2021-04-01","2021-12-31")):
    print(f"{q} base={slice_ret(sel,a,b)} no-gate={slice_ret(nogate,a,b)} "
          f"hybrid-gated={slice_ret(hyb,a,b)} bench={bench_ret(a,b)}")

def funnel(a,b,mask_=None,elig_=None):
    if mask_ is None: mask_=mask
    if elig_ is None: elig_=elig
    idx=[t for t in range(T) if a<=days[t]<=b]
    cn=np.array([int(mask_[t].sum()) for t in idx]); el=np.array([int(elig_[t].sum()) for t in idx])
    gate=np.array([bool(above[t]) for t in idx])
    tot=gate_block=lu_block=0; entry_cand=0
    for t in idx:  # signal-day attribution; entry is t+1
        cand=np.where(mask_[t])[0]; tot+=len(cand)
        if t+1<T:
            if not above[t+1]: gate_block+=len(cand)
            else: entry_cand+=int((traded[t+1,cand] & ~luS[t+1,cand] & elig_[t+1,cand]).sum())
            lu_block+=int(luS[t+1,cand].sum())
    return dict(days=len(idx),gate_open=int(gate.sum()),gate_closed=int((~gate).sum()),
                gate_open_share=round(float(gate.mean()),4),
                elig_med=int(np.median(el)),cand_total=int(cn.sum()),
                cand_per_day_mean=round(float(cn.mean()),2),cand_per_day_med=float(np.median(cn)),
                cand_max=int(cn.max()),zero_cand_days=int((cn==0).sum()),
                lt8_cand_days=int((cn<8).sum()),
                gate_blocked_cand=int(gate_block),
                gate_blocked_share=round(gate_block/tot,4) if tot else None,
                entry_cand_after_gate_recheck=int(entry_cand),
                entry_lu_sealed=int(lu_block),
                entry_lu_share=round(lu_block/tot,4) if tot else None)
def occ_entries(o,a,b):
    idx=[t for t in range(o["start"],o["end"]+1) if a<=days[t]<=b]
    occ=o["occ"][:,idx[0]-o["start"]:idx[-1]-o["start"]+1]
    lo,hi=idx[0],idx[-1]
    ent=[sum(1 for en,ex,i,r in tl if lo<=en<=hi) for tl in o["trades"]]
    pooled=[r for tl in o["trades"] for en,ex,i,r in tl if lo<=en<=hi]
    net=np.array(pooled)-0.005 if pooled else np.array([])
    return dict(occ_mean_slots=round(float(occ.mean()),2),occ_share=round(float(occ.mean()/8),4),
                empty_day_share=round(float(np.mean(occ==0)),4),
                full8_day_share=round(float(np.mean(occ==8)),4),
                entries_per_seed_med=float(np.median(ent)),
                trade_pooled_n=len(pooled),
                trade_gross_mean=round(float(np.mean(pooled)),4) if pooled else None,
                trade_net05_mean=round(float(net.mean()),4) if pooled else None,
                trade_net05_med=round(float(np.median(net)),4) if pooled else None,
                trade_win_net05=round(float(np.mean(net>0)),4) if pooled else None)

print("\n=== 2021 MONTHLY: gate / candidates / occupancy / returns (0.5%) ===")
for mo in range(1,13):
    a=f"2021-{mo:02d}-01"; b=f"2021-{mo:02d}-31"
    print(f"MONTH 2021-{mo:02d} funnel={funnel(a,b)} occ={occ_entries(sel,a,b)} "
          f"base={slice_ret(sel,a,b)} no-gate_ret_med={slice_ret(nogate,a,b)['ret_med']} bench={bench_ret(a,b)}")
print("\n=== YEAR COMPARISON funnel+occ+return (2026 to 11-30) ===")
for y in range(2021,2027):
    a,b=f"{y}-01-01",("2026-11-30" if y==2026 else f"{y}-12-31")
    print(f"YEAR {y} funnel={funnel(a,b)} occ={occ_entries(sel,a,b)} "
          f"base={slice_ret(sel,a,b)} bench={bench_ret(a,b)}")
print(f"2021-04..12 funnel={funnel('2021-04-01','2021-12-31')} occ={occ_entries(sel,'2021-04-01','2021-12-31')}")
print(f"FULL funnel={funnel('2021-01-04','2026-11-30')}")

# warmup anatomy
cn=np.array([int(mask[t].sum()) for t in range(T)])
cnh=np.array([int(mask_h[t].sum()) for t in range(T)])
first=lambda arr: days[next(t for t in range(S,E+1) if arr[t]>0)]
print(f"\nWARMUP panel_start={days[0]} first_candidate_signal base={first(cn)} hybrid={first(cnh)}")
for a,b in (("2021-01-01","2021-01-31"),("2021-02-01","2021-02-28"),("2021-03-01","2021-03-31"),
            ("2021-04-01","2021-04-30")):
    idx=[t for t in range(T) if a<=days[t]<=b]
    print(f"WARMUP {a[:7]} elig120_med={int(np.median([int(elig[t].sum()) for t in idx]))} "
          f"elig60_med={int(np.median([int(elig60[t].sum()) for t in idx]))} "
          f"cand120_total={int(cn[idx].sum())} cand60_total={int(cnh[idx].sum())} "
          f"nhist_ge120_med={int(np.median([(nhist[t]>=120).sum() for t in idx]))}")
# gate-closed stretches in 2021
idx21=[t for t in range(T) if days[t].startswith("2021-")]
stretches=[]; run_start=None
for t in idx21+[None]:
    if t is not None and not above[t] and run_start is None: run_start=t
    if (t is None or above[t]) and run_start is not None:
        stretches.append((days[run_start],days[prev],prev-run_start+1)); run_start=None
    if t is not None: prev=t
print(f"GATE-CLOSED stretches 2021 (start,end,trading_days): {stretches}")
# candidate forward-10d event layer by entry-day gate (entry t+1 close -> t+11 close, net 0.5%)
def cand_fwd(a,b):
    out={}
    for gate_open in (True,False):
        vals=[]
        for t in range(T-11):
            if not (a<=days[t]<=b): continue
            if bool(above[t+1])!=gate_open: continue
            cand=np.where(mask[t] & traded[t+1] & ~luS[t+1] & elig[t+1])[0]
            if len(cand): vals.extend((P[t+11,cand]/P[t+1,cand]-1-0.005).tolist())
        v=np.array(vals)
        out["gate_open" if gate_open else "gate_closed"]=(
            dict(n=len(v),mean=round(float(v.mean()),4),med=round(float(np.median(v)),4),
                 win=round(float(np.mean(v>0)),4)) if len(v) else None)
    return out
for tag,a,b in (("2021","2021-01-01","2021-12-31"),("2021-04..12","2021-04-01","2021-12-31"),
                ("2022-2025","2022-01-01","2025-12-31"),("2021-2026","2021-01-01","2026-11-30")):
    print(f"CAND-FWD10 net05 {tag}: {cand_fwd(a,b)}")
# funnel stages 2021 vs rest
r20p=pct(r20,elig); amtp=pct(amt20,elig); offp=pct(off60,elig)
def stages(a,b):
    idx=[t for t in range(T) if a<=days[t]<=b]
    f=lambda mm: int(np.median([int(mm[t].sum()) for t in idx]))
    return dict(elig=f(elig),r20_top40=f(elig&(r20p>0.6)),amt_bot20=f(elig&(amtp<=0.2)),
                off_deep20=f(elig&(offp<=0.2)),r20_and_amt=f(elig&(r20p>0.6)&(amtp<=0.2)),
                r20_and_off=f(elig&(r20p>0.6)&(offp<=0.2)),amt_and_off=f(elig&(amtp<=0.2)&(offp<=0.2)),
                all3=f(mask))
for tag,a,b in (("2021","2021-01-01","2021-12-31"),("2021-04..12","2021-04-01","2021-12-31"),
                ("2022-2025","2022-01-01","2025-12-31"),("full","2021-01-04","2026-11-30")):
    print(f"STAGES median/day {tag}: {stages(a,b)}")
print("TRIALS: 1 base rule (62, frozen) + 4 counterfactual cells (gate x warmup) + random control; "
      "monthly/yearly/gate/fwd10 are descriptive slices, no parameter search")
print("NOTE true pre-panel listing age / true 2021Q1 candidates: 未核实 (panel starts 2020-09-28); "
      "warmup-hybrid is a diagnostic bound, not a rule; gate uses entry-day close level as in item 62 "
      "(same-day timing caveat, item 249); close-price fill slippage: 未核实")
