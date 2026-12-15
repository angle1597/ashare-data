#!/usr/bin/env python3
"""4751 失败案例库: 冷门池(62 burst-day变体)历史上最差20笔交易共同特征, 只描述不扫参.
formal_pass=0. 引擎逐字复刻4737口径(其复刻4721/4001冻结定义+3071爆发日不进槽):
 elig=主板前缀+当日成交+nhist>=120+Cf>=3+PIT isST<0.5+近60日无|单日收益|>25%
      +r20/off60有限+amt20>0 (amt20=Cf*V的20日均, 排序用);
 候选=elig内 r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2
      (off60=Cf/max60(Hf)-1, 分位=(rank+0.5)/n);
 T收盘定候选, T+1开盘买(开盘涨幅>=9.5%剔除, 候选>20爆发日不进新仓,
 入场日elig复核), 8槽等权顺序机(空槽才进/已持有不重复/候选多于空槽随机抽),
 持10日后收盘卖(封跌停/无成交顺延<=60日, 窗末强制结算), 往返成本卖出时一次性扣.
 价格粗复权 P=cumprod(1+Rc), Rc为|R|>25%置0的单日收益; 开盘粗复权 Po=P[T]*O[T+1]/Cf[T].
 锚: 2026-12-08 elig=2822/候选3只; h=10@0.5% 30种子终值中位应=2.6902(4737/4743).
逐笔口径: 30种子全部已完成交易按(入场日,代码)去重(离场由入场确定性决定),
 即'任一种子路径实际成交过的唯一交易'; 净收益=(P[ex]/Po[en]-1)-0.5%.
特征(信号日T=en-1, PIT): r20=Cf[T]/Cf[T-20]-1; pos60=(Cf[T]-min60Cf)/(max60Cf-min60Cf)
 (窗T-59..T); off60同上; amt20_bs=bs amt信号日前20日均(规模代理, 单位未独立核实);
 流通市值代理=Cf[T]*liqaShare(fin_bs.csv.gz, pubDate<=T最新一期, 股本单位未核实);
 行业: 本地面板/meta/fin_bs均无行业字段 -> 行业未核实, 不填.
只描述最差20 vs 全部 vs 最好20的中位/占比, 不做显著性扫参、不提新过滤规则.
"""
import bisect, csv, datetime, gzip, math, pathlib, time
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); AMTBS=bs['amt'].astype(float); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} formal_pass=0 descriptive_only=1")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); lo60=np.full_like(C,np.nan); hi60c=np.full_like(C,np.nan)
for j0 in range(0,N,256):
    hi60[59:,j0:j0+256]=np.nanmax(sw(Hf[:,j0:j0+256],60,axis=0),axis=2)
    lo60[59:,j0:j0+256]=np.nanmin(sw(Cf[:,j0:j0+256],60,axis=0),axis=2)
    hi60c[59:,j0:j0+256]=np.nanmax(sw(Cf[:,j0:j0+256],60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
pos60=(Cf-lo60)/np.where(hi60c>lo60,hi60c-lo60,np.nan)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
r20p,amtp,offp=pct(r20),pct(amt20),pct(off60)
mask=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
P=np.cumprod(1+Rc,axis=0)
Po=np.full_like(C,np.nan); gap=np.full_like(C,np.nan)
gap[1:]=O[1:]/Cf[:-1]-1; Po[1:]=P[:-1]*(O[1:]/Cf[:-1])
# bs amt 20日均(信号日T含当日, 窗T-19..T; 至少10日有限)
A=np.where(np.isfinite(AMTBS),AMTBS,0.0); An=np.isfinite(AMTBS).astype(float)
amt20bs=np.full_like(C,np.nan)
cs=np.cumsum(A,0); cn=np.cumsum(An,0)
num=cs.copy(); den=cn.copy(); num[20:]=cs[20:]-cs[:-20]; den[20:]=cn[20:]-cn[:-20]
amt20bs=np.where(den>=10,num/np.maximum(den,1),np.nan)
# 锚
ta=days.index('2026-12-08'); anchor=[syms[i] for i in np.where(mask[ta])[0]]
print(f"ANCHOR 2026-12-08 elig={int(elig[ta].sum())} cand={len(anchor)} codes={','.join(anchor)} target_elig=2822 target=sh603900,sz001234,sz002999")
assert int(elig[ta].sum())==2822 and anchor==['sh603900','sz001234','sz002999']
print("ANCHOR_OK=1")
s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"WINDOW entry {days[s]}..{days[e]} days={e-s+1}")
cn=np.array([int(mask[t].sum()) for t in range(s-1,e)])
print(f"FUNNEL signal_days={len(cn)} cand/day median={np.median(cn):.1f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())} burst_gt20={int((cn>20).sum())} elig/day_median={np.median([int(elig[t].sum()) for t in range(s,e+1)]):.0f}")
cand={}
for t in range(s,e+1):
    if int(mask[t-1].sum())>20: continue
    mm=mask[t-1]&elig[t]&traded[t]&np.isfinite(O[t])&(gap[t]<0.095)
    ii=np.where(mm)[0]
    if len(ii): cand[t]=ii
print(f"ENTRY entry_days_with_cand={len(cand)} cand_after_entry_filter={sum(len(v) for v in cand.values())} burst_skipped_entry_days={sum(1 for t in range(s,e+1) if int(mask[t-1].sum())>20)}")
HOLD=10
def run(seed,cost,s_,e_,collect=False):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e_-s_+1); trades=[]
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j]:
                sellable=(traded[t,i] and not dnS[t,i])
                if sellable or t>=exd[j]+60 or t==e_:
                    r=P[t,i]/Po[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                    if collect: trades.append(dict(en=int(ent[j]),ex=int(t),i=int(i),nom=int(exd[j]),
                        gross=float(r),sellable=bool(sellable),sealed_nom=bool(dnS[exd[j],i]) if exd[j]<=e_ else False,
                        notraded_nom=bool(not traded[exd[j],i]) if exd[j]<=e_ else False))
        if t<e_ and t in cand:
            free=[j for j in range(K) if hold[j]<0]
            held=set(x for x in hold if x>=0)
            cl=[i for i in cand[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+HOLD
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/Po[ent[j],hold[j]]
        eq[t-s_]=v.sum()
    return eq,trades
def stats(cost,s_,e_):
    terms=[];dds=[];curves=[];ntrs=[]
    for sd in range(30):
        eq,tr=run(sd,cost,s_,e_,collect=True)
        terms.append(eq[-1]);curves.append(eq);ntrs.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
        p90=float(np.percentile(terms,90)),dd=float(np.median(dds)),
        ntr=float(np.median(ntrs)),curve=np.median(curves,axis=0))
# 对照 elig等权
ew=np.zeros(T)
for t in range(s,e+1):
    ii=np.where(elig[t])[0]; ew[t]=Rc[t,ii].mean() if len(ii) else 0.0
def bench(s_,e_):
    nav=np.cumprod(1+ew[s_:e_+1]); return float(nav[-1]),float(np.min(nav/np.maximum.accumulate(nav)-1)),nav
def weekly(curve,s_,e_):
    wk={}
    for t in range(s_,e_+1): wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=curve[t-s_]
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
def tstat(x): return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
bt,bdd,bnav=bench(s,e); wb=weekly(bnav,s,e)
print(f"BENCH elig_EW terminal={bt:.4f} mdd={bdd:.4f} weekly_n={len(wb)} weekly_t={tstat(wb):.4f}")
res={c:stats(c,s,e) for c in (0.0025,0.005,0.01)}
m=res[0.005]; ws=weekly(m['curve'],s,e); mm=min(len(ws),len(wb)); diff=ws[:mm]-wb[:mm]
print(f"ANCHOR_TERMINAL h=10 cost0.25 med={res[0.0025]['med']:.4f} cost0.5 med={m['med']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} cost1 med={res[0.01]['med']:.4f} mdd_med={m['dd']:.4f} trades_med={m['ntr']:.0f} target_med_4737=2.6902 match={int(round(m['med'],4)==2.6902)}")
print(f"WEEKLY n={mm} strat_mean={ws[:mm].mean():.5f} t={tstat(ws[:mm]):.4f} bench_mean={wb[:mm].mean():.5f} excess_mean={diff.mean():.5f} diff_t={tstat(diff):.4f}")
for lab,a,b in [('2021-23','2021-01-04','2023-12-31'),('2024-26','2024-01-01','2026-11-30')]:
    ss=days.index(next(x for x in days if x>=a)); ee=max(i for i,x in enumerate(days) if x<=b)
    rs=stats(0.005,ss,ee); tb,_,_=bench(ss,ee)
    print(f"SEG {lab} {days[ss]}..{days[ee]} med={rs['med']:.4f} p10={rs['p10']:.4f} p90={rs['p90']:.4f} mdd_med={rs['dd']:.4f} trades_med={rs['ntr']:.0f} bench={tb:.4f}")
for y in range(2021,2027):
    ss=days.index(next(x for x in days if x>=f'{y}-01-01'))
    ee=max(i for i,x in enumerate(days) if x<=(f'{y}-12-31' if y<2026 else '2026-11-30'))
    ry=stats(0.005,ss,ee); tb,_,_=bench(ss,ee)
    print(f"YEAR {y} med={ry['med']:.4f} p10={ry['p10']:.4f} mdd_med={ry['dd']:.4f} trades_med={ry['ntr']:.0f} bench={tb:.4f}")
# ---- 逐笔: 30种子去重 ----
uniq={}
seed_tr_counts=[]
for sd in range(30):
    _,tr=run(sd,0.005,s,e,collect=True); seed_tr_counts.append(len(tr))
    for x in tr:
        k=(x['en'],x['i'])
        if k in uniq:
            assert uniq[k]['ex']==x['ex'] and abs(uniq[k]['gross']-x['gross'])<1e-12
            uniq[k]['nseed']+=1
        else:
            x=dict(x); x['nseed']=1; uniq[k]=x
trades=sorted(uniq.values(),key=lambda x:x['gross']-0.005)
print(f"TRADES per_seed_min={min(seed_tr_counts)} med={int(np.median(seed_tr_counts))} max={max(seed_tr_counts)} total_seed_trades={sum(seed_tr_counts)} unique={len(trades)}")
# fin_bs liqaShare PIT
fin={}
with gzip.open(W/"18w-work/data/fin_bs.csv.gz",'rt') as f:
    for row in csv.DictReader(f):
        try: lq=float(row['liqaShare'])
        except Exception: continue
        if not (lq>0): continue
        fin.setdefault(row['code'].replace('.',''),[]).append((row['pubDate'][:10],lq))
for k in fin: fin[k].sort()
print(f"FIN codes_with_liqaShare={len(fin)} source=18w-work/data/fin_bs.csv.gz fields=code,pubDate,liqaShare")
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
delisted_proxy=last_tr<e-60
print(f"DELISTED_PROXY universe={int(delisted_proxy.sum())} (末次成交早于{days[e]}前60日,含长期停牌,事后诊断)")
for x in trades:
    en,ex,i=x['en'],x['ex'],x['i']; tg=en-1
    x['net']=x['gross']-0.005; x['hold']=ex-en
    x['r20']=float(r20[tg,i]); x['pos60']=float(pos60[tg,i]); x['off60']=float(off60[tg,i])
    x['amt20bs']=float(amt20bs[tg,i]); x['entry_px']=float(O[en,i]); x['exit_px']=float(Cf[ex,i])
    x['gap']=float(gap[en,i]); x['cand_n']=int(mask[tg].sum())
    x['delisted']=bool(delisted_proxy[i]); x['deferred']=ex>x['nom']; x['forced']=not x['sellable']
    lst=fin.get(syms[i],[]); k=bisect.bisect_right([a for a,_ in lst],days[tg])-1
    x['mktcap']=float(Cf[tg,i]*lst[k][1]) if k>=0 else float('nan')
print(f"EXEC unique={len(trades)} deferred_exit={sum(x['deferred'] for x in trades)} forced_settle={sum(x['forced'] for x in trades)} "
      f"sealed_nominal_exit={sum(x['sealed_nom'] for x in trades)} notraded_nominal_exit={sum(x['notraded_nom'] for x in trades)} "
      f"delisted_proxy_trades={sum(x['delisted'] for x in trades)} mktcap_coverage={sum(np.isfinite(x['mktcap']) for x in trades)}/{len(trades)} "
      f"amt20bs_coverage={sum(np.isfinite(x['amt20bs']) for x in trades)}/{len(trades)} industry_coverage=0/{len(trades)}")
net=np.array([x['net'] for x in trades])
print(f"NET_ALL n={len(net)} mean={net.mean():.4f} median={np.median(net):.4f} p10={np.percentile(net,10):.4f} p90={np.percentile(net,90):.4f} win={np.mean(net>0):.4f} min={net.min():.4f} max={net.max():.4f}")
for c in (0.0025,0.01):
    nn=np.array([x['gross']-c for x in trades])
    print(f"NET_ALL cost{c*100:.2f}% mean={nn.mean():.4f} median={np.median(nn):.4f} win={np.mean(nn>0):.4f}")
def show(tag,rows):
    print(f"--{tag} n={len(rows)}--")
    for rank,x in enumerate(rows,1):
        print(f"{tag} #{rank} {syms[x['i']]} entry={days[x['en']]} exit={days[x['ex']]} hold={x['hold']} "
              f"net={x['net']*100:.2f}% entry_px={x['entry_px']:.2f} exit_px={x['exit_px']:.2f} "
              f"r20={x['r20']*100:.2f}% pos60={x['pos60']:.3f} off60={x['off60']*100:.2f}% "
              f"amt20bs={x['amt20bs']:.3e} mktcap_proxy={x['mktcap']:.3e} gap={x['gap']*100:.2f}% cand_n={x['cand_n']} "
              f"nseed={x['nseed']} deferred={int(x['deferred'])} forced={int(x['forced'])} delisted_proxy={int(x['delisted'])} industry=未核实")
worst=trades[:20]; best=trades[-20:][::-1]
show("WORST20",worst); show("BEST20",best)
feats=[('net','净收益@0.5%'),('r20','前期20日涨幅'),('pos60','60日相对位置'),('off60','距60日高回撤'),
       ('amt20bs','amt20规模代理'),('mktcap','流通市值代理'),('entry_px','入场价'),('gap','入场跳空'),
       ('hold','持有天数'),('cand_n','信号日候选数'),('nseed','出现种子数')]
for tag,rows in [('WORST20',worst),('ALL',trades),('BEST20',best)]:
    parts=[]
    for k,lab in feats:
        v=np.array([x[k] for x in rows],dtype=float); v=v[np.isfinite(v)]
        parts.append(f"{lab}_med={np.median(v):.4g}(n={len(v)})")
    yrs={}
    for x in rows: yrs[days[x['en']][:4]]=yrs.get(days[x['en']][:4],0)+1
    print(f"SUMMARY {tag} "+" ".join(parts)+f" entry_years={dict(sorted(yrs.items()))} "
          f"deferred={sum(x['deferred'] for x in rows)} forced={sum(x['forced'] for x in rows)} delisted={sum(x['delisted'] for x in rows)}")
# 占比类描述(固定切点仅为描述坐标, 非扫参/非过滤建议)
for tag,rows in [('WORST20',worst),('ALL',trades),('BEST20',best)]:
    n=len(rows)
    print(f"SHARE {tag} r20>0={np.mean([x['r20']>0 for x in rows]):.3f} r20>10%={np.mean([x['r20']>0.10 for x in rows]):.3f} "
          f"pos60<=0.2={np.mean([x['pos60']<=0.2 for x in rows]):.3f} entry_px<5={np.mean([x['entry_px']<5 for x in rows]):.3f} "
          f"gap<0={np.mean([x['gap']<0 for x in rows]):.3f} hold>10={np.mean([x['hold']>10 for x in rows]):.3f} "
          f"entry2024={np.mean([days[x['en']][:4]=='2024' for x in rows]):.3f} n={n}")
for tag,rows in [('WORST20',worst),('BEST20',best)]:
    from collections import Counter
    print(f"CLUSTER {tag} distinct_codes={len(set(x['i'] for x in rows))} distinct_entry={len(set(x['en'] for x in rows))} "
          f"distinct_exit={len(set(x['ex'] for x in rows))} exit_date_counts={dict(Counter(days[x['ex']] for x in rows).most_common(3))} "
          f"code_counts={dict(Counter(syms[x['i']] for x in rows).most_common(3))}")
print(f"DONE elapsed={time.time()-t0:.1f}s formal_pass=0 descriptive_only_no_new_filter_no_sweep")
