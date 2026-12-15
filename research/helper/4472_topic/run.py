#!/usr/bin/env python3
"""4472 过线候选滑点0.3/0.5/1%压力+成交量占比容量上限. paper only, formal_pass=0.
62爆发日变体: 引擎逐字复用 ref3071(3068/3061粗复权); 滑点=买入单边额外劣化s,
每笔因子=(P_exit/P_entry)/(1+s)-cost (294口径), 卖出滑点未另加, 真实滑点未核实.
548: 复用 548_qturn_lowcold.py build(5)/basket 口径, 因子=1+f*((1+r)/(1+s)-1-cost).
容量: 绑定额=min(入场日,离场日)成交额(Cf*V*100, V=手经4003验证量级, 逐笔精确未核实);
上限=槽数*占比*绑定额分位. 占比->滑点映射未核实, 不假定. 不改规则不报过线."""
import sys, os, math, datetime, bisect, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} burst_days={sum(1 for t in range(s,e) if mask[t].sum()>20)}")

def cand_lists(s_,e_,random=False):
    out={}
    for t in range(s_,e_):
        if int(mask[t-1].sum())>20: continue
        mm=(elig[t]&traded[t]&~luS[t]) if random else (mask[t-1]&traded[t]&elig[t]&~luS[t])
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out

def run62(seed,cost,slip,s_,e_,cands):
    rng=np.random.default_rng(seed); K,Hd=8,10
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e_-s_+1); trades=[]
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
                g=P[t,i]/P[ent[j],i]; cap[j]*=(g/(1+slip)-cost); hold[j]=-1
                trades.append((ent[j],t,int(i)))
        if t<e_ and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])/(1+slip)
        eq[t-s_]=v.sum()
    return eq,trades

def stats62(cost,slip,s_,e_,cands):
    terms,dds,ntr,curves=[],[],[],[]
    for sd in range(30):
        eq,tr=run62(sd,cost,slip,s_,e_,cands)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)),dd=float(np.median(dds)),
                ntr=float(np.median(ntr)),curve=np.median(curves,axis=0))

cand=cand_lists(s,e); cand_r=cand_lists(s,e,random=True)
base=stats62(0.005,0.0,s,e,cand)
print(f"62_BASELINE cost0.5 slip0 med={base['med']:.4f} p10={base['p10']:.4f} p90={base['p90']:.4f} dd={base['dd']:.4f} trades_med={base['ntr']:.0f} target=2.7307")
assert abs(base['med']-2.7307)<0.00005,"62 baseline replica failed"
for cost in (0.0025,0.005,0.01):
    r=base if cost==0.005 else stats62(cost,0.0,s,e,cand)
    print(f"62_COST {cost:.4f} slip0 med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd={r['dd']:.4f}")
# elig等权对照
ew=np.zeros(T)
for t in range(s,e+1):
    ii=np.where(elig[t])[0]; ew[t]=Rc[t,ii].mean() if len(ii) else 0.0
ew_full=float(np.prod(1+ew[s:e+1])); nav=np.cumprod(1+ew[s:e+1])
print(f"EW_ELIG terminal={ew_full:.4f} mdd={float((nav/np.maximum.accumulate(nav)-1).min()):.4f}")
def weekly(curve):
    wk={}
    for t in range(s,e+1):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=curve[t-s]
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
cum=np.cumprod(1+ew); wk_b={}
for t in range(s,e+1): wk_b[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=cum[t]/cum[s-1]
w_b=np.diff(np.log(np.array([wk_b[k] for k in sorted(wk_b)])))
for slip in (0.0,0.003,0.005,0.01):
    r=base if slip==0 else stats62(0.005,slip,s,e,cand)
    rr=stats62(0.005,slip,s,e,cand_r)
    w_s=weekly(r['curve']); m=min(len(w_s),len(w_b)); diff=w_s[:m]-w_b[:m]
    tstat=diff.mean()/(diff.std(ddof=1)/math.sqrt(m))
    print(f"62_SLIP {slip:.4f} cost0.5 med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd={r['dd']:.4f} trades_med={r['ntr']:.0f} ratio_vs_slip0={r['med']/base['med']:.4f} random_med={rr['med']:.4f} incr={r['med']-rr['med']:.4f} weekly_n={m} excess_mean={diff.mean():.5f} t_vs_ew={tstat:.4f}")
    for lab,a,b in [('2021-23','2021-01-04','2023-12-31'),('2024-26','2024-01-01','2026-11-30')]:
        ss=days.index(next(x for x in days if x>=a)); ee=max(i for i,x in enumerate(days) if x<=b)
        rs=stats62(0.005,slip,ss,ee,cand_lists(ss,ee))
        print(f"62_SEG slip={slip:.4f} {lab} med={rs['med']:.4f} p10={rs['p10']:.4f} dd={rs['dd']:.4f}")
    yrs=[]
    for y in range(2021,2027):
        ss=days.index(next(x for x in days if x>=f'{y}-01-01'))
        ee=max(i for i,x in enumerate(days) if x<=(f'{y}-12-31' if y<2026 else '2026-11-30'))
        yrs.append(stats62(0.005,slip,ss,ee,cand_lists(ss,ee))['med'])
    print(f"62_YEARS slip={slip:.4f} "+" ".join(f"{y}={v:.4f}" for y,v in zip(range(2021,2027),yrs))+f" cum2023-26={np.prod(yrs[2:]):.4f}")
# 62容量: 全种子实际成交绑定额
bind=[]; ent_amt=[]
for sd in range(30):
    _,tr=run62(sd,0.005,0.0,s,e,cand)
    for en,ex,i in tr:
        a_en=Cf[en,i]*np.nan_to_num(V[en,i])*100; a_ex=Cf[ex,i]*np.nan_to_num(V[ex,i])*100
        ent_amt.append(a_en); bind.append(min(a_en,a_ex))
bind=np.array(bind); ent_amt=np.array(ent_amt)
print(f"62_CAPACITY trades_allseeds={len(bind)} entry_amt_yuan p10={np.percentile(ent_amt,10):.0f} med={np.median(ent_amt):.0f} bind_amt p10={np.percentile(bind,10):.0f} med={np.median(bind):.0f} p90={np.percentile(bind,90):.0f}")
for share in (0.01,0.03,0.05):
    print(f"62_CAP share={share:.2f} slot_cap_p10_yuan={share*np.percentile(bind,10):.0f} slot_cap_med_yuan={share*np.median(bind):.0f} total8slot_p10_yuan={8*share*np.percentile(bind,10):.0f} total8slot_med_yuan={8*share*np.median(bind):.0f}")
for total in (100000,500000,1000000):
    sh=(total/8)/bind
    print(f"62_SHARE total={total} slot={total//8} share_med={np.median(sh):.5f} share_p90={np.percentile(sh,90):.5f} frac_gt1pct={float((sh>0.01).mean()):.4f} frac_gt3pct={float((sh>0.03).mean()):.4f} frac_gt5pct={float((sh>0.05).mean()):.4f}")

# ---------- 548 ----------
import pandas as pd
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str}).dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
mm=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)]
mm=mm.sort_values('pubDate').drop_duplicates(subset=['code','statDate'],keep='first')
code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
keep=[]; last={}
for c,sd in zip(mm.code.str[-6:],mm.pubDate.dt.strftime('%Y-%m-%d')):
    dd=datetime.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
