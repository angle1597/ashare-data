"""553 冷门右尾贡献审计: BASE∩D10右尾(546)与最好5%交易剔除后终值, 判收益集中度.
审计非选优: 不扫新参数/不选最优/无过线门槛, 只量化集中度. 口径复用546
(2021-26 v2面板+turn_v2, BASE应复现0.5%终值中位1.9264, EXCL替补版1.9398):
elig=主板&traded&nhist>=120&Cf>=3&~PIT isST&bad60==0&有限r20/off60&amt20>0;
BASE=elig&r20分位>0.6&off60分位<=0.2&amt20分位<=0.2(分位在elig内);
turn20=20日均(>=15有效日), pt=turn20分位(宇宙elig&turn20有限);
D10子集=BASE&(pt>0.9), EXCL=BASE&~(pt>0.9)(pt缺失保留).
门above[s]=主板等权水平>MA20; s=t-1信号, t收盘买(跳封涨停/停牌), 持10日
收盘卖(封跌停/停牌顺延, 窗末强制), 8槽等权种子0..29.
剔除口径(498同法, 事后诊断不可交易): 每种子实际成交笔按0.5%单笔净收益排序,
最好5% k=ceil(0.05*ntr)笔(TRIM5) / 实际成交的D10笔(D10CASH) 该槽同期间持现金
(乘数=1、不补选、选股时点不变); EXCL为546替补口径对照(候选层剔D10允许替补).
贡献口径(517同法): 每笔美元盈亏=槽位卖出前资本(0.5%)x(毛倍数-0.005-1),
占净收益=子集盈亏和/(终值-1), 逐种子中位+合并; 恒等式校验.
对照498(每年去最好5笔1.9264->0.7761)/517(前5票占净收益中位0.6705)仅对照不重跑.
纸面研究, 不下单."""
import os, sys, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")

def manifest(f):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)

panel_f, bs_f, turn_f = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz"
for f in (panel_f, bs_f, turn_f):
    manifest(f)
d = np.load(panel_f, allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(bs_f, allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
tn = np.load(turn_f, allow_pickle=False)
assert [str(x)[:10] for x in tn["days"]] == days and [str(s) for s in tn["syms"]] == syms
TURN = tn["turn"].astype(float)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} turn_finite_frac={np.isfinite(TURN).mean():.4f} (unit pct presumed, unverified)")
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
tv = np.where(np.isfinite(TURN) & (TURN > 0), TURN, 0.0); tc = np.isfinite(TURN) & (TURN > 0)
turn20 = np.where(rsum(tc,20) >= 15, rsum(tv,20)/np.maximum(rsum(tc,20),1), np.nan)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist>=120) & (Cf>=3) & (~ISST) & (bad60==0) & np.isfinite(r20) & np.isfinite(off60) & (amt20>0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P_[t,idx] = (o+0.5)/len(idx)
    return P_
elig_t = elig & np.isfinite(turn20)
pr, pa, po = pct(r20,elig), pct(amt20,elig), pct(off60,elig); pt = pct(turn20,elig_t)
BASE = elig & (pr>0.6) & (po<=0.2) & (pa<=0.2)
EXCL = BASE & ~(pt>0.9); REMOVED = BASE & (pt>0.9)
P = np.cumprod(1+Rc, axis=0)
m_ = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma20
di = {x:i for i,x in enumerate(days)}
S = di["2021-01-04"]; E = max(i for i,x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_signal_days={int(above[S-1:E-1].sum())}")
sig = slice(S-1, E-1)
print(f"FUNNEL elig_signal_stockdays={int(elig[sig].sum())} elig_t_share={elig_t[sig].sum()/elig[sig].sum():.4f}")
for k, mask in (("BASE",BASE),("EXCL",EXCL),("REMOVED_BASE&D10",REMOVED)):
    print(f"FUNNEL cell={k} mask={int(mask[sig].sum())} per_day={mask[sig].sum()/(E-S-1):.3f} zero_days={int((mask[sig].sum(1)==0).sum())}/{E-S-1}")
print(f"FUNNEL BASE_pt_missing={int((BASE[sig]&~np.isfinite(pt[sig])).sum())} removed_share_of_BASE={int(REMOVED[sig].sum())/int(BASE[sig].sum()):.6f} gate_open_REMOVED={int((REMOVED[sig]&above[sig][:,None]).sum())}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1],0), -1)
gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (unverified)")

def make_cand(mask):
    cand=[None]*T; skip=0; denom=0
    for t in range(max(S,1),E):
        if above[t-1]:
            bb = mask[t-1] & traded[t]; denom += int(bb.sum())
            idx = np.where(bb & ~luS[t])[0]; skip += int(bb.sum()-len(idx))
            if len(idx): cand[t]=idx
    return cand, denom, skip

COSTS=["0%","0.25%","0.5%","1%"]
def run_port(cand_, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0,0.0025,0.005,0.01), banned=None):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); alltrades=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; ban=[False]*K
        eq=np.zeros((end-start+1,nc)); tl=0; trades=[]
        bset=banned[si] if banned is not None else set()
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]
                    trades.append(dict(entry=ent[j],exit=t,sym=i,gross=float(gross),
                                       cap05_pre=float(cap[j,2]), banned=bool(ban[j]),
                                       d10=bool(pt[ent[j]-1,i]>0.9) if ent[j]>=1 else False))
                    cap[j] *= np.ones(nc) if ban[j] else (gross-costs); tl+=1
                    hold[j]=-1; ban[j]=False
            if t<end and t>=1 and above[t-1] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; ban[j]=(t,int(i)) in bset
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0 and not ban[j]: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl; alltrades.append(trades)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,trades=alltrades)

