#!/usr/bin/env python3
"""4476 财报不亏过滤对62冷门池收益的边际贡献 (有/无对照, 边际贡献审计 formal_pass=0).
机制先行: 冷门池=低成交额+低位+近20日不弱, 本质博冷票被重新定价; 亏损股多一层基本面
  尾部(ST/退市/再融资稀释/业绩继续恶化)且反弹常为纯情绪, 不亏过滤可能砍掉左尾、
  提高终值中位与p10; 反面: 亏损也正是冷门与高弹性来源, 过滤可能同时砍掉右尾暴涨票,
  且财报滞后(季报披露晚于价格), 边际贡献可能为零甚至为负. 本题只测边际, 不预设方向.
口径: 精确复用4471_topic/run.py的62面板/冷门池构造(burst>20不入, 价格>=3,
  pr>0.6, pa<=0.2, po<=0.2, 持10日, 8槽, 种子0-29, 成本扣终值), 先assert复现2.7307.
  分位仍在无财报过滤的elig宇宙上计算, 财报过滤只作用于冷门候选掩码之后,
  以隔离过滤本身的边际(不与分位重算混杂).
财报PIT: fin_bs.csv.gz, pubDate为披露日; 信号日=t-1, 只用pubDate<=信号日的报告,
  取其中statDate最大者(同statDate取最早披露, 修订版不回填); 无记录=fail-closed剔除(治疗组).
  主定义不亏=epsTTM>=0(TTM口径, 与548一致); 敏感性=最新一期netProfit>=0(YTD累计口径);
  诊断组=仅epsTTM<0亏损票(看被砍掉的那部分本身赚不赚). 预定4臂全报, 不挑臂.
指标: 成本0.25/0.5/1%终值中位(30种子), 扣0.5% p10/p90/回撤中位/两段/逐年/周t,
  对照=无过滤基线同种子配对终值差t. 两段逐年=权益比跨种子中位; 周t=中位种子曲线周对数收益t.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板+fin_bs)
"""
import pathlib, datetime, warnings, bisect
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} arms=4 trials_new=3 (prespecified: epsTTM>=0 primary, netProfit>=0 sensitivity, epsTTM<0 diagnostic; baseline is replica, all arms reported)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel entry=close_t(signal_t-1) exit=close_t+10_deferred_if_limitdown_or_halted T+1_by_construction")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')

# ---------- 财报 PIT 矩阵 ----------
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
print(f"FIN rows={len(fin)} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} statDate {fin.statDate.min()}..{fin.statDate.max()} epsTTM_nan={int(fin.epsTTM.isna().sum())} netProfit_nan={int(fin.netProfit.isna().sum())}")
fin=fin.dropna(subset=['pubDate','statDate']).copy()
fin['code6']=fin.code.str[-6:]
# 同 code+statDate 只留最早披露(修订不回填); 再按 pubDate 顺序, statDate 递增才更新(PIT最新期)
fin=fin.sort_values(['code6','statDate','pubDate']).drop_duplicates(subset=['code6','statDate'],keep='first')
code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
def build(mode):
    """mode: pub_le (pubDate<=day, correct PIT) / pub_lt (pubDate<day strict) / stat_le (statDate<=day, lookahead wrong)"""
    HAS=np.zeros((T,N),bool); OK=np.zeros((T,N),bool); AGE=np.full((T,N),np.nan)
    days_arr=np.array(days); n=0
    for code6,g in fin.groupby('code6'):
        if code6 not in code_idx: continue
        n+=1; i=code_idx[code6]
        if mode=='stat_le':
            g=g.sort_values(['statDate']); keys=list(g.statDate); eps=list(g.epsTTM); stat=list(g.statDate)
            idx=np.searchsorted(np.array(keys),days_arr,side='right')-1
        else:
            g=g.sort_values(['pubDate','statDate']); eff_k=[];eff_e=[];eff_s=[];best=""
            for pub,st,e in zip(g.pubDate,g.statDate,g.epsTTM):
                if st>best: best=st; eff_k.append(pub); eff_e.append(e); eff_s.append(st)
            if not eff_k: continue
            keys,eps,stat=eff_k,eff_e,eff_s
            side='right' if mode=='pub_le' else 'left'
            idx=np.searchsorted(np.array(keys),days_arr,side=side)-1
        ok=idx>=0
        if not ok.any(): continue
        ea=np.array(eps,float)
        HAS[ok,i]=True
        OK[ok,i]=np.isfinite(ea[idx[ok]])&(ea[idx[ok]]>=0)
        # age: signal day minus statDate of latest usable report (calendar days)
        dd=pd.to_datetime(days_arr[ok]); ss=pd.to_datetime(np.array(stat)[idx[ok]])
        AGE[ok,i]=(dd-ss).days.values.astype(float)
    return HAS,OK,AGE,n
