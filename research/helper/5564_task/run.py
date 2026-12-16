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

# ---- distinct low-f trades taken + event-pool context ----
ev=[tr for t in sorted(by) for tr in by[t]]
key=lambda tr:(tr['en'],tr['i'])
seed_of=defaultdict(list)
for sd,trades in enumerate(runs):
    for tr in trades: seed_of[key(tr)].append(sd)
taken_keys=set(seed_of)
ev_taken=[tr for tr in ev if key(tr) in taken_keys]
low_taken=sorted([tr for tr in ev_taken if lots(tr['p'])<0.80],key=lambda tr:(tr['en'],tr['i']))
low_pool=[tr for tr in ev if lots(tr['p'])<0.80]
low_never=[tr for tr in low_pool if key(tr) not in taken_keys]
print(f'DISTINCT taken={len(ev_taken)} lowf_taken_distinct={len(low_taken)} '
      f'eventpool153_lowf={len(low_pool)} lowf_never_taken={len(low_never)} '
      f'lowf_share_eventpool={len(low_pool)/153:.2%} lowf_share_distinct_taken={len(low_taken)/len(ev_taken):.2%}',flush=True)
assert len(low_taken)==3
# same-day candidate count / competition on each low trade's entry day
for rank,tr in enumerate(low_taken,1):
    cand=by[tr['en']]
    print(f'LOWDAY rank={rank} en={days[tr["en"]]} candidates_that_day={len(cand)} '
          f'cand_f0={[round(lots(x["p"]),4) for x in cand]} cand_codes={[syms[x["i"]] for x in cand]}',flush=True)
# never-taken low-f pool detail (context: low-f in pool is not only these 3)
for tr in sorted(low_never,key=lambda x:(x['en'],x['i'])):
    print(f'LOW_NEVER code={syms[tr["i"]]} en={days[tr["en"]]} ex={days[tr["ex"]]} p={tr["p"]:.2f} '
          f'f0={lots(tr["p"]):.4f} shares={shares(tr["p"])} r={tr["r"]:+.4%} yr={tr["yr"]}',flush=True)
if low_pool:
    print(f'LOWPOOL n={len(low_pool)} f0_mean={np.mean([lots(x["p"]) for x in low_pool]):.4f} '
          f'p_median={np.median([x["p"] for x in low_pool]):.2f} r_mean={np.mean([x["r"] for x in low_pool]):+.4%} '
          f'taken_r_mean={np.mean([x["r"] for x in low_taken]):+.4%} '
          f'never_r_mean={np.mean([x["r"] for x in low_never]):+.4%}' if low_never else 'LOWPOOL never=0',flush=True)

# ---- per-distinct-trade decomposition, three cost tiers ----
tot_damp={c:sum(damp_log(tr,c)[0] for tr in pooled) for c in COSTS}
low_damp={c:sum(damp_log(tr,c)[0] for tr in pooled if lots(tr['p'])<0.80) for c in COSTS}
for c in COSTS:
    print(f'COSTTIER cost={c:.2%} total_damping_log_pooled={tot_damp[c]:+.6f} per_seed={tot_damp[c]/30:+.6f} '
          f'lowf_damping_log_pooled={low_damp[c]:+.6f} lowf_share={low_damp[c]/tot_damp[c]:.2%}',flush=True)
for rank,tr in enumerate(low_taken,1):
    sd_list=seed_of[key(tr)]; nrep=len(sd_list)
    f0=lots(tr['p']); f1=lots(tr['p']*(1+SL)); sh=shares(tr['p']); sh1=shares(tr['p']*(1+SL))
    print(f'LOWTRADE rank={rank} code={syms[tr["i"]]} en={days[tr["en"]]} ex={days[tr["ex"]]} yr={tr["yr"]} '
          f'p={tr["p"]:.2f} one_lot_yuan={tr["p"]*100:.1f} shares={sh} shares_impacted={sh1} '
          f'f0={f0:.4f} f1={f1:.4f} idle_yuan={(1-f0)*CAP:.1f} idle_share={1-f0:.2%} '
          f'next_lot_cost_yuan={tr["p"]*100:.1f} idle_minus_next_lot={(1-f0)*CAP-tr["p"]*100:+.1f} '
          f'r={tr["r"]:+.4%} r_impacted={(1+tr["r"])*(1-SL)/(1+SL)-1:+.4%} '
          f'seed_count={nrep} seed_share={nrep/30:.2%} pooled_n={nrep} pooled_share={nrep/870:.2%} '
          f'seeds={sd_list}',flush=True)
    for c in COSTS:
        dl,lg,lgf=damp_log(tr,c)
        print(f'  LOWTRADE_DAMP rank={rank} cost={c:.2%} damp_log_per_occurrence={dl:+.6f} '
              f'logdrag={lg:+.6f} full_logdrag={lgf:+.6f} pooled_contrib={dl*nrep:+.6f} '
              f'share_of_total_damping={dl*nrep/tot_damp[c]:.2%} '
              f'share_within_lowf={dl*nrep/low_damp[c]:.2%} '
              f'distinct_equal_weight_share={(dl/3)/(tot_damp[c]/870):.4f}x_mean_per_pooled_trade',flush=True)
