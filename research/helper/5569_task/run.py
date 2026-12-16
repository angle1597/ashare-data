#!/usr/bin/env python3
"""5564 548低f高价distinct3笔阻尼构成审计(续5559):f<0.80占合并笔4.37%
贡献20.60%阻尼的逐笔/种子构成,只审计不改冻结,formal_pass=0。
口径逐字沿5559/5554/5531:548冻结篮子(153可买事件,单仓位空仓日均匀抽1,
持5日,30种子0..29,每种子29笔,合并870种子-笔);双边冲击入场价*1.003/
离场价*0.997,r'=(1+r)*0.997/1.003-1;成本档每笔往返扣减,
因子=1+f*(r'-cost),f按冲击后入场价100股取整(1万本金),无冲击f0按原入场价取整。
逐笔对数阻尼(@成本档)=log(B/A)-log(Bfull/Afull),A/B=无冲击/双边实际因子,
Afull/Bfull=f=1满仓反事实同交易集。5559锚:@0.5% f<0.80合并38笔(4.37%),
distinct仅3笔,阻尼占比20.60%。本项拆这3笔各自:代码/日期/价格/股数/闲置/r/
被抽种子数/逐笔阻尼及占比(三成本档),以及种子层:每种子含低f笔数分布、
含/不含低f种子的阻尼差、低f笔占该种子阻尼份额;并列事件池153笔中f<0.80
的抽中/未抽中构成,防把种子重复加权读成逐笔证据。不立过滤、不扫阈值。"""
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

# ---- 1. why unique: funnel on the target entry day ----
inc_day=np.where(inc[ten])[0]; sig_day=np.where(sig[ten])[0]
lc_day=np.where(sig[ten]&lowcold[ten])[0]
print(f'FUNNEL day={days[ten]} inc_signal_raw={len(inc_day)} sig_in_window={len(sig_day)} '
      f'after_lowcold={len(lc_day)} buyable={len(by[ten])}',flush=True)
for i in inc_day:
    print(f'  INC code={syms[i]} lowcold={bool(lowcold[ten,i])} pos60_prev={pos60[ten-1,i]:.4f} '
          f'ret20_prev={Cf[ten-1,i]/Cf[ten-21,i]-1:+.4%} open={O[ten,i]:.2f} prev_close={Cf[ten-1,i]:.2f} '
          f'isST={bool(isST[ten,i])}',flush=True)
# sequential buyable filters (build_events order) on lowcold survivors that day
ex_tgt=ten+4; ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32))
stage=list(lc_day)
for name,cond in [('no_open',lambda i: np.isfinite(O[ten,i]) and O[ten,i]>0),
                  ('not_st',lambda i: not isST[ten,i]),
                  ('prev_close>=3',lambda i: Cf[ten-1,i]>=3),
                  ('not_sealed',lambda i: O[ten,i]<1.095*Cf[ten-1,i]),
                  ('lot>0',lambda i: shares(O[ten,i])>0),
                  ('exit_ok',lambda i: bool(ok[i]))]:
    dropped=[i for i in stage if not cond(i)]; stage=[i for i in stage if cond(i)]
    print(f'  FILTER {name} remaining={len(stage)} dropped={[syms[i] for i in dropped]}',flush=True)
assert [syms[i] for i in stage]==['sh600641']
# disclosure behind the signal (fin rows for 600641, eps turn rows)
fin_t=fin[(fin.code.str[-6:]=='600641')&(fin.statDate>='2025-12-31')].sort_values('statDate')
for _,row in fin_t.iterrows():
    print(f'  FIN600641 statDate={row.statDate.date()} pubDate={row.pubDate.date()} '
          f'epsTTM={row.epsTTM:.4f} eps_prev={row.eps_prev:.4f}' if np.isfinite(row.eps_prev) else
          f'  FIN600641 statDate={row.statDate.date()} pubDate={row.pubDate.date()} epsTTM={row.epsTTM:.4f} eps_prev=nan',flush=True)
print(f'  KEEP600641 signal_dates={[sd for c,sd in keep if c=="600641"]}',flush=True)
# neighbouring buyable days / isolation
bdays=sorted(by); pos=bdays.index(ten)
for lab,tt in [('prev',bdays[pos-1] if pos>0 else None),('target',ten),
               ('next',bdays[pos+1] if pos+1<len(bdays) else None)]:
    if tt is not None:
        print(f'NEIGHBOUR {lab} day={days[tt]} candidates={len(by[tt])} '
              f'codes={[syms[x["i"]] for x in by[tt]]} trading_day_gap_from_target={tt-ten:+d}',flush=True)

