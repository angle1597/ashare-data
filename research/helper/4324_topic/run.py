#!/usr/bin/env python3
"""4324 Q1周度版五线+奇偶分半正式判定。
周度构造沿4310: 每周末(该ISO周最后交易日)同资格同Q1定义形成(资格=主板&有成交&非ST&
Cf>=3&PIT市值有限>0,市值=fin_bs totalShare按pubDate<=形成日取最近一期x close_bs未复权,
Q1=最小市值int(0.2*elig)只),次周每日等权再平衡,成本=单边费率x周度单边换手周末扣
(换手含日等权再平衡+成员更替,归属/扣除时点同4310周期版引擎;首日建仓/末日清仓未扣)。
窗口2021-01-04..2026-11-30;Rc=Cf前填粗复权|R|>0.25记0,valid=C有限&|R|<=0.25。
锚点须复现4310: 周度净(0.5%)2.5973、周t+1.9050;月度版净2.4461(同引擎月度周期)。
五线定义沿4241(阈值不改): L1终值中位>1.44、L2两段2021-23/2024-26均>1、L3 p10>1.0、
L4随机增量>0.2、L5重抽p10>1.0。确定性组合构造适配同4241事前写死: L1中位=确定性净终值;
L3 p10=净NAV周收益(ISO周一键、周内最后交易日净NAV之比,302周)有放回重抽500次
(rng20261211)终值p10; L5重抽p10=净NAV月因子(71月)有放回重抽500次(rng20261211)终值p10
(月因子由周度版净NAV切分,保L3/L5不同构如4241); L4随机增量=Q1净终值-随机对照净终值中位,
随机对照=每周从同scope elig池随机抽同只数(种子1000-1029共30,同周度持有/等权/换手成本引擎)。
奇偶分半: 代码末位奇/偶先分宇宙,半内独立周度形成Q1,每半单独五线(含半内随机对照与重抽);
全样本5/5且两半各5/5才formal_pass=1(4241组合先例),任一不过=0降级观察。
组合因子非单票: 即使全过也只写文件标注组合非单票候选,不报单票过线(292号报告门槛)。
附三档成本(单边0.25%/0.5%/1%x换手)与两段(净NAV切分,乘积=全窗)。trial_count=1,不扫参数。"""
import datetime, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'fin_bs',sha(f'{W}/data/fin_bs.csv.gz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1')
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
sidx={s:i for i,s in enumerate(syms)}; day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
share=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val=g['totalShare'].values.astype(float)
 k=np.searchsorted(pub,day_ord,side='right')-1
 ok=k>=0; share[ok,j]=val[k[ok]]
print(f'FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} syms_with_fin={int(np.isfinite(share).any(0).sum())}/{N}')
mcap=close_bs*share
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
def monday(x):
 dt=datetime.date.fromisoformat(x); return (dt-datetime.timedelta(days=dt.weekday())).isoformat()
week_key=[monday(x) for x in days]
months=sorted({days[t][:7] for t in idx})
last_digit=np.array([int(s[-1]) for s in syms])
SCOPES={'FULL':np.ones(N,bool),'ODD':last_digit%2==1,'EVEN':last_digit%2==0}
print('SCOPE_N '+' '.join(f'{k}={int((v&main).sum())}' for k,v in SCOPES.items()))
def build(keyfn,sm):
 keys=sorted({keyfn(days[t]) for t in idx})
 form={k:max(t for t in range(T) if keyfn(days[t])<k) for k in keys}
 hold={k:[t for t in idx if keyfn(days[t])==k] for k in keys}
 elig_by={}; q1_by={}
 for k in keys:
  ft=form[k]
  elig=sm&main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
  ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]
  elig_by[k]=ii; q1_by[k]=order[:int(0.2*len(order))]
 return keys,form,hold,elig_by,q1_by
