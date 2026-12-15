#!/usr/bin/env python3
"""4241 小市值Q1组合五线+奇偶分半正式判定(4229口径月末Q1扣0.5%)。
口径完全沿4229: PIT真实市值(fin_bs totalShare按pubDate<=形成日取最近一期 x close_bs未复权),
每月末形成、最小市值五分位Q1=int(0.2*elig)只、次月持有、组内每日等权再平衡;
资格(形成日): 主板&有成交&非ST&Cf>=3&市值有限>0; 窗口2021-01-04..2026-11-30;
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25; 成本=月度单边换手x0.5%月末扣(4229/4234引擎)。
五线判据沿既有定义(18w-work/22预注册、548、2570): L1终值中位>1.44、L2两段2021-23/2024-26均>1、
L3 p10>1.0、L4随机增量>0.2、L5重抽p10>1.0。阈值不改; Q1为确定性组合(无种子选票),
构造适配事前写死于此: L1中位=确定性净终值; L3 p10=净NAV周收益(ISO周末)有放回重抽500次
(rng20261211, 沿2570 L5周重抽构造)终值p10; L5重抽p10=净NAV月因子(71月)有放回重抽500次
(rng20261211)终值p10; L4随机增量=Q1净终值-随机对照净终值中位, 随机对照=每月从同scope
elig池随机抽同只数(种子1000-1029共30, 同持有/等权/换手成本引擎)。
奇偶分半: 代码末位奇/偶先分宇宙, 半内独立形成Q1(elig半内、int(0.2*elig半)), 每半单独五线
(含半内随机对照与重抽); 全样本5/5且两半各5/5才formal_pass=1, 任一不过=0降级观察不报过线。
试验计数=1(预固定规格, 不扫分位/阈值/成本)。"""
import warnings, hashlib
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
months=sorted({days[t][:7] for t in idx})
form_day={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold_days={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
last_digit=np.array([int(s[-1]) for s in syms])
SCOPES={'FULL':np.ones(N,bool),'ODD':last_digit%2==1,'EVEN':last_digit%2==0}
print('SCOPE_N '+' '.join(f'{k}={int((v&main).sum())}' for k,v in SCOPES.items()))
# formation elig per scope/month
elig_by={}; q1_by={}
for sc,sm in SCOPES.items():
 elig_by[sc]={}; q1_by[sc]={}
 for mo in months:
  ft=form_day[mo]
  elig=sm&main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
  ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
  elig_by[sc][mo]=ii; q1_by[sc][mo]=order[:n1]
def mask_from(picks_by_month):
 M=np.zeros((T,N),bool)
 for mo,pick in picks_by_month.items(): M[np.ix_(hold_days[mo],pick)]=True
 return M
def engine(M):
 # 4229/4234 ew engine: daily EW gross rets, monthly turnover x0.5% deducted at month-end
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); gnav=np.cumprod(1+rets)
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-0.005*tm[mo])
  cf[i]=cum
 nnav=gnav*cf
 return dict(dn=float(np.mean(ns)),gross=float(gnav[-1]),net=float(nnav[-1]),nnav=nnav,
             turn=float(sum(tm.values())),
             dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min()))
def weekly_rets(nnav):
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); return wv[1:]/wv[:-1]-1
def monthly_factors(nnav):
 ends={}; 
 for i,t in enumerate(idx): ends[days[t][:7]]=nnav[i]
 vals=np.array([ends[mo] for mo in months]); prev=np.concatenate([[1.0],vals[:-1]])
 return vals/prev
def boot_p10(factors):
 rng=np.random.default_rng(20261211)
 draws=rng.choice(factors,size=(500,len(factors)),replace=True)
 terms=np.prod(draws,axis=1)
 return float(np.median(terms)),float(np.percentile(terms,10))
