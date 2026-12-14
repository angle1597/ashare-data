"""2803 全市场主板等权基准重算(含退市)各年收益表: template 2786 EW口径, replication EW=1.3631 assert first.
未扣版=模板EW(日再平衡等权,无成本); 扣成本版=日换手*0.5%(往返口径: 单边换手tau, 卖+买各tau, 单边0.25% => 拖累0.5%*tau).
基准非策略, formal_pass=0."""
#!/usr/bin/env python3
import hashlib, json, os
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print("SHA 2 files OK")
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N}")
# ---- 模板EW口径(2786逐字): m_=main&finite(C)&V>0&~bad&t>0, 无isST/价过滤, 含退市(面板内有价有量即计) ----
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
cnt=m_.sum(1)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
a,bnd=di["2021-01-04"],di["2026-11-30"]
ew_eq=np.cumprod(1+mret[a:bnd+1])
print(f"EW window {days[a]}..{days[bnd]} days={bnd-a+1} EW={ew_eq[-1]:.4f} (须复现1.3631)")
assert round(float(ew_eq[-1]),4)==1.3631, f"REPLICATION FAIL {ew_eq[-1]:.4f}"
print("REPLICATION OK EW=1.3631")
# ---- 日换手tau: t日收盘漂移权重 -> t+1日目标等权(成员集S_{t+1}); tau=0.5*sum|target-drift| ----
# drift[t,i]=(1+Rc[t,i])/sum_{S_t}(1+Rc) for i in S_t else 0 ; target[t,i]=1/|S_{t+1}| for i in S_{t+1}
gross=np.where(m_,1+Rc,0.0); drift=gross/np.maximum(gross.sum(1,keepdims=True),1e-12)
target=np.zeros((T,N)); target[:-1]=np.where(m_[1:],1.0/np.maximum(cnt[1:],1)[:,None],0.0)
tau=0.5*np.abs(target-drift).sum(1)  # tau[t]=为t+1日收益付的换手; tau[bnd]不用
# 扣成本日收益: t>a时 factor=(1+mret[t])*(1-0.005*tau[t-1]); 首日a不扣建仓(声明); 逐年首日扣上年末换手 => 逐年连乘=全程
cost_drag=np.zeros(T); cost_drag[a+1:bnd+1]=0.005*tau[a:bnd]
net_ret=mret.copy(); net_ret[a:bnd+1]=(1+mret[a:bnd+1])*(1-cost_drag[a:bnd+1])-1
print(f"TURNOVER tau mean={tau[a:bnd].mean():.4f} med={np.median(tau[a:bnd]):.4f} p90={np.percentile(tau[a:bnd],90):.4f} max={tau[a:bnd].max():.4f} (单边/日)")
print(f"COST drag/day mean={cost_drag[a+1:bnd+1].mean():.6f} cum_factor={np.prod(1-cost_drag[a:bnd+1]):.4f}")
print(f"MEMBERS cnt start={cnt[a]} end={cnt[bnd]} mean={cnt[a:bnd+1].mean():.1f} min={cnt[a:bnd+1].min()} max={cnt[a:bnd+1].max()}")
print(f"ST-in-EW share mean={(m_&isST).sum(1)[a:bnd+1].mean()/cnt[a:bnd+1].mean():.4f} (模板EW不剔ST, 声明)")
def seg_stats(s,e):
 """s,e为日索引闭区间; 收益=prod(1+ret[s:e+1]) (含s日相对前收收益, 与模板EW一致)"""
 out={}
 for tag,ret in [('gross',mret),('net',net_ret)]:
  eq=np.cumprod(1+ret[s:e+1]); peak=np.maximum.accumulate(np.concatenate([[1.],eq]))
  dd=np.concatenate([[1.],eq])/peak-1
  out[tag]=dict(term=round(float(eq[-1]),4),ret_pct=round(float(eq[-1]-1),4),
   maxdd=round(float(dd.min()),4),
   dd_trough=days[s-1+int(np.argmin(dd))] if int(np.argmin(dd))>0 else days[s],
   daily_vol=round(float(ret[s:e+1].std(ddof=1)),4))
 # 周波动: ISO周末净值对数收益 std (周界同模板 wk_idx)
 wk={}
 for i in range(s,e+1):
  dt=pd.Timestamp(days[i]); wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
 widx=np.array([v[-1] for v in wk.values()])
 for tag,ret in [('gross',mret),('net',net_ret)]:
  eq=np.cumprod(1+ret[s:e+1]); w=np.diff(np.log(np.concatenate([[1.],eq[widx-s]])))
  out[tag].update(weeks=int(len(widx)),weekly_vol=round(float(w.std(ddof=1)),4),
   weekly_vol_ann=round(float(w.std(ddof=1)*np.sqrt(52)),4),
   weekly_mean=round(float(w.mean()),4))
 out.update(start=days[s],end=days[e],ndays=int(e-s+1),
  members_mean=round(float(cnt[s:e+1].mean()),1),
  tau_mean=round(float(tau[max(s-1,a):e].mean()),4) if e>max(s-1,a) else None)
 return out
