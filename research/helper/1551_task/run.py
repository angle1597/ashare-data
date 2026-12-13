#!/usr/bin/env python3
"""HELPER_TODO 1551: cold-pool 2026 decay attribution (2026 seg 1.1574 vs
2024-25 seg 1.9409 at 0.5% cost, 1534/1535 baseline).
Attribution ONLY, no parameter search/tuning: same engine as 1535_11/run.py
(item62 D+gate lag1: main board, price>=3, PIT isST excl, no |ret|>25% in 60d,
>=60 traded days in panel, finite turn20; cand = r20 top40% & amt20 lowest20%
& off60 deepest20%; 8 slots, signal T close, buy T+1 close, hold 10d close,
defer limit-down/suspended, gate = entry-day EW level > 20d MA).
Decomposition per calendar year 2024(partial)/2025/2026: candidate density,
gate-open ratio, slot occupancy (position), per-trade gross/net mean/median/
win-rate, cost drag (gross vs 0.5% curve), EW same-period; plus event layer
(all entry candidates' 10d forward gross return) to separate pool quality
from slot sampling. Costs [0,0.25,0.5,1]% x 30 seeds, 1 config.
Data: local 3y daily 2023-12-12..2026-12-11 unadjusted; isST missing last
3 days -> ineligible at entry (as 1534). Prior rule from ~15,000 sets.
"""
import os, json
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST","turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V,TURN = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")
main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok,TURN,0.0),20)/np.maximum(rsum(turn_ok,20),1)
turn20[rsum(turn_ok,20) < 15] = np.nan
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=60) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma

COSTS = np.array([0.0,0.0025,0.005,0.01]); Hd = 10; S = 61; E = T-1
yr = np.array([int(d[:4]) for d in days])
print(f"ENTRY window {days[S]}..{days[E]} gate_open={int(above[S:E].sum())}/{E-S}")
print(f"FUNNEL elig/day median={np.median(elig[S-1:E].sum(1)):.0f} "
      f"cand_stockdays={int(base_mask[S-1:E-1].sum())} cand/day med={np.median(base_mask[S-1:E-1].sum(1)):.1f} "
      f"zero_days={int((base_mask[S-1:E-1].sum(1)==0).sum())}/{E-S}")

# entry candidates per entry day (gate applied separately)
entry_cand = [None]*T
for t in range(S,E):
    idx = np.where(base_mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    entry_cand[t] = idx

def run(nsim=30):
    nc = len(COSTS); curves = np.zeros((nsim,E-S+1,nc))
    occ = np.zeros((nsim,E-S+1)); trades = []  # (seed, entry_t, exit_t, gross_r)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        for t in range(S,E+1):
            for j in range(8):
                i = hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-COSTS)
                    trades.append((k,ent[j],t,r)); hold[j]=-1
            if t<E and above[t] and len(entry_cand[t]):
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in entry_cand[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[k,t-S] = sum(1 for h in hold if h>=0)/8
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq += cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1)
            curves[k,t-S] = eq
    return curves, occ, trades

curves, occ, trades = run()
tr = pd.DataFrame(trades, columns=["seed","ent","ext","r"])
tr["ent_yr"] = yr[tr.ent.values]; tr["ext_yr"] = yr[tr.ext.values]
tr["hold_d"] = tr.ext - tr.ent

def idx_le(d): return max(i for i,x in enumerate(days) if x<=d)
bounds = {"2024":(S-1, idx_le("2024-12-31")), "2025":(idx_le("2024-12-31"), idx_le("2025-12-31")),
          "2026":(idx_le("2025-12-31"), E), "2024-2025":(S-1, idx_le("2025-12-31"))}
def seg_ratio(ci, a, b):
    base = np.ones(curves.shape[0]) if a<S else curves[:,a-S,ci]
    return curves[:,b-S,ci]/base