inc=np.zeros((T,N),bool)
for code,sd in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx: inc[bi,code_idx[code]]=True
sig=inc.copy(); sig[:s]=False; sig[e+1:]=False
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sw(C[:,j0:j0+512],60,axis=0); mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
lowcold=np.zeros((T,N),bool); lowcold[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
sig=sig&lowcold; sig_days=[t for t in range(s,e+1) if sig[t].any()]
isSTb=bs['isST'].astype(bool); jdx=np.arange(N)
_sell=np.isfinite(C)&(R>-0.095)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
    ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
    return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
by={}; CAP=10000.0
for t in sig_days:
    ex_all,ok=defer(np.full(N,t+4,dtype=np.int32)); lst=[]
    for i in np.where(sig[t])[0]:
        o=O[t,i]
        if not np.isfinite(o) or o<=0 or isSTb[t,i] or Cf[t-1,i]<3 or o>=1.095*Cf[t-1,i]: continue
        sh=int(CAP//(o*100))*100
        if sh<=0 or not ok[i]: continue
        lst.append(dict(en=int(t),ex=int(ex_all[i]),i=int(i),f=float(sh*o/CAP),
                        r=float(C[ex_all[i],i]/o-1),yr=int(days[t][:4])))
    if lst: by[t]=lst
ev=[x for v in by.values() for x in v]
print(f"548_EVENTS buyable={len(ev)} days={len(by)} target=153")
def basket548(slip,cost=0.005):
    terms=[]; ntr=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); free=-1; cap=1.0; n=0
        for t in sorted(by):
            if t<=free: continue
            tr=by[t][int(rng.integers(len(by[t])))]
            cap*=1+tr['f']*((1+tr['r'])/(1+slip)-1-cost); free=tr['ex']; n+=1
        terms.append(cap); ntr.append(n)
    terms=np.array(terms)
    return float(np.median(terms)),float(np.percentile(terms,10)),float(np.percentile(terms,90)),float(np.median(ntr))
b548=basket548(0.0)
print(f"548_BASELINE cost0.5 slip0 med={b548[0]:.4f} p10={b548[1]:.4f} p90={b548[2]:.4f} trades_med={b548[3]:.0f} target=1.9259")
assert abs(b548[0]-1.9259)<0.00005,"548 baseline replica failed"
for cost in (0.0025,0.005,0.01):
    r=basket548(0.0,cost); print(f"548_COST {cost:.4f} slip0 med={r[0]:.4f} p10={r[1]:.4f} p90={r[2]:.4f}")
for slip in (0.003,0.005,0.01):
    r=basket548(slip)
    print(f"548_SLIP {slip:.4f} cost0.5 med={r[0]:.4f} p10={r[1]:.4f} p90={r[2]:.4f} ratio_vs_slip0={r[0]/b548[0]:.4f}")
bind548=np.array([min(Cf[x['en'],x['i']]*np.nan_to_num(V[x['en'],x['i']])*100,
                      Cf[x['ex'],x['i']]*np.nan_to_num(V[x['ex'],x['i']])*100) for x in ev])
print(f"548_CAPACITY events={len(bind548)} bind_amt p10={np.percentile(bind548,10):.0f} med={np.median(bind548):.0f} p90={np.percentile(bind548,90):.0f}")
for share in (0.01,0.03,0.05):
    print(f"548_CAP share={share:.2f} single_cap_p10_yuan={share*np.percentile(bind548,10):.0f} single_cap_med_yuan={share*np.median(bind548):.0f}")
for total in (10000,100000,500000):
    sh=total/bind548
    print(f"548_SHARE single={total} share_med={np.median(sh):.5f} share_p90={np.percentile(sh,90):.5f} frac_gt1pct={float((sh>0.01).mean()):.4f} frac_gt5pct={float((sh>0.05).mean()):.4f}")
print("TRIALS slip_tiers=3x2candidates +cost3 +capacity shares pre-fixed; no search, no rule change")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
