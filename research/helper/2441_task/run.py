#!/usr/bin/env python3
"""2441 K1/K2考题复核: 原定义复现(基线窗口) + 延伸至面板末日2026-12-08.
K1: 周五收盘t->t+10收盘>=+50%命中率; buyable=C[t],C[t+10]有限,C[t]>=3,~isST[t],R[t]<0.095;
    主面板 t>=250 & t+20<T (基线); 延伸版 t>=250 & t+10<T (用满至12-08可观测窗口, 与基线D2同定义).
K2: 主板等权日再平衡; FILT=valid&~isST&C>=3(Cf>=3), ALL=valid, NOST/PRICE诊断;
    基线窗口2021-01-04..2026-11-30; 延伸窗口..2026-12-08. 成本=月度单向换手版(原k2_run.py逻辑).
基线出处: goals/goal-4/hidden_files/helper-run-20261211-1427/K1K2/{k1,k2}_report.md; 2430/2379对账.
无种子/无参数搜索. 纸面统计, 不动真钱."""
import hashlib, json, os
import numpy as np
from datetime import datetime, date

WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'output.txt')
lines=[]
def P(s=''):
    print(s,flush=True); lines.append(s)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()

for p,exp in [(f'{DATA}/cache_full5_v2.npz','d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'),
              (f'{WORK}/bs_aligned_v2.npz','9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')]:
    s=sha(p); P(f'INPUT {p} sha256={s} bytes={os.path.getsize(p)} match_baseline_sha={s==exp}')
    assert s==exp
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,V=d['O'].astype(float),d['C'].astype(float),d['V'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); isST=b['isST'].astype(bool)
assert b['days'].tolist()==days and b['syms'].tolist()==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
assert main.all()
P(f'PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} fields=OCHLV+isST/amt/close_bs')
P('TRIALS definitions=K1x2(main/t+10ext)+K2x4(FILT/ALL/NOST/PRICE)x2(base/ext) param_search=0 seeds=0')
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs_all=np.array([int(x[:4]) for x in days])
res={}

# ---------- K1 ----------
fri=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4]
def k1(t_min,horizon):
    ent=np.array([t for t in fri if t>=t_min and t+horizon<T]); ex=ent+10
    ret10=Cf[ex,:]/Cf[ent,:]-1
    buy=np.isfinite(C[ent,:])&np.isfinite(C[ex,:])&(C[ent,:]>=3)&(~isST[ent,:])&(R[ent,:]<0.095)
    hit=buy&(ret10>=0.5); hit[~np.isfinite(ret10)]=False
    share=hit.sum(1)/np.maximum(buy.sum(1),1); yrs=yrs_all[ent]
    o=dict(W=len(ent),entry=f'{days[ent[0]]}..{days[ent[-1]]}',exit=f'{days[ex[0]]}..{days[ex[-1]]}',
        n=int(buy.sum()),hit=int(hit.sum()),pooled_pct=float(hit.sum()/buy.sum()*100),
        weekly_mean_pct=float(share.mean()*100),weekly_median_pct=float(np.median(share)*100),
        weekly_std_pct=float(share.std(ddof=1)*100),
        weekly_t=float(share.mean()/(share.std(ddof=1)/np.sqrt(len(share)))),
        weeks_ge1=int((hit.sum(1)>0).sum()),per_week=float(hit.sum(1).mean()),
        unique=int((hit.sum(0)>0).sum()))
    for lab,msk in (('2021-23',yrs<=2023),('2024-26',yrs>=2024)):
        o[f'seg_{lab}']=dict(n=int(buy[msk].sum()),hit=int(hit[msk].sum()),
                             pct=float(hit[msk].sum()/buy[msk].sum()*100))
    o['by_year']={str(y):dict(n=int(buy[yrs==y].sum()),hit=int(hit[yrs==y].sum()),
        pct=float(hit[yrs==y].sum()/buy[yrs==y].sum()*100)) for y in sorted(set(yrs.tolist()))}
    de=np.zeros(len(ent),bool); de[::2]=True
    o['deov']=dict(n=int(buy[de].sum()),hit=int(hit[de].sum()),
                   pct=float(hit[de].sum()/buy[de].sum()*100),blocks=int(de.sum()))
    for c in (0.005,0.007,0.01):
        h=buy&(ret10>=0.5+c); h[~np.isfinite(ret10)]=False
        o[f'cost_{c}']=dict(hit=int(h.sum()),pct=float(h.sum()/buy.sum()*100))
    # T+1 open sensitivity
    on=O[ent+1,:]; sel=buy&np.isfinite(on)&(on>0)
    ro=np.where(sel,Cf[ex,:]/np.where(on>0,on,np.nan)-1,np.nan)
    ho=sel&(ro>=0.5); ho[~np.isfinite(ro)]=False
    sealed=sel&(on/Cf[ent,:]-1>=0.095)
    o['t1open']=dict(n=int(sel.sum()),hit=int(ho.sum()),pct=float(ho.sum()/sel.sum()*100),
                     sealed=int(sealed.sum()),missing=int(buy.sum()-sel.sum()))
    # funnel over entry Fridays (stock-weeks)
    tot=len(ent)*N
    o['funnel']=dict(stockweeks=tot,finiteCt=int(np.isfinite(C[ent,:]).sum()),
        finiteCt10=int(np.isfinite(C[ex,:]).sum()),
        price_ge3=int((np.isfinite(C[ent,:])&(C[ent,:]>=3)).sum()),
        nonST=int((~isST[ent,:]).sum()),not_limitup=int((R[ent,:]<0.095).sum()),buyable=o['n'])
    return o

