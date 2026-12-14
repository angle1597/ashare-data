#!/usr/bin/env python3
"""4058 月份季节性分解: 62基线(3071变体冻结引擎,0.5%成本)按入场月1-12拆交易净收益/笔数/log贡献份额.
机制: 若收益集中个别月份, 可能是日历效应/流动性季节性而非选股alpha, 且样本外脆弱; 只分解不加月份过滤.
先复现全期终值中位2.7307 assert. formal_pass=0 诊断项不报过线. 试验=12月份格(描述性,多重比较).
log份额口径: 8槽并行, log终值不可严格按交易加总; 用槽位log sum log(1+r_net)份额 + 资本加权pnl(cap_ent*r_net)份额双口径.
30种子复用同一候选池, 交易非独立, t为朴素描述值(高估显著性).
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)}")
# ---------- 冷门引擎信号层 (4005/3071 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (4005 verbatim, Hd=10) ----------
def cand_lists(s_, e_, keep=None):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if keep is not None: mm = mm & keep
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr, all_tr = [], [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); ntr.append(len(tr)); all_tr += tr
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), trades=all_tr)


seeds=list(range(30)); COST=0.005
ss,ee=s,e  # FULL 2021-01-04..2026-11-30 (signal window defined above)
cands=cand_lists(ss,ee)
st=stats(seeds,COST,ss,ee,cands,P_coarse)
print(f"BASE med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} trades_total30={len(st['trades'])}")
assert abs(st['med']-2.7307)<0.00005, "replica failed"
print("REPLICA_OK med=2.7307")
# weekly t (same def as 4050)
from collections import defaultdict
import datetime
g=defaultdict(list)
for ent,_x,_i,_r,rn,_c in st['trades']:
    dt=datetime.date.fromisoformat(days[ent]); g[dt.isocalendar()[:2]].append(rn)
wm=np.array([np.mean(v) for v in g.values()])
print(f"WEEKLY weeks={len(wm)} wk_mean={wm.mean():.5f} wk_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.3f}")

tr=st['trades']
ent=np.array([x[0] for x in tr]); rn=np.array([x[4] for x in tr]); cap=np.array([x[5] for x in tr])
mon=np.array([int(days[t][5:7]) for t in ent]); yr=np.array([int(days[t][:4]) for t in ent])
lg=np.log1p(rn); pnl=cap*rn
print(f"TOTAL n={len(rn)} mean_net={rn.mean():.5f} med_net={np.median(rn):.5f} win={(rn>0).mean():.4f} sum_log={lg.sum():.4f} sum_log_per_seed={lg.sum()/30:.4f} sum_pnl_per_seed={pnl.sum()/30:.4f}")
print("MONTH m n n_per_seed mean_net med_net win t_naive sum_log log_share pnl_share")
rows=[]
for m in range(1,13):
    k=mon==m; r=rn[k]
    t=r.mean()/(r.std(ddof=1)/np.sqrt(len(r))) if len(r)>1 else float('nan')
    rows.append((m,int(k.sum()),r.mean(),lg[k].sum(),pnl[k].sum()))
    print(f"MONTH {m} n={int(k.sum())} n_per_seed={k.sum()/30:.1f} mean_net={r.mean():.5f} med_net={np.median(r):.5f} win={(r>0).mean():.4f} t_naive={t:.3f} sum_log={lg[k].sum():.4f} log_share={lg[k].sum()/lg.sum():.4f} pnl_share={pnl[k].sum()/pnl.sum():.4f}")
# concentration
shares=np.array([r[3] for r in rows])/lg.sum()
order=np.argsort(-shares)
print("CONC log_share_sorted="+" ".join(f"{rows[i][0]}月:{shares[i]:.4f}" for i in order))
print(f"CONC top1={shares[order[0]]:.4f} top3={shares[order[:3]].sum():.4f} top6={shares[order[:6]].sum():.4f} neg_months={int((shares<0).sum())} pos_log_sum={sum(r[3] for r in rows if r[3]>0):.4f} top1_of_pos={max(r[3] for r in rows)/sum(r[3] for r in rows if r[3]>0):.4f} top3_of_pos={sum(sorted([r[3] for r in rows],reverse=True)[:3])/sum(r[3] for r in rows if r[3]>0):.4f}")
ab=np.abs(shares)/np.abs(shares).sum(); hhi=float((ab**2).sum())
print(f"CONC hhi_abs={hhi:.4f} eff_months={1/hhi:.2f} uniform_hhi={1/12:.4f}")
ps=np.array([r[4] for r in rows])/pnl.sum(); po=np.argsort(-ps)
print(f"CONC pnl_top1={ps[po[0]]:.4f}({rows[po[0]][0]}月) pnl_top3={ps[po[:3]].sum():.4f} pnl_neg_months={int((ps<0).sum())}")
# candidate supply by signal month (seasonality of opportunity set)
print("SUPPLY m sig_days cand_per_day_med cand_per_day_mean zero_share burst_share")
for m in range(1,13):
    tt=[t for t in sig if int(days[t][5:7])==m]; cc=np.array([int(mask[t].sum()) for t in tt],float)
    print(f"SUPPLY {m} sig_days={len(tt)} cand_med={np.median(cc):.1f} cand_mean={cc.mean():.2f} zero_share={(cc==0).mean():.4f} burst_share={(cc>20).mean():.4f}")
# year x month matrix: mean_net / n
print("YM_MEAN rows=year cols=1..12 (mean_net, . = no trades)")
for y in range(2021,2027):
    cells=[]
    for m in range(1,13):
        k=(yr==y)&(mon==m)
        cells.append(f"{rn[k].mean():+.3f}" if k.sum() else "  .  ")
    print(f"YM_MEAN {y} "+" ".join(cells))
print("YM_N rows=year cols=1..12 (n across 30 seeds)")
for y in range(2021,2027):
    print(f"YM_N {y} "+" ".join(f"{int(((yr==y)&(mon==m)).sum()):4d}" for m in range(1,13)))
print("YM_LOG rows=year cols=1..12 (sum_log across 30 seeds)")
for y in range(2021,2027):
    print(f"YM_LOG {y} "+" ".join(f"{lg[(yr==y)&(mon==m)].sum():+.2f}" for m in range(1,13)))
# sign consistency per calendar month across years (only years with >=30 trades that month)
for m in range(1,13):
    vals=[(y,rn[(yr==y)&(mon==m)].mean(),int(((yr==y)&(mon==m)).sum())) for y in range(2021,2027) if ((yr==y)&(mon==m)).sum()>=30]
    pos=sum(1 for _,v,_ in vals if v>0)
    print(f"SIGN {m}月 years_ge30={len(vals)} pos_years={pos} "+" ".join(f"{y}:{v:+.3f}(n{n})" for y,v,n in vals))
# halves by period for stability of month ranking
for lab,y0,y1 in [('2021-23',2021,2023),('2024-26',2024,2026)]:
    kk=(yr>=y0)&(yr<=y1)
    ms=[(m,lg[kk&(mon==m)].sum()/lg[kk].sum() if lg[kk].sum()!=0 else float('nan')) for m in range(1,13)]
    ms_s=sorted(ms,key=lambda x:-x[1])
    print(f"HALF {lab} sum_log={lg[kk].sum():.4f} top3="+" ".join(f"{m}月:{v:.4f}" for m,v in ms_s[:3])+" bottom3="+" ".join(f"{m}月:{v:.4f}" for m,v in ms_s[-3:]))
print("MULTCOMP 12 month cells; Bonferroni alpha=0.05/12=0.0042 (|t|~2.87 naive, and trades non-independent across 30 seeds/overlap so true threshold higher); no month filter added")
print("TRIALS configs=12 month cells descriptive, frozen rule, no filter")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
