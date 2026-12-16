#!/usr/bin/env python3
"""5594 548 distinct64第5/6硬边界构成审计(续5589,基底为5589脚本复制后追加本项审计段):
sz002933/sh603628差1.2638倍的逐笔/f构成与log乘法分解,只审计不改冻结,formal_pass=0。
--- 以下为5589/5584/5579原docstring ---
5589 548 distinct64自身topk构成审计(续5584,基底为5584脚本复制后追加本项审计段):
distinct64排序前5占34.29%与S20名次映射19-22名的逐笔构成,只审计不改冻结,formal_pass=0。
5579 548单候选组内前5阻尼构成审计(续5574):S20组内前5笔占组内阻尼
56.40%的逐笔/f构成与等权对照,只审计不改冻结,formal_pass=0。
口径逐字沿5569/5564/5559:548冻结篮子(153可买事件/69入场日,单仓位空仓日
均匀抽1,持5日,30种子0..29,每种子29笔,合并870种子-笔);双边冲击入场价
*1.003/离场价*0.997,r'=(1+r)*0.997/1.003-1;成本档每笔往返扣减,
因子=1+f*(r'-cost),f按冲击后入场价100股取整(1万本金),f0按原入场价取整。
逐笔对数阻尼(@成本档)=log(B/A)-log(Bfull/Afull)。5569锚:单候选日42/69,
抽中distinct20笔各30次合计600/870=68.97%,合并阻尼占比67.46%@0.5%,
distinct等权阻尼占比31.79%@0.5%。本项逐笔拆这20笔(代码/日期/价格/股数/
f0/f/闲置/r/阻尼及合并vs等权份额),并列f分布、年份构成、集中度、种子层
(每种子单候选笔数)、未抽中22笔单候选与多候选44笔distinct对照,三成本档。
描述性分档仅作构成呈现,不立过滤、不扫阈值、不改冻结。"""
import bisect, datetime as dt, hashlib, pathlib, time
from collections import Counter, defaultdict
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

t0=time.time(); W=pathlib.Path.home()/"workspace"; WORK=W/"18w-work"; DATA=WORK/"data"
CAP=10000.0; SL=0.003; COSTS=(0.0025,0.005,0.01)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2',flush=True)
d=np.load(DATA/'cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(x) for x in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
bs=np.load(WORK/'bs_aligned_v2.npz',allow_pickle=False)
isST=bs['isST'].astype(bool); assert list(bs['days'])==days and list(bs['syms'])==syms
code_idx={}
for i,s_ in enumerate(syms): code_idx.setdefault(s_[-6:],i)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
s=days.index('2021-01-04'); e=days.index('2026-11-30')
print(f'v2 T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]}',flush=True)

# ---- 548 events (5559/5554 verbatim logic) ----
_sell=np.isfinite(C)&(R>-0.095)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
    ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
    return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
def build_events(sig,hold=5):
    by={}; sk=dict(no_open=0,st_en=0,sealed=0,lot0=0,exit_void=0,lowprice=0)
    for t in [t for t in range(s,e+1) if sig[t].any()]:
        en=t; ex_tgt=en+hold-1
        if ex_tgt>=T: continue
        sel=np.where(sig[t])[0]; ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); lst=[]
        for i in sel:
            o=O[en,i]
            if not np.isfinite(o) or o<=0: sk['no_open']+=1; continue
            if isST[en,i]: sk['st_en']+=1; continue
            if Cf[t-1,i]<3: sk['lowprice']+=1; continue
            if o>=1.095*Cf[t-1,i]: sk['sealed']+=1; continue
            if int(CAP//(o*100))*100<=0: sk['lot0']+=1; continue
            if not ok[i]: sk['exit_void']+=1; continue
            lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),p=float(o),
                            r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t])))
        if lst: by[t]=lst
    return by,sk
fin=pd.read_csv(DATA/'fin_bs.csv.gz',dtype={'code':str}).dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)]
m=m.sort_values('pubDate').drop_duplicates(subset=['code','statDate'],keep='first')
m['code6']=m.code.str[-6:]; m['pub']=m.pubDate.dt.strftime('%Y-%m-%d')
allr=m[['code6','pub']].rename(columns={'code6':'code','pub':'signal_date'}).sort_values(['code','signal_date'])
keep=[]; last={}
for c,sd_ in zip(allr.code,allr.signal_date):
    dd=dt.date.fromisoformat(sd_)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd_)); last[c]=dd
inc=np.zeros((T,N),bool)
for code,sd_ in keep:
    bi=bisect.bisect_right(days,sd_)
    if bi<T and code in code_idx: inc[bi,code_idx[code]]=True
sig=inc.copy(); sig[:s]=False; sig[e+1:]=False
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sw(C[:,j0:j0+512],60,axis=0)
    with np.errstate(all='ignore'):
        mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
