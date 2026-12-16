#!/usr/bin/env python3
"""5260 62候选12月贴线两笔原始值邻居构成审计(续5255): 失败邻居12名原始值分布与两笔原始距对照.
只审计不改冻结不立过滤 formal_pass=0 新增试验0. 口径逐字复用5255/5250/5245冻结爆发日版:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=Pr(r20分位)>0.6 + Pa(amt20分位)<=0.2 + Po(off60分位)<=0.2 (分位在当日elig内,(rank0+0.5)/n,rank0为0起);
T信号/T+1收盘买/爆发日(候选>20)不进槽.
本项只审两笔贴线腿的原始值邻居构成: 2026-12-03 sz001223 Po贴线与2026-12-08 sh603900 Pr贴线:
恶化方向1..13名邻居(通过侧12名+首个失败名次)逐名原始值/原始距pp/相邻间距, 与改善方向1..13名对照;
邻居密度/间距结构(最密段/首个失败邻居距/12名总跨度), 两笔原始距可比性, 邻居中12月候选/重复票核查.
不设余量门/不模拟收益/不模拟槽位/NAV. 先对账5255锚assert再新增邻居审计.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz.
"""
import os, math
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} audit Dec two bind-leg raw-neighbor composition")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
RAW={"Pr":r20,"Pa":amt20,"Po":off60}
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
Pr,Pa,Po=pct(r20),pct(amt20),pct(off60)
PCT={"Pr":Pr,"Pa":Pa,"Po":Po}
mask=elig&(Pr>0.6)&(Pa<=0.2)&(Po<=0.2)
cand_n=mask.sum(1); elig_n=elig.sum(1)

# ---- 对账5255/5250 ----
dec=[t for t in range(T) if "2026-12-01"<=days[t]<="2026-12-08"]
dec_daily=[int(cand_n[t]) for t in dec]
dec_pairs=[(t,syms[i],i) for t in dec for i in np.where(mask[t])[0]]
dec_syms=sorted(set(s for _,s,_ in dec_pairs))
print(f"REPLICA5255 dec_daily={dec_daily} total={len(dec_pairs)} distinct={len(dec_syms)} dec_syms={dec_syms}")
assert dec_daily==[5,2,3,0,1,3] and len(dec_pairs)==14 and len(dec_syms)==9
def margins(t,i): return Pr[t,i]-0.6, 0.2-Pa[t,i], 0.2-Po[t,i]
all_min=sorted(((min(margins(t,i)),days[t],s) for t,s,i in dec_pairs))
print("REPLICA5255 all14 smallest min_margins: "+" ; ".join(f"{dt} {s} {m:+.4f}" for m,dt,s in all_min[:3]))
assert (all_min[0][1],all_min[0][2],round(all_min[0][0],4))==("2026-12-03","sz001223",0.0043)
assert (all_min[1][1],all_min[1][2],round(all_min[1][0],4))==("2026-12-08","sh603900",0.0044)

# 5255锚: (date,sym,leg,P6,margin6,rank1,n,bound_rank1,dist,flip_k,bound_sym,first_fail_sym)
ANCHORS=[("2026-12-03","sz001223","Po",0.195729,0.004271,555,2833,567,12,13,"sh603050","sz002614"),
         ("2026-12-08","sh603900","Pr",0.604359,0.004359,1706,2822,1694,12,13,"sh601069","sz002034")]

def leg_sorted(t,i,leg):
    n=int(elig_n[t]); p=float(PCT[leg][t,i]); x=float(RAW[leg][t,i])
    rank0=int(round(p*n-0.5)); assert abs((rank0+0.5)/n-p)<1e-12
    idx=np.where(elig[t])[0]
    order=np.argsort(RAW[leg][t,idx])
    ranks=np.empty(len(idx),dtype=int); ranks[order]=np.arange(len(idx))
    pos=int(np.where(idx==i)[0][0]); assert int(ranks[pos])==rank0
    sorted_idx=idx[order]; sorted_vals=RAW[leg][t,idx][order]
    sorted_syms=[syms[j] for j in sorted_idx]
    assert sorted_vals[rank0]==x and sorted_syms[rank0]==syms[i]
    if leg=="Pr":
        bound=int(math.floor(0.6*n-0.5))+1; direction=-1; margin=p-0.6
        assert (bound+0.5)/n>0.6 and (bound-1+0.5)/n<=0.6
    else:
        bound=int(math.floor(0.2*n-0.5)); direction=+1; margin=0.2-p
        assert (bound+0.5)/n<=0.2 and (bound+1+0.5)/n>0.2
    dist=(rank0-bound) if leg=="Pr" else (bound-rank0)
    def passes(r):
        pp=(r+0.5)/n
        return pp>0.6 if leg=="Pr" else pp<=0.2
    assert passes(rank0+direction*dist) and not passes(rank0+direction*(dist+1))
    return dict(n=n,p=p,x=x,rank0=rank0,bound0=bound,direction=direction,margin=float(margin),
                dist=dist,flip_k=dist+1,sorted_vals=sorted_vals,sorted_syms=sorted_syms,
                sorted_idx=sorted_idx,passes=passes,ties=int(np.sum(RAW[leg][t,idx]==x)))