# distinct-equal-weight vs seed-repeat weighting contrast
r_low=np.array([tr['r'] for tr in low_taken]); rep=np.array([len(seed_of[key(tr)]) for tr in low_taken],float)
print(f'WEIGHTING lowf distinct_r_mean={r_low.mean():+.4%} pooled_repeat_weighted_r_mean={np.average(r_low,weights=rep):+.4%} '
      f'repeats={rep.astype(int).tolist()} repeat_share_of_lowf_pooled={(rep/rep.sum()).round(4).tolist()} '
      f'f0_distinct_mean={np.mean([lots(x["p"]) for x in low_taken]):.4f} '
      f'f0_pooled_weighted_mean={np.average([lots(x["p"]) for x in low_taken],weights=rep):.4f} '
      f'p_distinct_median={np.median([x["p"] for x in low_taken]):.2f}',flush=True)
# concentration within the 3: top1/top2 share of lowf damping and of total
for c in COSTS:
    contrib=sorted([damp_log(tr,c)[0]*len(seed_of[key(tr)]) for tr in low_taken],reverse=True)
    print(f'CONCENTRATION cost={c:.2%} top1_share_lowf={contrib[0]/low_damp[c]:.2%} '
          f'top2_share_lowf={sum(contrib[:2])/low_damp[c]:.2%} top1_share_total={contrib[0]/tot_damp[c]:.2%} '
          f'herfindahl_within_lowf={sum((x/low_damp[c])**2 for x in contrib):.4f}',flush=True)
# leave-one-distinct-out arithmetic (audit only, not a filter): damping share if that
# distinct trade's occurrences are removed from numerator AND denominator
for c in COSTS:
    for rank,tr in enumerate(low_taken,1):
        contrib=damp_log(tr,c)[0]*len(seed_of[key(tr)])
        print(f'LEAVE_ONE_OUT cost={c:.2%} drop_rank={rank} remaining_lowf_share={(low_damp[c]-contrib)/(tot_damp[c]-contrib):.2%} '
              f'remaining_total_damping_per_seed={(tot_damp[c]-contrib)/30:+.6f}',flush=True)

# ---- seed composition @0.5% (and pp damping) ----
seed_rows=[]
for sd,trades in enumerate(runs):
    low=[tr for tr in trades if lots(tr['p'])<0.80]
    dl_all=sum(damp_log(tr,0.005)[0] for tr in trades)
    dl_low=sum(damp_log(tr,0.005)[0] for tr in low)
    A=np.prod([fac(tr,0.005)[0] for tr in trades]); B=np.prod([fac(tr,0.005)[1] for tr in trades])
    Af=np.prod([fac(tr,0.005,full=True)[0] for tr in trades]); Bf=np.prod([fac(tr,0.005,full=True)[1] for tr in trades])
    seed_rows.append(dict(sd=sd,nlow=len(low),low_codes=[syms[x['i']] for x in low],
        mean_f0=np.mean([lots(x['p']) for x in trades]),dl_all=dl_all,dl_low=dl_low,
        low_share_seed=dl_low/dl_all if dl_all else np.nan,
        drag=B/A-1,full_drag=Bf/Af-1,damp_pp=(B/A-Bf/Af)*100,term_none=A))
cnt=Counter(r['nlow'] for r in seed_rows)
print(f'SEED_LOWCOUNT dist={dict(sorted(cnt.items()))} seeds_with_low={sum(1 for r in seed_rows if r["nlow"]>0)}/30 '
      f'seeds_without={sum(1 for r in seed_rows if r["nlow"]==0)}/30 max_low_per_seed={max(cnt)}',flush=True)
for k in sorted(cnt):
    sel=[r for r in seed_rows if r['nlow']==k]
    print(f'SEED_GROUP nlow={k} n_seeds={len(sel)} mean_f0_mean={np.mean([r["mean_f0"] for r in sel]):.4f} '
          f'damping_pp_mean={np.mean([r["damp_pp"] for r in sel]):+.4f} damping_pp_median={np.median([r["damp_pp"] for r in sel]):+.4f} '
          f'log_damping_mean={np.mean([r["dl_all"] for r in sel]):+.6f} '
          f'low_share_of_seed_damping_mean={np.mean([r["low_share_seed"] for r in sel]):.2%} '
          f'drag_mean={np.mean([r["drag"] for r in sel]):+.4%} term_none_median={np.median([r["term_none"] for r in sel]):.4f}',flush=True)
