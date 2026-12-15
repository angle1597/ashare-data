#!/usr/bin/env python3
"""4223 全主板等权基准重算2021-01~2026-11, 与W4/冷门池逐年对照, 复核K2口径一致(formal_pass=0, 基准项)。
等权=K2三口径(4104): 每日等权再平衡, valid=C finite且|R|<=0.25(|R|>0.25记0, Cf前向填充粗复权);
 ALL不滤ST/价; FILT=当日~isST且Cf>=3(含前视, 沿4104/4157); PIT=资格取t-1(有成交&非ST&Cf>=3)。
 成本版=月度单边换手x0.5%月末扣(4104口径)。窗口2021-01-04..2026-11-30。
W4=4221中心格同定义移植到v2面板全窗: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3,
 t+1开盘gap[-4%,-3%]买t+2收盘卖, net=gross-0.5%; 逐年按入场年, 终值=逐笔复利prod(1+net)(忽略重叠,非组合)。
冷门池=冷门D(18w-work/04_cold.py规则移植v2面板): 主板,价>=3,st_cnt250<3,bad60==0,nhist>=120,
 r20截面分位>0.6,amt20分位<=0.2,off60分位<=0.2; 8槽x10日,lag1,成本0.5%,种子0-29;
 逐年=每种子年末NAV/上年末NAV的30种子中位。注:04_cold原用旧cache_full5+疑似ST代理,无eps过滤,与定稿草稿口径差标注。
数据源仅本地 cache_full5_v2.npz + bs_aligned_v2.npz。试验计数=1(基准重算,不扫参)。"""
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
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
YEARS=['2021','2022','2023','2024','2025','2026']
# ---------- EW (K2) ----------
def ew(mask_fn):
 rets=[]; ns=[]; tm={}; pw=None; pt=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); nav=np.cumprod(1+rets)
 dd=float((np.concatenate([[1],nav])/np.maximum.accumulate(np.concatenate([[1],nav]))-1).min())
 yearly={y:float(np.prod(1+rets[[i for i,t in enumerate(idx) if days[t][:4]==y]])) for y in YEARS}
 f=1.0
 for mo,to in tm.items(): f*=(1-0.005*to)
 return dict(days=len(idx),dn=float(np.mean(ns)),gross=float(nav[-1]),cost05=float(nav[-1]*f),dd=dd,yearly=yearly,turn=float(sum(tm.values())))
masks={'ALL':lambda t:np.ones(N,bool),'FILT':lambda t:(~isST[t])&(Cf[t]>=3),
 'PIT':lambda t:np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)}
EW={}
for nm,mf in masks.items():
 k=ew(mf); EW[nm]=k
 print(f"EW {nm} days={k['days']} daily_n={k['dn']:.1f} gross={k['gross']:.4f} cost0.5={k['cost05']:.4f} maxDD={k['dd']:.4f} turnover={k['turn']:.4f}")
 print(f"EW_YEARLY {nm} "+" ".join(f"{y}={k['yearly'][y]:.4f}" for y in YEARS)+f" prod_yearly={np.prod(list(k['yearly'].values())):.4f}")