results={}
for sc in SCOPES:
 k=engine(mask_from(q1_by[sc]))
 # random control: same count from elig each month, seeds 1000-1029
 rterms=[]; rgross=[]; rturn=[]
 for sd in range(1000,1030):
  rng=np.random.default_rng(sd)
  picks={mo:rng.choice(elig_by[sc][mo],size=len(q1_by[sc][mo]),replace=False) for mo in months}
  rk=engine(mask_from(picks)); rterms.append(rk['net']); rgross.append(rk['gross']); rturn.append(rk['turn'])
 rterms=np.array(rterms)
 wr=weekly_rets(k['nnav']); mf=monthly_factors(k['nnav'])
 wmed,wp10=boot_p10(1+wr); mmed,mp10=boot_p10(mf)
 i23=max(i for i,t in enumerate(idx) if days[t][:4]<='2023')
 seg1=float(k['nnav'][i23]); seg2=float(k['nnav'][-1]/k['nnav'][i23])
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 elig_mean=float(np.mean([len(elig_by[sc][mo]) for mo in months]))
 q1_mean=float(np.mean([len(q1_by[sc][mo]) for mo in months]))
 inc=float(k['net']-np.median(rterms))
 lines=[k['net']>1.44, seg1>1 and seg2>1, wp10>1.0, inc>0.2, mp10>1.0]
 results[sc]=dict(k=k,seg1=seg1,seg2=seg2,wp10=wp10,wmed=wmed,mp10=mp10,mmed=mmed,
                  rmed=float(np.median(rterms)),rp10=float(np.percentile(rterms,10)),
                  rp90=float(np.percentile(rterms,90)),inc=inc,lines=lines,wt=wt,
                  nweeks=len(wr),elig_mean=elig_mean,q1_mean=q1_mean)
 print(f"FUNNEL {sc} elig_mean={elig_mean:.1f} q1_n_mean={q1_mean:.1f} formations={len(months)}")
 print(f"PORT {sc} daily_n={k['dn']:.1f} gross={k['gross']:.4f} net05={k['net']:.4f} maxDD_net={k['dd']:.4f} turnover={k['turn']:.4f} weekly_t={wt:+.4f} n_weeks={len(wr)}")
 print(f"RANDOM {sc} seeds=1000-1029 median={np.median(rterms):.4f} p10={np.percentile(rterms,10):.4f} p90={np.percentile(rterms,90):.4f} increment={inc:+.4f} gross_median={np.median(rgross):.4f} turnover_median={np.median(rturn):.4f}")
 print(f"BOOT {sc} weekly500 median={wmed:.4f} p10={wp10:.4f} monthly500 median={mmed:.4f} p10={mp10:.4f} monthly_factors={len(mf)} prod_monthly={np.prod(mf):.4f}")
 print(f"FIVELINE {sc} L1_net={k['net']:.4f}>1.44:{int(lines[0])} L2_seg21-23={seg1:.4f} seg24-26={seg2:.4f} both>1:{int(lines[1])} L3_weeklyboot_p10={wp10:.4f}>1:{int(lines[2])} L4_rand_inc={inc:+.4f}>0.2:{int(lines[3])} L5_monthlyboot_p10={mp10:.4f}>1:{int(lines[4])} score={sum(lines)}/5")
f=results['FULL']
print(f"ANCHOR FULL gross={f['k']['gross']:.4f} vs4229=2.6658 diff={f['k']['gross']-2.6658:+.4f} net05={f['k']['net']:.4f} vs4229=2.4461 diff={f['k']['net']-2.4461:+.4f} turnover={f['k']['turn']:.4f} vs4229=17.1900")
formal=int(all(results[sc]['lines'][i] for sc in SCOPES for i in range(5)))
print('TABLE scope net05 seg21-23 seg24-26 L3_weeklyboot_p10 rand_median rand_inc L5_monthlyboot_p10 score')
for sc in SCOPES:
 r=results[sc]
 print(f"ROW {sc} {r['k']['net']:.4f} {r['seg1']:.4f} {r['seg2']:.4f} {r['wp10']:.4f} {r['rmed']:.4f} {r['inc']:+.4f} {r['mp10']:.4f} {sum(r['lines'])}/5")
print('NOTE 五线阈值沿22预注册/548/2570(中位>1.44/两段均>1/p10>1/随机增量>0.2/重抽p10>1); Q1确定性组合无种子选票, L1中位=净终值, L3=周收益重抽500 p10(沿2570周重抽构造), L5=月因子重抽500 p10, 构造适配已在docstring事前写死, 阈值未改')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 终值偏高幅度未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/小票冲击成本(仅0.5%换手); 周/月重抽未保留日历相关性')
print(f'formal_pass={formal}')
