"""1850: 62 frozen cold candidate pool, signal-day float-mcap-proxy quintile
monotonicity of EW basket forward-10d returns vs same-quintile main-board EW.
True mcap absent in bs_aligned_v2 (isST/amt/close_bs only); proxy verbatim 1771:
20d mean amt(yuan)/(20d mean turn%/100), turn_aligned_v2. UNVERIFIED as mcap.
Quintile: per signal day t-1, cross-sectional quintiles of proxy among elig_b[t-1]
(point-in-time); candidate (mask[t-1]&gate&traded[t]&elig_b[t], 1844/1765 verbatim)
assigned by its t-1 proxy. Entry t close, exit t+10 close (P cumprod Rc, Cf ffill),
sealed luS[t] excluded (unbuyable). Control: same day, same quintile, elig_b[t-1]
stocks traded[t]&~luS[t], EW same forward window, gross.
Costs flat 0.25/0.5/1% deducted from candidate basket return; diff net-vs-gross
control shown and gross-gross (cost cancels if both charged). Weekly t: daily
basket returns averaged within ISO entry week, t vs 0 / paired vs control;
10d overlap => t overstated, descriptive only. Anchor 62 med 0.5%=2.3442 or stop.
No threshold scan, no passing verdict (292). Data ends 2026-11-30."""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("DEF1850 proxy=float_mcap_proxy_1771 amt20_yuan/(turn20_pct/100) UNVERIFIED_true_mcap_absent; quintile=signal_day_t-1 elig_b cross-section; cand=62 mask[t-1]&gate_above[t-1]&traded[t]&elig_b[t]&~luS[t]; fwd=P[t+10]/P[t]-1 entry_t_close exit_t+10_close; control=same_day_same_quintile elig_b[t-1]&traded[t]&~luS[t] EW gross")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS>0), AMTBS/100.0, 0.0),20)/20
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
base_elig = traded & (nhist>=120) & (bad60==0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW>=3) & (amt_raw>0)
def pct_within(x,elig):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
mask = elig_b & (pct_within(r20,elig_b)>0.6) & (pct_within(amt_raw,elig_b)<=0.2) & (pct_within(off60,elig_b)<=0.2)
cands=[None]*T
for t in range(s0,e0):
    if not above[t-1]: continue
    idx=np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t]=idx

# ---- anchor: 62 current engine (1844 verbatim), 0.5% only + 0.25/1 for table ----
def run62(k,cost,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1)
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            cash*=(1+P[t,hold]/P[ent,hold]-1-cost); hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+Hd
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq
meds={}
for cost in [0.0025,0.005,0.01]:
    fin=np.array([run62(k,cost)[-1] for k in range(30)])
    meds[cost]=float(np.median(fin))
    print(f"ANCHOR62 cost={cost} med={meds[cost]:.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} min={fin.min():.4f} max={fin.max():.4f}")
ok = abs(meds[0.005]-2.3442)<0.00005 and abs(meds[0.0025]-2.9899)<0.00005 and abs(meds[0.01]-1.4380)<0.00005
print(f"ANCHOR62 match={ok} must_0.5=2.3442")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

# ---- mcap proxy (1771 verbatim) ----
turn_d = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)
assert list(turn_d["days"]) == days and list(turn_d["syms"]) == syms
TURN = turn_d["turn"].astype(float)
_tok = np.isfinite(TURN) & (TURN > 0)
turn20 = np.where(rsum(_tok,20)>0, rsum(np.where(_tok,TURN,0.0),20)/np.maximum(rsum(_tok,20),1), np.nan)
amt20_yuan = amt_raw*100.0
proxy = np.where(np.isfinite(turn20)&(turn20>0)&(amt20_yuan>0), amt20_yuan/(turn20/100.0), np.nan)
print(f"PROXY turn_finite_pos_frac={_tok.mean():.4f} proxy_finite_frac={np.isfinite(proxy).mean():.4f} "
      f"proxy_med_yi={np.nanmedian(proxy)/1e8:.2f} note=proxy_only_true_mcap_unverified_bs_keys=isST,amt,close_bs")

