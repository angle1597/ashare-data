#!/usr/bin/env python3
"""4493 62同票重复入选审计: 重复入选次数分布、间隔与贡献集中度, 剔除重复入选后终值.
机制一句: 若62终值主要靠少数票反复入槽贡献, 同票只许首次入槽(其后永久剔除, 预定规则不扫间隔阈值)
 后终值应明显塌陷且贡献前10/前1%占比高; 若剔重后终值大体保留、贡献分散, 收益是候选池广度而非
 少数票重复收割. 本项只判定不改冻结规则, formal_pass=0.
口径分清: (1)候选池重复=6258候选(1182日)按票计数/相邻入选交易日差; (2)实际入槽腿重复=
 30种子基线腿(中位911/种子)按种子统计后取中位(贡献/间隔同), 不固定单一种子.
贡献集中度: 每种子按票汇总腿log净贡献 sum log(离场/入场-0.5%成本) 与腿净收益 sum(倍数-1),
 前10票/前1%票(ceil(1%*入槽票数))占该种子总log/总净收益之比, 30种子取中位(p10/p90附).
剔重版: 与基线同候选池/同种子/八槽/持10日收盘出, 仅cl再剔除历史上已入槽过的票(永久),
 空槽无合格候选则闲置; 对照组=基线, 配对种子log终值差t.
统一标准: 主板前缀/含面板内退市/PIT isST<0.5剔真实ST/T+1(信号u=t-1收盘已知,t收盘入场,
 入场封涨停luS剔除可替补,离场收盘跌停封死dnS顺延)/成本0.25,0.5,1%(主报0.5%)/周等权t/两段.
基线assert复现: 候选6258、1182日、扣0.5%终值中位2.7307、腿中位911, 不符停. formal_pass=0.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板)
"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
from collections import Counter, defaultdict
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=1 (prespecified no-repeat audit variant, baseline=control, no gap-threshold scan)")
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
t23=max(i for i,x in enumerate(days) if x<='2023-12-31')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} seg_split={days[t23]} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e
def metrics(eqs, legs_list):
    med=np.median(eqs,axis=0)
    wk={}
    for k,t in enumerate(range(s,e+1)):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=med[k]
    vals=np.array(list(wk.values())); wret=np.diff(np.log(vals))
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    seg1=float(np.median(eqs[:,t23-s])); seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s]))
    yrf={}; prev=np.ones(eqs.shape[0])
    for yr in range(2021,2027):
        cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
    return dict(term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
                p90=float(np.percentile(eqs[:,-1],90)),dd=dd,seg1=seg1,seg2=seg2,yrf=yrf,
                week_t=tstat(wret),nweeks=len(wret),legs=float(np.median(legs_list)))
def report(name,bycost,base_terms=None):
    m=bycost[0.005]
    pdiff=""
    if base_terms is not None:
        pdiff=f" paired_logdiff_t_vs_base={tstat(np.log(m['terms']/base_terms)):.3f} paired_med_ratio={np.median(m['terms']/base_terms):.4f}"
    yrf=" ".join(f"y{yr}={m['yrf'][yr]:.4f}" for yr in range(2021,2027))
    print(f"CELL62 {name} term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} "
          f"term_c10={bycost[0.01]['term']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} "
          f"seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} week_t={m['week_t']:.3f} nweeks={m['nweeks']} "
          f"legs_med={m['legs']:.0f}{pdiff} {yrf}")

# ---------- 62 candidate pool (identical to 4486) ----------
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
cv={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
cand_total=sum(len(v) for v in cv.values())
print(f"CAND62 total={cand_total} cand_days={len(cv)} cand_per_day_mean={np.mean([len(v) for v in cv.values()]):.2f} cand_per_day_med={np.median([len(v) for v in cv.values()]):.1f}")
assert cand_total==6258 and len(cv)==1182, f"candidate replica failed {cand_total} {len(cv)}"

# ---------- (1) candidate-pool repeat audit ----------
cand_days_by=defaultdict(list)
for t in sorted(cv):
    for i in cv[t]: cand_days_by[int(i)].append(t)
counts=np.array([len(v) for v in cand_days_by.values()])
hist=Counter(counts.tolist())
def bucket_str(cnts):
    b=[("k1",1,1),("k2",2,2),("k3",3,3),("k4",4,4),("k5",5,5),("k6_10",6,10),("k11_20",11,20),("k21p",21,10**9)]
    out=[]
    for nm,lo,hi in b:
        sel=cnts[(cnts>=lo)&(cnts<=hi)]
        out.append(f"{nm}_stocks={len(sel)}({len(sel)/len(cnts):.4f})_entries={int(sel.sum())}({sel.sum()/cnts.sum():.4f})")
    return " ".join(out)
print(f"CAND_REPEAT distinct_stocks={len(counts)} repeat_entries={int(cand_total-len(counts))} "
      f"repeat_entry_share={(cand_total-len(counts))/cand_total:.4f} stocks_ge2={int((counts>=2).sum())} "
      f"stocks_ge2_share={(counts>=2).mean():.4f} stocks_ge3={int((counts>=3).sum())} stocks_ge5={int((counts>=5).sum())} "
      f"max_count={int(counts.max())} mean_per_distinct={counts.mean():.4f} med_per_distinct={np.median(counts):.1f} "
      f"p90_per_distinct={np.percentile(counts,90):.1f}")
print(f"CAND_REPEAT_HIST {bucket_str(counts)}")
top_cand=sorted(cand_days_by.items(),key=lambda kv:-len(kv[1]))[:10]
print("CAND_TOP10 "+" ".join(f"{syms[i]}:{len(v)}" for i,v in top_cand))
cand_gaps=np.array([b-a for v in cand_days_by.values() for a,b in zip(v[:-1],v[1:])],float)
def gap_str(g,prefix):
    q=np.percentile(g,[10,25,50,75,90])
    bk=[("le10",g<=10),("11_20",(g>10)&(g<=20)),("21_60",(g>20)&(g<=60)),
        ("61_120",(g>60)&(g<=120)),("121_250",(g>120)&(g<=250)),("gt250",g>250)]
    return (f"{prefix} n_gaps={len(g)} mean={g.mean():.2f} p10={q[0]:.1f} p25={q[1]:.1f} med={q[2]:.1f} "
            f"p75={q[3]:.1f} p90={q[4]:.1f} "+" ".join(f"share_{nm}={sel.mean():.4f}" for nm,sel in bk))
print(gap_str(cand_gaps,"CAND_GAP"))
episodes=[1+sum(1 for a,b in zip(v[:-1],v[1:]) if b-a>1) for v in cand_days_by.values()]
ep=np.array(episodes,float)
print(f"CAND_EPISODE episodes_total={int(ep.sum())} episodes_per_distinct_med={np.median(ep):.1f} "
      f"episodes_per_distinct_mean={ep.mean():.4f} entries_per_episode={cand_total/ep.sum():.4f} "
      f"stocks_single_episode={int((ep==1).sum())} stocks_single_episode_share={(ep==1).mean():.4f}")

# ---------- 62 engine with leg records + optional permanent no-repeat ----------
def run62(seed,cost,norepeat=False):
    K=8; w0=0.125
    rng=np.random.default_rng(seed)
    cap=np.full(K,w0); state=np.zeros(K,int)
    hold_i=np.full(K,-1); ent_day=np.zeros(K,int); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=[]; ever=set(); banned_cand=0; occ=0.0
    for t in range(s,e+1):
        for j in range(K):
            if state[j]!=1 or t<exd[j]: continue
            i=hold_i[j]
            if (traded[t,i] and not dnS[t,i]) or t==e:
                mult=float(P[t,i]/ent_f[j]-cost)
                cap[j]*=mult; legs.append((int(ent_day[j]),int(i),int(t),mult))
                state[j]=0; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if state[j]==0]
            held=set(h for h in hold_i if h>=0)
            cl=[int(i) for i in cv[t] if i not in held]
            if norepeat:
                banned_cand+=sum(1 for i in cl if i in ever)
                cl=[i for i in cl if i not in ever]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    i=int(i); hold_i[j]=i; exd[j]=t+10; state[j]=1
                    ent_day[j]=t; ent_f[j]=P[t,i]; ever.add(i)
        occ+=float((state==1).sum())/K
        v=cap.copy()
        for j in range(K):
            if state[j]==1: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    return eq,legs,banned_cand,occ/(e-s+1)

res={}
for name,nr in [("base",False),("norepeat_first_only",True)]:
    bycost={}
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,nr) for sd in range(30)]
        eqs=np.array([x[0] for x in rr])
        mm=metrics(eqs,[len(x[1]) for x in rr]); mm['terms']=eqs[:,-1]
        mm['occ_med']=float(np.median([x[3] for x in rr]))
        mm['banned_cand_med']=float(np.median([x[2] for x in rr]))
        if cost==0.005: mm['legs_by_seed']=[x[1] for x in rr]
        bycost[cost]=mm
    res[name]=bycost
    report(name,bycost,None if name=="base" else res["base"][0.005]['terms'])
    print(f"OCC62 {name} slot_occupancy_med={bycost[0.005]['occ_med']:.4f} banned_cand_entries_med={bycost[0.005]['banned_cand_med']:.0f}")
base=res["base"][0.005]
assert abs(base['term']-2.7307)<0.00005, f"62 replica failed {base['term']}"
assert base['legs']==911, f"62 legs replica failed {base['legs']}"
print(f"REPLICA_OK 62 baseline={base['term']:.4f} legs_med={base['legs']:.0f}")

# ---------- (2) slot-leg repeat / gap / contribution, per seed then median ----------
def med_p10_p90(vals):
    v=np.array(vals,float)
    return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
per=defaultdict(list); slot_gaps_all=[]
for legs in base['legs_by_seed']:
    by_stock=defaultdict(list)
    for en,i,ex,mult in legs: by_stock[i].append((en,mult))
    cnts=np.array([len(v) for v in by_stock.values()])
    per['legs'].append(len(legs)); per['distinct'].append(len(cnts))
    per['repeat_legs'].append(len(legs)-len(cnts))
    per['repeat_share'].append((len(legs)-len(cnts))/len(legs))
    per['stocks_ge2'].append(int((cnts>=2).sum())); per['stocks_ge2_share'].append((cnts>=2).mean())
    per['stocks_ge3'].append(int((cnts>=3).sum())); per['max_count'].append(int(cnts.max()))
    for k in (1,2,3,4):
        per[f'hist_k{k}_stocks'].append(int((cnts==k).sum()))
    per['hist_k5p_stocks'].append(int((cnts>=5).sum()))
    per['hist_k5p_entry_share'].append(cnts[cnts>=5].sum()/cnts.sum())
    gaps=np.array([b[0]-a[0] for v in by_stock.values() for a,b in zip(sorted(v)[:-1],sorted(v)[1:])],float)
    slot_gaps_all.extend(gaps.tolist())
    if len(gaps):
        per['gap_med'].append(np.median(gaps)); per['gap_mean'].append(gaps.mean())
        per['gap_share_le10'].append((gaps<=10).mean())
        per['gap_share_le20'].append((gaps<=20).mean()); per['gap_share_le60'].append((gaps<=60).mean())
        per['gap_share_gt250'].append((gaps>250).mean())
    # contribution: by stock sum log / sum net, cost 0.5% legs
    log_by=np.array([sum(np.log(m) for _,m in v) for v in by_stock.values()])
    net_by=np.array([sum(m-1 for _,m in v) for v in by_stock.values()])
    for tag,arr in [("log",log_by),("net",net_by)]:
        tot=arr.sum(); srt=np.sort(arr)[::-1]
        n1=max(1,int(np.ceil(0.01*len(arr))))
        per[f'contrib_{tag}_total'].append(tot)
        per[f'contrib_{tag}_top10_share'].append(srt[:10].sum()/tot)
        per[f'contrib_{tag}_top1pct_share'].append(srt[:n1].sum()/tot)
        per[f'contrib_{tag}_top1_share'].append(srt[0]/tot)
        per[f'contrib_{tag}_pos_share_top10'].append(srt[:10].sum()/arr[arr>0].sum())
        per[f'contrib_{tag}_pos_share_top1pct'].append(srt[:n1].sum()/arr[arr>0].sum())
    per['top1pct_n'].append(max(1,int(np.ceil(0.01*len(cnts)))))
    # first vs repeat legs (chronological within seed)
    seen=set(); first=[]; rep=[]
    for en,i,ex,mult in sorted(legs):
        (rep if i in seen else first).append(mult); seen.add(i)
    for tag,arr in [("first",first),("repeat",rep)]:
        a=np.array(arr,float)
        per[f'{tag}_n'].append(len(a)); per[f'{tag}_mean_net'].append((a-1).mean())
        per[f'{tag}_med_net'].append(np.median(a-1)); per[f'{tag}_win'].append((a>1).mean())
        per[f'{tag}_mean_log'].append(np.log(a).mean()); per[f'{tag}_log_share'].append(np.log(a).sum()/log_by.sum())
print(f"SLOT_REPEAT legs {med_p10_p90(per['legs'])} distinct_stocks {med_p10_p90(per['distinct'])} "
      f"repeat_legs {med_p10_p90(per['repeat_legs'])} repeat_leg_share {med_p10_p90(per['repeat_share'])} "
      f"stocks_ge2 {med_p10_p90(per['stocks_ge2'])} stocks_ge2_share {med_p10_p90(per['stocks_ge2_share'])} "
      f"stocks_ge3 {med_p10_p90(per['stocks_ge3'])} max_count {med_p10_p90(per['max_count'])}")
print("SLOT_REPEAT_HIST_MED "+" ".join(
    [f"k{k}_stocks_med={np.median(per[f'hist_k{k}_stocks']):.1f}" for k in (1,2,3,4)]+
    [f"k5p_stocks_med={np.median(per['hist_k5p_stocks']):.1f}",
     f"k5p_entry_share {med_p10_p90(per['hist_k5p_entry_share'])}"]))
print(gap_str(np.array(slot_gaps_all,float),"SLOT_GAP_POOLED30SEEDS"))
print(f"SLOT_GAP_PERSEED med_of_med={np.median(per['gap_med']):.1f} mean_med={np.median(per['gap_mean']):.2f} "
      f"share_le10 {med_p10_p90(per['gap_share_le10'])} "
      f"share_le20 {med_p10_p90(per['gap_share_le20'])} share_le60 {med_p10_p90(per['gap_share_le60'])} "
      f"share_gt250 {med_p10_p90(per['gap_share_gt250'])}")
for tag in ("log","net"):
    print(f"CONTRIB_{tag.upper()} total {med_p10_p90(per[f'contrib_{tag}_total'])} "
          f"top1_share {med_p10_p90(per[f'contrib_{tag}_top1_share'])} "
          f"top10_share {med_p10_p90(per[f'contrib_{tag}_top10_share'])} "
          f"top1pct_share(n_med={np.median(per['top1pct_n']):.0f}) {med_p10_p90(per[f'contrib_{tag}_top1pct_share'])} "
          f"top10_of_positive {med_p10_p90(per[f'contrib_{tag}_pos_share_top10'])} "
          f"top1pct_of_positive {med_p10_p90(per[f'contrib_{tag}_pos_share_top1pct'])}")
for tag in ("first","repeat"):
    print(f"LEG_{tag.upper()} n {med_p10_p90(per[f'{tag}_n'])} mean_net {med_p10_p90(per[f'{tag}_mean_net'])} "
          f"med_net {med_p10_p90(per[f'{tag}_med_net'])} win {med_p10_p90(per[f'{tag}_win'])} "
          f"mean_log {med_p10_p90(per[f'{tag}_mean_log'])} log_share_of_total {med_p10_p90(per[f'{tag}_log_share'])}")

# norepeat sanity + legs by entry year (exposure shrinkage check)
for name in ("base","norepeat_first_only"):
    by_yr=defaultdict(list); distincts=[]
    for legs in res[name][0.005]['legs_by_seed']:
        c=Counter(yrs[en] for en,_,_,_ in legs)
        for yr in range(2021,2027): by_yr[yr].append(c.get(yr,0))
        distincts.append(len(set(i for _,i,_,_ in legs)))
    print(f"LEGS_BY_YEAR {name} "+" ".join(f"y{yr}_med={np.median(by_yr[yr]):.0f}" for yr in range(2021,2027))+
          f" distinct_med={np.median(distincts):.0f}")
nr_legs=res["norepeat_first_only"][0.005]['legs_by_seed']
assert all(len(legs)==len(set(i for _,i,_,_ in legs)) for legs in nr_legs)
print("NOREPEAT_CHECK repeat_legs=0 all seeds (assert)")
_b=res["base"][0.005]; _n=res["norepeat_first_only"][0.005]
print(f"EXPOSURE_RATIO norepeat_vs_base legs_ratio={_n['legs']/_b['legs']:.4f} "
      f"occupancy_ratio={_n['occ_med']/_b['occ_med']:.4f} term_ratio={_n['term']/_b['term']:.4f} "
      f"logterm_ratio={np.log(_n['term'])/np.log(_b['term']):.4f}")
print("NOTE contribution shares use per-seed totals (log sum / net-return sum of legs, unweighted by slot capital path); pooled gap mixes 30 alternative seed paths, per-seed gap line is the primary read")
print("NOTE norepeat permanent ban shrinks eligible pool over time (banned candidate entries / occupancy / legs-by-year printed); terminal diff mixes repeat-quality and exposure shrinkage, not pure quality")
print("formal_pass=0 (repeat-selection audit only; frozen paper-only 62 unchanged, no-repeat variant not adopted)")