out = {}
for name,(a,b) in bounds.items():
    seg = {f"c{c}": round(float(np.median(seg_ratio(ci,a,b))),4) for ci,c in enumerate(COSTS)}
    nd = b-a
    out[name] = dict(days=int(nd), seg=seg,
        ann_net05=round(float(np.median(seg_ratio(2,a,b)))**(242/nd),4),
        ew=round(float(lvl[b]/lvl[a]),4),
        cost_drag_ratio=round(float(np.median(seg_ratio(2,a,b)/seg_ratio(0,a,b))),4),
        excess_vs_ew=round(float(np.median(seg_ratio(2,a,b)))/(lvl[b]/lvl[a]),4))
    print(f"SEG {name} days={nd} gross/0.25/0.5/1%={seg['c0.0']}/{seg['c0.0025']}/{seg['c0.005']}/{seg['c0.01']} "
          f"ann05={out[name]['ann_net05']} EW={out[name]['ew']} excess_x={out[name]['excess_vs_ew']} "
          f"cost_drag_x={out[name]['cost_drag_ratio']}")
fin = {f"c{c}": round(float(np.median(curves[:,-1,ci])),4) for ci,c in enumerate(COSTS)}
print(f"FIN med {fin} p10_05={np.percentile(curves[:,-1,2],10):.4f} p90_05={np.percentile(curves[:,-1,2],90):.4f} "
      f"(1535 replication: 2.4993/2.2559/1.8370 seg24-25=1.9409 seg26=1.1574)")
mdd = [(curves[k,:,2]/np.maximum.accumulate(curves[k,:,2])-1).min() for k in range(30)]
print(f"MDD05 seedmed={np.median(mdd):.4f} EW_fin={lvl[E]/lvl[S-1]:.4f}")

# per-year decomposition
for y in (2024,2025,2026):
    et = [t for t in range(S,E) if yr[t]==y]           # entry days
    gate = np.mean([above[t] for t in et])
    cand_sig = base_mask[[t-1 for t in et]].sum(1)      # signal-day candidates
    elig_sig = elig[[t-1 for t in et]].sum(1)
    cand_ent = np.array([len(entry_cand[t]) for t in et])
    cand_ent_open = np.array([len(entry_cand[t]) for t in et if above[t]])
    days_y = [t for t in range(S,E+1) if yr[t]==y]
    occ_y = occ[:,[t-S for t in days_y]]
    sub = tr[tr.ent_yr==y]                              # trades by entry year, pooled seeds
    per_seed_n = sub.groupby("seed").size().reindex(range(30),fill_value=0)
    # event layer: all entry candidates on gate-open days, 10d fwd gross (defer dn/susp)
    ev = []
    for t in et:
        if not above[t]: continue
        for i in entry_cand[t]:
            x = min(t+Hd, E)
            while x<E and not (traded[x,i] and not dnS[x,i]): x += 1
            ev.append(P[x,i]/P[t,i]-1)
    ev = np.array(ev)
    # EW 10d fwd on same gate-open entry days (market backdrop per trade horizon)
    ew10 = np.array([lvl[min(t+Hd,E)]/lvl[t]-1 for t in et if above[t]])
    d = dict(entry_days=len(et), gate_open=round(float(gate),4),
        elig_day_med=float(np.median(elig_sig)),
        cand_day_mean=round(float(cand_sig.mean()),2), cand_day_med=float(np.median(cand_sig)),
        cand_zero_share=round(float((cand_sig==0).mean()),4),
        cand_entry_open_mean=round(float(cand_ent_open.mean()),2) if len(cand_ent_open) else None,
        occ_mean=round(float(occ_y.mean()),4), occ_med=round(float(np.median(occ_y)),4),
        full_occ_share=round(float((occ_y>=0.999).mean()),4),
        trades_per_seed_med=float(np.median(per_seed_n)),
        trade_gross_mean=round(float(sub.r.mean()),4), trade_gross_med=round(float(sub.r.median()),4),
        trade_win_gross=round(float((sub.r>0).mean()),4),
        trade_net05_mean=round(float((sub.r-0.005).mean()),4),
        trade_win_net05=round(float((sub.r>0.005).mean()),4),
        trade_p10=round(float(sub.r.quantile(.1)),4), trade_p90=round(float(sub.r.quantile(.9)),4),
        hold_d_mean=round(float(sub.hold_d.mean()),2),
        event_n=int(len(ev)), event_mean=round(float(ev.mean()),4),
        event_med=round(float(np.median(ev)),4), event_win=round(float((ev>0).mean()),4),
        ew10_mean=round(float(ew10.mean()),4), ew10_med=round(float(np.median(ew10)),4))
    out[str(y)].update(d)
    print(f"YEAR {y}: entry_days={d['entry_days']} gate_open={d['gate_open']} elig_med={d['elig_day_med']:.0f} "
          f"cand/day mean={d['cand_day_mean']} med={d['cand_day_med']:.0f} zero={d['cand_zero_share']} "
          f"cand_entry_open_mean={d['cand_entry_open_mean']}")
    print(f"YEAR {y}: occ_mean={d['occ_mean']} occ_med={d['occ_med']} full_share={d['full_occ_share']} "
          f"trades/seed_med={d['trades_per_seed_med']:.0f} hold_d={d['hold_d_mean']}")
    print(f"YEAR {y}: trade gross mean={d['trade_gross_mean']:+.4f} med={d['trade_gross_med']:+.4f} "
          f"win={d['trade_win_gross']} net05mean={d['trade_net05_mean']:+.4f} win_net={d['trade_win_net05']} "
          f"p10={d['trade_p10']:+.4f} p90={d['trade_p90']:+.4f} (pooled {len(sub)} seed-trades)")
    print(f"YEAR {y}: event(all gate-open entry cand) n={d['event_n']} mean={d['event_mean']:+.4f} "
          f"med={d['event_med']:+.4f} win={d['event_win']} | EW10d mean={d['ew10_mean']:+.4f} med={d['ew10_med']:+.4f}")