def show_k1(name,o):
    P(f"K1 {name} W={o['W']} entries={o['entry']} exits={o['exit']} n={o['n']} hit={o['hit']} "
      f"pooled={o['pooled_pct']:.4f}% weekly_mean={o['weekly_mean_pct']:.4f}% median={o['weekly_median_pct']:.4f}% "
      f"std={o['weekly_std_pct']:.4f}% t_vs0={o['weekly_t']:.2f} weeks_ge1={o['weeks_ge1']}/{o['W']} "
      f"per_week={o['per_week']:.2f} unique={o['unique']}")
    P(f"K1 {name} seg2021-23 n={o['seg_2021-23']['n']} hit={o['seg_2021-23']['hit']} {o['seg_2021-23']['pct']:.3f}% "
      f"seg2024-26 n={o['seg_2024-26']['n']} hit={o['seg_2024-26']['hit']} {o['seg_2024-26']['pct']:.3f}% "
      f"deov n={o['deov']['n']} hit={o['deov']['hit']} {o['deov']['pct']:.3f}% blocks={o['deov']['blocks']}")
    P(f"K1 {name} by_year "+" ".join(f"{y}:n={v['n']},hit={v['hit']},{v['pct']:.3f}%" for y,v in o['by_year'].items()))
    P(f"K1 {name} cost "+" ".join(f"{c}:hit={o[f'cost_{c}']['hit']}({o[f'cost_{c}']['pct']:.4f}%)" for c in (0.005,0.007,0.01))
      +f" t1open n={o['t1open']['n']} hit={o['t1open']['hit']}({o['t1open']['pct']:.4f}%) sealed={o['t1open']['sealed']} missing={o['t1open']['missing']}")
    f=o['funnel']
    P(f"K1 {name} FUNNEL stockweeks={f['stockweeks']} finiteC[t]={f['finiteCt']} finiteC[t+10]={f['finiteCt10']} "
      f"C[t]>=3&finite={f['price_ge3']} nonST={f['nonST']} R[t]<9.5%={f['not_limitup']} buyable={f['buyable']} hit={o['hit']}")

k1_base=k1(250,20); k1_ext=k1(250,10)
show_k1('BASE_main_t250_h20',k1_base); show_k1('EXT_t250_h10_to2026-12-08',k1_ext)
P(f"K1 DIFF ext-base dW={k1_ext['W']-k1_base['W']:+d} dn={k1_ext['n']-k1_base['n']:+d} dhit={k1_ext['hit']-k1_base['hit']:+d} "
  f"dpooled={k1_ext['pooled_pct']-k1_base['pooled_pct']:+.4f}pp dweekly_mean={k1_ext['weekly_mean_pct']-k1_base['weekly_mean_pct']:+.4f}pp "
  f"added_entries=2026-11-13,2026-11-20(exits 2026-11-27,2026-12-04)")
# baseline asserts (k1_report/k1_output)
assert (k1_base['n'],k1_base['hit'],k1_base['W'])==(687993,1519,243)
assert round(k1_base['pooled_pct'],4)==0.2208 and round(k1_base['weekly_mean_pct'],4)==0.2220
assert (k1_ext['n'],k1_ext['hit'])==(693617,1534)  # =基线D2, 本次以延伸口径重报
P('ASSERT K1 baseline reproduction PASS (n=687993 hit=1519 pooled=0.2208% weekly_mean=0.2220%); EXT equals baseline D2 counts')
res['k1_base']=k1_base; res['k1_ext']=k1_ext