def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)

# 472 baseline + random control
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
months={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    if len(idx)==0 or len(nxt)==0: continue
    w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
    tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq=np.ones(E-S+1); v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=(1+r_b[t])
        if t==E or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq)
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f}")
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
dd=days[S+1:E+1]
def wk_seedmean(curves_ci):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    return np.array([list(weekly(dd,lr[i]).values()) for i in range(lr.shape[0])]).mean(0)
def wk_base(rate):
    return np.array(list(weekly(dd,np.diff(np.log(base_curve(rate)))).values()))
def tline(label,ex):
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
    return tt,pp

cand,denom,skip=make_cand(BASE)
tot=sum(len(c) for c in cand if c is not None)
print(f"CELL BASE clean_cand={tot} denom={denom} skip={skip} skip_rate={skip/denom:.4f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)}",flush=True)
cand_excl,denom_e,skip_e=make_cand(EXCL)
print(f"CELL EXCL clean_cand={sum(len(c) for c in cand_excl if c is not None)} denom={denom_e} skip={skip_e}",flush=True)
cand_rand=[None]*T
for t in range(max(S,1),E):
    if above[t-1]:
        ridx=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(ridx): cand_rand[t]=ridx
rand=run_port(cand_rand,range(1000,1030))
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
wk_rand=wk_seedmean(rand["curves"][:,:,2]); wb_g=wk_base(0.0)

full=run_port(cand,range(30))
excl=run_port(cand_excl,range(30))
for name,o in (("BASE",full),("EXCL_REFILL",excl)):
    for ci,c in enumerate(COSTS):
        print(f"FULL cell={name} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}",flush=True)
wk_base_strat=wk_seedmean(full["curves"][:,:,2])
tline("WEEKLY BASE@0.5% vs BASE472_gross",wk_base_strat-wb_g)
tline("WEEKLY BASE@0.5% vs RANDOM_0.5%",wk_base_strat-wk_rand)