# monthly 2026 vs 2025 trade means (is decay diffuse or a few months?)
tr["ent_ym"] = [days[t][:7] for t in tr.ent.values]
mm = tr.groupby("ent_ym").r.agg(["count","mean","median",lambda s:(s>0).mean()])
print("MONTHLY entry-month pooled trade gross (count=30 seeds pooled):")
for ym,row in mm.iterrows():
    print(f"  {ym} n={int(row['count'])} mean={row['mean']:+.4f} med={row['median']:+.4f} win={row.iloc[3]:.3f}")
out["monthly"] = {ym: dict(n=int(r["count"]),mean=round(float(r["mean"]),4),
    med=round(float(r["median"]),4),win=round(float(r.iloc[3]),4)) for ym,r in mm.iterrows()}

# gate/entry calendar: long gate-closed stretches?
print("GATE monthly open/entry_days and entries/seed-med:")
gate_m = {}
for ym in sorted(set(days[t][:7] for t in range(S,E))):
    et = [t for t in range(S,E) if days[t][:7]==ym]
    n_ent = tr[[days[t][:7]==ym for t in tr.ent.values]].groupby("seed").size().reindex(range(30),fill_value=0)
    gate_m[ym] = dict(open=int(sum(above[t] for t in et)), days=len(et),
                      entries_med=float(np.median(n_ent)),
                      cand_mean=round(float(base_mask[[t-1 for t in et]].sum(1).mean()),2))
    print(f"  {ym} gate {gate_m[ym]['open']}/{len(et)} entries_med={gate_m[ym]['entries_med']:.0f} cand/day_mean={gate_m[ym]['cand_mean']}")
out["gate_monthly"] = gate_m
last_ent = max(tr.ent); print(f"LAST entry day={days[last_ent]} last exit={days[max(tr.ext)]}")

# log-return attribution arithmetic: ann log gap 2026 vs 2025 decomposed approx
# slot model: log seg ~ sum over trades log(1+r-c)/8 approx (slots independent, cap weights drift)
for y in (2024,2025,2026):
    sub = tr[tr.ent_yr==y]
    approx = sub.assign(x=np.log1p(sub.r-0.005)/8).groupby("seed").x.sum()
    out[str(y)]["log_approx_med"] = round(float(approx.median()),4)
    print(f"LOGAPPROX {y}: median sum log(1+r-0.5%)/8 by entry year = {approx.median():.4f} "
          f"(actual seg log net05 = {np.log(out[str(y)]['seg']['c0.005']):.4f}; diff=cross-year exits/cap drift)")
print("\nJSON " + json.dumps({"fin":fin,"mdd05":round(float(np.median(mdd)),4),
      "ew_fin":round(float(lvl[E]/lvl[S-1]),4),"segs":out},ensure_ascii=False))
print("TRIALS configs=1 (fixed 1534/1535 baseline, attribution only, no new params) "
      "x 4 costs (0 added for drag) x 30 seeds; base rule from ~15,000 prior sets (item62/1525)")