res=dict(meta=dict(task='2803 全市场主板等权基准年度表',formal_pass=0,
 definition='EW模板2786: S_t=main&finite(C)&V>0&|R|<=0.25&t>0 (不剔ST/不设价下限, 面板内退市股有价有量日计入); mret=mean Rc[S_t], Rc=Cf前填收盘收益, |R|>0.25置0且剔除; 日再平衡等权',
 cost='未扣版=模板EW无成本; 扣成本版: tau_t=0.5*sum|1/|S_{t+1}|-drift_t|单边换手, 日拖累=0.5%*tau_{t-1} (0.5%为往返口径=单边0.25%x买卖各tau), factor=(1+mret)*(1-drag); 首日2021-01-04建仓不扣, 逐年首日扣上年末换手, 逐年连乘=全程',
 window='2021-01-04..2026-11-30, 逐年收益含该年首交易日相对上年末收盘收益; 2026为至11-30部分年',
 trials='1基准x2成本版, 无参数扫描; 累计未核实'))
res['full']=seg_stats(a,bnd)
res['seg21_23']=seg_stats(di['2021-01-04'],di['2023-12-29'])
res['seg24_26']=seg_stats(di['2024-01-02'],di['2026-11-30'])
res['yearly']={}
for y in range(2021,2027):
 ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
 res['yearly'][str(y)]=seg_stats(ds[0],ds[-1])
# 连乘校验
for tag in ('gross','net'):
 prod=float(np.prod([res['yearly'][str(y)][tag]['term'] for y in range(2021,2027)]))
 segp=res['seg21_23'][tag]['term']*res['seg24_26'][tag]['term']
 print(f"CHECK {tag} yearly_prod={prod:.4f} seg_prod={segp:.4f} full={res['full'][tag]['term']:.4f}")
def show(tag,s):
 print(f"{tag} {s['start']}..{s['end']} ndays={s['ndays']} members={s['members_mean']} tau={s['tau_mean']} "
  f"gross={s['gross']['term']:.4f}({s['gross']['ret_pct']:+.4f}) dd={s['gross']['maxdd']:.4f}@{s['gross']['dd_trough']} wkvol={s['gross']['weekly_vol']:.4f} ann={s['gross']['weekly_vol_ann']:.4f} "
  f"net={s['net']['term']:.4f}({s['net']['ret_pct']:+.4f}) dd={s['net']['maxdd']:.4f}@{s['net']['dd_trough']} wkvol={s['net']['weekly_vol']:.4f} ann={s['net']['weekly_vol_ann']:.4f} weeks={s['gross']['weeks']}")
show('FULL',res['full']); show('SEG21_23',res['seg21_23']); show('SEG24_26',res['seg24_26'])
for y in range(2021,2027): show(f'Y{y}',res['yearly'][str(y)])
print("formal_pass=0 (基准非策略, 对照组统一口径存档, 纸面only)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