# ---- per-seed trade sets: top5% and D10 filled ----
def net(tr): return tr["gross"]-0.005-1
def pnl(tr): return tr["cap05_pre"]*net(tr)
trim_bans=[]; d10_bans=[]; rows=[]
for si,trs in enumerate(full["trades"]):
    k=math.ceil(0.05*len(trs))
    ranked=sorted(trs,key=net,reverse=True); top=ranked[:k]
    d10=[tr for tr in trs if tr["d10"]]
    both=[tr for tr in top if tr["d10"]]
    trim_bans.append(set((tr["entry"],tr["sym"]) for tr in top))
    d10_bans.append(set((tr["entry"],tr["sym"]) for tr in d10))
    tot_pnl=sum(pnl(tr) for tr in trs); pos=sum(pnl(tr) for tr in trs if pnl(tr)>0)
    rows.append(dict(n=len(trs),k=k,nd10=len(d10),nboth=len(both),
        thresh=net(top[-1]), top_net_med=float(np.median([net(tr) for tr in top])),
        top_share=sum(pnl(tr) for tr in top)/tot_pnl, d10_share=sum(pnl(tr) for tr in d10)/tot_pnl if d10 else 0.0,
        both_share=sum(pnl(tr) for tr in both)/tot_pnl if both else 0.0,
        top_share_pos=sum(pnl(tr) for tr in top)/pos, d10_share_pos=sum(pnl(tr) for tr in d10)/pos if d10 else 0.0,
        rest_share=sum(pnl(tr) for tr in ranked[k:])/tot_pnl,
        ident_err=abs(tot_pnl-(full["fin"][si,2]-1)),
        d10_net_mean=float(np.mean([net(tr) for tr in d10])) if d10 else np.nan,
        top_in_d10_rate=len(both)/k, d10_in_top_rate=(len(both)/len(d10)) if d10 else np.nan))
def q(key):
    a=np.array([r[key] for r in rows],dtype=float)
    return f"med={np.nanmedian(a):.4f} p10={np.nanpercentile(a,10):.4f} p90={np.nanpercentile(a,90):.4f}"
print(f"TRADES per_seed n {q('n')} top5pct_k {q('k')} d10_filled {q('nd10')} overlap_top5_d10 {q('nboth')}")
print(f"TOP5 thresh_net {q('thresh')} top_net_med {q('top_net_med')} share_of_net_pnl {q('top_share')} share_of_pos_pnl {q('top_share_pos')} rest95_share_of_net {q('rest_share')}")
print(f"D10FILLED share_of_net_pnl {q('d10_share')} share_of_pos_pnl {q('d10_share_pos')} d10_net_mean_per_seed {q('d10_net_mean')}")
print(f"OVERLAP top5_that_are_d10_rate {q('top_in_d10_rate')} d10_that_are_top5_rate {q('d10_in_top_rate')} both_share_of_net {q('both_share')}")
print(f"IDENTITY max_abs_pnl_sum_minus_fin_minus1={max(r['ident_err'] for r in rows):.3g}")
# pooled
alltrs=[tr for trs in full["trades"] for tr in trs]
# pooled top5% defined per-seed (union of per-seed tops), pooled D10
top_keys=[set((tr["entry"],tr["sym"]) for tr in sorted(trs,key=net,reverse=True)[:math.ceil(0.05*len(trs))]) for trs in full["trades"]]
pool_top=[tr for si,trs in enumerate(full["trades"]) for tr in trs if (tr["entry"],tr["sym"]) in top_keys[si]]
pool_d10=[tr for tr in alltrs if tr["d10"]]
pool_both=[tr for si,trs in enumerate(full["trades"]) for tr in trs if tr["d10"] and (tr["entry"],tr["sym"]) in top_keys[si]]
pool_tot=sum(pnl(tr) for tr in alltrs); pool_pos=sum(pnl(tr) for tr in alltrs if pnl(tr)>0)
print(f"POOLED trades={len(alltrs)} top5_n={len(pool_top)} d10_n={len(pool_d10)} both_n={len(pool_both)} "
      f"net_pnl_sum={pool_tot:.4f} pos_pnl_sum={pool_pos:.4f} "
      f"top_share_net={sum(pnl(tr) for tr in pool_top)/pool_tot:.4f} d10_share_net={sum(pnl(tr) for tr in pool_d10)/pool_tot:.4f} "
      f"both_share_net={sum(pnl(tr) for tr in pool_both)/pool_tot:.4f} "
      f"top_share_pos={sum(pnl(tr) for tr in pool_top)/pool_pos:.4f} d10_share_pos={sum(pnl(tr) for tr in pool_d10)/pool_pos:.4f}")
