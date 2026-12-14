"""2808 前视偏差审计: 固定种子抽20笔W4中盘83信号, 逐笔逐字段核已知时点.
模板2786口径复现247/83后抽样; 2736索引级审计的逐笔增量. 只诊断, formal_pass=0.
判定基准两档: (A)信号日s收盘前 (B)入场日en=s+1开盘竞价决策前. s收盘字段对A为否、对B为是, 不算前视;
带宽用O[en]只在en开盘已知, 若宣称s晚定票则为前视, en晨决策则为执行条件."""
#!/usr/bin/env python3
import hashlib, json, os
from datetime import datetime
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
SEED=2808; NSAMP=20
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
print("SHA 3 files OK")
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; valid=np.isfinite(C)&~bad
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N}")
# PIT liqaShare (同2786): pubDate -> 首个>pubDate的交易日生效, 前向填充; 保留逐条记录供逐笔溯源
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
liqa=np.full((T,N),np.nan); recs={}  # sym -> list of (eff_t, pubDate, statDate, liqa)
for code,pub,stat,liq in zip(fin.sym,fin.pubDate,fin.statDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 recs.setdefault(code,[]).append((t,str(pub)[:10],str(stat)[:10],float(liq)))
 if t>=T: continue
 liqa[t,i]=liq
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=close_bs[:-1]*liqa[1:]
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); ok=elig&np.isfinite(cap)&(cap>0)
 q1=q2=None
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3])
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert,q1,q2,int(ok.sum())
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
LU=valid&(R>=0.095)
TERT=np.full((T,N),-1,dtype=np.int8); TERT_Q={}
for s in range(a-1,bnd):
 TT,q1,q2,nok=tertile(main&valid[s]&~isST[s]&(Cf[s]>=3),CAP_NEW[s]); TERT[s]=TT; TERT_Q[s]=(q1,q2,nok)
