#!/usr/bin/env python3
"""4329 Q1剔高换手Q5版五线+奇偶分半判定。
构造完全沿4326: 月度形成(每月末前一交易日为形成日), 资格=主板&有成交&非ST&Cf>=3&
PIT市值有限>0(市值=fin_bs totalShare按pubDate<=形成日取最近一期 x close_bs未复权),
Q1=最小市值int(0.2*elig)只, 再在Q1内按形成日turn(daily_bs.parquet的turn列, baostock,
单位%, 4231口径)降序剔除最高int(0.2*len(Q1))只, turn缺失/非有限/<=0者不参与排序、
保留并计数; 次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30,
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25, 成本=单边费率x月度单边换手
月末扣(首日建仓/末日清仓未扣, 4241/4326口径)。锚点须复现4326全样本剔除版:
净(0.5%)3.1386、周t+2.2117、换手24.6754。
五线定义沿4241/4324(阈值不改): L1终值中位>1.44、L2两段2021-23/2024-26均>1、
L3 p10>1.0、L4随机增量>0.2、L5重抽p10>1.0。确定性组合月度适配事前写死:
L1中位=确定性净终值; L3 p10=净NAV周收益(ISO周一键、周内最后交易日净NAV之比,
302周)有放回重抽500次(rng20261211)终值p10; L5重抽p10=净NAV月因子(71月)
有放回重抽500次(rng20261211)终值p10; L4随机增量=组合净终值-随机对照净终值中位,
随机对照=每月从同scope elig池随机抽同只数(同剔除后保留只数, 种子1000-1029共30,
同月度持有/等权/换手成本引擎, 每月重抽)。
奇偶分半: 代码末位奇/偶先分宇宙, 半内独立月度形成Q1并剔高换手Q5, 每半单独五线
(含半内随机对照与重抽); 全样本+两半各5/5才formal_pass=1(组合先例), 否则0降级观察,
不换分半、不扫阈值。组合因子非单票: 即使全过也标注组合非单票、不报单票过线;
in-sample(4326已看全样本)。附三档成本(0.25%/0.5%/1%)、两段、回撤、周t、
随机换手中位注记。trial_count=1。需pyarrow, 用.venv-realtime的python。"""
import datetime, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'fin_bs',sha(f'{W}/data/fin_bs.csv.gz'),'daily_bs',sha(f'{W}/data/daily_bs.parquet'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
bs=pd.read_parquet(f'{W}/data/daily_bs.parquet',columns=['date','code','turn'])
bs['sym']=bs['code'].str.replace('.','',regex=False)
didx={x:i for i,x in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
bs=bs[bs['date'].isin(didx)&bs['sym'].isin(sidx)]
turn=np.full((T,N),np.nan)
turn[bs['date'].map(didx).values,bs['sym'].map(sidx).values]=bs['turn'].values.astype(float)
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 turn_rows_aligned={len(bs)}')
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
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
def build(sm):
 form={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
 hold={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
 elig_by={}; q1_by={}; kept_by={}; drop_n={}; miss_n={}
 for mo in months:
  ft=form[mo]
  elig=sm&main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
  ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]
  q1=order[:int(0.2*len(order))]
  tv=turn[ft,q1]; ok=np.isfinite(tv)&(tv>0)
  miss_n[mo]=int((~ok).sum())
  k=int(0.2*len(q1))
  ranked=q1[ok][np.argsort(tv[ok],kind='stable')]
  drop=set(ranked[-k:].tolist()) if k>0 else set()
  elig_by[mo]=ii; q1_by[mo]=q1
  kept_by[mo]=np.array([j for j in q1 if j not in drop])
  drop_n[mo]=len(drop)
 return form,hold,elig_by,q1_by,kept_by,drop_n,miss_n
def engine(hold,picks):
 M=np.zeros((T,N),bool)
 for mo in months: M[np.ix_(hold[mo],picks[mo])]=True
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0)
   pk=days[pt][:7]; tm[pk]=tm.get(pk,0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 gnav=np.cumprod(1+np.array(rets))
 return dict(dn=float(np.mean(ns)),gross=float(gnav[-1]),gnav=gnav,tm=tm,
             turn=float(sum(tm.values())))
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} def=seg1_netNAV_end,seg2=final/seg1end,product=full_net')
def metrics(eng,cost):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in eng['tm']: cum*=(1-cost*eng['tm'][mo])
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
results={}
for sc,sm in SCOPES.items():
 form,hold,elig_by,q1_by,kept_by,drop_n,miss_n=build(sm)
 eng=engine(hold,kept_by); met=metrics(eng,0.005)
 if sc=='FULL':
  print(f"ANCHOR net05={met['net']:.4f} vs4326=3.1386 diff={met['net']-3.1386:+.4f} weekly_t={met['wt']:+.4f} vs4326=+2.2117 diff={met['wt']-2.2117:+.4f} turnover={eng['turn']:.4f} vs4326=24.6754 diff={eng['turn']-24.6754:+.4f} gross={eng['gross']:.4f}")
  assert abs(met['net']-3.1386)<0.0001 and abs(met['wt']-2.2117)<0.0001 and abs(eng['turn']-24.6754)<0.0001,"anchor failed, stop"
 rterms=[];rgross=[];rturn=[]
 for sd in range(1000,1030):
  rng=np.random.default_rng(sd)
  picks={mo:rng.choice(elig_by[mo],size=len(kept_by[mo]),replace=False) for mo in months}
  rk=engine(hold,picks); rm=metrics(rk,0.005)
  rterms.append(rm['net']); rgross.append(rk['gross']); rturn.append(rk['turn'])
 rterms=np.array(rterms)
 mf=monthly_factors(met['nnav'])
 wmed,wp10=boot_p10(1+met['wr']); mmed,mp10=boot_p10(mf)
 inc=float(met['net']-np.median(rterms))
 lines=[met['net']>1.44, met['seg1']>1 and met['seg2']>1, wp10>1.0, inc>0.2, mp10>1.0]
 nets=[metrics(eng,c)['net'] for c in (0.0025,0.005,0.01)]
 elig_ns=[len(elig_by[mo]) for mo in months]; q1_ns=[len(q1_by[mo]) for mo in months]
 kept_ns=[len(kept_by[mo]) for mo in months]
 miss_total=int(sum(miss_n.values())); q1_total=int(sum(q1_ns))
 results[sc]=dict(eng=eng,met=met,wp10=wp10,wmed=wmed,mp10=mp10,mmed=mmed,
                  rmed=float(np.median(rterms)),inc=inc,lines=lines,nets=nets)
 print(f"FUNNEL {sc} formations={len(months)} elig_mean={np.mean(elig_ns):.1f} elig_min={min(elig_ns)} elig_max={max(elig_ns)} q1_n_mean={np.mean(q1_ns):.1f} q1_n_min={min(q1_ns)} q1_n_max={max(q1_ns)} drop_n_mean={np.mean(list(drop_n.values())):.1f} kept_n_mean={np.mean(kept_ns):.1f} kept_n_min={min(kept_ns)} kept_n_max={max(kept_ns)} turn_missing_in_Q1_total={miss_total} q1_stock_formations={q1_total} hold_days={len(idx)} daily_n_mean={eng['dn']:.1f}")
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
print('NOTE 五线阈值沿4241(中位>1.44/两段均>1/p10>1/随机增量>0.2/重抽p10>1); 月度构造沿4326, L3=周收益重抽500 p10, L5=月因子71月重抽500 p10, L4=每月同scope elig池随机同保留只数30种子; 组合因子非单票, 即使全过不报单票过线, in-sample(4326已看全样本); 未全过降级观察')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 终值偏高幅度未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; turn为baostock口径(流通股本分母)与官方换手率差; 涨跌停无法成交/停牌无法调仓/小票冲击成本未核实(仅单边费率x换手); 首日建仓/末日清仓未扣; 周/月重抽未保留日历相关性; 非真样本外')
print(f'formal_pass={formal}')