# ---------- K2 ----------
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad
didx={x:i for i,x in enumerate(days)}; s=didx['2021-01-04']
sels={'FILT':main[None,:]&valid&~isST&(Cf>=3),'ALL':main[None,:]&valid,
      'NOST':main[None,:]&valid&~isST,'PRICE':main[None,:]&valid&(Cf>=3)}
def mdd(eq):
    pk=np.maximum.accumulate(eq); i=int(np.argmin(eq/pk-1)); j=int(np.argmax(eq[:i+1]))
    return float(eq[i]/pk[i]-1),j,i
def k2(name,sel,e):
    sl=sel[s:e+1]; cnt=sl.sum(1)
    daily=np.array([Rc[s+i,sl[i]].mean() if cnt[i] else 0.0 for i in range(e-s+1)])
    eq=np.cumprod(1+daily); yrs=yrs_all[s:e+1]
    dd,j,i=mdd(eq)
    fri_i=[k for k in range(len(daily)) if datetime.strptime(days[s+k],'%Y-%m-%d').weekday()==4]
    wk=eq[fri_i][1:]/eq[fri_i][:-1]-1
    yrs_span=(date.fromisoformat(days[e])-date.fromisoformat(days[s])).days/365.25
    o=dict(window=f'{days[s]}..{days[e]}',ndays=int(e-s+1),stockdays=int(sl.sum()),
        cnt_mean=float(cnt.mean()),cnt_min=int(cnt.min()),cnt_max=int(cnt.max()),
        terminal=float(eq[-1]),ann=float(eq[-1]**(1/yrs_span)-1),mdd=dd,
        peak=days[s+j],trough=days[s+i],
        seg={lab:float(np.prod(1+daily[msk])) for lab,msk in (('2021-23',yrs<=2023),('2024-26',yrs>=2024))},
        by_year={str(y):float(np.prod(1+daily[yrs==y])) for y in range(2021,2027)},
        weekly_mean_pct=float(wk.mean()*100),weekly_std_pct=float(wk.std(ddof=1)*100),
        weekly_t=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk)))),n_weeks=int(len(wk)),
        daily_mean=float(daily.mean()),daily_sd=float(daily.std(ddof=1)))
    # monthly one-way turnover cost (original logic; final partial month not charged)
    turn=np.zeros(len(daily))
    for k in range(len(daily)-1):
        if cnt[k]==0: continue
        w=np.zeros(N); w[sl[k]]=(1.0/cnt[k])*(1+Rc[s+k,sl[k]])/(1+daily[k])
        tgt=np.zeros(N); tgt[sl[k+1]]=1.0/max(cnt[k+1],1)
        turn[k]=0.5*np.abs(w-tgt).sum()
    months={}
    for k in range(len(daily)-1):
        months[days[s+k][:7]]=months.get(days[s+k][:7],0.0)+float(turn[k])
    o['turnover']=dict(total=float(turn.sum()),months=len(months),
        mean_monthly=float(np.mean(list(months.values()))),max_monthly=float(max(months.values())),
        dec2026_partial=float(months.get('2026-12',0.0)))
    for rate in (0.005,0.007,0.01):
        eqc=eq.copy()
        for k in range(len(daily)-1):
            if days[s+k+1][:7]!=days[s+k][:7]: eqc[k:]*=(1-rate*months[days[s+k][:7]])
        o[f'cost_{rate}']=dict(terminal=float(eqc[-1]),mdd=mdd(eqc)[0],
                               drag=float(eqc[-1]/eq[-1]))
    o['_daily']=daily
    P(f"K2 {name} {o['window']} ndays={o['ndays']} stockdays={o['stockdays']} cnt_mean={o['cnt_mean']:.1f} "
      f"cnt_range={o['cnt_min']}..{o['cnt_max']} terminal={o['terminal']:.4f} ann={o['ann']:+.4%} "
      f"mdd={o['mdd']:.4f} peak={o['peak']} trough={o['trough']} daily_mean={o['daily_mean']:+.6f} daily_sd={o['daily_sd']:.5f}")
    P(f"K2 {name} seg2021-23={o['seg']['2021-23']:.4f} seg2024-26={o['seg']['2024-26']:.4f} by_year "
      +" ".join(f"{y}:{v:.4f}" for y,v in o['by_year'].items())
      +f" weekly mean={o['weekly_mean_pct']:.3f}% std={o['weekly_std_pct']:.3f}% t={o['weekly_t']:.2f} n_weeks={o['n_weeks']}")
    P(f"K2 {name} turnover total={o['turnover']['total']:.4f} months={o['turnover']['months']} "
      f"mean_monthly={o['turnover']['mean_monthly']:.4f} max_monthly={o['turnover']['max_monthly']:.4f} "
      f"dec2026_partial_turnover={o['turnover']['dec2026_partial']:.4f} cost "
      +" ".join(f"{r}:term={o[f'cost_{r}']['terminal']:.4f},mdd={o[f'cost_{r}']['mdd']:.4f},drag={o[f'cost_{r}']['drag']:.4f}"
               for r in (0.005,0.007,0.01)))
    return o