print(f"K2_CHECK FILT_gross={EW['FILT']['gross']:.4f} vs4157/4104_anchor=1.5202 diff={EW['FILT']['gross']-1.5202:+.4f}")
print(f"K2_CHECK FILT_cost0.5={EW['FILT']['cost05']:.4f} vs4157=1.4140 diff={EW['FILT']['cost05']-1.4140:+.4f} vs4104=1.4123 diff={EW['FILT']['cost05']-1.4123:+.4f} (1.4140-1.4123=0.0017月末扣费分组口径,沿4104未核实)")
print(f"K2_CHECK ALL_gross={EW['ALL']['gross']:.4f} vs4104=1.3631 diff={EW['ALL']['gross']-1.3631:+.4f} PIT_gross={EW['PIT']['gross']:.4f} vs4104=1.3400 diff={EW['PIT']['gross']-1.3400:+.4f}")
# ---------- W4 full window on v2 panel ----------
ret=np.full((T,N),np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=np.isfinite(ret)&(ret>=0.098)
from numpy.lib.stride_tricks import sliding_window_view as sw
lo60=np.full((T,N),np.nan); hi60=np.full((T,N),np.nan)
lo60[59:]=np.nanmin(sw(C,60,axis=0),axis=2); hi60[59:]=np.nanmax(sw(C,60,axis=0),axis=2)
rp60=(C-lo60)/np.where(hi60-lo60==0,np.nan,hi60-lo60)
trades=[]; funnel=dict(limit_first=0,nonST_price3=0,rp60=0,band=0)
for ti in range(2,T-2):
 if not ('2021-01-01'<=days[ti+1]<='2026-11-30'): continue
 lim=limit[ti]&~limit[ti-1]&~limit[ti-2]; funnel['limit_first']+=int(lim.sum())
 ok=lim&(~isST[ti])&(C[ti]>=3); funnel['nonST_price3']+=int(ok.sum())
 ok2=ok&np.isfinite(rp60[ti])&(rp60[ti]<=0.5); funnel['rp60']+=int(ok2.sum())
 gap=O[ti+1]/C[ti]-1; band=ok2&np.isfinite(gap)&(gap>=-0.04)&(gap<=-0.03); funnel['band']+=int(band.sum())
 for j in np.where(band)[0]:
  if all(np.isfinite(x) and x>0 for x in (O[ti+1,j],C[ti+1,j],C[ti+2,j])):
   trades.append((days[ti+1],syms[j],float(C[ti+2,j]/O[ti+1,j]-1-0.005)))
trades.sort()
print(f"W4_FUNNEL {funnel} trades={len(trades)} entry={trades[0][0]}..{trades[-1][0]} src=v2面板(4221为data-3y 2024起,口径同定义不同数据源)")
W4={}
cum=1.0
for y in YEARS:
 g=[x[2] for x in trades if x[0][:4]==y]; term=float(np.prod(1+np.array(g))) if g else float('nan'); cum*=term if g else 1
 W4[y]=(len(g),float(np.mean(g))*100 if g else float('nan'),term,cum)
 print(f"W4_YEARLY {y} n={len(g)} net_mean%={W4[y][1]:+.4f} term_seq={term:.4f} cum={cum:.4f}")
g=np.array([x[2] for x in trades])
print(f"W4_ALL n={len(g)} net_mean%={g.mean()*100:+.4f} term_seq={np.prod(1+g):.4f}")
# ---------- Cold D (04_cold rule on v2) ----------
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001); lu=traded&(R>=0.095)
st5=traded&(np.abs(R)>=0.048)&(np.abs(R)<=0.052)&(((R>0)&(Cf>=Hf*0.999))|((R<0)&(Cf<=Lf*1.001)))
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
st_cnt=rsum(st5,250); bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full((T,N),np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60f=np.full((T,N),np.nan); hi60f[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60f-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(st_cnt<3)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P=np.full((T,N),np.nan)
 for t in range(T):
  ii=np.where(elig[t])[0]
  if len(ii)<300: continue
  o=np.argsort(np.argsort(x[t,ii])); P[t,ii]=(o+0.5)/len(ii)
 return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
s=idx[0]; e=idx[-1]
cand_n=[int(mask[t].sum()) for t in range(s,e)]
print(f"COLD cand_per_day median={float(np.median(cand_n)):.1f} mean={np.mean(cand_n):.1f} days0={sum(1 for c in cand_n if c==0)}/{len(cand_n)} rule=04_cold移植v2(疑似ST代理st_cnt<3,无eps过滤,非定稿草稿全口径)")
cands=[None]*T
for t in range(s,e):
 ii=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
 if len(ii): cands[t]=ii
def run_cold(seed):
 rng=np.random.default_rng(seed); K,Hd,cost=8,10,0.005
 cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; eq=np.zeros(e-s+1); ntr=0
 for t in range(s,e+1):
  for j in range(K):
   i=hold[j]
   if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
    cap[j]*=(P[t,i]/P[ent[j],i]-cost); hold[j]=-1; ntr+=1
  if t<e and cands[t] is not None:
   free=[j for j in range(K) if hold[j]<0]
   if free:
    held={h for h in hold if h>=0}; cl=[i for i in cands[t] if i not in held]
    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
  v=cap.copy()
  for j in range(K):
   if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
  eq[t-s]=v.sum()
 return eq,ntr
eqs=[]; ntrs=[]
for seed in range(30):
 eq,ntr=run_cold(seed); eqs.append(eq); ntrs.append(ntr)
eqs=np.array(eqs)
print(f"COLD_ALL seeds=30 terminal_median={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} trades_median={float(np.median(ntrs)):.1f} vs草稿引用2.34(0.5%成本30种子中位,旧面板/口径差未核实)")
# yearly NAV factor per seed: year-end eq / prior year-end eq (2021 from 1.0 at s-1 conceptually eq start)
year_end={y:max(t for t in idx if days[t][:4]==y) for y in YEARS}
prev=None; COLD={}
for y in YEARS:
 ye=eqs[:,year_end[y]-s]; base=np.ones(30) if prev is None else eqs[:,prev-s]
 fac=ye/base; COLD[y]=float(np.median(fac))
 print(f"COLD_YEARLY {y} factor_median={np.median(fac):.4f} p10={np.percentile(fac,10):.4f} p90={np.percentile(fac,90):.4f} cum_median={np.median(ye):.4f} year_end={days[year_end[y]]}")
 prev=year_end[y]
# ---------- side-by-side ----------
print("TABLE year EW_ALL EW_FILT EW_PIT W4_n W4_term_seq COLD_factor_median (2026为至11-30部分年; W4逐笔复利忽略重叠; 冷门30种子中位)")
for y in YEARS:
 print(f"ROW {y} {EW['ALL']['yearly'][y]:.4f} {EW['FILT']['yearly'][y]:.4f} {EW['PIT']['yearly'][y]:.4f} n={W4[y][0]} {W4[y][2]:.4f} {COLD[y]:.4f}")
print(f"ROW ALL {EW['ALL']['gross']:.4f} {EW['FILT']['gross']:.4f} {EW['PIT']['gross']:.4f} n={len(g)} {np.prod(1+g):.4f} {np.median(eqs[:,-1]):.4f}")
print("NOTE 口径不可直接比终值量级: 等权=每日全仓再平衡组合; W4=逐笔全仓顺序复利(重叠未扣资金占用,笔数放大成本); 冷门=8槽组合30种子中位。逐年方向对照为主。")
print("NOTE 未核实: 粗复权(Cf前填)vs精确复权; 涨停9.8%近似; 冷门v2移植与草稿2.34差因; 4157原文未在本地(锚点经任务/4104转引)。")
print("formal_pass=0")