rets=np.array([net(tr) for tr in alltrs]); d10rets=np.array([net(tr) for tr in pool_d10])
print(f"TRADE_NET_0.5% pooled mean={rets.mean():.4f} med={np.median(rets):.4f} p95={np.percentile(rets,95):.4f} p99={np.percentile(rets,99):.4f} max={rets.max():.4f} win={(rets>0).mean():.4f}")
print(f"D10_TRADE_NET_0.5% pooled n={len(d10rets)} mean={d10rets.mean():.4f} med={np.median(d10rets):.4f} win={(d10rets>0).mean():.4f} share_of_filled={len(d10rets)/len(rets):.4f}")

# ---- cash-removal runs ----
for name,bans in (("TRIM5PCT",trim_bans),("D10CASH",d10_bans)):
    o=run_port(cand,range(30),banned=bans)
    print(f"{name} banned_per_seed_med={int(np.median([len(b) for b in bans]))} banned_total={sum(len(b) for b in bans)} "
          f"ntr_med={int(np.median(o['ntr']))} same_ntr_as_base={bool(np.array_equal(o['ntr'],full['ntr']))}",flush=True)
    for ci,c in enumerate(COSTS):
        print(f"FULL cell={name} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}",flush=True)
        ratio=o["fin"][:,ci]/full["fin"][:,ci]
        print(f"{name}_RATIO_VS_BASE cost={c} med={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} "
              f"log_drop_med={np.median(np.log(full['fin'][:,ci])-np.log(o['fin'][:,ci])):.4f} seeds_below1={int((o['fin'][:,ci]<1).sum())}/30")
    wk=wk_seedmean(o["curves"][:,:,2])
    tline(f"WEEKLY {name}@0.5% vs BASE472_gross",wk-wb_g)
    tline(f"WEEKLY {name}@0.5% vs RANDOM_0.5%",wk-wk_rand)
    tline(f"PAIRED_WEEKLY {name}-BASE@0.5%",wk-wk_base_strat)
    # segment/year attribution from continuous run (498口径)
    curves=o["curves"][:,:,2]; lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1); ad=days[S+1:E+1]
    tot_lr=lr.sum(1); print(f"{name}_ATTR TOTAL log_med={np.median(tot_lr):.4f} exp_med={np.exp(np.median(tot_lr)):.4f}")
    for lab,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
        sel=np.array([int(x[:4]) in ys for x in ad]); per=lr[:,sel].sum(1)
        print(f"{name}_ATTR {lab} log_med={np.median(per):.4f} exp_med={np.exp(np.median(per)):.4f}")
    for y in range(2021,2027):
        sel=np.array([x.startswith(str(y)) for x in ad]); per=lr[:,sel].sum(1)
        print(f"{name}_ATTR YEAR{y} exp_med={np.exp(np.median(per)):.4f}")
# BASE/EXCL attribution for comparison
for name,o in (("BASE",full),("EXCL_REFILL",excl)):
    curves=o["curves"][:,:,2]; lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1); ad=days[S+1:E+1]
    for lab,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
        sel=np.array([int(x[:4]) in ys for x in ad]); per=lr[:,sel].sum(1)
        print(f"{name}_ATTR {lab} exp_med={np.exp(np.median(per)):.4f}")