for tag,e in (('BASE_to2026-11-30',didx['2026-11-30']),('EXT_to2026-12-08',didx['2026-12-08'])):
    res[tag]={}
    for name,sel in sels.items():
        res[tag][name]=k2(f'{name}_{tag}',sel,e)
    dlt=res[tag]['FILT']['_daily']-res[tag]['ALL']['_daily']
    P(f"K2 {tag} PAIRED FILT-ALL daily_diff_mean={dlt.mean()*100:+.4f}%/day "
      f"t={dlt.mean()/(dlt.std(ddof=1)/np.sqrt(len(dlt))):.2f} n={len(dlt)} "
      f"terminal_ratio={res[tag]['FILT']['terminal']/res[tag]['ALL']['terminal']:.4f}")
    # funnel
    sl=slice(s,e+1)
    P(f"K2 {tag} FUNNEL main_stockdays={int((main[None,:]&np.ones_like(valid))[sl].sum())} "
      f"valid_ALL={int(sels['ALL'][sl].sum())} FILT={int(sels['FILT'][sl].sum())} "
      f"NOST={int(sels['NOST'][sl].sum())} PRICE={int(sels['PRICE'][sl].sum())} "
      f"bad_stockdays={int((main[None,:]&bad)[sl].sum())} st_stockdays={int(isST[sl].sum())}")
for name in sels:
    a,bv=res['BASE_to2026-11-30'][name],res['EXT_to2026-12-08'][name]
    ext_factor=bv['terminal']/a['terminal']
    P(f"K2 DIFF {name} ext-base dndays={bv['ndays']-a['ndays']:+d} dstockdays={bv['stockdays']-a['stockdays']:+d} "
      f"terminal {a['terminal']:.4f}->{bv['terminal']:.4f} (d={bv['terminal']-a['terminal']:+.4f}, ext6d_factor={ext_factor:.4f}) "
      f"mdd {a['mdd']:.4f}->{bv['mdd']:.4f} seg2024-26 {a['seg']['2024-26']:.4f}->{bv['seg']['2024-26']:.4f} "
      f"year2026 {a['by_year']['2026']:.4f}->{bv['by_year']['2026']:.4f} weekly_t {a['weekly_t']:.2f}->{bv['weekly_t']:.2f} "
      f"cost0.5 {a['cost_0.005']['terminal']:.4f}->{bv['cost_0.005']['terminal']:.4f}")
# extension daily returns (the 6 added days)
for name in ('FILT','ALL'):
    dd=res['EXT_to2026-12-08'][name]['_daily'][-6:]
    P(f"K2 EXT6D {name} "+" ".join(f"{days[didx['2026-12-08']-5+k]}:{v:+.4%}" for k,v in enumerate(dd))
      +f" factor={np.prod(1+dd):.4f}")
# baseline asserts vs k2_report/2430
assert round(res['BASE_to2026-11-30']['FILT']['terminal'],4)==1.5202
assert round(res['BASE_to2026-11-30']['ALL']['terminal'],4)==1.3631
assert round(res['BASE_to2026-11-30']['FILT']['mdd'],4)==-0.2963
assert round(res['BASE_to2026-11-30']['ALL']['mdd'],4)==-0.3079
assert res['BASE_to2026-11-30']['FILT']['stockdays']==4094740
assert res['BASE_to2026-11-30']['ALL']['stockdays']==4518832
P('ASSERT K2 baseline reproduction PASS (FILT 1.5202/-0.2963, ALL 1.3631/-0.3079, stockdays 4094740/4518832; 与2430/2379一致)')
P('NOTE 同一面板文件(SHA与基线相同), 差异仅来自窗口延伸6个交易日(K2)/2个周五入场(K1 t+10版); '
  'K1主面板t+20<T在同一面板下无新增入场; 12月为未满月, 其换手按原逻辑未在窗内扣费; 不称过线候选')
for tag in ('BASE_to2026-11-30','EXT_to2026-12-08'):
    for v in res[tag].values(): v.pop('_daily',None)
with open(os.path.join(os.path.dirname(OUT),'results.json'),'w') as f:
    json.dump(res,f,ensure_ascii=False,indent=1)
with open(OUT,'w') as f: f.write('\n'.join(lines)+'\n')
print('WROTE',OUT)