def engine(keys,hold,picks,keyfn):
 M=np.zeros((T,N),bool)
 for k in keys: M[np.ix_(hold[k],picks[k])]=True
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0)
   pk=keyfn(days[pt]); tm[pk]=tm.get(pk,0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 gnav=np.cumprod(1+np.array(rets))
 return dict(dn=float(np.mean(ns)),gross=float(gnav[-1]),gnav=gnav,tm=tm,
             turn=float(sum(tm.values())))
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} def=seg1_netNAV_end,seg2=final/seg1end,product=full_net')
def metrics(eng,cost,keyfn):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  k=keyfn(days[t]); nxt=keyfn(days[idx[i+1]]) if i+1<len(idx) else None
  if nxt!=k and k in eng['tm']: cum*=(1-cost*eng['tm'][k])
  cf[i]=cum
 nnav=eng['gnav']*cf
 dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min())
 wk={}
 for i,t in enumerate(idx): wk[week_key[t]]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 return dict(net=float(nnav[-1]),nnav=nnav,dd=dd,wr=wr,wt=wt,
             seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]))
def monthly_factors(nnav):
 ends={}
 for i,t in enumerate(idx): ends[days[t][:7]]=nnav[i]
 vals=np.array([ends[mo] for mo in months]); prev=np.concatenate([[1.0],vals[:-1]])
 return vals/prev
def boot_p10(factors):
 rng=np.random.default_rng(20261211)
 draws=rng.choice(factors,size=(500,len(factors)),replace=True)
 terms=np.prod(draws,axis=1)
 return float(np.median(terms)),float(np.percentile(terms,10))