def neighbor_rows(t,a,step_dir,K=13):
    """step_dir=+1/-1 名次步进方向; 返回k=1..K逐名 dict. gap_pp为邻居原始值减本笔(pp,带号);
    spacing_pp为与前一名(更靠近本笔者,k=1时为本笔)的原始值绝对间距(pp)."""
    rows=[]; prev=a['x']
    for k in range(1,K+1):
        r=a['rank0']+step_dir*k
        v=float(a['sorted_vals'][r]); s=a['sorted_syms'][r]; j=int(a['sorted_idx'][r])
        rows.append(dict(k=k,rank0=r,rank1=r+1,sym=s,val=v,
                         gap_pp=(v-a['x'])*100,abs_gap_pp=abs(v-a['x'])*100,
                         spacing_pp=abs(v-prev)*100,pass_leg=bool(a['passes'](r)),
                         is_dec_cand=s in dec_syms,is_cand_today=bool(mask[t,j]),
                         dec_days=[days[tt] for tt,ss,_ in dec_pairs if ss==s]))
        prev=v
    return rows

def density(rows,label):
    sp=np.array([r['spacing_pp'] for r in rows])          # 13个相邻间距(含首个失败步)
    sp12=sp[:12]
    seg=[(f"k{lo}-{hi}",float(sum(sp[lo-1:hi]))) for lo,hi in [(1,4),(5,8),(9,12)]]
    # 最密4名连续段(间距和最小, k=1..10起, 每段4步含进入该段的间距)
    win4=[(k,float(sum(sp[k-1:k+3]))) for k in range(1,11)]
    densest4=min(win4,key=lambda z:z[1]); sparsest4=max(win4,key=lambda z:z[1])
    print(f"  DENSITY {label}: span12_pp={rows[11]['abs_gap_pp']:.4f} span13_pp={rows[12]['abs_gap_pp']:.4f} "
          f"mean_spacing_k1-12={sp12.mean():.4f}pp median={np.median(sp12):.4f}pp "
          f"min_spacing={sp12.min():.4f}pp@k{int(np.argmin(sp12))+1} max_spacing={sp12.max():.4f}pp@k{int(np.argmax(sp12))+1} "
          f"spacing_k13(first_fail_step)={sp[12]:.4f}pp")
    print(f"  DENSITY {label} segments(4步间距和pp): "+" ".join(f"{s}={v:.4f}" for s,v in seg)+
          f" | densest4 start k{densest4[0]} sum={densest4[1]:.4f}pp sparsest4 start k{sparsest4[0]} sum={sparsest4[1]:.4f}pp")
    # 累计跨度里程碑
    print(f"  DENSITY {label} cum_abs_gap_pp: "+" ".join(f"k{k}={rows[k-1]['abs_gap_pp']:.4f}" for k in (1,3,5,8,10,12,13)))
    return dict(span12=rows[11]['abs_gap_pp'],span13=rows[12]['abs_gap_pp'],
                mean12=float(sp12.mean()),median12=float(np.median(sp12)),
                min_sp=float(sp12.min()),min_k=int(np.argmin(sp12))+1,
                max_sp=float(sp12.max()),max_k=int(np.argmax(sp12))+1,
                sp13=float(sp[12]),seg=seg,densest4=densest4,sparsest4=sparsest4)

