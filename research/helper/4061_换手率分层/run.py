#!/usr/bin/env python3
"""4061 换手率分层: 62候选按信号日换手率五分位收益单调性检验.
机制: 冷门池内换手高低区分无人问津(低换手,信息扩散慢)与已有资金 churn(高换手,注意已到);
若收益随换手单调, 说明冷门溢价的来源层位; 本项只检验单调性, 不选层、不改规则、不设阈值.
换手率=本地 turn_aligned_v2.npz turn 字段(%, 与v2网格同形1500x3446, 源daily_bs), 非代理.
口径写死: 信号日 t-1 当日换手率(入场 t 收盘前可知, 无未来函数); 候选事件=mask[t-1]&traded[t]&elig[t]&~luS[t]
且信号日候选数<=20(爆发日剔除, 同引擎); 入场 t 收盘, 持10日, 退出日跌停/停牌顺延(上限窗末),
净收益=毛收益-0.5%往返成本; 五分位=全期候选事件换手率 pooled 分位切分(描述性, 非可交易阈值).
周t=该组事件按入场ISO周均值的t; Spearman=个体换手秩 vs 净收益秩, 及五组序号 vs 组净均值.
先复现0.5%全期终值中位2.7307 assert. formal_pass=0. 试验=1个分层变量(5组描述).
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


# turnover aligned v2
tn=np.load(W/"18w-work/turn_aligned_v2.npz",allow_pickle=True)
TURN=tn['turn'].astype(float)
assert [str(x)[:10] for x in tn['days']]==days and [str(x) for x in tn['syms']]==syms
print(f"TURN finite_frac={np.isfinite(TURN).mean():.4f} median={np.nanmedian(TURN):.4f}%")

seeds=list(range(30))
def win(a,b):
    return (days.index(next(x for x in days if x>=a)), max(i for i,x in enumerate(days) if x<=b))
def weekly_t_pairs(pairs):
    from collections import defaultdict
    import datetime
    g=defaultdict(list)
    for ent,rn in pairs:
        dt=datetime.date.fromisoformat(days[ent]); g[dt.isocalendar()[:2]].append(rn)
    wm=np.array([np.mean(v) for v in g.values()])
    return len(wm), float(wm.mean()), float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm)>1 else float('nan')
def weekly_t(trades):
    return weekly_t_pairs([(ent,rn) for ent,_x,_i,_r,rn,_c in trades])
def ew_control(ss,ee):
    eq=[1.0]
    for t in range(ss+1,ee+1):
        m=elig[t-1]&traded[t]
        eq.append(eq[-1]*(1+(float(Rc[t,m].mean()) if m.sum() else 0.0)))
    eq=np.array(eq); return float(eq[-1]), float(np.min(eq/np.maximum.accumulate(eq)-1))
WINDOWS=[('FULL','2021-01-04','2026-11-30'),('2021-23','2021-01-04','2023-12-31'),('2024-26','2024-01-01','2026-11-30')]
WINDOWS+=[(y,f'{y}-01-01',f'{y}-12-31') for y in ['2021','2022','2023','2024','2025','2026']]
for lab,a,b in WINDOWS:
    ss,ee=win(a,b); cands=cand_lists(ss,ee); ew,ewdd=ew_control(ss,ee)
    st=stats(seeds,0.005,ss,ee,cands,P_coarse)
    nw,wm,wt=weekly_t(st['trades'])
    print(f"BASE {lab} {days[ss]}..{days[ee]} ew_term={ew:.4f} ew_dd={ewdd:.4f} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} weeks={nw} wk_mean={wm:.5f} wk_t={wt:.3f} ratio_vs_ew={st['med']/ew:.4f}")
    if lab=='FULL':
        assert abs(st['med']-2.7307)<0.00005, "replica failed"
        print("REPLICA_OK med=2.7307")

# ---------- candidate events stratified by signal-day turnover ----------
ss,ee=win('2021-01-04','2026-11-30')
cands=cand_lists(ss,ee)
ev=[]  # (ent, sym, turn_sig, net)
n_cand=0; n_noturn=0; n_noexit=0
for t in sorted(cands):
    for i in cands[t]:
        n_cand+=1
        tv=TURN[t-1,i]
        if not np.isfinite(tv): n_noturn+=1; continue
        ex=t+10
        if ex>ee: n_noexit+=1; continue
        while ex<ee and not (traded[ex,i] and not dnS[ex,i]): ex+=1
        r=P_coarse[ex,i]/P_coarse[t,i]-1
        ev.append((t,int(i),float(tv),float(r-0.005)))
print(f"EVENTS cand={n_cand} no_turn={n_noturn} no_exit_window={n_noexit} used={len(ev)}")
turns=np.array([x[2] for x in ev]); nets=np.array([x[3] for x in ev])
qs=np.quantile(turns,[0,.2,.4,.6,.8,1.0])
print("QUINTILE_EDGES "+" ".join(f"{q:.4f}" for q in qs))
grp=np.minimum(np.searchsorted(qs[1:-1],turns,side='right'),4)
def rankdata(a):
    o=np.argsort(a,kind='mergesort'); r=np.empty(len(a),float); r[o]=np.arange(len(a))
    # average ties
    sa=a[o]; i=0
    while i<len(a):
        j=i
        while j+1<len(a) and sa[j+1]==sa[i]: j+=1
        if j>i: r[o[i:j+1]]=(i+j)/2
        i=j+1
    return r
def spearman(x,y):
    rx,ry=rankdata(np.asarray(x,float)),rankdata(np.asarray(y,float))
    return float(np.corrcoef(rx,ry)[0,1])
gmeans=[]
for g in range(5):
    m=grp==g; pairs=[(ev[k][0],ev[k][3]) for k in np.where(m)[0]]
    nw,wm,wt=weekly_t_pairs(pairs); gmeans.append(float(nets[m].mean()))
    print(f"Q{g+1} n={int(m.sum())} turn_med={np.median(turns[m]):.4f} turn_range={turns[m].min():.4f}..{turns[m].max():.4f} net_mean={nets[m].mean():.5f} net_med={np.median(nets[m]):.5f} win_rate={(nets[m]>0).mean():.4f} weeks={nw} wk_mean={wm:.5f} wk_t={wt:.3f}")
print(f"ALL n={len(ev)} net_mean={nets.mean():.5f} net_med={np.median(nets):.5f}")
steps=[gmeans[i+1]-gmeans[i] for i in range(4)]
print("QMEANS "+" ".join(f"{x:.5f}" for x in gmeans))
print("QSTEPS "+" ".join(f"{x:+.5f}" for x in steps)+f" up_steps={sum(s>0 for s in steps)}/4 down_steps={sum(s<0 for s in steps)}/4")
print(f"SPEARMAN individual={spearman(turns,nets):.4f} quintile_means={spearman([1,2,3,4,5],gmeans):.4f}")
# halves descriptive (same pooled edges)
mid=win('2024-01-01','2024-01-01')[0]
for lab,cond in [('2021-23',np.array([x[0]<mid for x in ev])),('2024-26',np.array([x[0]>=mid for x in ev]))]:
    ms=[]
    for g in range(5):
        m=cond&(grp==g); ms.append(float(nets[m].mean()) if m.sum() else float('nan'))
        print(f"HALF {lab} Q{g+1} n={int(m.sum())} net_mean={ms[-1]:.5f}")
    print(f"HALF {lab} spearman_qmeans={spearman([1,2,3,4,5],ms):.4f} up_steps={sum(ms[i+1]>ms[i] for i in range(4))}/4")
print("TRIALS configs=1 stratification variable, 5 descriptive quintiles, no layer selection")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