# anchor: monthly FULL (4310/4241)
mk,mform,mhold,melig,mq1=build(lambda x:x[:7],SCOPES['FULL'])
meng=engine(mk,mhold,mq1,lambda x:x[:7]); mmet=metrics(meng,0.005,lambda x:x[:7])
print(f"ANCHOR_MONTHLY formations={len(mk)} gross={meng['gross']:.4f} net05={mmet['net']:.4f} vs4310_monthly=2.4461 diff={mmet['net']-2.4461:+.4f} weekly_t={mmet['wt']:+.4f} turnover={meng['turn']:.4f}")
assert abs(mmet['net']-2.4461)<0.0001,"monthly anchor failed, stop"
results={}
for sc,sm in SCOPES.items():
 keys,form,hold,elig_by,q1_by=build(monday,sm)
 eng=engine(keys,hold,q1_by,monday); met=metrics(eng,0.005,monday)
 if sc=='FULL':
  print(f"ANCHOR_WEEKLY net05={met['net']:.4f} vs4310_weekly=2.5973 diff={met['net']-2.5973:+.4f} weekly_t={met['wt']:+.4f} vs4310=+1.9050 diff={met['wt']-1.9050:+.4f} gross={eng['gross']:.4f} turnover={eng['turn']:.4f}")
  assert abs(met['net']-2.5973)<0.0001 and abs(met['wt']-1.9050)<0.0001,"weekly anchor failed, stop"
 rterms=[];rgross=[];rturn=[]
 for sd in range(1000,1030):
  rng=np.random.default_rng(sd)
  picks={k:rng.choice(elig_by[k],size=len(q1_by[k]),replace=False) for k in keys}
  rk=engine(keys,hold,picks,monday); rm=metrics(rk,0.005,monday)
  rterms.append(rm['net']); rgross.append(rk['gross']); rturn.append(rk['turn'])
 rterms=np.array(rterms)
 mf=monthly_factors(met['nnav'])
 wmed,wp10=boot_p10(1+met['wr']); mmed,mp10=boot_p10(mf)
 inc=float(met['net']-np.median(rterms))
 lines=[met['net']>1.44, met['seg1']>1 and met['seg2']>1, wp10>1.0, inc>0.2, mp10>1.0]
 nets=[metrics(eng,c,monday)['net'] for c in (0.0025,0.005,0.01)]
 elig_ns=[len(elig_by[k]) for k in keys]; q1_ns=[len(q1_by[k]) for k in keys]
 results[sc]=dict(eng=eng,met=met,wp10=wp10,wmed=wmed,mp10=mp10,mmed=mmed,
                  rmed=float(np.median(rterms)),inc=inc,lines=lines,nets=nets)
 print(f"FUNNEL {sc} formations={len(keys)} elig_mean={np.mean(elig_ns):.1f} elig_min={min(elig_ns)} elig_max={max(elig_ns)} q1_n_mean={np.mean(q1_ns):.1f} q1_n_min={min(q1_ns)} q1_n_max={max(q1_ns)} hold_days={len(idx)} daily_n_mean={eng['dn']:.1f}")
 print(f"PORT {sc} gross={eng['gross']:.4f} net05={met['net']:.4f} maxDD_net={met['dd']:.4f} turnover={eng['turn']:.4f} weekly_t={met['wt']:+.4f} n_weeks={len(met['wr'])} weekly_mean={met['wr'].mean():+.6f} weekly_std={met['wr'].std(ddof=1):.6f}")
 print(f"COST {sc} net_0.25pct={nets[0]:.4f} net_0.5pct={nets[1]:.4f} net_1pct={nets[2]:.4f}")
 print(f"SEGMENT {sc} seg21-23={met['seg1']:.4f} seg24-26={met['seg2']:.4f} product={met['seg1']*met['seg2']:.4f} full_net05={met['net']:.4f}")
 print(f"RANDOM {sc} seeds=1000-1029 median={np.median(rterms):.4f} p10={np.percentile(rterms,10):.4f} p90={np.percentile(rterms,90):.4f} increment={inc:+.4f} gross_median={np.median(rgross):.4f} turnover_median={np.median(rturn):.4f}")
 print(f"BOOT {sc} weekly500 median={wmed:.4f} p10={wp10:.4f} monthly500 median={mmed:.4f} p10={mp10:.4f} monthly_factors={len(mf)} prod_monthly={np.prod(mf):.4f}")
 print(f"FIVELINE {sc} L1_net={met['net']:.4f}>1.44:{int(lines[0])} L2_seg21-23={met['seg1']:.4f} seg24-26={met['seg2']:.4f} both>1:{int(lines[1])} L3_weeklyboot_p10={wp10:.4f}>1:{int(lines[2])} L4_rand_inc={inc:+.4f}>0.2:{int(lines[3])} L5_monthlyboot_p10={mp10:.4f}>1:{int(lines[4])} score={sum(lines)}/5")
formal=int(all(results[sc]['lines'][i] for sc in SCOPES for i in range(5)))
print('TABLE scope net05 seg21-23 seg24-26 L3_weeklyboot_p10 rand_median rand_inc L5_monthlyboot_p10 score net025 net1pct')
for sc in SCOPES:
 r=results[sc]
 print(f"ROW {sc} {r['met']['net']:.4f} {r['met']['seg1']:.4f} {r['met']['seg2']:.4f} {r['wp10']:.4f} {r['rmed']:.4f} {r['inc']:+.4f} {r['mp10']:.4f} {sum(r['lines'])}/5 {r['nets'][0]:.4f} {r['nets'][2]:.4f}")
print('NOTE 五线阈值沿4241(中位>1.44/两段均>1/p10>1/随机增量>0.2/重抽p10>1); 周度构造沿4310, L3=周收益重抽500 p10, L5=月因子(周度净NAV切分71月)重抽500 p10, L4=每周同scope elig池随机同只数30种子; 组合因子非单票, 即使全过不报单票过线')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 终值偏高幅度未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/停牌无法调仓/小票冲击成本(仅单边费率x换手,周度换手更高时缺口更大程度未核实); 首日建仓/末日清仓未扣; 周/月重抽未保留日历相关性; 非真样本外(4310已先看周度全样本)')
print(f'formal_pass={formal}')