results={}
for date,sym,leg,p6,m6,rank1,n_exp,bound1,dist_exp,flip_exp,bound_sym,ff_sym in ANCHORS:
    t=days.index(date); i=syms.index(sym); assert mask[t,i]
    a=leg_sorted(t,i,leg)
    print(f"\nTARGET {date} {sym} leg={leg} raw={a['x']:.6f} ({a['x']*100:.4f}%) P={a['p']:.6f} "
          f"margin={a['margin']:+.6f} rank1={a['rank0']+1}/{a['n']} bound_rank1={a['bound0']+1} "
          f"dist={a['dist']} flip_k={a['flip_k']} ties_exact={a['ties']} cand_n={int(cand_n[t])}")
    # 5255锚对账assert
    assert round(a['p'],6)==p6 and round(a['margin'],6)==m6
    assert a['rank0']+1==rank1 and a['n']==n_exp and a['bound0']+1==bound1
    assert a['dist']==dist_exp==12 and a['flip_k']==flip_exp==13
    assert a['sorted_syms'][a['bound0']]==bound_sym
    assert a['sorted_syms'][a['bound0']+a['direction']]==ff_sym
    adv=neighbor_rows(t,a,a['direction'],13)      # 恶化: k1..12通过侧, k13首个失败
    fav=neighbor_rows(t,a,-a['direction'],13)     # 改善方向对照
    assert all(r['pass_leg'] for r in adv[:12]) and not adv[12]['pass_leg']
    assert adv[11]['sym']==bound_sym and adv[12]['sym']==ff_sym
    assert all(r['pass_leg'] for r in fav)
    rawname="off60回撤" if leg=="Po" else "r20涨幅"
    for label,rows in [("ADVERSE恶化",adv),("FAVORABLE改善",fav)]:
        print(f"  [{label} k=1..13 {rawname}] k rank1 sym raw% gap_pp(邻居-本笔) abs_gap_pp spacing_pp pass_leg dec_cand cand_today")
        for r in rows:
            print(f"    k={r['k']:2d} rank1={r['rank1']:4d} {r['sym']} raw={r['val']*100:+.4f}% "
                  f"gap={r['gap_pp']:+.4f}pp abs={r['abs_gap_pp']:.4f}pp spacing={r['spacing_pp']:.4f}pp "
                  f"pass={r['pass_leg']} dec_cand={r['is_dec_cand']}{r['dec_days'] if r['is_dec_cand'] else ''} cand_today={r['is_cand_today']}")
    da=density(adv,"adverse"); df=density(fav,"favorable")
    print(f"  COMPARE adverse_vs_favorable: span12 adv={da['span12']:.4f}pp fav={df['span12']:.4f}pp "
          f"ratio_adv/fav={da['span12']/df['span12']:.3f} mean_spacing adv={da['mean12']:.4f} fav={df['mean12']:.4f} "
          f"first_fail_gap={adv[12]['abs_gap_pp']:.4f}pp first_fail_spacing_from_bound={adv[12]['spacing_pp']:.4f}pp")
    dec_in_adv=[r for r in adv if r['is_dec_cand']]; dec_in_fav=[r for r in fav if r['is_dec_cand']]
    today_adv=[r['sym'] for r in adv if r['is_cand_today']]; today_fav=[r['sym'] for r in fav if r['is_cand_today']]
    print(f"  DEC_CAND_IN_NEIGHBORS adverse={[(r['k'],r['sym'],r['dec_days']) for r in dec_in_adv]} "
          f"favorable={[(r['k'],r['sym'],r['dec_days']) for r in dec_in_fav]} "
          f"cand_today adverse={today_adv} favorable={today_fav}")
    assert len(set(r['sym'] for r in adv))==13 and len(set(r['sym'] for r in fav))==13
    assert not (set(r['sym'] for r in adv)&set(r['sym'] for r in fav))
    results[sym]=dict(date=date,leg=leg,a=a,adv=adv,fav=fav,da=da,df=df)

# ---- 两笔对照 ----
s1,s2=results["sz001223"],results["sh603900"]
overlap_adv=set(r['sym'] for r in s1['adv'])&set(r['sym'] for r in s2['adv'])
overlap_all=(set(r['sym'] for r in s1['adv']+s1['fav'])&set(r['sym'] for r in s2['adv']+s2['fav']))
print(f"\nCROSS sz001223(Po回撤pp) vs sh603900(Pr涨幅pp): span12 {s1['da']['span12']:.4f} vs {s2['da']['span12']:.4f} "
      f"ratio={s1['da']['span12']/s2['da']['span12']:.3f}; span13(first_fail) {s1['da']['span13']:.4f} vs {s2['da']['span13']:.4f} "
      f"ratio={s1['da']['span13']/s2['da']['span13']:.3f}; mean_spacing12 {s1['da']['mean12']:.4f} vs {s2['da']['mean12']:.4f}")
print(f"CROSS neighbor overlap adverse13={sorted(overlap_adv)} all26={sorted(overlap_all)}")
print("CROSS NOTE 回撤pp(off60=C/60日高-1)与涨幅pp(r20=20日收益)为不同原始量纲/不同分母, pp数值不可直接换算为同一脆弱度; "
      "可比的只有名次/分位口径(两笔dist均12名/flip均13名/余量0.004271 vs 0.004359), 原始距仅作各自截面邻居密度描述")
print("\nNOTE audit only; neighbor composition is that-day elig cross-section description, NOT a margin gate/filter/return simulation; name not in panel = 未核实; 12-08 T+1 needs 12-09 = 未核实")
print("formal_pass=0 新增试验=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线) 62纸面HOLD 0/30")