with_low=[r for r in seed_rows if r['nlow']>0]; without=[r for r in seed_rows if r['nlow']==0]
if with_low and without:
    print(f'SEED_WITH_VS_WITHOUT with_n={len(with_low)} without_n={len(without)} '
          f'damping_pp_mean_with={np.mean([r["damp_pp"] for r in with_low]):+.4f} '
          f'without={np.mean([r["damp_pp"] for r in without]):+.4f} '
          f'diff_pp={np.mean([r["damp_pp"] for r in with_low])-np.mean([r["damp_pp"] for r in without]):+.4f} '
          f'log_damping_mean_with={np.mean([r["dl_all"] for r in with_low]):+.6f} '
          f'without={np.mean([r["dl_all"] for r in without]):+.6f} '
          f'mean_f0_with={np.mean([r["mean_f0"] for r in with_low]):.4f} '
          f'without={np.mean([r["mean_f0"] for r in without]):.4f}',flush=True)
nlow_arr=np.array([r['nlow'] for r in seed_rows],float)
print(f'SEEDCORR nlow_vs_damping_pp={np.corrcoef(nlow_arr,[r["damp_pp"] for r in seed_rows])[0,1]:+.4f} '
      f'nlow_vs_log_damping={np.corrcoef(nlow_arr,[r["dl_all"] for r in seed_rows])[0,1]:+.4f} '
      f'nlow_vs_mean_f0={np.corrcoef(nlow_arr,[r["mean_f0"] for r in seed_rows])[0,1]:+.4f} '
      f'low_share_seed_median_with={np.median([r["low_share_seed"] for r in with_low]):.2%} '
      f'low_share_seed_max={max(r["low_share_seed"] for r in seed_rows):.2%}',flush=True)
for r in sorted(seed_rows,key=lambda x:(-x['nlow'],-x['damp_pp'])):
    print(f'SEED {r["sd"]} nlow={r["nlow"]} low_codes={r["low_codes"]} mean_f0={r["mean_f0"]:.4f} '
          f'damping_pp={r["damp_pp"]:+.4f} log_damping={r["dl_all"]:+.6f} '
          f'low_log_damping={r["dl_low"]:+.6f} low_share={r["low_share_seed"]:.2%} '
          f'drag={r["drag"]:+.4%} full_drag={r["full_drag"]:+.4%}',flush=True)
# per distinct trade: damping of seeds containing it vs not
for rank,tr in enumerate(low_taken,1):
    inside=set(seed_of[key(tr)])
    a=[r for r in seed_rows if r['sd'] in inside]; b=[r for r in seed_rows if r['sd'] not in inside]
    if b:
        print(f'TRADE_SEEDS rank={rank} code={syms[tr["i"]]} in_seeds={len(a)} out_seeds={len(b)} '
              f'damping_pp_mean_in={np.mean([r["damp_pp"] for r in a]):+.4f} out={np.mean([r["damp_pp"] for r in b]):+.4f} '
              f'log_damping_mean_in={np.mean([r["dl_all"] for r in a]):+.6f} out={np.mean([r["dl_all"] for r in b]):+.6f} '
              f'mean_f0_in={np.mean([r["mean_f0"] for r in a]):.4f} out={np.mean([r["mean_f0"] for r in b]):.4f}',flush=True)
    else:
        print(f'TRADE_SEEDS rank={rank} code={syms[tr["i"]]} in_seeds={len(a)} out_seeds=0 '
              f'(all seeds contain it; no out-group) damping_pp_mean_in={np.mean([r["damp_pp"] for r in a]):+.4f} '
              f'log_damping_mean_in={np.mean([r["dl_all"] for r in a]):+.6f} '
              f'mean_f0_in={np.mean([r["mean_f0"] for r in a]):.4f}',flush=True)
# year composition of the 3 + pooled low occurrences
for y in sorted(set(tr['yr'] for tr in low_taken)):
    sel=[tr for tr in low_taken if tr['yr']==y]
    occ=sum(len(seed_of[key(tr)]) for tr in sel)
    print(f'LOWYEAR {y} distinct={len(sel)} pooled_occ={occ} share_lowf_pooled={occ/38:.2%} '
          f'codes={[syms[x["i"]] for x in sel]}',flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0'); print('DONE 5564')