# ---- 2. candidate-pool composition: 69 days, singleton days ----
cand_dist=Counter(len(by[t]) for t in bdays)
print(f'CANDDIST days={len(bdays)} events={len(ev)} dist_candidates_per_day={dict(sorted(cand_dist.items()))} '
      f'mean={np.mean([len(by[t]) for t in bdays]):.4f} median={np.median([len(by[t]) for t in bdays]):.1f} '
      f'max={max(len(by[t]) for t in bdays)}',flush=True)
single_days=[t for t in bdays if len(by[t])==1]
single_ev=[by[t][0] for t in single_days]
single_taken=[tr for tr in single_ev if key(tr) in taken_keys]
single_pooled_n=sum(len(seed_of[key(tr)]) for tr in single_taken)
print(f'SINGLETON days={len(single_days)} share_days={len(single_days)/len(bdays):.2%} '
      f'distinct_events={len(single_ev)} share_events153={len(single_ev)/153:.2%} '
      f'taken_distinct={len(single_taken)} pooled_occ={single_pooled_n} share_pooled870={single_pooled_n/870:.2%} '
      f'repeats_per_singleton_taken={[len(seed_of[key(tr)]) for tr in single_taken]}',flush=True)
for c in COSTS:
    sd_damp=sum(damp_log(tr,c)[0]*len(seed_of[key(tr)]) for tr in single_taken)
    print(f'SINGLETON_DAMP cost={c:.2%} pooled_damping_share={sd_damp/tot_damp[c]:.2%} '
          f'distinct_equal_damping_share={sum(damp_log(tr,c)[0] for tr in single_taken)/sum(damp_log(tr,c)[0] for tr in ev_taken):.2%} '
          f'lowf_among_singleton_distinct={sum(1 for tr in single_ev if lots(tr["p"])<0.80)}',flush=True)
rep_dist=Counter(len(seed_of[key(tr)]) for tr in ev_taken)
print(f'REPEATDIST distinct_taken64 repeats_dist={dict(sorted(rep_dist.items()))} '
      f'mean_repeats={np.mean([len(seed_of[key(tr)]) for tr in ev_taken]):.4f} '
      f'median_repeats={np.median([len(seed_of[key(tr)]) for tr in ev_taken]):.1f} '
      f'distinct_with_30_repeats={sum(1 for tr in ev_taken if len(seed_of[key(tr)])==30)}',flush=True)
for lab,sel in [('singleton_day',[tr for tr in ev_taken if len(by[tr['en']])==1]),
                ('multi_day',[tr for tr in ev_taken if len(by[tr['en']])>1])]:
    if sel:
        print(f'REPEAT_BY_POOL {lab} distinct={len(sel)} mean_repeats={np.mean([len(seed_of[key(tr)]) for tr in sel]):.4f} '
              f'pooled_occ={sum(len(seed_of[key(tr)]) for tr in sel)} '
              f'share_pooled={sum(len(seed_of[key(tr)]) for tr in sel)/870:.2%} '
              f'mean_candidates_that_day={np.mean([len(by[tr["en"]]) for tr in sel]):.4f}',flush=True)

# ---- 3. seed composition on target day (+ low-f comparison days) ----
def eligible_seeds(t):
    out=[]
    for sd,trades in enumerate(runs):
        prev=[tr for tr in trades if tr['en']<t]
        if not prev or prev[-1]['ex']<t: out.append(sd)
    return out
for tr in low_taken:
    t=tr['en']; elig=eligible_seeds(t)
    picks=Counter()
    for sd in elig:
        same=[x for x in runs[sd] if x['en']==t]
        picks[syms[same[0]['i']] if same else 'NONE']+=1
    print(f'DAYSEEDS code={syms[tr["i"]]} day={days[t]} candidates={len(by[t])} eligible_seeds={len(elig)}/30 '
          f'busy_seeds={30-len(elig)} picks_among_eligible={dict(picks)} '
          f'this_code_seed_count={len(seed_of[key(tr)])} naive_expected_if_all_eligible={30/len(by[t]):.2f} '
          f'expected_given_eligible={len(elig)/len(by[t]):.2f}',flush=True)
ranks=[]; gaps=[]; prev_exs=[]
for sd,trades in enumerate(runs):
    idx=[j for j,tr in enumerate(trades) if key(tr)==key(tgt)]
    assert len(idx)==1; j=idx[0]; ranks.append(j+1)
    prev=trades[j-1] if j>0 else None; nxt=trades[j+1] if j+1<len(trades) else None
    gap=ten-prev['ex'] if prev else None; gaps.append(gap); prev_exs.append(days[prev['ex']] if prev else 'none')
    print(f'SEEDTARGET seed={sd} rank_in_29={j+1} prev_code={syms[prev["i"]] if prev else "none"} '
          f'prev_en={days[prev["en"]] if prev else "none"} prev_ex={days[prev["ex"]] if prev else "none"} '
          f'free_gap_trading_days={gap} next_code={syms[nxt["i"]] if nxt else "none"} '
          f'next_en={days[nxt["en"]] if nxt else "none"}',flush=True)