# quintile pct among elig_b at each day (log proxy, rank only)
qpct = pct_within(np.log(proxy), elig_b)
def quint(p): return min(int(p*5),4) if np.isfinite(p) else -1

# daily baskets: rows (t, q, cand_ret, ctrl_ret, n_cand, n_ctrl, proxy_med_yi_cand)
rows=[]; funnel=dict(cand_days=0,cand_tot=0,sealed_excl=0,proxy_missing=0,used=0,no_fwd=0)
for t in range(s0,e0-9):  # need t+10<=e0
    if cands[t] is None: continue
    funnel['cand_days']+=1
    fwd = P[t+10]/P[t]-1
    # control universe that day
    ctrl_idx=np.where(elig_b[t-1] & traded[t] & ~luS[t] & np.isfinite(qpct[t-1]))[0]
    ctrl_q=np.array([quint(qpct[t-1,i]) for i in ctrl_idx])
    for i in cands[t]:
        funnel['cand_tot']+=1
        if luS[t,i]: funnel['sealed_excl']+=1; continue
        if not np.isfinite(qpct[t-1,i]): funnel['proxy_missing']+=1; continue
        funnel['used']+=1
        rows.append((t,quint(qpct[t-1,i]),int(i),float(fwd[i]),float(proxy[t-1,i]/1e8)))
    # control daily means stored separately
    for q in range(5):
        sel=ctrl_idx[ctrl_q==q]
        if len(sel): rows.append((t,q,-1,float(fwd[sel].mean()),float(np.median(proxy[t-1,sel])/1e8),len(sel)))
print(f"FUNNEL {funnel} gate_days={int(above[s0:e0].sum())}/{e0-s0} elig_med={np.median(elig_b[s0:e0].sum(1)):.0f} mask_med={np.median(mask[s0:e0].sum(1)):.0f}")

cand=[r for r in rows if r[2]>=0]; ctrl=[r for r in rows if r[2]<0]
# daily candidate basket per (t,q)
from collections import defaultdict
cb=defaultdict(list); kb={}
for t,q,i,r,pm in cand: cb[(t,q)].append((r,pm))
for t,q,i,r,pm,n in ctrl: kb[(t,q)]=(r,pm,n)

def wk_key(t):
    dt=pd.Timestamp(days[t]); return f"{dt.year}-{dt.isocalendar()[1]:02d}"
def weekly_t(pairs):
    # pairs list (t, val) -> weekly means -> t vs 0
    g=defaultdict(list)
    for t,v in pairs: g[wk_key(t)].append(v)
    w=np.array([np.mean(v) for v in g.values()])
    if len(w)<3 or w.std(ddof=1)==0: return len(w),float('nan'),float(np.mean(w)) if len(w) else float('nan')
    return len(w), float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))), float(w.mean())