HAS_PUB,OK_PUB,AGE_PUB,n_codes_fin=build('pub_le')
HAS_STRICT,OK_STRICT,AGE_STRICT,_=build('pub_lt')
HAS_STAT,OK_STAT,AGE_STAT,_=build('stat_le')
print(f"FIN codes_in_panel={n_codes_fin} arms: B=pubDate<=signal(correct PIT) C=statDate<=signal(lookahead,WRONG) D=pubDate<signal(strict) missing=fail_closed")
lag=(pd.to_datetime(fin.pubDate)-pd.to_datetime(fin.statDate)).dt.days
print(f"LAG pubDate-statDate days n={len(lag)} median={lag.median():.0f} p10={lag.quantile(.1):.0f} p90={lag.quantile(.9):.0f} max={lag.max()} neg={int((lag<0).sum())} zero={int((lag==0).sum())}")
print(f"FIN_MISSING pubDate_nan_or_statDate_nan_dropped_before={int(fin.pubDate.isna().sum()+fin.statDate.isna().sum())} epsTTM_nan={int(fin.epsTTM.isna().sum())}")

# ---------- 62 冷门池 (4471 精确复用) ----------
def pct_mats(price_floor=3.0):
    elig=main&traded&(nhist>=120)&(Cf>=price_floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    def pct(x):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            ii=np.where(elig[t])[0]
            if len(ii)<300: continue
            o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
        return Pp
    return elig,pct(r20),pct(amt20),pct(off60)
elig,pr,pa,po=pct_mats()
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
def cand(fin_mask=None):
    """fin_mask: (T,N) bool, 在信号日 t-1 上判定; None=无过滤基线. burst计数沿4471: 过滤前候选数>20不入."""
    out={}
    for t in range(s,e):
        if int(mask[t-1].sum())>20: continue
        m=mask[t-1] if fin_mask is None else (mask[t-1]&fin_mask[t-1])
        ii=np.where(m&traded[t]&elig[t]&~luS[t])[0]
        if len(ii): out[t]=ii
    return out
def run62(seed,cv,cost,hold=10,slots=8):
    rng=np.random.default_rng(seed); K=slots
    cap=np.full(K,1.0/K); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); entries=0
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                cap[j]*=(P[t,i]/P[ent[j],i]-cost); hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entries+=1
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        eq[t-s]=v.sum()
    return eq,entries
def seg62(eqs):
    def ratio(t0,t1): return float(np.median(eqs[:,t1-s]/eqs[:,t0-s])) if t0>s else float(np.median(eqs[:,t1-s]))
    last={y:max(t for t in range(s,e+1) if yrs[t]==y) for y in range(2021,2027)}
    seg=(ratio(s,last[2023]), float(np.median(eqs[:,e-s]/eqs[:,last[2023]-s])))
    yr={y:(ratio(s,last[y]) if y==2021 else float(np.median(eqs[:,last[y]-s]/eqs[:,last[y-1]-s]))) for y in range(2021,2027)}
    return seg,yr
def weekt62(eqs):
    med=np.median(eqs,axis=0); wk={}
    for k,t in enumerate(range(s,e+1)):
        iso=datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[iso]=med[k]
    vals=np.array(list(wk.values())); return tstat(np.diff(np.log(vals))), len(vals)-1

# 候选层漏斗(信号日口径, burst日除外与cand一致)
sig_days=[t for t in range(s,e) if int(mask[t-1].sum())<=20]
base_cand=np.array([int((mask[t-1]&traded[t]&elig[t]&~luS[t]).sum()) for t in sig_days])
def cand_share(fm):
    return np.array([int((mask[t-1]&fm[t-1]&traded[t]&elig[t]&~luS[t]).sum()) for t in sig_days])
for nm,fm in [("has_fin_pub",HAS_PUB),("B_pub_le_eps>=0",OK_PUB),("C_stat_le_eps>=0_LOOKAHEAD",OK_STAT),("D_pub_lt_eps>=0",OK_STRICT)]:
    cc=cand_share(fm)
    print(f"FUNNEL {nm} candidates={int(cc.sum())}/{int(base_cand.sum())} share={cc.sum()/max(base_cand.sum(),1):.4f} cand_days_nonempty={int((cc>0).sum())}/{len(sig_days)}")