# ---- event layer: clean candidates top5% vs D10 ----
cand_removed,_,_=make_cand(REMOVED)
ev=[]  # (net05, is_d10, entry)
for t in range(max(S,1),E):
    if cand[t] is None: continue
    d10set=set(int(i) for i in cand_removed[t]) if cand_removed[t] is not None else set()
    for i in cand[t]:
        ex=min(t+10,E)
        while ex<E and not (traded[ex,i] and not dnS[ex,i]): ex+=1
        ev.append((P[ex,i]/P[t,i]-1-0.005, int(i) in d10set, t))
ev_net=np.array([x[0] for x in ev]); ev_d10=np.array([x[1] for x in ev])
k_ev=math.ceil(0.05*len(ev_net)); order=np.argsort(-ev_net); top_idx=set(order[:k_ev].tolist())
ev_top=np.array([i in top_idx for i in range(len(ev_net))])
print(f"EVENT n={len(ev_net)} net_mean={ev_net.mean()*100:.4f}% net_med={np.median(ev_net)*100:.4f}% win={(ev_net>0).mean():.4f} sum_net={ev_net.sum():.4f}")
print(f"EVENT_TOP5PCT k={k_ev} thresh_net={ev_net[order[k_ev-1]]:.4f} top_mean={ev_net[ev_top].mean():.4f} sum_top={ev_net[ev_top].sum():.4f} "
      f"share_of_sum_net={ev_net[ev_top].sum()/ev_net.sum():.4f} rest_mean={ev_net[~ev_top].mean()*100:.4f}% rest_sum={ev_net[~ev_top].sum():.4f}")
print(f"EVENT_D10 n={int(ev_d10.sum())} net_mean={ev_net[ev_d10].mean()*100:.4f}% net_med={np.median(ev_net[ev_d10])*100:.4f}% win={(ev_net[ev_d10]>0).mean():.4f} "
      f"sum={ev_net[ev_d10].sum():.4f} share_of_sum_net={ev_net[ev_d10].sum()/ev_net.sum():.4f} share_of_cand={ev_d10.mean():.4f}")
both_ev=ev_top&ev_d10
print(f"EVENT_OVERLAP both_n={int(both_ev.sum())} top_that_are_d10={both_ev.sum()/k_ev:.4f} d10_that_are_top={both_ev.sum()/max(ev_d10.sum(),1):.4f} "
      f"both_sum={ev_net[both_ev].sum():.4f} both_share_of_sum_net={ev_net[both_ev].sum()/ev_net.sum():.4f} "
      f"excl_event_mean={ev_net[~ev_d10].mean()*100:.4f}% (546 EXCL event mean check)")

# standalone segments/years BASE (P2 reference, pseudo-OOS)
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0,e0=seg_bounds(a,b); o=run_port(cand,range(30),start=s0,end=e0)
    print(f"SEGMENT BASE {seg} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o=run_port(cand,range(30),start=s0,end=e0)
    print(f"YEAR BASE {y} standalone 0.5%: {summ(o,2)} occ={o['occ'].mean():.2f}",flush=True)

print("COMPARE_498 annual_best5_cash_removal med05 1.9264->0.7761 (30 trades/seed); COMPARE_517 top5_stocks_share_of_net_med=0.6705 (per-seed, by stock not trade)")
print("TRIALS 1 audit calibre: BASE/EXCL-refill/TRIM5PCT-cash/D10CASH x4 costs + contribution shares + event layer + random/472 controls; "
      "no parameter scan, no selection, trim/D10 sets ex-post; rule family ~15000 sets unverified")
print("NOTE cash removal no replacement overstates drop vs replacement world (EXCL refill shown for D10); best5% known only after exit, not tradable; "
      "pooled trades overlap across seeds/days not independent; share_of_net amplified by pos/neg offset (share_of_pos also shown); "
      "turn unit unverified; slippage beyond cost unverified (D10 small-float, direction reasoning unverified); Cf dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
