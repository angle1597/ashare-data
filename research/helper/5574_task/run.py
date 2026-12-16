#!/usr/bin/env python3
"""5574 548单候选distinct20笔构成审计(续5569):20笔单候选distinct各计30次
占合并600/870=68.97%的逐笔/f构成与等权对照,只审计不改冻结,formal_pass=0。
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

# ---- 5574: singleton distinct 20 composition ----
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

# 1. per-trade rows (20), sorted by entry date
print('--- PER-TRADE S20 (entry-date order) ---',flush=True)
for j,tr in enumerate(S20,1):
    p=tr['p']; f0=lots(p); f1=lots(p*(1+SL)); sh=shares(p)
    d05=damp_log(tr,0.005)[0]
    print(f'S20 #{j:02d} code={syms[tr["i"]]} en={days[tr["en"]]} ex={days[tr["ex"]]} '
          f'p={p:.2f} shares={sh} f0={f0:.4f} f_impact={f1:.4f} idle0={1-f0:.4f} '
          f'r={tr["r"]:+.4%} damp05_per_occ={d05:+.6f} '
          f'damp05_pooled_x30={d05*30:+.6f} share_pooled_total={d05*30/tot_damp[0.005]:.2%} '
          f'share_within_S20_pooled={d05*30/pooled_damp(S20,0.005):.2%} '
          f'share_distinct64_total={d05/damp_sum(ev_taken,0.005):.2%} '
          f'share_within_S20_distinct={d05/damp_sum(S20,0.005):.2%}',flush=True)

# 2. f composition: S20 vs M44 vs S22 vs pools
print('--- F COMPOSITION ---',flush=True)
for lab,grp in [('S20_taken_singleton',S20),('S22_untaken_singleton',S22),
                ('S42_all_singleton',single_ev),('M44_taken_multi',M44),
                ('M111_pool_multi',Mpool),('distinct64',ev_taken),('pool153',ev)]:
    f0s=[lots(tr['p']) for tr in grp]; f1s=[lots(tr['p']*(1+SL)) for tr in grp]
    ps=[tr['p'] for tr in grp]
    bins={'f0<0.80':sum(1 for x in f0s if x<0.80),'0.80<=f0<0.90':sum(1 for x in f0s if 0.80<=x<0.90),
          '0.90<=f0<0.95':sum(1 for x in f0s if 0.90<=x<0.95),'f0>=0.95':sum(1 for x in f0s if x>=0.95)}
    print(f'F {lab} f0[{stats(f0s)}] f_impact_mean={np.mean(f1s):.4f} '
          f'price_mean={np.mean(ps):.2f} price_median={np.median(ps):.2f} '
          f'price_max={max(ps):.2f} bins={bins} lowf_share={bins["f0<0.80"]/len(grp):.2%}',flush=True)
# pooled-weighted f (merged 870) split singleton vs multi
for lab,grp in [('S20_pooled600',S20),('M44_pooled270',M44)]:
    w=np.array([len(seed_of[key(tr)]) for tr in grp],float)
    f0s=np.array([lots(tr['p']) for tr in grp])
    print(f'F_POOLED {lab} occ={int(w.sum())} f0_weighted_mean={np.average(f0s,weights=w):.4f} '
          f'lowf_occ={int(w[f0s<0.80].sum())} lowf_occ_share={w[f0s<0.80].sum()/w.sum():.2%}',flush=True)
print(f'F_POOLED all870 f0_mean={f0_pool.mean():.4f} (anchor 0.9453)',flush=True)
# which S20 are low-f / lowest f0
for tr in sorted(S20,key=lambda tr:lots(tr['p']))[:5]:
    print(f'F_LOWEST5_S20 code={syms[tr["i"]]} en={days[tr["en"]]} p={tr["p"]:.2f} '
          f'f0={lots(tr["p"]):.4f} r={tr["r"]:+.4%}',flush=True)

# 3. r / damping composition + concentration within S20
print('--- R / DAMPING / CONCENTRATION ---',flush=True)
for lab,grp in [('S20',S20),('S22',S22),('M44',M44),('distinct64',ev_taken),('pool153',ev)]:
    rs=[tr['r'] for tr in grp]; ds=[damp_log(tr,0.005)[0] for tr in grp]
    print(f'R {lab} r_mean={np.mean(rs):+.4%} r_median={np.median(rs):+.4%} '
          f'r_min={min(rs):+.4%} r_max={max(rs):+.4%} win_share={np.mean([x>0 for x in rs]):.2%} '
          f'damp05_mean={np.mean(ds):+.6f} damp05_median={np.median(ds):+.6f} '
          f'damp05_min={min(ds):+.6f} damp05_max={max(ds):+.6f} '
          f'neg_damp_n={sum(1 for x in ds if x<0)}',flush=True)
# pooled-weighted r
for lab,grp in [('S20_x30',S20),('M44_x_repeats',M44)]:
    w=np.array([len(seed_of[key(tr)]) for tr in grp],float); rs=np.array([tr['r'] for tr in grp])
    print(f'R_POOLED {lab} occ={int(w.sum())} r_weighted_mean={np.average(rs,weights=w):+.4%} '
          f'win_occ_share={w[rs>0].sum()/w.sum():.2%}',flush=True)
d_sorted=sorted(S20,key=lambda tr:-damp_log(tr,0.005)[0])
tot20=damp_sum(S20,0.005)
for k in (1,3,5,10,20):
    top=d_sorted[:k]
    print(f'CONC_S20 top{k} damp_share_within_S20={damp_sum(top,0.005)/tot20:.2%} '
          f'codes={[(syms[tr["i"]],days[tr["en"]]) for tr in top]}',flush=True)
bot=d_sorted[-3:]
print(f'CONC_S20 bottom3 damp_share_within_S20={damp_sum(bot,0.005)/tot20:.2%} '
      f'codes={[(syms[tr["i"]],days[tr["en"]],round(damp_log(tr,0.005)[0],6)) for tr in bot]}',flush=True)
# year composition
for lab,grp in [('S20',S20),('S22',S22),('M44',M44)]:
    yc=Counter(days[tr['en']][:4] for tr in grp)
    yd={y:round(damp_sum([tr for tr in grp if days[tr['en']][:4]==y],0.005),6) for y in sorted(yc)}
    print(f'YEAR {lab} counts={dict(sorted(yc.items()))} damp05_by_year={yd}',flush=True)

# 4. equal-weight three denominators, singleton group (3 costs)
print('--- EQUAL-WEIGHT: SINGLETON GROUP, 3 DENOMINATORS x 3 COSTS ---',flush=True)
for c in COSTS:
    rows=[('pooled870_x30',600,870,pooled_damp(S20,c),tot_damp[c]),
          ('distinct_taken64',20,64,damp_sum(S20,c),damp_sum(ev_taken,c)),
          ('eventpool153_S42',42,153,damp_sum(single_ev,c),damp_sum(ev,c)),
          ('eventpool153_S20only',20,153,damp_sum(S20,c),damp_sum(ev,c))]
    for lab,n,den,grp_d,tot_d in rows:
        print(f'EQ cost={c:.2%} denom={lab} n={n}/{den} n_share={n/den:.2%} '
              f'group_damping={grp_d:+.6f} total_damping={tot_d:+.6f} '
              f'damping_share={grp_d/tot_d:.2%} mean_damp_per_unit_group={grp_d/n:+.6f} '
              f'mean_damp_per_unit_total={tot_d/den:+.6f}',flush=True)
    # multi counterpart for symmetry
    print(f'EQ_MULTI cost={c:.2%} pooled270/870 n_share={270/870:.2%} '
          f'damping_share={pooled_damp(M44,c)/tot_damp[c]:.2%} '
          f'distinct44/64 n_share={44/64:.2%} damping_share={damp_sum(M44,c)/damp_sum(ev_taken,c):.2%} '
          f'pool111/153 n_share={111/153:.2%} damping_share={damp_sum(Mpool,c)/damp_sum(ev,c):.2%}',flush=True)
# amplification pooled vs distinct (count and damping) @0.5%
print(f'AMPLIFY_S20 count_share_pooled_over_distinct={(600/870)/(20/64):.4f}x '
      f'damping_share_pooled_over_distinct={(pooled_damp(S20,0.005)/tot_damp[0.005])/(damp_sum(S20,0.005)/damp_sum(ev_taken,0.005)):.4f}x '
      f'count_share_pooled_over_poolS42={(600/870)/(42/153):.4f}x '
      f'damping_share_pooled_over_poolS42={(pooled_damp(S20,0.005)/tot_damp[0.005])/(damp_sum(single_ev,0.005)/damp_sum(ev,0.005)):.4f}x',flush=True)

# 5. seed layer: every seed identical singleton count?
print('--- SEED LAYER ---',flush=True)
per_seed_single=[sum(1 for tr in trades if len(by[tr['en']])==1) for trades in runs]
per_seed_multi=[29-x for x in per_seed_single]
print(f'SEED singleton_per_seed_dist={dict(sorted(Counter(per_seed_single).items()))} '
      f'multi_per_seed_dist={dict(sorted(Counter(per_seed_multi).items()))} '
      f'singleton_share_per_seed={per_seed_single[0]/29:.2%}',flush=True)
# per-seed damping share from singleton trades @0.5% (spread = multi picks only)
shares_seed=[]
for trades in runs:
    sd_tot=sum(damp_log(tr,0.005)[0] for tr in trades)
    sd_s=sum(damp_log(tr,0.005)[0] for tr in trades if len(by[tr['en']])==1)
    shares_seed.append(sd_s/sd_tot if sd_tot!=0 else np.nan)
shares_seed=np.array(shares_seed)
print(f'SEED singleton_damp_share_per_seed05 mean={shares_seed.mean():.2%} '
      f'median={np.median(shares_seed):.2%} min={shares_seed.min():.2%} max={shares_seed.max():.2%} '
      f'note=numerator identical across seeds (same 20), spread from multi-day denominator only',flush=True)
sd_s_const=damp_sum(S20,0.005)
print(f'SEED singleton_damp_numerator_per_seed05={sd_s_const:+.6f} identical_all_30=True',flush=True)

# 6. untaken S22 rows (compact) for all-or-nothing contrast
print('--- S22 UNTAKEN SINGLETON (eligible=0, repeats=0) ---',flush=True)
for tr in S22:
    print(f'S22 code={syms[tr["i"]]} en={days[tr["en"]]} p={tr["p"]:.2f} f0={lots(tr["p"]):.4f} '
          f'r={tr["r"]:+.4%} damp05={damp_log(tr,0.005)[0]:+.6f} repeats=0',flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0'); print('DONE 5574')