print(f"FUNNEL baseline candidates={int(base_cand.sum())} cand_days_nonempty={int((base_cand>0).sum())}/{len(sig_days)} burst_days_excluded={e-s-len(sig_days)}")

# flip audit on candidate layer (signal days, burst excluded, entry-eligible)
flip_bc=flip_bd=only_stat=only_pub=0
age_pub_l=[]; age_stat_l=[]
for t in sig_days:
    m=mask[t-1]&traded[t]&elig[t]&~luS[t]
    ii=np.where(m)[0]
    flip_bc+=int((OK_PUB[t-1,ii]!=OK_STAT[t-1,ii]).sum()); flip_bd+=int((OK_PUB[t-1,ii]!=OK_STRICT[t-1,ii]).sum())
    only_stat+=int((OK_STAT[t-1,ii]&~OK_PUB[t-1,ii]).sum()); only_pub+=int((OK_PUB[t-1,ii]&~OK_STAT[t-1,ii]).sum())
    age_pub_l.extend(AGE_PUB[t-1,ii][np.isfinite(AGE_PUB[t-1,ii])].tolist()); age_stat_l.extend(AGE_STAT[t-1,ii][np.isfinite(AGE_STAT[t-1,ii])].tolist())
nb=int(base_cand.sum())
print(f"FLIP candidates={nb} B_vs_C_stat_disagree={flip_bc} ({flip_bc/nb:.4f}) only_stat_ok={only_stat} only_pub_ok={only_pub} B_vs_D_strict_disagree={flip_bd} ({flip_bd/nb:.4f})")
print(f"AGE latest_report_statDate_age_at_signal days B_pub median={np.median(age_pub_l):.0f} p90={np.percentile(age_pub_l,90):.0f} C_stat median={np.median(age_stat_l):.0f} p90={np.percentile(age_stat_l,90):.0f}")
ARMS=[("A_baseline_nofin",None),("B_pub_le_eps>=0",OK_PUB),("C_stat_le_eps>=0_LOOKAHEAD",OK_STAT),("D_pub_lt_eps>=0",OK_STRICT)]
base_terms=None
for name,fm in ARMS:
    cv=cand(fm); ncand=sum(len(v) for v in cv.values())
    med={}; eqs5=None; terms=None; ents=None
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cv,cost) for sd in range(30)]
        eqs=np.array([x[0] for x in rr]); med[cost]=float(np.median(eqs[:,-1]))
        if cost==0.005: eqs5=eqs; terms=eqs[:,-1]; ents=float(np.median([x[1] for x in rr]))
    seg,yr=seg62(eqs5); wt,nwk=weekt62(eqs5)
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs5]))
    if name=="A_baseline_nofin":
        base_terms=terms.copy(); assert abs(med[0.005]-2.7307)<0.00005,"62 replica failed"; print("REPLICA_OK 62 baseline=2.7307")
    difft=tstat(terms-base_terms) if base_terms is not None and name!="A_baseline_nofin" else float('nan')
    diffmed=float(np.median(terms-base_terms)) if name!="A_baseline_nofin" else float('nan')
    print(f"ARM {name} candidates={ncand} cand_days={len(cv)} entries_med={ents:.0f} term_c025={med[0.0025]:.4f} term_c05={med[0.005]:.4f} term_c10={med[0.01]:.4f} "
          f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_med={dd:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
          f"yr=" + ",".join(f"{y}:{yr[y]:.4f}" for y in yr) +
          f" week_t={wt:.3f} nweeks={nwk} diff_vs_A_med={diffmed:.4f} diff_vs_A_paired_t={difft:.3f}")
print("NOTE pit-caliber audit only; C is deliberate lookahead counterfactual, never tradable; burst count uses pre-filter candidate count (4471 rule unchanged); percentiles computed on unfiltered elig universe")
print("NOTE rolling-OOS: none true; 62 itself is in-sample-inspired (burst-day variant), segments/yearly are pseudo-OOS description only; fin filter is prespecified discipline, not fitted here, but that does not make arm B out-of-sample validated")
print("formal_pass=0 (pit-caliber audit; no five-line/split-half pass claimed, paper-only unchanged)")