print(f'SEEDTARGET_SUMMARY rank_dist={dict(sorted(Counter(ranks).items()))} '
      f'free_gap_dist={dict(sorted(Counter(gaps).items()))} prev_ex_dist={dict(sorted(Counter(prev_exs).items()))} '
      f'all_30_free={len(eligible_seeds(ten))==30}',flush=True)

# ---- 4. distinct equal-weight vs pooled repeat-weighting ----
def damp_sum(trades,c): return sum(damp_log(tr,c)[0] for tr in trades)
for c in COSTS:
    for lab,universe in [('pooled870',pooled),('distinct_taken64',ev_taken),('eventpool153',ev)]:
        low=[tr for tr in universe if lots(tr['p'])<0.80]
        sh=[tr for tr in universe if syms[tr['i']]=='sh600641' and tr['en']==ten]
        td=damp_sum(universe,c); ld=damp_sum(low,c); shd=damp_sum(sh,c)
        print(f'EQUALWEIGHT cost={c:.2%} universe={lab} n={len(universe)} low_n={len(low)} '
              f'low_n_share={len(low)/len(universe):.2%} total_damping={td:+.6f} mean_damping_per_unit={td/len(universe):+.6f} '
              f'low_damping={ld:+.6f} low_damping_share={ld/td:.2%} low_mean_damping={ld/len(low):+.6f} '
              f'sh600641_n={len(sh)} sh_n_share={len(sh)/len(universe):.2%} sh_damping={shd:+.6f} '
              f'sh_share_total={shd/td:.2%} sh_share_within_low={shd/ld:.2%} '
              f'sh_damping_vs_mean_unit={(shd/len(sh))/(td/len(universe)):.4f}x',flush=True)
# within-low-3: count weight vs damping weight, distinct vs pooled
for c in COSTS:
    ld_distinct=damp_sum(low_taken,c)
    for tr in low_taken:
        d1=damp_log(tr,c)[0]; nrep=len(seed_of[key(tr)])
        print(f'WITHIN_LOW3 cost={c:.2%} code={syms[tr["i"]]} repeats={nrep} '
              f'count_share_distinct={1/3:.2%} count_share_pooled={nrep/38:.2%} '
              f'damping_share_distinct_equal={d1/ld_distinct:.2%} '
              f'damping_share_pooled={d1*nrep/low_damp[c]:.2%} damp_per_occurrence={d1:+.6f}',flush=True)
# amplification factors @0.5%: pooled share / distinct share
for lab,universe in [('distinct_taken64',ev_taken),('eventpool153',ev)]:
    low=[tr for tr in universe if lots(tr['p'])<0.80]
    sh=[tr for tr in universe if syms[tr['i']]=='sh600641' and tr['en']==ten]
    print(f'AMPLIFY vs_{lab} low_damping_share_pooled_over_distinct='
          f'{(low_damp[0.005]/tot_damp[0.005])/(damp_sum(low,0.005)/damp_sum(universe,0.005)):.4f}x '
          f'sh_share_total_pooled_over_distinct='
          f'{(sh_contrib05/tot_damp[0.005])/(damp_sum(sh,0.005)/damp_sum(universe,0.005)):.4f}x '
          f'sh_share_within_low_pooled_over_distinct='
          f'{(sh_contrib05/low_damp[0.005])/(damp_sum(sh,0.005)/damp_sum(low,0.005)):.4f}x',flush=True)

# ---- 5. seed synchronisation: eligible-seed count per buyable day ----
elig_dist=Counter(len(eligible_seeds(t)) for t in bdays)
taken_days=sorted(set(tr['en'] for tr in ev_taken))
print(f'DAYELIG eligible_dist_over_69days={dict(sorted(elig_dist.items()))} taken_entry_days={len(taken_days)} '
      f'singleton_taken_days={sum(1 for t in taken_days if len(by[t])==1)} '
      f'multi_taken_days={sum(1 for t in taken_days if len(by[t])>1)} '
      f'distinct_from_multi_taken_days={sum(1 for tr in ev_taken if len(by[tr["en"]])>1)}',flush=True)
for t in bdays:
    el=len(eligible_seeds(t))
    if len(by[t])==1 or el not in (0,30):
        tr=by[t][0]
        print(f'  DAYELIG_ROW day={days[t]} candidates={len(by[t])} eligible={el} '
              f'code={syms[tr["i"]]} f0={lots(tr["p"]):.4f} repeats={len(seed_of.get(key(tr),[]))}',flush=True)
print(f'LOW_SINGLETON codes={[(syms[tr["i"]],days[tr["en"]],len(seed_of.get(key(tr),[]))) for tr in single_ev if lots(tr["p"])<0.80]}',flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0'); print('DONE 5569')