lowcold=np.zeros((T,N),bool); lowcold[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
print(f'548 LOWCOLD {int(sig.sum())} -> {int((sig&lowcold).sum())}',flush=True)
by,sk=build_events(sig&lowcold,5)
nev=sum(len(v) for v in by.values())
print(f'548 buyable={nev} days={len(by)} skips={sk}',flush=True)
assert nev==153 and len(by)==69
def basket_trades(seed):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']
    return taken
runs=[basket_trades(sd) for sd in range(30)]
assert all(len(r)==29 for r in runs)
pooled=[tr for trades in runs for tr in trades]
print(f'trades per seed=29 pooled_seed_trades={len(pooled)}',flush=True)

def shares(p): return int(CAP//(p*100))*100
def lots(p):
    sh=shares(p); return sh*p/CAP if sh>0 else 0.0
def fac(tr,cost,full=False):
    r=tr['r']; rb=(1+r)*(1-SL)/(1+SL)-1
    fn,fb=(1.0,1.0) if full else (lots(tr['p']),lots(tr['p']*(1+SL)))
    return 1+fn*(r-cost),1+fb*(rb-cost)
def damp_log(tr,cost):
    A,B=fac(tr,cost); Af,Bf=fac(tr,cost,full=True)
    return np.log(B/A)-np.log(Bf/Af), np.log(B/A), np.log(Bf/Af)
def q(a,p): return float(np.percentile(a,p))

# ---- anchor reproduce 5559 @0.5% ----
f0_pool=np.array([lots(tr['p']) for tr in pooled])
damp05=np.array([damp_log(tr,0.005)[0] for tr in pooled])
low_mask=f0_pool<0.80
print(f'ANCHOR pooled870 f0_mean={f0_pool.mean():.4f} lowf_n={int(low_mask.sum())} '
      f'share_n={low_mask.mean():.2%} lowf_damping_share={damp05[low_mask].sum()/damp05.sum():.2%} '
      f'lowf_r_mean_pooled={np.mean([tr["r"] for tr,mk in zip(pooled,low_mask) if mk]):+.4%} '
      f'total_damping_log_pooled={damp05.sum():+.6f} per_seed_mean={damp05.sum()/30:+.6f}',flush=True)
assert int(low_mask.sum())==38 and abs(low_mask.mean()-0.0437)<0.00005
assert abs(damp05[low_mask].sum()/damp05.sum()-0.2060)<0.00005
assert abs(f0_pool.mean()-0.9453)<0.00005

# ---- distinct / seed_of scaffolding (5564 verbatim) ----
ev=[tr for t in sorted(by) for tr in by[t]]
key=lambda tr:(tr['en'],tr['i'])
seed_of=defaultdict(list)
for sd,trades in enumerate(runs):
    for tr in trades: seed_of[key(tr)].append(sd)
taken_keys=set(seed_of)
ev_taken=[tr for tr in ev if key(tr) in taken_keys]
low_taken=sorted([tr for tr in ev_taken if lots(tr['p'])<0.80],key=lambda tr:(tr['en'],tr['i']))
low_pool=[tr for tr in ev if lots(tr['p'])<0.80]
assert len(ev_taken)==64 and len(low_taken)==3 and len(low_pool)==4
tot_damp={c:sum(damp_log(tr,c)[0] for tr in pooled) for c in COSTS}
low_damp={c:sum(damp_log(tr,c)[0] for tr in pooled if lots(tr['p'])<0.80) for c in COSTS}
tgt=[tr for tr in low_taken if syms[tr['i']]=='sh600641']
assert len(tgt)==1; tgt=tgt[0]; ten=tgt['en']
# assert reproduce 5564 key numbers
sh_contrib05=damp_log(tgt,0.005)[0]*len(seed_of[key(tgt)])
print(f'ANCHOR5564 sh600641 en={days[ten]} ex={days[tgt["ex"]]} p={tgt["p"]:.2f} f0={lots(tgt["p"]):.4f} '
      f'r={tgt["r"]:+.4%} candidates_that_day={len(by[ten])} seed_count={len(seed_of[key(tgt)])} '
      f'share_within_lowf={sh_contrib05/low_damp[0.005]:.2%} share_of_total={sh_contrib05/tot_damp[0.005]:.2%} '
      f'leave_one_out_remaining_lowf_share={(low_damp[0.005]-sh_contrib05)/(tot_damp[0.005]-sh_contrib05):.2%}',flush=True)
assert days[ten]=='2026-08-03' and len(by[ten])==1 and len(seed_of[key(tgt)])==30
assert abs(sh_contrib05/low_damp[0.005]-0.7688)<0.00005
assert abs(sh_contrib05/tot_damp[0.005]-0.1584)<0.00005
assert abs((low_damp[0.005]-sh_contrib05)/(tot_damp[0.005]-sh_contrib05)-0.0566)<0.00005

# ---- 5579: S20 top5 damping composition (scaffolding verbatim from 5574) ----
bdays=sorted(by)
single_days=[t for t in bdays if len(by[t])==1]
single_ev=[by[t][0] for t in single_days]                       # 42 distinct
S20=sorted([tr for tr in single_ev if key(tr) in taken_keys],key=lambda tr:tr['en'])
S22=sorted([tr for tr in single_ev if key(tr) not in taken_keys],key=lambda tr:tr['en'])
M44=sorted([tr for tr in ev_taken if len(by[tr['en']])>1],key=lambda tr:(tr['en'],tr['i']))
Mpool=[tr for tr in ev if len(by[tr['en']])>1]                  # 111 multi-day events
assert len(single_ev)==42 and len(S20)==20 and len(S22)==22 and len(M44)==44 and len(Mpool)==111
assert all(len(seed_of[key(tr)])==30 for tr in S20)
assert sum(len(seed_of[key(tr)]) for tr in S20)==600
def damp_sum(trades,c): return sum(damp_log(tr,c)[0] for tr in trades)
def pooled_damp(trades,c): return sum(damp_log(tr,c)[0]*len(seed_of.get(key(tr),[])) for tr in trades)
def stats(a):
    a=np.array(a,float)
    return (f'n={len(a)} mean={a.mean():.4f} median={np.median(a):.4f} '
            f'p10={q(a,10):.4f} p90={q(a,90):.4f} min={a.min():.4f} max={a.max():.4f}')
# reproduce 5569 anchors (assert, not copy)
for c,exp_pool,exp_dist in [(0.0025,0.6753,0.3191),(0.005,0.6746,0.3179),(0.01,0.6731,0.3152)]:
    ps=pooled_damp(S20,c)/tot_damp[c]; ds=damp_sum(S20,c)/damp_sum(ev_taken,c)
    print(f'ANCHOR5569 cost={c:.2%} singleton20_pooled_damping_share={ps:.2%} '
          f'distinct_equal_damping_share={ds:.2%} pooled_occ_share={600/870:.2%}',flush=True)
    assert abs(ps-exp_pool)<0.00005 and abs(ds-exp_dist)<0.00005
assert abs(600/870-0.6897)<0.00005
print(f'ANCHOR5569 singleton_days=42/69 taken_distinct=20 pooled_occ=600/870={600/870:.2%} REPRODUCED',flush=True)

# ---- 5579 new: top5 within S20 ----
# extra anchors from 5574 (assert, not copy): S20 f0 mean, concentration ladder
assert abs(np.mean([lots(tr['p']) for tr in S20])-0.9484)<0.00005
ranked=sorted(S20,key=lambda tr:-damp_log(tr,0.005)[0])
tot20=damp_sum(S20,0.005); top5=ranked[:5]; rest15=ranked[5:]
for k,exp in [(1,0.2348),(3,0.4270),(5,0.5640),(10,0.8037)]:
    sh=damp_sum(ranked[:k],0.005)/tot20
    print(f'ANCHOR5574 top{k}_within_S20={sh:.2%} (5574 {exp:.2%})',flush=True)
    assert abs(sh-exp)<0.00005
assert [syms[tr['i']] for tr in top5]==['sh600641','sh603232','sh603103','sh605358','sh600604']
# identities: top5+rest15=S20; pooled within == distinct within (each x30)
assert abs(damp_sum(top5,0.005)+damp_sum(rest15,0.005)-tot20)<1e-12
assert abs(pooled_damp(top5,0.005)/pooled_damp(S20,0.005)-damp_sum(top5,0.005)/tot20)<1e-12
print(f'IDENTITY top5+rest15=S20 damp05 {damp_sum(top5,0.005):+.6f}+{damp_sum(rest15,0.005):+.6f}={tot20:+.6f} '
      f'top5_share={damp_sum(top5,0.005)/tot20:.2%} rest15_share={damp_sum(rest15,0.005)/tot20:.2%} '
      f'pooled_within==distinct_within OK',flush=True)

def decomp(tr,cost=0.005):
    """exact split: damp = log(B/Bf) - log(A/Af)  (idle drag, impact minus no-impact)"""
    A,B=fac(tr,cost); Af,Bf=fac(tr,cost,full=True)
    idle_no=np.log(A/Af); idle_im=np.log(B/Bf)
    d=damp_log(tr,cost)[0]
    assert abs((idle_im-idle_no)-d)<1e-12
    return idle_no,idle_im,d

print('--- TOP5 PER-TRADE (damping rank, @0.5%) ---',flush=True)
cum=0.0
for j,tr in enumerate(ranked[:10],1):
    p=tr['p']; f0=lots(p); f1=lots(p*(1+SL)); rb=(1+tr['r'])*(1-SL)/(1+SL)-1
    ino,iim,d=decomp(tr); cum+=d/tot20
    print(f'RANK{j:02d} code={syms[tr["i"]]} en={days[tr["en"]]} ex={days[tr["ex"]]} p={p:.2f} shares={shares(p)} '
          f'f0={f0:.4f} f_impact={f1:.4f} idle0={1-f0:.4f} idle_impact={1-f1:.4f} '
          f'r={tr["r"]:+.4%} r_impact={rb:+.4%} r_minus_cost={tr["r"]-0.005:+.4%} '
          f'idle_x_excess={(1-f0)*(tr["r"]-0.005):+.6f} '
          f'damp05={d:+.6f} share_within_S20={d/tot20:.2%} cum_share={cum:.2%} '
          f'share_pooled870={d*30/tot_damp[0.005]:.2%} share_distinct64={d/damp_sum(ev_taken,0.005):.2%} '
          f'share_pool153={d/damp_sum(ev,0.005):.2%} '
          f'idle_drag_noimpact={ino:+.6f} idle_drag_impact={iim:+.6f} check_diff={iim-ino:+.6f}',flush=True)
print(f'BOUNDARY rank5_damp={damp_log(ranked[4],0.005)[0]:+.6f} rank6_code={syms[ranked[5]["i"]]} '
      f'rank6_damp={damp_log(ranked[5],0.005)[0]:+.6f} ratio5_over_6={damp_log(ranked[4],0.005)[0]/damp_log(ranked[5],0.005)[0]:.4f}x '
      f'rank1_over_rank5={damp_log(ranked[0],0.005)[0]/damp_log(ranked[4],0.005)[0]:.4f}x',flush=True)

print('--- F / R COMPOSITION: top5 vs rest15 vs benchmarks ---',flush=True)
for lab,grp in [('top5',top5),('rest15',rest15),('S20',S20),('M44',M44),('distinct64',ev_taken),('pool153',ev)]:
    f0s=np.array([lots(tr['p']) for tr in grp]); rs=np.array([tr['r'] for tr in grp])
    ds=np.array([damp_log(tr,0.005)[0] for tr in grp]); ps=np.array([tr['p'] for tr in grp])
    bins={'f0<0.80':int((f0s<0.80).sum()),'0.80-0.90':int(((f0s>=0.80)&(f0s<0.90)).sum()),
          '0.90-0.95':int(((f0s>=0.90)&(f0s<0.95)).sum()),'f0>=0.95':int((f0s>=0.95).sum())}
    print(f'GRP {lab} n={len(grp)} f0_mean={f0s.mean():.4f} f0_median={np.median(f0s):.4f} '
          f'f0_min={f0s.min():.4f} f0_max={f0s.max():.4f} idle0_mean={1-f0s.mean():.4f} bins={bins} '
          f'price_median={np.median(ps):.2f} price_max={ps.max():.2f} '
          f'r_mean={rs.mean():+.4%} r_median={np.median(rs):+.4%} win={np.mean(rs>0):.2%} '
          f'damp05_sum={ds.sum():+.6f} damp05_mean={ds.mean():+.6f} damp05_median={np.median(ds):+.6f}',flush=True)
# is top5 just lowest-f? overlap + descriptive correlations within S20 (n=20, no inference)
low5=sorted(S20,key=lambda tr:lots(tr['p']))[:5]
print(f'LOWF5 codes={[(syms[tr["i"]],round(lots(tr["p"]),4)) for tr in low5]} '
      f'overlap_with_top5_damp={len(set(map(key,low5))&set(map(key,top5)))}/5 '
      f'in_lowf5_not_top5={[(syms[tr["i"]],days[tr["en"]],round(lots(tr["p"]),4),round(damp_log(tr,0.005)[0],6)) for tr in low5 if key(tr) not in set(map(key,top5))]} '
      f'in_top5_not_lowf5={[(syms[tr["i"]],days[tr["en"]],round(lots(tr["p"]),4),round(damp_log(tr,0.005)[0],6)) for tr in top5 if key(tr) not in set(map(key,low5))]}',flush=True)
def rankdata(a):
    a=np.asarray(a,float); order=a.argsort(); rk=np.empty(len(a),float); rk[order]=np.arange(len(a))
    # average ties
    for v in np.unique(a):
        m=a==v
        if m.sum()>1: rk[m]=rk[m].mean()
    return rk
f0_all=np.array([lots(tr['p']) for tr in S20]); idle_all=1-f0_all
r_all=np.array([tr['r'] for tr in S20]); d_all=np.array([damp_log(tr,0.005)[0] for tr in S20])
prod_all=idle_all*(r_all-0.005)
for lab,x in [('idle0',idle_all),('r',r_all),('idle_x_(r-cost)',prod_all),('f0',f0_all)]:
    print(f'CORR_S20 pearson({lab},damp05)={np.corrcoef(x,d_all)[0,1]:+.4f} '
          f'spearman={np.corrcoef(rankdata(x),rankdata(d_all))[0,1]:+.4f} n=20 descriptive_only',flush=True)
# driver split for top5: idle share of S20 idle vs excess; contribution if f were S20 mean (accounting only)
print(f'DRIVER top5_idle0_sum={sum(1-lots(tr["p"]) for tr in top5):.4f} S20_idle0_sum={idle_all.sum():.4f} '
      f'top5_idle_share={sum(1-lots(tr["p"]) for tr in top5)/idle_all.sum():.2%} '
      f'top5_count_share=25.00% top5_damp_share={damp_sum(top5,0.005)/tot20:.2%}',flush=True)

print('--- EQUAL-WEIGHT: top5 / rest15, denominators x costs ---',flush=True)
for c in COSTS:
    rk_c=sorted(S20,key=lambda tr:-damp_log(tr,c)[0])
    print(f'COST {c:.2%} top5_codes={[syms[tr["i"]] for tr in rk_c[:5]]} '
          f'same_membership_as_0.5pct={set(map(key,rk_c[:5]))==set(map(key,top5))} '
          f'top5_within_S20={damp_sum(rk_c[:5],c)/damp_sum(S20,c):.2%} '
          f'fixed_top5_within_S20={damp_sum(top5,c)/damp_sum(S20,c):.2%}',flush=True)
    for lab,grp,n_occ in [('top5',top5,150),('rest15',rest15,450),('S20',S20,600)]:
        print(f'EQ cost={c:.2%} grp={lab} within_S20={damp_sum(grp,c)/damp_sum(S20,c):.2%} '
              f'pooled870 occ={n_occ}/870 count_share={n_occ/870:.2%} damp_share={pooled_damp(grp,c)/tot_damp[c]:.2%} | '
              f'distinct64 n={len(grp)}/64 count_share={len(grp)/64:.2%} damp_share={damp_sum(grp,c)/damp_sum(ev_taken,c):.2%} | '
              f'pool153 n={len(grp)}/153 count_share={len(grp)/153:.2%} damp_share={damp_sum(grp,c)/damp_sum(ev,c):.2%} '
              f'mean_damp_per_distinct={damp_sum(grp,c)/len(grp):+.6f}',flush=True)
print(f'AMPLIFY top5 damp_share pooled_over_distinct={(pooled_damp(top5,0.005)/tot_damp[0.005])/(damp_sum(top5,0.005)/damp_sum(ev_taken,0.005)):.4f}x '
      f'count_share pooled_over_distinct={(150/870)/(5/64):.4f}x '
      f'top5_mean_damp_over_rest15={(damp_sum(top5,0.005)/5)/(damp_sum(rest15,0.005)/15):.4f}x',flush=True)

print('--- CONCENTRATION BENCHMARKS (descriptive, @0.5%) ---',flush=True)
for lab,grp in [('S20',S20),('S22_untaken',S22),('S42_all_singleton',single_ev),('M44',M44),
                ('distinct64',ev_taken),('pool153',ev)]:
    ds=np.sort(np.array([damp_log(tr,0.005)[0] for tr in grp]))[::-1]; tot=ds.sum()
    shares_arr=ds/tot; hhi=float((shares_arr**2).sum())
    print(f'CONC {lab} n={len(grp)} total_damp={tot:+.6f} top1={ds[:1].sum()/tot:.2%} '
          f'top5={ds[:5].sum()/tot:.2%} top5_count_share={5/len(grp):.2%} '
          f'HHI={hhi:.4f} effN={1/hhi:.2f} neg_n={int((ds<0).sum())}',flush=True)
# leave-one-out within S20 for each top5 (renormalised share of remaining 19; accounting only)
for tr in top5:
    d=damp_log(tr,0.005)[0]
    print(f'LOO remove={syms[tr["i"]]} en={days[tr["en"]]} remaining19_damp={tot20-d:+.6f} '
          f'removed_share_of_S20={d/tot20:.2%} top4_of_remaining_share={(damp_sum(top5,0.005)-d)/(tot20-d):.2%}',flush=True)
print(f'LOO remove_top5 remaining15_damp={damp_sum(rest15,0.005):+.6f} share_of_S20={damp_sum(rest15,0.005)/tot20:.2%} '
      f'rest15_mean_damp={damp_sum(rest15,0.005)/15:+.6f} vs M44_mean={damp_sum(M44,0.005)/44:+.6f}',flush=True)
# year split of top5
yc=Counter(days[tr['en']][:4] for tr in top5)
yd={y:round(damp_sum([tr for tr in top5 if days[tr['en']][:4]==y],0.005),6) for y in sorted(yc)}
print(f'YEAR top5 counts={dict(sorted(yc.items()))} damp05_by_year={yd} '
      f'share_within_S20_by_year={{}}'.replace('{}',str({y:f"{v/tot20:.2%}" for y,v in yd.items()})),flush=True)

print('--- EXACT SPLIT: f-step vs idle-wedge at fixed f0 (@0.5%) ---',flush=True)
# B=1+f1*(r'-c), Bmid=1+f0*(r'-c): damp=[logB-logBmid]+[(logBmid-logA)-(logBf-logAf)]
for j,tr in enumerate(ranked[:10],1):
    f0=lots(tr['p']); f1=lots(tr['p']*(1+SL)); rb=(1+tr['r'])*(1-SL)/(1+SL)-1
    A,B=fac(tr,0.005); Af,Bf=fac(tr,0.005,full=True); Bmid=1+f0*(rb-0.005)
    fstep=np.log(B/Bmid); wedge=(np.log(Bmid/A)-np.log(Bf/Af)); d=damp_log(tr,0.005)[0]
    assert abs(fstep+wedge-d)<1e-12
    print(f'SPLIT rank{j:02d} code={syms[tr["i"]]} df={f1-f0:+.4f} f_step={fstep:+.6f} '
          f'idle_wedge_fixedf={wedge:+.6f} sum={fstep+wedge:+.6f} damp05={d:+.6f} '
          f'fstep_share_of_damp={fstep/d:.2%} wedge_share={wedge/d:.2%}',flush=True)
for lab,grp in [('top5',top5),('rest15',rest15),('S20',S20)]:
    fs=wd=0.0
    for tr in grp:
        f0=lots(tr['p']); rb=(1+tr['r'])*(1-SL)/(1+SL)-1
        A,B=fac(tr,0.005); Af,Bf=fac(tr,0.005,full=True); Bmid=1+f0*(rb-0.005)
        fs+=np.log(B/Bmid); wd+=(np.log(Bmid/A)-np.log(Bf/Af))
    print(f'SPLIT_SUM {lab} f_step_sum={fs:+.6f} idle_wedge_sum={wd:+.6f} total={fs+wd:+.6f} '
          f'fstep_share={fs/(fs+wd):.2%} wedge_share={wd/(fs+wd):.2%}',flush=True)

# ================= 5584 appended audit: topk curve + rank5/6 boundary softness =================
print('--- 5584 ASSERT REPRODUCE 5579 KEY NUMBERS ---',flush=True)
_d=[damp_log(tr,0.005)[0] for tr in ranked]
assert abs(sum(_d[:5])/tot20-0.5640)<0.00005
assert abs(_d[4]/_d[5]-1.0135)<0.00005
assert abs(sum(_d[:5])/damp_sum(ev_taken,0.005)-0.1793)<0.00005
assert abs(pooled_damp(top5,0.005)/tot_damp[0.005]-0.3805)<0.00005
assert syms[ranked[4]['i']]=='sh600604' and syms[ranked[5]['i']]=='sz002494'
assert abs(_d[0]/tot20-0.2348)<0.00005 and abs(sum(_d[:10])/tot20-0.8037)<0.00005
print(f'ASSERT5579 top5_within_S20={sum(_d[:5])/tot20:.2%} ratio5_over_6={_d[4]/_d[5]:.4f}x '
      f'top5_distinct64_equal={sum(_d[:5])/damp_sum(ev_taken,0.005):.2%} '
      f'top5_pooled870={pooled_damp(top5,0.005)/tot_damp[0.005]:.2%} OK',flush=True)

print('--- 5584 TOPK CURVE S20 k=1..20 (@0.5%, within vs distinct64-equal vs pooled870) ---',flush=True)
_dist_tot=damp_sum(ev_taken,0.005)
_cum=0.0
for k,tr in enumerate(ranked,1):
    d=damp_log(tr,0.005)[0]; _cum+=d
    print(f'TOPK_S20 k={k:02d} code={syms[tr["i"]]} en={days[tr["en"]]} f0={lots(tr["p"]):.4f} '
          f'f_impact={lots(tr["p"]*(1+SL)):.4f} r={tr["r"]:+.4%} damp05={d:+.6f} '
          f'marginal_within={d/tot20:.2%} cum_damp={_cum:+.6f} cum_within_S20={_cum/tot20:.2%} '
          f'cum_distinct64_equal={_cum/_dist_tot:.2%} cum_pooled870={_cum*30/tot_damp[0.005]:.2%} '
          f'count_share_S20={k/20:.2%} count_share_distinct64={k/64:.2%}',flush=True)
assert abs(_cum-tot20)<1e-12

print('--- 5584 TOPK CURVE distinct64 own ranking k=1..20,64 (@0.5%, equal weight) ---',flush=True)
_r64=sorted(ev_taken,key=lambda tr:-damp_log(tr,0.005)[0]); _cum64=0.0
for k,tr in enumerate(_r64,1):
    d=damp_log(tr,0.005)[0]; _cum64+=d
    if k<=20 or k==64:
        print(f'TOPK_D64 k={k:02d} code={syms[tr["i"]]} en={days[tr["en"]]} in_S20={key(tr) in set(map(key,S20))} '
              f'f0={lots(tr["p"]):.4f} r={tr["r"]:+.4%} damp05={d:+.6f} marginal_distinct64={d/_dist_tot:.2%} '
              f'cum_damp={_cum64:+.6f} cum_distinct64={_cum64/_dist_tot:.2%} count_share={k/64:.2%}',flush=True)
assert abs(_cum64-_dist_tot)<1e-12
# where do S20 rank5/6 sit in distinct64 own ranking?
_pos64={key(tr):k for k,tr in enumerate(_r64,1)}
for j in (4,5,6,7):
    tr=ranked[j]
    print(f'BOUNDARY_IN_D64 S20_rank={j+1} code={syms[tr["i"]]} distinct64_rank={_pos64[key(tr)]} '
          f'damp05={damp_log(tr,0.005)[0]:+.6f}',flush=True)

print('--- 5584 BOUNDARY PER-TRADE ranks1..10 + adjacent ratios all19 ---',flush=True)
for j,tr in enumerate(ranked[:10],1):
    d=_d[j-1]
    nxt=f'{d/_d[j]:.4f}x' if j<20 else 'NA'
    print(f'BND rank={j:02d} code={syms[tr["i"]]} en={days[tr["en"]]} ex={days[tr["ex"]]} p={tr["p"]:.2f} '
          f'shares={shares(tr["p"])} f0={lots(tr["p"]):.4f} f_impact={lots(tr["p"]*(1+SL)):.4f} '
          f'idle0={1-lots(tr["p"]):.4f} r={tr["r"]:+.4%} damp05={d:+.6f} share_within={d/tot20:.2%} '
          f'cum_within={sum(_d[:j])/tot20:.2%} ratio_to_next={nxt} '
          f'gap_to_next_pp={(d-_d[j])/tot20*100:+.4f}pp' if j<20 else '',flush=True)
_ratios=[_d[j]/_d[j+1] for j in range(19)]
for j,rt in enumerate(_ratios,1):
    print(f'ADJ ratio rank{j:02d}_over_rank{j+1:02d}={rt:.4f}x codes={syms[ranked[j-1]["i"]]}/{syms[ranked[j]["i"]]} '
          f'gap_pp={(_d[j-1]-_d[j])/tot20*100:+.4f}pp marginal_share_next={_d[j]/tot20:.2%}',flush=True)
_sr=sorted(_ratios); _r56=_ratios[4]
print(f'ADJ_DIST n=19 min={min(_ratios):.4f}x(at_rank{_ratios.index(min(_ratios))+1}) '
      f'p25={q(_ratios,25):.4f}x median={float(np.median(_ratios)):.4f}x p75={q(_ratios,75):.4f}x '
      f'max={max(_ratios):.4f}x(at_rank{_ratios.index(max(_ratios))+1}) mean={float(np.mean(_ratios)):.4f}x',flush=True)
print(f'ADJ_56 ratio5_over_6={_r56:.4f}x sorted_ascending_position={_sr.index(_r56)+1}/19 '
      f'n_adjacent_ratios_le_ratio56={sum(1 for x in _ratios if x<=_r56)} '
      f'n_adjacent_ratios_ge_1.10x={sum(1 for x in _ratios if x>=1.10)} '
      f'n_adjacent_ratios_ge_1.40x={sum(1 for x in _ratios if x>=1.40)}',flush=True)
print(f'ADJ_LARGEST ' + ' '.join(f'rank{j+1}/{j+2}={rt:.4f}x' for j,rt in
      sorted(enumerate(_ratios),key=lambda x:-x[1])[:5]),flush=True)
print(f'ADJ_SMALLEST ' + ' '.join(f'rank{j+1}/{j+2}={rt:.4f}x' for j,rt in
      sorted(enumerate(_ratios),key=lambda x:x[1])[:5]),flush=True)

print('--- 5584 SLOPE NEAR k=5 (marginal share = curve slope per step) ---',flush=True)
for k in range(1,21):
    print(f'SLOPE k={k:02d} marginal_pp={_d[k-1]/tot20*100:.4f}pp cum_within={sum(_d[:k])/tot20:.2%}',flush=True)
for a,b in [(1,5),(2,5),(3,5),(4,6),(5,6),(5,7),(5,8),(5,10),(6,10),(1,10),(10,20)]:
    # average slope over steps a+1..b if a<b and a>=1 handled as cum diff/(b-a); for a=1 use cum1..5/5 separately below
    if a==1:
        print(f'SLOPE_AVG steps1..{b} avg_marginal_pp={sum(_d[:b])/tot20*100/b:.4f}pp cum={sum(_d[:b])/tot20:.2%}',flush=True)
    else:
        print(f'SLOPE_AVG steps{a+1}..{b} avg_marginal_pp={(sum(_d[:b])-sum(_d[:a]))/tot20*100/(b-a):.4f}pp '
              f'cum_from_k{a}={sum(_d[:a])/tot20:.2%} cum_to_k{b}={sum(_d[:b])/tot20:.2%} '
              f'delta_pp={(sum(_d[:b])-sum(_d[:a]))/tot20*100:.4f}pp',flush=True)
print(f'SLOPE_K5 marginal_k4_pp={_d[3]/tot20*100:.4f}pp marginal_k5_pp={_d[4]/tot20*100:.4f}pp '
      f'marginal_k6_pp={_d[5]/tot20*100:.4f}pp marginal_k7_pp={_d[6]/tot20*100:.4f}pp '
      f'marginal_k8_pp={_d[7]/tot20*100:.4f}pp drop_k4_to_k5_pp={(_d[3]-_d[4])/tot20*100:.4f}pp '
      f'drop_k5_to_k6_pp={(_d[4]-_d[5])/tot20*100:.4f}pp drop_k8_to_k9_pp={(_d[7]-_d[8])/tot20*100:.4f}pp',flush=True)
# band widths around boundary
for a,b in [(5,6),(5,7),(5,8),(5,10),(4,8),(3,8)]:
    seg=_d[a-1:b]
    print(f'BAND ranks{a}..{b} n={len(seg)} share_range={min(seg)/tot20:.2%}..{max(seg)/tot20:.2%} '
          f'max_over_min={max(seg)/min(seg):.4f}x sum_share={sum(seg)/tot20:.2%} '
          f'mean_share={float(np.mean(seg))/tot20:.2%} cv={float(np.std(seg)/np.mean(seg)):.4f}',flush=True)

print('--- 5584 BOUNDARY SOFTNESS: swap distance + cost档 ---',flush=True)
print(f'SWAP rank5_damp={_d[4]:+.6f} rank6_damp={_d[5]:+.6f} abs_gap={_d[4]-_d[5]:+.6f} '
      f'gap_pp_within={(_d[4]-_d[5])/tot20*100:.4f}pp rank6_needs_rise_to_tie={_d[4]/_d[5]-1:.4%} '
      f'rank5_fall_to_tie={1-_d[5]/_d[4]:.4%} gap_over_rank5_mean_top5={(_d[4]-_d[5])/(sum(_d[:5])/5):.4%} '
      f'gap_over_S20_total={(_d[4]-_d[5])/tot20:.4%}',flush=True)
for c in COSTS:
    rk_c=sorted(S20,key=lambda tr:-damp_log(tr,c)[0])
    d5=damp_log(ranked[4],c)[0]; d6=damp_log(ranked[5],c)[0]
    print(f'COSTBND cost={c:.2%} fixed_rank5_code={syms[ranked[4]["i"]]} damp={d5:+.6f} '
          f'fixed_rank6_code={syms[ranked[5]["i"]]} damp={d6:+.6f} ratio_fixed5_over_6={d5/d6:.4f}x '
          f'reranked_rank5={syms[rk_c[4]["i"]]} reranked_rank6={syms[rk_c[5]["i"]]} '
          f'ratio_reranked5_over_6={damp_log(rk_c[4],c)[0]/damp_log(rk_c[5],c)[0]:.4f}x '
          f'top5_within={damp_sum(rk_c[:5],c)/damp_sum(S20,c):.2%} top6_within={damp_sum(rk_c[:6],c)/damp_sum(S20,c):.2%}',flush=True)
# f/r contrast across boundary (descriptive)
for lab,seg in [('rank5',ranked[4:5]),('rank6',ranked[5:6]),('ranks5_8',ranked[4:8]),('ranks1_4',ranked[:4])]:
    print(f'FR {lab} codes={[syms[tr["i"]] for tr in seg]} '
          f'f0={[round(lots(tr["p"]),4) for tr in seg]} r={[f"{tr["r"]:+.4%}" for tr in seg]} '
          f'f0_mean={float(np.mean([lots(tr["p"]) for tr in seg])):.4f} r_mean={float(np.mean([tr["r"] for tr in seg])):+.4%}',flush=True)

print('VERDICT5584 top5_is_not_natural_breakpoint descriptive_only no_filter no_threshold formal_pass=0',flush=True)

# ================= 5589 appended audit: distinct64 own topk + S20 rank mapping 19-22 =================
print('--- 5589 ASSERT REPRODUCE 5584 KEY NUMBERS ---',flush=True)
_r64b=sorted(ev_taken,key=lambda tr:-damp_log(tr,0.005)[0])
_d64=[damp_log(tr,0.005)[0] for tr in _r64b]
_dist_tot_b=sum(_d64)
assert len(_r64b)==64 and abs(_dist_tot_b-0.022430)<0.0000005
assert abs(sum(_d64[:5])/_dist_tot_b-0.3429)<0.00005
assert syms[_r64b[0]['i']]=='sh600536' and abs(_d64[0]/_dist_tot_b-0.0867)<0.00005
assert abs(sum(_d[:5])/tot20-0.5640)<0.00005 and abs(_d[4]/_d[5]-1.0135)<0.00005
_pos64b={key(tr):k for k,tr in enumerate(_r64b,1)}
assert [_pos64b[key(ranked[j])] for j in (4,5,6,7)]==[19,20,21,22]
assert [syms[_r64b[j]['i']] for j in (18,19,20,21)]==['sh600604','sz002494','sh600678','sh600011']
assert abs(sum(_d64)-_dist_tot_b)<1e-12
print(f'ASSERT5584 d64_top5_share={sum(_d64[:5])/_dist_tot_b:.2%} d64_top1={syms[_r64b[0]["i"]]}:{_d64[0]/_dist_tot_b:.2%} '
      f'S20_top5_within={sum(_d[:5])/tot20:.2%} ratio5_over_6={_d[4]/_d[5]:.4f}x '
      f'S20_ranks5_8_in_d64={[ _pos64b[key(ranked[j])] for j in (4,5,6,7)]} d64_total={_dist_tot_b:+.6f} OK',flush=True)

_s20pos={key(tr):k for k,tr in enumerate(ranked,1)}
def _src(tr):
    return 'S20_singleton_taken' if key(tr) in _s20pos else ('M44_multi_taken' if len(by[tr['en']])>1 else 'singleton_untaken?')
print('--- 5589 D64 TOPK k=1..25 + tail61..64 (@0.5% equal weight) ---',flush=True)
_cum=0.0; _cums=[]
for k,tr in enumerate(_r64b,1):
    d=_d64[k-1]; _cum+=d; _cums.append(_cum)
    if k<=25 or k>=61:
        print(f'D64 k={k:02d} code={syms[tr["i"]]} en={days[tr["en"]]} ex={days[tr["ex"]]} p={tr["p"]:.2f} shares={shares(tr["p"])} '
              f'f0={lots(tr["p"]):.4f} f_impact={lots(tr["p"]*(1+SL)):.4f} idle0={1-lots(tr["p"]):.4f} r={tr["r"]:+.4%} '
              f'damp05={d:+.6f} marginal={d/_dist_tot_b:.2%} cum_damp={_cum:+.6f} cum_share={_cum/_dist_tot_b:.2%} '
              f'count_share={k/64:.2%} src={_src(tr)} S20_rank={_s20pos.get(key(tr),"NA")} '
              f'cand_that_day={len(by[tr["en"]])} seed_count={len(seed_of[key(tr)])} '
              f'pooled870_share={d*len(seed_of[key(tr)])/tot_damp[0.005]:.2%}',flush=True)
print(f'D64_TAIL neg_n={sum(1 for x in _d64 if x<0)} neg_sum={sum(x for x in _d64 if x<0):+.6f} '
      f'pos_n={sum(1 for x in _d64 if x>0)} pos_sum={sum(x for x in _d64 if x>0):+.6f} '
      f'cum_peak_k={int(np.argmax(_cums))+1} cum_peak={max(_cums):+.6f} cum_peak_share={max(_cums)/_dist_tot_b:.2%} '
      f'cum_k61={_cums[60]/_dist_tot_b:.2%} cum_k64={_cums[63]/_dist_tot_b:.2%}',flush=True)
for k in (1,3,4,5,6,8,10,18,19,20,21,22,23,32,64):
    print(f'D64_TOPK_SUM k={k} cum_damp={sum(_d64[:k]):+.6f} cum_share={sum(_d64[:k])/_dist_tot_b:.2%} '
          f'count_share={k/64:.2%} marginal_k={_d64[k-1]/_dist_tot_b:.2%} code_k={syms[_r64b[k-1]["i"]]}',flush=True)

print('--- 5589 D64 TOP5 PER-TRADE SPLIT f-step vs idle-wedge (@0.5%) ---',flush=True)
for k,tr in enumerate(_r64b[:10],1):
    f0=lots(tr['p']); f1=lots(tr['p']*(1+SL)); rb=(1+tr['r'])*(1-SL)/(1+SL)-1
    A,B=fac(tr,0.005); Af,Bf=fac(tr,0.005,full=True); Bmid=1+f0*(rb-0.005)
    fstep=np.log(B/Bmid); wedge=(np.log(Bmid/A)-np.log(Bf/Af)); d=_d64[k-1]
    assert abs(fstep+wedge-d)<1e-12
    ino,iim,dd=decomp(tr)
    print(f'D64SPLIT k={k:02d} code={syms[tr["i"]]} en={days[tr["en"]]} df={f1-f0:+.4f} f_step={fstep:+.6f} '
          f'idle_wedge_fixedf={wedge:+.6f} damp05={d:+.6f} fstep_share={fstep/d:.2%} wedge_share={wedge/d:.2%} '
          f'idle_x_excess={(1-f0)*(tr["r"]-0.005):+.6f} idle_drag_noimpact={ino:+.6f} idle_drag_impact={iim:+.6f}',flush=True)
for lab,grp in [('d64_top5',_r64b[:5]),('d64_ranks6_10',_r64b[5:10]),('d64_ranks11_18',_r64b[10:18]),
                ('d64_ranks19_22_S20_5_8',_r64b[18:22]),('d64_ranks23_64',_r64b[22:]),('d64_rest59',_r64b[5:]),
                ('S20_top5',top5),('d64_all64',_r64b)]:
    f0s=np.array([lots(tr['p']) for tr in grp]); rs=np.array([tr['r'] for tr in grp])
    ds=np.array([damp_log(tr,0.005)[0] for tr in grp]); ps=np.array([tr['p'] for tr in grp])
    fs=wd=0.0
    for tr in grp:
        f0=lots(tr['p']); rb=(1+tr['r'])*(1-SL)/(1+SL)-1
        A,B=fac(tr,0.005); Af,Bf=fac(tr,0.005,full=True); Bmid=1+f0*(rb-0.005)
        fs+=np.log(B/Bmid); wd+=(np.log(Bmid/A)-np.log(Bf/Af))
    bins={'f0<0.80':int((f0s<0.80).sum()),'0.80-0.90':int(((f0s>=0.80)&(f0s<0.90)).sum()),
          '0.90-0.95':int(((f0s>=0.90)&(f0s<0.95)).sum()),'f0>=0.95':int((f0s>=0.95).sum())}
    print(f'D64GRP {lab} n={len(grp)} damp_sum={ds.sum():+.6f} share_d64={ds.sum()/_dist_tot_b:.2%} '
          f'damp_mean={ds.mean():+.6f} damp_median={np.median(ds):+.6f} f0_mean={f0s.mean():.4f} f0_median={np.median(f0s):.4f} '
          f'f0_min={f0s.min():.4f} f0_max={f0s.max():.4f} idle0_mean={1-f0s.mean():.4f} idle0_sum={(1-f0s).sum():.4f} bins={bins} '
          f'price_median={np.median(ps):.2f} price_max={ps.max():.2f} r_mean={rs.mean():+.4%} r_median={np.median(rs):+.4%} '
          f'win={np.mean(rs>0):.2%} fstep_sum={fs:+.6f} wedge_sum={wd:+.6f} fstep_share={fs/ds.sum():.2%} wedge_share={wd/ds.sum():.2%} '
          f'in_S20_n={sum(1 for tr in grp if key(tr) in _s20pos)} seed_occ_sum={sum(len(seed_of[key(tr)]) for tr in grp)}',flush=True)
print(f'D64_TOP5_OVERLAP codes={[syms[tr["i"]] for tr in _r64b[:5]]} in_S20={[syms[tr["i"]] for tr in _r64b[:5] if key(tr) in _s20pos]} '
      f'overlap_with_S20_top5={len(set(map(key,_r64b[:5]))&set(map(key,top5)))}/5 '
      f'S20_top5_d64_ranks={[_pos64b[key(tr)] for tr in top5]}',flush=True)
for lab,grp in [('d64_top5',_r64b[:5]),('d64_19_22',_r64b[18:22])]:
    yc=Counter(days[tr['en']][:4] for tr in grp)
    yd={y:round(damp_sum([tr for tr in grp if days[tr['en']][:4]==y],0.005),6) for y in sorted(yc)}
    print(f'D64YEAR {lab} counts={dict(sorted(yc.items()))} damp_by_year={yd} '
          f'share_d64_by_year={ {y:f"{v/_dist_tot_b:.2%}" for y,v in yd.items()} } '
          f'cand_days={[len(by[tr["en"]]) for tr in grp]} seed_counts={[len(seed_of[key(tr)]) for tr in grp]}',flush=True)

print('--- 5589 S20 RANK -> D64 RANK MAPPING all20 ---',flush=True)
for j,tr in enumerate(ranked,1):
    d=_d[j-1]
    print(f'MAP S20_rank={j:02d} code={syms[tr["i"]]} en={days[tr["en"]]} d64_rank={_pos64b[key(tr)]:02d} '
          f'displacement={_pos64b[key(tr)]-j:+d} damp05={d:+.6f} share_S20={d/tot20:.2%} share_d64={d/_dist_tot_b:.2%} '
          f'f0={lots(tr["p"]):.4f} r={tr["r"]:+.4%}',flush=True)
_disp=[_pos64b[key(tr)]-j for j,tr in enumerate(ranked,1)]
print(f'MAP_SUM S20_in_d64_top5={sum(1 for tr in S20 if _pos64b[key(tr)]<=5)} top10={sum(1 for tr in S20 if _pos64b[key(tr)]<=10)} '
      f'top18={sum(1 for tr in S20 if _pos64b[key(tr)]<=18)} top22={sum(1 for tr in S20 if _pos64b[key(tr)]<=22)} '
      f'M44_in_d64_top5={sum(1 for tr in M44 if _pos64b[key(tr)]<=5)} M44_top18={sum(1 for tr in M44 if _pos64b[key(tr)]<=18)} '
      f'displacement_min={min(_disp)} median={float(np.median(_disp)):.1f} max={max(_disp)} '
      f'S20_d64_ranks_sorted={sorted(_pos64b[key(tr)] for tr in S20)}',flush=True)

print('--- 5589 RANKS19-22 PER-TRADE + NEIGHBOURS 18/23 (@0.5%) ---',flush=True)
for k in range(17,24):  # ranks18..23
    tr=_r64b[k]; d=_d64[k]
    f0=lots(tr['p']); f1=lots(tr['p']*(1+SL)); rb=(1+tr['r'])*(1-SL)/(1+SL)-1
    A,B=fac(tr,0.005); Af,Bf=fac(tr,0.005,full=True); Bmid=1+f0*(rb-0.005)
    fstep=np.log(B/Bmid); wedge=(np.log(Bmid/A)-np.log(Bf/Af))
    print(f'R1922 d64_rank={k+1:02d} code={syms[tr["i"]]} en={days[tr["en"]]} ex={days[tr["ex"]]} p={tr["p"]:.2f} shares={shares(tr["p"])} '
          f'f0={f0:.4f} f_impact={f1:.4f} idle0={1-f0:.4f} r={tr["r"]:+.4%} r_impact={rb:+.4%} damp05={d:+.6f} '
          f'share_d64={d/_dist_tot_b:.2%} cum_d64={sum(_d64[:k+1])/_dist_tot_b:.2%} S20_rank={_s20pos.get(key(tr),"NA")} '
          f'share_S20={(d/tot20 if key(tr) in _s20pos else 0):.2%} cand_that_day={len(by[tr["en"]])} seed_count={len(seed_of[key(tr)])} '
          f'f_step={fstep:+.6f} wedge={wedge:+.6f} fstep_share={fstep/d:.2%} wedge_share={wedge/d:.2%} '
          f'ratio_to_next={d/_d64[k+1]:.4f}x gap_to_next_pp={(d-_d64[k+1])/_dist_tot_b*100:+.4f}pp',flush=True)
_seg=_d64[18:22]
print(f'R1922_SUM n=4 damp_sum={sum(_seg):+.6f} share_d64={sum(_seg)/_dist_tot_b:.2%} share_S20={sum(_seg)/tot20:.2%} '
      f'mean_damp={float(np.mean(_seg)):+.6f} max_over_min={max(_seg)/min(_seg):.4f}x cv={float(np.std(_seg)/np.mean(_seg)):.4f} '
      f'f0_mean={float(np.mean([lots(tr["p"]) for tr in _r64b[18:22]])):.4f} r_mean={float(np.mean([tr["r"] for tr in _r64b[18:22]])):+.4%} '
      f'cum_before18={sum(_d64[:18])/_dist_tot_b:.2%} cum_after22={sum(_d64[:22])/_dist_tot_b:.2%}',flush=True)

print('--- 5589 D64 ADJACENT RATIOS ranks1..23 + boundary softness ---',flush=True)
_rat64=[_d64[j]/_d64[j+1] for j in range(23)]
for j,rt in enumerate(_rat64,1):
    print(f'D64ADJ rank{j:02d}_over_{j+1:02d}={rt:.4f}x codes={syms[_r64b[j-1]["i"]]}/{syms[_r64b[j]["i"]]} '
          f'gap_pp={(_d64[j-1]-_d64[j])/_dist_tot_b*100:+.4f}pp marginal_next={_d64[j]/_dist_tot_b:.2%}',flush=True)
print(f'D64ADJ_DIST n=23 min={min(_rat64):.4f}x(at_rank{_rat64.index(min(_rat64))+1}) p25={q(_rat64,25):.4f}x '
      f'median={float(np.median(_rat64)):.4f}x p75={q(_rat64,75):.4f}x max={max(_rat64):.4f}x(at_rank{_rat64.index(max(_rat64))+1}) '
      f'mean={float(np.mean(_rat64)):.4f}x ratio5_over_6={_rat64[4]:.4f}x sorted_pos={sorted(_rat64).index(_rat64[4])+1}/23 '
      f'ratio18_over_19={_rat64[17]:.4f}x ratio22_over_23={_rat64[21]:.4f}x',flush=True)
print(f'D64ADJ_LARGEST ' + ' '.join(f'rank{j+1}/{j+2}={rt:.4f}x' for j,rt in sorted(enumerate(_rat64),key=lambda x:-x[1])[:5]),flush=True)
print(f'D64ADJ_SMALLEST ' + ' '.join(f'rank{j+1}/{j+2}={rt:.4f}x' for j,rt in sorted(enumerate(_rat64),key=lambda x:x[1])[:5]),flush=True)
for a,b in [(5,6),(18,19),(19,20),(20,21),(21,22),(22,23)]:
    print(f'SWAP64 rank{a}_code={syms[_r64b[a-1]["i"]]} damp={_d64[a-1]:+.6f} rank{b}_code={syms[_r64b[b-1]["i"]]} damp={_d64[b-1]:+.6f} '
          f'ratio={_d64[a-1]/_d64[b-1]:.4f}x abs_gap={_d64[a-1]-_d64[b-1]:+.6f} gap_pp={(_d64[a-1]-_d64[b-1])/_dist_tot_b*100:.4f}pp '
          f'rank{b}_needs_rise={_d64[a-1]/_d64[b-1]-1:.4%} rank{a}_fall_to_tie={1-_d64[b-1]/_d64[a-1]:.4%}',flush=True)

print('--- 5589 COST档 STABILITY d64 top5 + fixed19-22 positions ---',flush=True)
for c in COSTS:
    rk=sorted(ev_taken,key=lambda tr:-damp_log(tr,c)[0]); pos={key(tr):k for k,tr in enumerate(rk,1)}
    totc=damp_sum(ev_taken,c)
    print(f'COST64 cost={c:.2%} reranked_top5={[syms[tr["i"]] for tr in rk[:5]]} '
          f'same_top5_membership={set(map(key,rk[:5]))==set(map(key,_r64b[:5]))} '
          f'reranked_top5_share={damp_sum(rk[:5],c)/totc:.2%} fixed_top5_share={damp_sum(_r64b[:5],c)/totc:.2%} '
          f'reranked_rank5={syms[rk[4]["i"]]} rank6={syms[rk[5]["i"]]} ratio5_over_6={damp_log(rk[4],c)[0]/damp_log(rk[5],c)[0]:.4f}x '
          f'fixed19_22_codes={[syms[tr["i"]] for tr in _r64b[18:22]]} fixed19_22_positions={[pos[key(tr)] for tr in _r64b[18:22]]} '
          f'fixed19_22_share={damp_sum(_r64b[18:22],c)/totc:.2%}',flush=True)
for tr in _r64b[:5]:
    d=damp_log(tr,0.005)[0]
    print(f'LOO64 remove={syms[tr["i"]]} en={days[tr["en"]]} share_d64={d/_dist_tot_b:.2%} '
          f'remaining63_damp={_dist_tot_b-d:+.6f} top4_of_remaining_share={(sum(_d64[:5])-d)/(_dist_tot_b-d):.2%}',flush=True)
print(f'LOO64 remove_top5 remaining59_damp={sum(_d64[5:]):+.6f} share_d64={sum(_d64[5:])/_dist_tot_b:.2%} '
      f'rest59_mean={float(np.mean(_d64[5:])):+.6f} top5_mean={float(np.mean(_d64[:5])):+.6f} '
      f'top5_mean_over_rest59={float(np.mean(_d64[:5]))/float(np.mean(_d64[5:])):.4f}x',flush=True)
# concentration identity check vs 5579 CONC distinct64
_sh=np.array(_d64)/_dist_tot_b; _hhi=float((_sh**2).sum())
print(f'CONC64 total={_dist_tot_b:+.6f} top1={_d64[0]/_dist_tot_b:.2%} top5={sum(_d64[:5])/_dist_tot_b:.2%} '
      f'HHI={_hhi:.4f} effN={1/_hhi:.2f} neg_n={sum(1 for x in _d64 if x<0)}',flush=True)
assert abs(_hhi-0.0416)<0.00005
print(f'POOLED64 d64_top5_pooled870_share={pooled_damp(_r64b[:5],0.005)/tot_damp[0.005]:.2%} '
      f'd64_top5_seed_occ={sum(len(seed_of[key(tr)]) for tr in _r64b[:5])}/870 '
      f'S20_top5_pooled870_share={pooled_damp(top5,0.005)/tot_damp[0.005]:.2%} '
      f'ranks19_22_pooled870_share={pooled_damp(_r64b[18:22],0.005)/tot_damp[0.005]:.2%} '
      f'ranks19_22_seed_occ={sum(len(seed_of[key(tr)]) for tr in _r64b[18:22])}/870 '
      f'd64_top5_idle_share={sum(1-lots(tr["p"]) for tr in _r64b[:5])/sum(1-lots(tr["p"]) for tr in _r64b):.2%} '
      f'd64_top5_count_share={5/64:.2%}',flush=True)
print('VERDICT5589 distinct64_topk_and_S20_mapping19_22_descriptive_only no_filter no_threshold formal_pass=0',flush=True)

# ================= 5594 appended audit: distinct64 rank5/6 hard-boundary composition =================
print('--- 5594 ASSERT REPRODUCE 5589 KEY NUMBERS ---',flush=True)
_a,_b=_r64b[4],_r64b[5]; _da,_db=_d64[4],_d64[5]
assert syms[_a['i']]=='sz002933' and syms[_b['i']]=='sh603628'
assert abs(sum(_d64[:5])/_dist_tot_b-0.3429)<0.00005
assert abs(_da/_db-1.2638)<0.00005
assert len(by[_a['en']])==2 and len(by[_b['en']])==11
assert len(seed_of[key(_a)])==21 and len(seed_of[key(_b)])==1
assert key(_a) not in _s20pos and key(_b) not in _s20pos
assert abs(_da*21/tot_damp[0.005]-0.0685)<0.00005
print(f'ASSERT5589 d64_top5_share={sum(_d64[:5])/_dist_tot_b:.2%} rank5={syms[_a["i"]]} damp={_da:+.6f} '
      f'rank6={syms[_b["i"]]} damp={_db:+.6f} ratio5_over_6={_da/_db:.4f}x '
      f'cand={len(by[_a["en"]])}/{len(by[_b["en"]])} seed_count={len(seed_of[key(_a)])}/{len(seed_of[key(_b)])} OK',flush=True)

def _D(f0,f1,r,cost=0.005):
    rb=(1+r)*(1-SL)/(1+SL)-1
    return float(np.log((1+f1*(rb-cost))/(1+f0*(r-cost)))-np.log((1+rb-cost)/(1+r-cost)))
for _tr in (_a,_b):
    assert abs(_D(lots(_tr['p']),lots(_tr['p']*(1+SL)),_tr['r'])-damp_log(_tr,0.005)[0])<1e-12

print('--- 5594 PER-TRADE rank5 vs rank6: signal/entry/exit/f/r/damping (@0.5%) ---',flush=True)
for _rk,_tr in [(5,_a),(6,_b)]:
    _p=_tr['p']; _f0=lots(_p); _f1=lots(_p*(1+SL)); _rb=(1+_tr['r'])*(1-SL)/(1+SL)-1
    _A,_B=fac(_tr,0.005); _Af,_Bf=fac(_tr,0.005,full=True); _Bmid=1+_f0*(_rb-0.005)
    _fstep=float(np.log(_B/_Bmid)); _wedge=float(np.log(_Bmid/_A)-np.log(_Bf/_Af)); _d=damp_log(_tr,0.005)[0]
    _ino,_iim,_dd=decomp(_tr)
    _code6=syms[_tr['i']][-6:]
    _sig=[sd for c,sd in keep if c==_code6 and bisect.bisect_right(days,sd)==_tr['en']]
    _fin=m[(m.code.str[-6:]==_code6)&(m.pub.isin(_sig))] if _sig else m.iloc[0:0]
    _fin_s=';'.join(f"statDate={x.statDate.date()} pubDate={x.pubDate.date()} epsTTM={x.epsTTM:.6f} eps_prev={x.eps_prev:.6f}"
                    for x in _fin.itertuples()) if len(_fin) else 'NA_unverified'
    print(f'PAIR rank={_rk} code={syms[_tr["i"]]} signal_pubDate={_sig} fin={_fin_s} '
          f'entry_day={days[_tr["en"]]} exit_day={days[_tr["ex"]]} hold_trading_days_incl={_tr["ex"]-_tr["en"]+1} '
          f'prev_close={Cf[_tr["en"]-1,_tr["i"]]:.2f} entry_open={_p:.2f} open_gap_vs_prevclose={_p/Cf[_tr["en"]-1,_tr["i"]]-1:+.4%} '
          f'exit_close={C[_tr["ex"],_tr["i"]]:.2f} shares={shares(_p)} invested={shares(_p)*_p:.2f} cash_idle={CAP-shares(_p)*_p:.2f} '
          f'f0={_f0:.4f} idle0={1-_f0:.4f} shares_impact={shares(_p*(1+SL))} f_impact={_f1:.4f} idle_impact={1-_f1:.4f} df={_f1-_f0:+.4f} '
          f'r={_tr["r"]:+.4%} r_impact={_rb:+.4%} r_minus_cost={_tr["r"]-0.005:+.4%} r_impact_minus_cost={_rb-0.005:+.4%} '
          f'idle_x_excess={(1-_f0)*(_tr["r"]-0.005):+.6f} A={_A:.6f} B={_B:.6f} Afull={_Af:.6f} Bfull={_Bf:.6f} '
          f'damp05={_d:+.6f} share_d64_equal={_d/_dist_tot_b:.2%} cum_d64_through_rank={sum(_d64[:_rk])/_dist_tot_b:.2%} '
          f'f_step={_fstep:+.6f} fstep_share={_fstep/_d:.2%} idle_wedge={_wedge:+.6f} wedge_share={_wedge/_d:.2%} '
          f'idle_drag_noimpact={_ino:+.6f} idle_drag_impact={_iim:+.6f} '
          f'cand_that_day={len(by[_tr["en"]])} single_candidate={len(by[_tr["en"]])==1} src=M44_multi_taken S20_rank=NA '
          f'seed_count={len(seed_of[key(_tr)])}/30 seed_ids={seed_of[key(_tr)]} '
          f'pooled870_contrib={_d*len(seed_of[key(_tr)]):+.6f} share_pooled870={_d*len(seed_of[key(_tr)])/tot_damp[0.005]:.2%} '
          f'pool153_equal_share={_d/damp_sum(ev,0.005):.2%}',flush=True)
print(f'PAIR_DIFF damp_gap={_da-_db:+.6f} gap_pp_d64={(_da-_db)/_dist_tot_b*100:.4f}pp ratio={_da/_db:.4f}x '
      f'ln_ratio={np.log(_da/_db):.6f} rank6_needs_rise={_da/_db-1:.4%} rank5_fall_to_tie={1-_db/_da:.4%} '
      f'f0_diff={lots(_a["p"])-lots(_b["p"]):+.4f} idle0_diff={(1-lots(_a["p"]))-(1-lots(_b["p"])):+.4f} '
      f'idle0_ratio={(1-lots(_a["p"])) / (1-lots(_b["p"])):.4f}x r_diff_pp={(_a["r"]-_b["r"])*100:+.4f}pp '
      f'excess_ratio={(_a["r"]-0.005)/(_b["r"]-0.005):.4f}x idle_x_excess_ratio={((1-lots(_a["p"]))*(_a["r"]-0.005))/((1-lots(_b["p"]))*(_b["r"]-0.005)):.4f}x '
      f'seed_count_ratio={21/1:.4f}x pooled_contrib_ratio={(_da*21)/(_db*1):.4f}x ln_pooled_ratio={np.log((_da*21)/_db):.6f}',flush=True)

print('--- 5594 LOG MULTIPLICATIVE DECOMPOSITION f-block vs return (Shapley, exact) ---',flush=True)
# D(f0,f1,r); f-block=(f0,f1) jointly (lot quantisation), return block=r. Shapley over 2 blocks on ln D.
_fa=(lots(_a['p']),lots(_a['p']*(1+SL))); _fb=(lots(_b['p']),lots(_b['p']*(1+SL)))
_Daa=_D(_fa[0],_fa[1],_a['r']); _Dbb=_D(_fb[0],_fb[1],_b['r'])
_Dab=_D(_fa[0],_fa[1],_b['r']); _Dba=_D(_fb[0],_fb[1],_a['r'])  # f of first, r of second
_phi_f=0.5*((np.log(_Daa)-np.log(_Dba))+(np.log(_Dab)-np.log(_Dbb)))
_phi_r=0.5*((np.log(_Daa)-np.log(_Dab))+(np.log(_Dba)-np.log(_Dbb)))
_lnr=float(np.log(_da/_db))
assert abs(_phi_f+_phi_r-_lnr)<1e-12 and abs(np.exp(_phi_f)*np.exp(_phi_r)-_da/_db)<1e-12
print(f'COUNTERFACTUAL D(f5,r5)={_Daa:+.6f} D(f6,r5)={_Dba:+.6f} D(f5,r6)={_Dab:+.6f} D(f6,r6)={_Dbb:+.6f} '
      f'f5=({_fa[0]:.4f},{_fa[1]:.4f}) f6=({_fb[0]:.4f},{_fb[1]:.4f}) r5={_a["r"]:+.4%} r6={_b["r"]:+.4%}',flush=True)
print(f'SEQ f_first: f_factor_at_r6={_Dab/_Dbb:.4f}x then r_factor_at_f5={_Daa/_Dab:.4f}x product={_Dab/_Dbb*_Daa/_Dab:.4f}x | '
      f'r_first: r_factor_at_f6={_Dba/_Dbb:.4f}x then f_factor_at_r5={_Daa/_Dba:.4f}x product={_Dba/_Dbb*_Daa/_Dba:.4f}x',flush=True)
print(f'SHAPLEY2 equal_weight ln_ratio={_lnr:.6f} phi_f={_phi_f:+.6f} f_factor={np.exp(_phi_f):.4f}x phi_f_share_of_ln={_phi_f/_lnr:.2%} '
      f'phi_r={_phi_r:+.6f} r_factor={np.exp(_phi_r):.4f}x phi_r_share_of_ln={_phi_r/_lnr:.2%} '
      f'phi_freq=0.000000 freq_factor=1.0000x freq_share=0.00% product_check={np.exp(_phi_f)*np.exp(_phi_r)*1.0:.4f}x',flush=True)
_lnpool=float(np.log((_da*21)/_db)); _phi_freq=float(np.log(21/1))
assert abs(_phi_f+_phi_r+_phi_freq-_lnpool)<1e-12
print(f'SHAPLEY2 pooled870 ln_pooled_ratio={_lnpool:.6f} phi_f={_phi_f:+.6f} share={_phi_f/_lnpool:.2%} f_factor={np.exp(_phi_f):.4f}x '
      f'phi_r={_phi_r:+.6f} share={_phi_r/_lnpool:.2%} r_factor={np.exp(_phi_r):.4f}x '
      f'phi_freq={_phi_freq:+.6f} share={_phi_freq/_lnpool:.2%} freq_factor=21.0000x '
      f'product_check={np.exp(_phi_f)*np.exp(_phi_r)*21:.4f}x pooled_ratio={(_da*21)/_db:.4f}x',flush=True)
# 3-factor Shapley sub-split: f0 level / f1 impact-step / r (all 6 orders, exact on ln D)
import itertools as _it
# parametrise f as (f0 level, df=f1-f0 impact step): swapping f0/f1 separately can make D<0 (log undefined)
_vals5={'f0':_fa[0],'df':_fa[1]-_fa[0],'r':_a['r']}; _vals6={'f0':_fb[0],'df':_fb[1]-_fb[0],'r':_b['r']}
_phi3={k:0.0 for k in _vals5}
for _perm in _it.permutations(_vals5):
    _cur=dict(_vals6); _prev=np.log(_D(_cur['f0'],_cur['f0']+_cur['df'],_cur['r']))
    for _k in _perm:
        _cur[_k]=_vals5[_k]; _now=np.log(_D(_cur['f0'],_cur['f0']+_cur['df'],_cur['r']))
        _phi3[_k]+=_now-_prev; _prev=_now
for _k in _phi3: _phi3[_k]/=6
assert abs(sum(_phi3.values())-_lnr)<1e-12
print(f'SHAPLEY3 equal_weight phi_f0={_phi3["f0"]:+.6f} f0_factor={np.exp(_phi3["f0"]):.4f}x share={_phi3["f0"]/_lnr:.2%} '
      f'phi_df={_phi3["df"]:+.6f} df_factor={np.exp(_phi3["df"]):.4f}x share={_phi3["df"]/_lnr:.2%} '
      f'phi_r={_phi3["r"]:+.6f} r_factor={np.exp(_phi3["r"]):.4f}x share={_phi3["r"]/_lnr:.2%} '
      f'phi_f0_plus_df={_phi3["f0"]+_phi3["df"]:+.6f} vs phi_f_block={_phi_f:+.6f} '
      f'product_check={np.exp(sum(_phi3.values())):.4f}x',flush=True)
# additive f-step/wedge contrast (5589 split) for the pair
for _rk,_tr in [(5,_a),(6,_b)]:
    _f0=lots(_tr['p']); _rb=(1+_tr['r'])*(1-SL)/(1+SL)-1
    _A,_B=fac(_tr,0.005); _Af,_Bf=fac(_tr,0.005,full=True); _Bmid=1+_f0*(_rb-0.005)
    print(f'ADDITIVE rank={_rk} code={syms[_tr["i"]]} f_step={np.log(_B/_Bmid):+.6f} wedge={np.log(_Bmid/_A)-np.log(_Bf/_Af):+.6f} '
          f'damp={damp_log(_tr,0.005)[0]:+.6f}',flush=True)

_wd5=float(np.log((1+_fa[0]*(((1+_a['r'])*(1-SL)/(1+SL)-1)-0.005))/(1+_fa[0]*(_a['r']-0.005)))-np.log((1+((1+_a['r'])*(1-SL)/(1+SL)-1)-0.005)/(1+_a['r']-0.005)))
_wd6=float(np.log((1+_fb[0]*(((1+_b['r'])*(1-SL)/(1+SL)-1)-0.005))/(1+_fb[0]*(_b['r']-0.005)))-np.log((1+((1+_b['r'])*(1-SL)/(1+SL)-1)-0.005)/(1+_b['r']-0.005)))
_fs5,_fs6=_da-_wd5,_db-_wd6
print(f'GAPDECOMP additive damp_gap={_da-_db:+.6f} wedge_gap={_wd5-_wd6:+.6f} wedge_gap_share_of_gap={(_wd5-_wd6)/(_da-_db):.2%} wedge_ratio={_wd5/_wd6:.4f}x '
      f'fstep_gap={_fs5-_fs6:+.6f} fstep_gap_share={(_fs5-_fs6)/(_da-_db):.2%} fstep_ratio={_fs5/_fs6:.4f}x',flush=True)
print('--- 5594 CANDIDATE POOL on entry day (all candidates, taken or not) ---',flush=True)
for _rk,_tr in [(5,_a),(6,_b)]:
    _pool=by[_tr['en']]; _day_picks=sum(len(seed_of.get(key(x),[])) for x in _pool)
    print(f'POOL rank={_rk} code={syms[_tr["i"]]} entry_day={days[_tr["en"]]} cand_n={len(_pool)} single={len(_pool)==1} '
          f'seeds_picking_this_day={_day_picks}/30 seeds_blocked_or_other={30-_day_picks} '
          f'uniform_expected_share_if_reached={1/len(_pool):.2%} observed_share_of_day_picks={len(seed_of[key(_tr)])/_day_picks if _day_picks else float("nan"):.2%} '
          f'observed_seed_rate={len(seed_of[key(_tr)])/30:.2%}',flush=True)
    for _x in sorted(_pool,key=lambda z:-damp_log(z,0.005)[0]):
        print(f'  POOLMATE entry_day={days[_x["en"]]} code={syms[_x["i"]]} p={_x["p"]:.2f} shares={shares(_x["p"])} '
              f'f0={lots(_x["p"]):.4f} r={_x["r"]:+.4%} damp05={damp_log(_x,0.005)[0]:+.6f} taken={key(_x) in seed_of} '
              f'seed_count={len(seed_of.get(key(_x),[]))} d64_rank={_pos64b.get(key(_x),"NA_untaken")} '
              f'S20_rank={_s20pos.get(key(_x),"NA")}',flush=True)

print('--- 5594 RELATION to distinct64 top5 / S20 mapping / pooled ranking ---',flush=True)
_poolrank=sorted(ev_taken,key=lambda tr:-damp_log(tr,0.005)[0]*len(seed_of[key(tr)]))
_ppos={key(tr):k for k,tr in enumerate(_poolrank,1)}
for _rk,_tr in [(5,_a),(6,_b)]:
    print(f'REL rank_d64={_rk} code={syms[_tr["i"]]} in_d64_top5={_rk<=5} in_S20=False S20_rank=NA src=M44 '
          f'pooled870_rank_among_d64={_ppos[key(_tr)]} pooled_share={damp_log(_tr,0.005)[0]*len(seed_of[key(_tr)])/tot_damp[0.005]:.2%} '
          f'equal_share={damp_log(_tr,0.005)[0]/_dist_tot_b:.2%}',flush=True)
print(f'REL top5_codes={[syms[tr["i"]] for tr in _r64b[:5]]} top5_share={sum(_d64[:5])/_dist_tot_b:.2%} '
      f'cum_k4={sum(_d64[:4])/_dist_tot_b:.2%} cum_k5={sum(_d64[:5])/_dist_tot_b:.2%} cum_k6={sum(_d64[:6])/_dist_tot_b:.2%} '
      f'if_rank6_replaced_rank5_top5_share={(sum(_d64[:5])-_da+_db)/_dist_tot_b:.2%} '
      f'replacement_delta_pp={(_db-_da)/_dist_tot_b*100:+.4f}pp '
      f'ratio_rank4_over_5={_d64[3]/_da:.4f}x ratio_rank6_over_7={_db/_d64[6]:.4f}x rank7_code={syms[_r64b[6]["i"]]} '
      f'adjacent_ratio_5_6_sorted_pos={sorted(_rat64).index(_rat64[4])+1}/23 '
      f'S20_ranks_in_d64={[ _pos64b[key(tr)] for tr in ranked]} nearest_S20_above_rank5=rank3:sh600641(S20#1) '
      f'pooled_top5_codes={[syms[tr["i"]] for tr in _poolrank[:5]]} '
      f'pooled_top5_share={pooled_damp(_poolrank[:5],0.005)/tot_damp[0.005]:.2%}',flush=True)
# nearest S20 neighbours in d64 order around ranks5/6
for _k in range(1,13):
    _tr=_r64b[_k-1]
    print(f'NEIGH d64_rank={_k:02d} code={syms[_tr["i"]]} S20_rank={_s20pos.get(key(_tr),"NA")} cand={len(by[_tr["en"]])} '
          f'seed_count={len(seed_of[key(_tr)])} damp05={_d64[_k-1]:+.6f} share_d64={_d64[_k-1]/_dist_tot_b:.2%} '
          f'pooled_rank={_ppos[key(_tr)]} pooled_share={_d64[_k-1]*len(seed_of[key(_tr)])/tot_damp[0.005]:.2%}',flush=True)

print('--- 5594 COST档 + swap distance in r / lot-step (descriptive) ---',flush=True)
for _c in COSTS:
    _rkc=sorted(ev_taken,key=lambda tr:-damp_log(tr,_c)[0]); _posc={key(tr):k for k,tr in enumerate(_rkc,1)}
    _totc=damp_sum(ev_taken,_c)
    print(f'COSTPAIR cost={_c:.2%} rank5_fixed={syms[_a["i"]]} pos={_posc[key(_a)]} damp={damp_log(_a,_c)[0]:+.6f} share={damp_log(_a,_c)[0]/_totc:.2%} '
          f'rank6_fixed={syms[_b["i"]]} pos={_posc[key(_b)]} damp={damp_log(_b,_c)[0]:+.6f} share={damp_log(_b,_c)[0]/_totc:.2%} '
          f'ratio_fixed={damp_log(_a,_c)[0]/damp_log(_b,_c)[0]:.4f}x reranked5={syms[_rkc[4]["i"]]} reranked6={syms[_rkc[5]["i"]]}',flush=True)
def _solve_r(f0,f1,target):
    lo,hi=-0.90,5.0
    for _ in range(200):
        mid=(lo+hi)/2
        if _D(f0,f1,mid)<target: lo=mid
        else: hi=mid
    return (lo+hi)/2
_r6_tie=_solve_r(_fb[0],_fb[1],_da); _r5_tie=_solve_r(_fa[0],_fa[1],_db)
print(f'RTIE rank6_r_to_tie_at_f6={_r6_tie:+.4%} vs actual_r6={_b["r"]:+.4%} delta_pp={(_r6_tie-_b["r"])*100:+.4f}pp check_D={_D(_fb[0],_fb[1],_r6_tie):+.6f} '
      f'rank5_r_to_fall_to_rank6_at_f5={_r5_tie:+.4%} vs actual_r5={_a["r"]:+.4%} delta_pp={(_r5_tie-_a["r"])*100:+.4f}pp check_D={_D(_fa[0],_fa[1],_r5_tie):+.6f}',flush=True)
for _rk,_tr in [(5,_a),(6,_b)]:
    _p=_tr['p']; _sh=shares(_p)
    for _dsh in (-100,100):
        _f0n=(_sh+_dsh)*_p/CAP; _f1n=(_sh+_dsh)*_p*(1+SL)/CAP
        print(f'LOTSTEP rank={_rk} code={syms[_tr["i"]]} shares {_sh}->{_sh+_dsh} f0 {_f0n:.4f} f_impact_forced {_f1n:.4f} '
              f'damp_forced={_D(_f0n,_f1n,_tr["r"]):+.6f} vs actual={damp_log(_tr,0.005)[0]:+.6f} feasible_under_cap={(_sh+_dsh)*_p<=CAP}',flush=True)
    print(f'LOTBOUND rank={_rk} code={syms[_tr["i"]]} p={_p:.2f} shares={_sh} '
          f'max_p_for_plus100lot={CAP/(_sh+100):.4f} dist={CAP/(_sh+100)/_p-1:+.4%} '
          f'min_p_to_keep_shares={CAP/(_sh+100):.4f} note_same_boundary_formula '
          f'p_at_which_shares_drop={CAP/_sh:.4f} dist_to_drop={CAP/_sh/_p-1:+.4%}',flush=True)
print('VERDICT5594 rank5_6_hard_boundary_composition_descriptive_only no_filter no_threshold formal_pass=0',flush=True)

print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0'); print('DONE 5594')
