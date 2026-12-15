#!/usr/bin/env python3
"""4242 低价3-5元篮子五线+奇偶分半正式判定(4230口径扣成本,含退市暴露说明)。
复用4230: 本地面板 cache_full5_v2+bs_aligned_v2, 窗口2021-01-04..2026-11-30;
资格取t-1日PIT(有成交&非ST), 低价=Cf[t-1] in [3,5], 非低价=Cf[t-1]>5作对照;
t日等权再平衡, valid=C有限且|R|<=0.25(|R|>0.25记0, Cf前填粗复权);
成本=月度单边换手x0.5%月末扣(4230/4223口径), 终值/两段均扣成本后判定。
五线既有定义(单票种子篮子原版): 中位>1.44、两段2021-23/2024-26均>1、p10>1.0、
随机增量>0.2、重抽p10>1.0。本篮子为确定性日等权路径(无种子分布), 映射写死如下,
不改阈值: L1中位=扣成本终值>1.44; L2两段扣成本段终值均>1;
L3 p10=日收益iid重抽(1431日,10000次,种子0,总成本因子乘入)终值p10>1;
L4增量=低价扣成本终值-非低价(>5元同口径对照篮子)扣成本终值>0.2
(原版同日随机对照对日等权篮子会引入每日全换仓的额外换手, 故以同构造对照篮子替代并明示);
L5重抽p10=月度净因子整月重抽(71个月,10000次,种子1)终值p10>1。
全样本与代码末位奇/偶两半各单独五线判定; 任一半未全过 -> formal_pass=0, 降级观察,
不换分半方式、不扫价位阈值救活。试验计数=1(4230规格原样判定, 不扫参)。
退市暴露沿4230/4225事后定义(官方退市日未核实): 疑似退市/长缺席=全面板末60交易日无成交,
everST=观测期曾isST, union含长停>=20; 退市最终损失(末收盘后整理期/归零)未计入终值。"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 ndays={len(idx)} trial_count=1')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
elig_prev=np.zeros((T,N),bool); elig_prev[1:]=traded[:-1]&(~isST[:-1])
price_prev=np.full((T,N),np.nan); price_prev[1:]=Cf[:-1]
LOW=elig_prev&(price_prev>=3)&(price_prev<=5)
HIGH=elig_prev&(price_prev>5)
lastdig=np.array([int(s[-1]) if s[-1].isdigit() else -1 for s in syms])
for nm,M in [('LOW_3to5',LOW),('NONLOW_gt5',HIGH)]:
 sd=int(M[idx].sum()); sdv=int((M[idx]&valid[idx]).sum())
 print(f'FUNNEL {nm} stock_days_pit={sd} stock_days_valid_t={sdv} daily_n_valid={sdv/len(idx):.1f} unique_codes={int(M[idx].any(0).sum())}')
def ew(M):
 rets=[]; ns=[]; tm={}; pw=None; pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); nav=np.cumprod(1+rets)
 dd=float((np.concatenate([[1],nav])/np.maximum.accumulate(np.concatenate([[1],nav]))-1).min())
 # monthly net factors: gross monthly factor x (1-0.005*turnover_month); months sorted
 months=sorted(set(days[t][:7] for t in idx))
 mf={}
 for mo in months:
  ii=[i for i,t in enumerate(idx) if days[t][:7]==mo]
  mf[mo]=float(np.prod(1+rets[ii]))*(1-0.005*tm.get(mo,0.0))
 costfac=float(np.prod([1-0.005*v for v in tm.values()]))
 costfac1=float(np.prod([1-0.01*v for v in tm.values()]))
 seg={}
 for sname,years in [('2021-23',('2021','2022','2023')),('2024-26',('2024','2025','2026'))]:
  ii=[i for i,t in enumerate(idx) if days[t][:4] in years]
  cf=float(np.prod([1-0.005*v for mo,v in tm.items() if mo[:4] in years]))
  seg[sname]=float(np.prod(1+rets[ii]))*cf
 # net daily series for 10d rolling: cost factor spread as month-end charge on last day of month
 netrets=rets.copy()
 for mo in months:
  ii=[i for i,t in enumerate(idx) if days[t][:7]==mo]
  netrets[ii[-1]]=(1+netrets[ii[-1]])*(1-0.005*tm.get(mo,0.0))-1
 roll10=np.array([np.prod(1+netrets[i:i+10])-1 for i in range(len(netrets)-9)])
 return dict(dn=float(np.mean(ns)),gross=float(nav[-1]),net=float(nav[-1]*costfac),
  net_cost1=float(nav[-1]*costfac1),costfac=costfac,dd=dd,turn=float(sum(tm.values())),
  seg=seg,rets=rets,mf=mf,months=months,roll10max=float(roll10.max()*100),
  roll10ge50=float((roll10>=0.5).mean()*100))
def five(k,ctrl_net):
 rng=np.random.default_rng(0)
 samp=rng.choice(k['rets'],size=(10000,len(k['rets'])),replace=True)
 term_d=np.prod(1+samp,axis=1)*k['costfac']
 p10_d=float(np.percentile(term_d,10)); med_d=float(np.median(term_d))
 mvals=np.array([k['mf'][mo] for mo in k['months']])
 rng1=np.random.default_rng(1)
 sampm=rng1.choice(mvals,size=(10000,len(mvals)),replace=True)
 term_m=np.prod(sampm,axis=1)
 p10_m=float(np.percentile(term_m,10)); med_m=float(np.median(term_m))
 inc=k['net']-ctrl_net
 lines=[k['net']>1.44, (k['seg']['2021-23']>1 and k['seg']['2024-26']>1),
        p10_d>1.0, inc>0.2, p10_m>1.0]
 return dict(p10_d=p10_d,med_d=med_d,p10_m=p10_m,med_m=med_m,inc=inc,lines=lines,npass=int(sum(lines)))
CTRL=ew(HIGH)
print(f"CTRL NONLOW_gt5 daily_n={CTRL['dn']:.1f} gross={CTRL['gross']:.4f} net_cost0.5={CTRL['net']:.4f} maxDD_gross={CTRL['dd']:.4f} turnover={CTRL['turn']:.4f} seg2021-23_net={CTRL['seg']['2021-23']:.4f} seg2024-26_net={CTRL['seg']['2024-26']:.4f}")
# parity control nets for half increment (same-parity nonlow)
ctrl_par={}
for par,pm in [('odd',lastdig%2==1),('even',lastdig%2==0)]:
 c=ew(HIGH&pm[None,:]); ctrl_par[par]=c
 print(f"CTRL NONLOW_{par} daily_n={c['dn']:.1f} gross={c['gross']:.4f} net_cost0.5={c['net']:.4f} turnover={c['turn']:.4f}")
RESULTS={}
for nm,M,ctrl in [('LOW_full',LOW,CTRL['net']),
                  ('LOW_odd',LOW&(lastdig%2==1)[None,:],ctrl_par['odd']['net']),
                  ('LOW_even',LOW&(lastdig%2==0)[None,:],ctrl_par['even']['net'])]:
 k=ew(M); f=five(k,ctrl); RESULTS[nm]=(k,f)
 print(f"BASKET {nm} daily_n={k['dn']:.1f} gross={k['gross']:.4f} net_cost0.5={k['net']:.4f} net_cost1.0={k['net_cost1']:.4f} maxDD_gross={k['dd']:.4f} turnover={k['turn']:.4f} seg2021-23_net={k['seg']['2021-23']:.4f} seg2024-26_net={k['seg']['2024-26']:.4f} roll10d_net_max%={k['roll10max']:+.4f} roll10d_ge50_share%={k['roll10ge50']:.4f}")
 print(f"FIVE {nm} L1_net_terminal={k['net']:.4f}>1.44:{int(f['lines'][0])} L2_seg2021-23={k['seg']['2021-23']:.4f} seg2024-26={k['seg']['2024-26']:.4f} both>1:{int(f['lines'][1])} L3_p10_dailyboot={f['p10_d']:.4f}>1:{int(f['lines'][2])} (boot_median={f['med_d']:.4f}) L4_increment_vs_nonlow={f['inc']:+.4f}>0.2:{int(f['lines'][3])} L5_p10_monthboot={f['p10_m']:.4f}>1:{int(f['lines'][4])} (boot_median={f['med_m']:.4f}) pass={f['npass']}/5")
# delist exposure (4230 ex-post definitions)
last_idx=np.where(traded.any(0),T-1-np.argmax(traded[::-1],axis=0),-1)
suspected=last_idx<=T-1-60
everST=isST.any(0)
maxgap=np.zeros(N,dtype=int)
for j in range(N):
 ii=np.where(traded[:,j])[0]
 if len(ii)>1: maxgap[j]=np.diff(ii).max()
longhalt=maxgap>=20
union=suspected|everST|longhalt
print(f"RISK_UNIVERSE codes={N} suspected={int(suspected.sum())}({suspected.mean()*100:.4f}%) everST={int(everST.sum())}({everST.mean()*100:.4f}%) longhalt20={int(longhalt.sum())}({longhalt.mean()*100:.4f}%) union={int(union.sum())}({union.mean()*100:.4f}%) panel_end={days[-1]}")
def future_any(flag,h=250):
 cs=np.cumsum(flag[::-1],axis=0)[::-1]
 fut=np.zeros_like(flag)
 for t in range(T):
  a=t+1; bb=min(T,t+1+h)
  if a<bb: fut[t]=(cs[a]-(cs[bb] if bb<T else 0))>0
 return fut
futST=future_any(isST); futSub3=future_any(traded&(Cf<3))
for nm,M in [('LOW_full',LOW),('LOW_odd',LOW&(lastdig%2==1)[None,:]),('LOW_even',LOW&(lastdig%2==0)[None,:]),('NONLOW_gt5',HIGH)]:
 codes=np.where(M[idx].any(0))[0]; sd=int((M[idx]&valid[idx]).sum())
 for gname,g in [('suspected',suspected),('everST',everST),('union',union)]:
  uc=int(g[codes].sum()); sdh=int((M[idx]&valid[idx]&g[None,:]).sum())
  print(f"RISK {nm} {gname} unique_codes={uc}/{len(codes)}({uc/len(codes)*100:.4f}%) stock_days={sdh}/{sd}({sdh/sd*100:.4f}%)")
 mm=M[idx]&valid[idx]; tot=int(mm.sum())
 for gname,F in [('ST_within250d',futST),('sub3_within250d',futSub3)]:
  h=int((mm&F[idx]).sum()); print(f"FATE {nm} {gname} stock_days={h}/{tot}({h/tot*100:.4f}%) (事后,面板末端截断)")
full_pass=RESULTS['LOW_full'][1]['npass']==5
odd_pass=RESULTS['LOW_odd'][1]['npass']==5
even_pass=RESULTS['LOW_even'][1]['npass']==5
formal=int(full_pass and odd_pass and even_pass)
print(f"VERDICT full_pass={int(full_pass)} odd_pass={int(odd_pass)} even_pass={int(even_pass)} formal_pass={formal} (未全过=降级观察,不报过线候选,不换分半/不扫阈值救活)")
print("NOTE 未核实: 官方退市日/退市最终损失(末收盘后整理期归零未计,真实低价终值只会更低,幅度未核实); 粗复权vs精确复权; 收盘成交与封板不可成交未建模; 0.5%月度换手成本为4230近似,低价股真实滑点/最小价位冲击未核实; 日等权417只量级篮子非单票十日+50%选股器; L3/L5重抽为收益序列重抽,非原版种子/交易重抽,映射已明示")
print(f"formal_pass={formal}")