summary={}
for q in range(5):
    occ=[r for r in cand if r[1]==q]
    daily=[(t,float(np.mean([x[0] for x in v]))) for (t,qq),v in sorted(cb.items()) if qq==q]
    daily_ctrl=[(t,kb[(t,q)][0]) for t,_ in daily if (t,q) in kb]
    paired=[(t,v-kb[(t,q)][0]) for t,v in daily if (t,q) in kb]
    g=np.array([v for _,v in daily]); cg=np.array([v for _,v in daily_ctrl])
    nw,t0,wm=weekly_t([(t,v-0.005) for t,v in daily])
    nw2,td,wdm=weekly_t(paired)
    yrs={}
    for y in range(2021,2027):
        sel=[v-0.005 for t,v in daily if int(days[t][:4])==y]
        selc=[kb[(t,q)][0] for t,v in daily if int(days[t][:4])==y and (t,q) in kb]
        yrs[y]=(len(sel), float(np.mean(sel)) if sel else float('nan'),
                float(np.mean(selc)) if selc else float('nan'))
    summary[q]=dict(nocc=len(occ),ndays=len(daily),gross_mean=float(g.mean()),gross_med=float(np.median(g)),
        ctrl_mean=float(cg.mean()),ctrl_med=float(np.median(cg)),diff_mean=float(np.mean([v for _,v in paired])),
        nw=nw,t0=t0,td=td,proxy_med=float(np.median([r[4] for r in occ])) if occ else float('nan'),
        ctrl_proxy_med=float(np.median([kb[(t,q)][1] for t,_ in daily if (t,q) in kb])),
        ctrl_n_med=float(np.median([kb[(t,q)][2] for t,_ in daily if (t,q) in kb])),yrs=yrs,
        win=float((g-0.005>0).mean()))
    s=summary[q]
    print(f"Q{q+1} n_occ={s['nocc']} n_days={s['ndays']} n_weeks={nw} proxy_med_yi={s['proxy_med']:.2f} ctrl_proxy_med_yi={s['ctrl_proxy_med']:.2f} ctrl_n_med={s['ctrl_n_med']:.0f} "
          f"gross_mean={s['gross_mean']:.4f} net025_mean={s['gross_mean']-0.0025:.4f} net05_mean={s['gross_mean']-0.005:.4f} net1_mean={s['gross_mean']-0.01:.4f} "
          f"net05_med={s['gross_med']-0.005:.4f} win_net05={s['win']:.4f} ctrl_gross_mean={s['ctrl_mean']:.4f} ctrl_gross_med={s['ctrl_med']:.4f} "
          f"diff_gross_mean={s['diff_mean']:.4f} wk_t0_net05={t0:.3f} wk_t_diff={td:.3f} wk_diff_mean={wdm:.4f}")
    print(f"Q{q+1}_YRS "+" ".join(f"{y}:n={yrs[y][0]},net05={yrs[y][1]:.4f},ctrl={yrs[y][2]:.4f}" for y in range(2021,2027)))

means=np.array([summary[q]['gross_mean'] for q in range(5)])
meds_q=np.array([summary[q]['gross_med'] for q in range(5)])
diffs=np.array([summary[q]['diff_mean'] for q in range(5)])
for name,arr in [("gross_mean",means),("gross_med",meds_q),("diff_vs_ctrl",diffs)]:
    steps=np.diff(arr); rho=stats.spearmanr(np.arange(5),arr).statistic
    print(f"MONO {name} values="+" ".join(f"{v:.4f}" for v in arr)+f" steps="+" ".join(f"{v:+.4f}" for v in steps)+
          f" up_steps={int((steps>0).sum())}/4 down_steps={int((steps<0).sum())}/4 spearman_rho={rho:.3f} Q5-Q1={arr[-1]-arr[0]:+.4f} Q1-Q5={arr[0]-arr[-1]:+.4f}")
# all-pool basket for reference
daily_all=[(t,float(np.mean([r[3] for r in cand if r[0]==t]))) for t in sorted(set(r[0] for r in cand))]
g=np.array([v for _,v in daily_all]); nw,t0,_=weekly_t([(t,v-0.005) for t,v in daily_all])
print(f"ALLPOOL n_occ={len(cand)} n_days={len(daily_all)} n_weeks={nw} gross_mean={g.mean():.4f} net05_mean={g.mean()-0.005:.4f} net05_med={np.median(g)-0.005:.4f} wk_t0_net05={t0:.3f}")
print("TRIALS1850 quintiles=5 fixed, costs=3, new_param_search=0, thresholds_none_scanned; daily baskets overlap 10d, weekly t descriptive overstated; occ not independent (same stock repeats, same day cluster)")
print("NOTE1850 proxy is float-mcap proxy not true total mcap (unverified); candidate pool pre-filtered amt_pct<=0.2 so proxy distribution truncated vs elig; control=elig_b same quintile (not all main-board raw) EW gross, includes candidate stocks themselves (small share)")
