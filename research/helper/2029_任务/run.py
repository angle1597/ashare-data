#!/usr/bin/env python3
"""2029 等权归零11只末价>=3退市票身份核查.
沿2023: v2面板1500x3446, 窗2021-01-04~2026-11-30, FILT=点时非ST且Cf>=3且valid,
候选=最后有价日距窗末>60交易日, 末日在FILT者=11只. 本项逐只核:
meta.csv(name/ipoDate/outDate/type/status)+delisted.json日期+面板OHLCV/isST/amt字段.
仓库已有字段无退市类型/回收率字段(公告类型未核实,不猜); 只按字段证据分:
 A组=末日真实成交(V>0,amt>0)且窗内从未isST; B组=末日前isST段刚结束/末段价平量缺(伪入池嫌疑).
归零界: 全11归零(2023上界) / 仅A组9只归零(剔B组伪事件后的上界) / 零归零(下界,回收未核实).
成本沿2023月换手法. 无参数搜索,纸面计算."""
import hashlib, numpy as np, json, csv
from datetime import date
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
checks=[]
def ck(n,ok): checks.append((n,bool(ok))); print(f"CHECK {n}: {'PASS' if ok else 'FAIL'}")
ck('sha_cache',sha(f'{W}/data/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605')
ck('sha_bs',sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')
d=np.load(f'{W}/data/cache_full5_v2.npz'); C=d['C'].astype(float); V=d['V'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
b=np.load(f'{W}/bs_aligned_v2.npz'); IS=b['isST'].astype(bool); AMT=b['amt'].astype(float)
ck('align',b['days'].tolist()==days and b['syms'].tolist()==syms)
T,N=C.shape; di={x:i for i,x in enumerate(days)}; s,e=di['2021-01-04'],di['2026-11-30']
yrs=np.array([int(x[:4]) for x in days])
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
FILT=valid&~IS&(Cf>=3)
last=np.array([np.max(np.where(np.isfinite(C[:,j]))[0]) if np.isfinite(C[:,j]).any() else -1 for j in range(N)])
cand=np.where((last>=s)&(e-last>60))[0]
hits=[j for j in cand if FILT[last[j],j]]
ge3=[j for j in cand if C[last[j],j]>=3]
print(f"FUNNEL panel {T}x{N} window {days[s]}..{days[e]} cand_tail60={len(cand)} lastprice>=3={len(ge3)} inFILT_lastday={len(hits)}")
print("GE3_NOT_IN_FILT: "+" ".join(f"{syms[j]}:{days[last[j]]}:{C[last[j],j]:.2f}:isST={bool(IS[last[j],j])}" for j in ge3 if j not in hits))
meta={r['code'].replace('.',''):r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}
delist=json.load(open(f'{W}/delisted.json'))
print(f"META_FIELDS {list(next(iter(meta.values())).keys())} (无退市类型/回收字段)")
rows=[]
for j in sorted(hits,key=lambda j:last[j]):
 code=syms[j]; L=int(last[j]); m=meta.get(code,{})
 seg=[]; t=0
 while t<T:
  if IS[t,j]:
   a=t
   while t<T and IS[t,j]: t+=1
   seg.append(f"{days[a]}..{days[t-1]}")
  else: t+=1
 priced=np.where(np.isfinite(C[:L+1,j]))[0]
 flat=0
 for t in range(L,0,-1):
  if C[t,j]==C[L,j]: flat+=1
  else: break
 vpos=np.where(np.isfinite(V[:L+1,j])&(V[:L+1,j]>0))[0]
 lastv=days[vpos[-1]] if len(vpos) else 'none'
 gap=(date.fromisoformat(m['outDate'])-date.fromisoformat(days[L])).days if m.get('outDate') else -1
 grp='A' if (np.isfinite(V[L,j]) and V[L,j]>0 and not seg) else 'B'
 r20=C[L,j]/C[priced[-21],j]-1 if len(priced)>20 else float('nan')
 rows.append(dict(code=code,name=m.get('name','?'),L=L,grp=grp,sel=int(FILT[L].sum())))
 print(f"STOCK {code} {m.get('name','?')} grp={grp} last={days[L]} lastprice={C[L,j]:.2f} outDate={m.get('outDate')} "
       f"delisted_json={delist.get(code)} gap_cal_days={gap} meta_status={m.get('status')} meta_type={m.get('type')} "
       f"isST_last={bool(IS[L,j])} isST_segs={seg if seg else 'none'} V_last={V[L,j]} amt_last={AMT[L,j]:.0f} "
       f"last_Vpos_day={lastv} flat_tail_days={flat} ret20_priced={r20:+.4f} sel_n={int(FILT[L].sum())} "
       f"weight={1/FILT[L].sum():.6f} delist_type=未核实 recovery=未核实")
ck('hits11',len(hits)==11)
ck('all_lastprice_ge3',all(C[last[j],j]>=3 for j in hits))
ck('meta_outdate_eq_delisted_json',all(meta[syms[j]]['outDate']==delist.get(syms[j]) for j in hits))
ck('meta_status0_all',all(meta[syms[j]]['status']=='0' for j in hits))
A=[r for r in rows if r['grp']=='A']; B=[r for r in rows if r['grp']=='B']
print(f"GROUPS A_real_traded_neverST={len(A)} {[r['code'] for r in A]} B_flat_STseg_ended={len(B)} {[r['code'] for r in B]}")
# replicate 2023 FILT dy + monthly turnover cost, zero variants
sel=FILT[s:e+1]; dy=np.array([Rc[s+i,sel[i]].mean() for i in range(e-s+1)])
turn=np.zeros(e-s+1)
for i in range(e-s):
 w=np.zeros(N); w[sel[i]]=(1/sel[i].sum())*(1+Rc[s+i,sel[i]])/(1+dy[i])
 tg=np.zeros(N); tg[sel[i+1]]=1/max(sel[i+1].sum(),1); turn[i]=.5*np.abs(w-tg).sum()
months={}
for i in range(e-s): months[days[s+i][:7]]=months.get(days[s+i][:7],0)+turn[i]
def apply_cost(dyv,rate):
 eq=np.cumprod(1+dyv).copy()
 for i in range(len(dyv)-1):
  if days[s+i][:7]!=days[s+i+1][:7]: eq[i:]*=(1-rate*months[days[s+i][:7]])
 return float(eq[-1])
def variant(name,evrows):
 dz=dy.copy(); fac=1.0
 for r in evrows:
  i=r['L']-s; dz[i+1]=(1+dy[i+1])*(1-1/r['sel'])-1; fac*=1-1/r['sel']
 eq=np.cumprod(1+dz); term=float(eq[-1]); dd=float((eq/np.maximum.accumulate(eq)-1).min())
 seg1=float(np.prod(1+dz[yrs[s:e+1]<=2023])); seg2=float(np.prod(1+dz[yrs[s:e+1]>=2024]))
 by={y:float(np.prod(1+dz[yrs[s:e+1]==y])) for y in range(2021,2027)}
 fri=[i for i in range(len(dz)) if date.fromisoformat(days[s+i]).weekday()==4]
 wk=eq[fri[1:]]/eq[fri[:-1]]-1; wt=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))))
 costs=[apply_cost(dz,r) for r in(.0025,.005,.01)]
 print(f"{name}: n_events={len(evrows)} zero_factor={fac:.6f} terminal_gross={term:.4f} cost025={costs[0]:.4f} "
       f"cost05={costs[1]:.4f} cost1={costs[2]:.4f} maxDD={dd:.4f} seg21-23={seg1:.4f} seg24-26={seg2:.4f} "
       f"by_year="+" ".join(f"{y}:{v:.4f}" for y,v in by.items())+f" weekly_t={wt:.2f} n_weeks={len(wk)}")
 return costs[1],term
c_orig=variant('orig_zero0',[])
c_11=variant('zero11_2023upper',rows)
c_A=variant('zeroA9_only',A)
c_B=variant('zeroB2_only',B)
print(f"BOUNDS cost05 orig={c_orig[0]:.4f} zero11={c_11[0]:.4f} zeroA9={c_A[0]:.4f} zeroB2={c_B[0]:.4f}")
print(f"WIDTH cost05 before={c_orig[0]-c_11[0]:.4f} after_excl_B={c_orig[0]-c_A[0]:.4f} "
      f"narrowed_by={c_A[0]-c_11[0]:.4f} narrowed_pct={(c_A[0]-c_11[0])/(c_orig[0]-c_11[0])*100:.2f}%")
ck('replicate_orig_cost05_1.4140',abs(c_orig[0]-1.4140)<0.0005)
ck('replicate_zero11_cost05_1.4085',abs(c_11[0]-1.4085)<0.0005)
ck('A9_between',c_11[0]<c_A[0]<c_orig[0])
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)}")
assert all(v for _,v in checks)
print('2029 DONE')