cand=[]
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  i=int(i)
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  if not (0.96<=O[en,i]/Cf[s,i]<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  cand.append(dict(en=en,i=i,x=x,s=s,tert_new=int(TERT[s,i])))
print(f"W4 funnel cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} (2786应为247/186)")
assert len(cand)==247
mid=[c for c in cand if c['tert_new']==1]
print(f"MID n={len(mid)} entrydays={len(set(c['en'] for c in mid))} (2786应为83/70)")
assert len(mid)==83
# 固定种子抽20 (无放回), 按信号日排序呈现, 保留原始下标
rng=np.random.default_rng(SEED)
idx=sorted(rng.choice(len(mid),size=NSAMP,replace=False).tolist())
samp=sorted((mid[j] for j in idx),key=lambda c:(c['s'],syms[c['i']]))
print(f"SAMPLE seed={SEED} n={NSAMP} mid_idx={idx}")
rows=[]
for k,c in enumerate(samp,1):
 s,en,i=c['s'],c['en'],c['i']; sym=syms[i]
 # LU: R[s]=Cf[s]/Cf[s-1]-1; 查Cf是否=原始C (前向填充污染)
 lu=dict(R_s=round(float(R[s,i]),6),R_s_1=round(float(R[s-1,i]),6),LU_s=bool(LU[s,i]),LU_s_1=bool(LU[s-1,i]),
   C_s_finite=bool(np.isfinite(C[s,i])),C_s_1_finite=bool(np.isfinite(C[s-1,i])),C_s_2_finite=bool(np.isfinite(C[s-2,i])),
   Cf_eq_C_s=bool(Cf[s,i]==C[s,i]),Cf_eq_C_s_1=bool(np.isfinite(C[s-1,i]) and Cf[s-1,i]==C[s-1,i]),
   known_at='s_close',before_s_close=False,before_en_open=True)
 # rp60: 手工截断重算 [s-59,s] 原始H/L, 与面板RP60比对 (证明不含s之后)
 lo=max(0,s-59); hx=np.nanmax(H[lo:s+1,i]); lx=np.nanmin(L[lo:s+1,i])
 rp_manual=float((Cf[s,i]-lx)/max(hx-lx,1e-12))
 rp=dict(rp60=round(float(RP60[s,i]),6),rp60_manual_trunc=round(rp_manual,6),
   match=bool(abs(rp_manual-RP60[s,i])<1e-12),win=f"{days[lo]}..{days[s]}",win_len=int(s-lo+1),
   H_s_finite=bool(np.isfinite(H[s,i])),L_s_finite=bool(np.isfinite(L[s,i])),
   known_at='s_close(H/L/Cf含s)',before_s_close=False,before_en_open=True)
 # isST: 戳义未核实; 查s-1/s/s+1及近20日翻转
 flips=[days[t] for t in range(max(1,s-20),min(T,s+21)) if isST[t,i]!=isST[t-1,i]]
 st=dict(isST_s_1=bool(isST[s-1,i]),isST_s=bool(isST[s,i]),isST_s_1next=bool(isST[s+1,i]) if s+1<T else None,
   flips_pm20d=flips,known_at='未核实(戳义:当日状态/生效日不明)',before_s_close='未核实',before_en_open='未核实')
 # Cf>=3
 cf=dict(Cf_s=round(float(Cf[s,i]),4),ge3=bool(Cf[s,i]>=3),Cf_eq_C_s=bool(Cf[s,i]==C[s,i]),
   known_at='s_close',before_s_close=False,before_en_open=True)
 # CAP_new liqaShare pubDate 溯源: 生效t<=s的最后一条 + 下一条(未来,应被排除)
 rr=recs.get(sym,[]); past=[r for r in rr if r[0]<=s]; fut=[r for r in rr if r[0]>s]
 last=past[-1] if past else None; nxt=fut[0] if fut else None
 cap_recomp=float(close_bs[s-1,i]*liqa[s,i]) if np.isfinite(close_bs[s-1,i]) and np.isfinite(liqa[s,i]) else float('nan')
 q1,q2,nok=TERT_Q[s]
 cap=dict(cap_new=float(CAP_NEW[s,i]),recomp_match=bool(np.isfinite(cap_recomp) and abs(cap_recomp-CAP_NEW[s,i])<1e-6*max(1,abs(CAP_NEW[s,i]))),
   close_bs_s_1=float(close_bs[s-1,i]) if np.isfinite(close_bs[s-1,i]) else None,
   liqa_s=float(liqa[s,i]) if np.isfinite(liqa[s,i]) else None,
   liqa_src_pubDate=last[1] if last else None,liqa_src_statDate=last[2] if last else None,
   liqa_src_eff_day=days[last[0]] if last and last[0]<T else None,
   liqa_src_eq_panel=bool(last and abs(last[3]-liqa[s,i])<1e-9*max(1,abs(liqa[s,i]))),
   pub_before_s=bool(last and last[1]<days[s]),pub_eq_s=bool(last and last[1]==days[s]),
   pub_to_s_days=int((datetime.strptime(days[s],'%Y-%m-%d')-datetime.strptime(last[1],'%Y-%m-%d')).days) if last else None,
   next_pubDate=nxt[1] if nxt else None,next_eff_day=days[nxt[0]] if nxt and nxt[0]<T else None,
   tert=int(TERT[s,i]),tert_q1=float(q1),tert_q2=float(q2),tert_universe_n=nok,
   known_at='liqa/close_bs[s-1]:s前已知; 三分位档界:全市场s收盘后',before_s_close='部分(liqa是/档界否)',before_en_open=True)
 # 带宽: O[en]/Cf[s]
 bw=dict(entry_day=days[en],open_en=float(O[en,i]),ratio=round(float(O[en,i]/Cf[s,i]),6),
   in_band=bool(0.96<=O[en,i]/Cf[s,i]<=0.97),
   known_at='en_open_auction',before_s_close=False,before_en_open='竞价时点本身(09:25后/开盘价定格时)')
 row=dict(k=k,sym=sym,signal_day=days[s],entry_day=days[en],exit_day=days[c['x']],
   LU=lu,rp60=rp,isST=st,Cf_ge3=cf,CAP_new=cap,bandwidth=bw)
 rows.append(row)
 print(f"#{k:02d} {sym} s={days[s]} en={days[en]} R_s={lu['R_s']:+.4f} R_s-1={lu['R_s_1']:+.4f} CfEqC={lu['Cf_eq_C_s']}/{lu['Cf_eq_C_s_1']} "
   f"rp60={rp['rp60']:.4f} truncMatch={rp['match']} isST={st['isST_s']} flips20={len(flips)} Cf={cf['Cf_s']} "
   f"liqaPub={cap['liqa_src_pubDate']}({cap['pub_to_s_days']}d前,eq={cap['liqa_src_eq_panel']}) nextPub={cap['next_pubDate']} "
   f"tert={cap['tert']} capMatch={cap['recomp_match']} bw={bw['ratio']:.4f}in={bw['in_band']}")
def cnt(f): return int(sum(1 for r in rows if f(r)))
summary=dict(
 n=len(rows),
 LU_s_all=cnt(lambda r:r['LU']['LU_s']),LU_s_1_none=cnt(lambda r:not r['LU']['LU_s_1']),
 Cf_eq_C_s=cnt(lambda r:r['LU']['Cf_eq_C_s']),Cf_eq_C_s_1=cnt(lambda r:r['LU']['Cf_eq_C_s_1']),
 C_s_1_finite=cnt(lambda r:r['LU']['C_s_1_finite']),
 rp60_trunc_match=cnt(lambda r:r['rp60']['match']),
 isST_s_false=cnt(lambda r:not r['isST']['isST_s']),isST_flips_pm20d=cnt(lambda r:len(r['isST']['flips_pm20d'])>0),
 Cf_ge3_all=cnt(lambda r:r['Cf_ge3']['ge3']),
 liqa_pub_before_s=cnt(lambda r:r['CAP_new']['pub_before_s']),liqa_pub_eq_s=cnt(lambda r:r['CAP_new']['pub_eq_s']),
 liqa_src_eq_panel=cnt(lambda r:r['CAP_new']['liqa_src_eq_panel']),
 cap_recomp_match=cnt(lambda r:r['CAP_new']['recomp_match']),tert_mid_all=cnt(lambda r:r['CAP_new']['tert']==1),
 bw_in_band=cnt(lambda r:r['bandwidth']['in_band']),
 pub_to_s_days_min=int(min(r['CAP_new']['pub_to_s_days'] for r in rows)),
 pub_to_s_days_med=float(np.median([r['CAP_new']['pub_to_s_days'] for r in rows])),
 pub_to_s_days_max=int(max(r['CAP_new']['pub_to_s_days'] for r in rows)))
print(f"SUMMARY {json.dumps(summary,ensure_ascii=False)}")
print("VERDICT 信号字段(LU/rp60/Cf/三分位档界)均需s收盘值: s收盘前未知(20/20), en开盘决策前已知, 相对入场非前视; "
 "liqaShare源pubDate全部严格早于s且面板值=源记录, close_bs用s-1: s前已知; isST戳义未核实为唯一时点残余风险; "
 "带宽O[en]为en竞价执行条件, s晚定票口径下属未来信息. formal_pass=0")
print("DONE")
res=dict(meta=dict(task='2808 前视偏差审计 W4中盘20笔逐字段',formal_pass=0,seed=SEED,n_sample=NSAMP,
  template='2786中盘83 (247/83复现assert)',increment='2736索引级审计之逐笔增量',
  decision_points='A=s收盘前 B=en开盘竞价决策前',
  trials='1冻结规则x中盘83抽20逐字段审计, 无策略试验; 累计试验精确数未核实'),
 funnel=dict(w4_cand=len(cand),mid=len(mid)),sample_mid_idx=idx,summary=summary,rows=rows)
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
