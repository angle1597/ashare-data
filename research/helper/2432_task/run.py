#!/usr/bin/env python3
"""2432 涨停次日溢价事件复核: 主板首板次日开盘买入, 持1/2/3日。
事前定义(写定, 无搜索): 首板=信号日t涨停(R>=9.5%,valid)且t-1未涨停,
主板/valid[t]/非ST[t]/Cf[t]>=3; en=t+1开盘买, 剔除en停牌(O无效或V=0)/
开盘涨幅O/Cf[t]-1>=9.5%(含一字封死, 单独计数)/en日ST; 持h日=en+h收盘卖
(h=1/2/3, T+1合规最早en+1), 缺失/跌停顺延; 成本往返0.25/0.5/1%三档同交易集。
事件层: 全部可买事件均值/中位/胜率/周聚合t(周均值单样本t, 重叠偏乐观);
组合层: 单票随机抽(30种子, 同时1只不重叠, 1万整手lot, 同2397引擎);
对照: 同信号日历随机1000(池main&valid[t]&非ST&Cf>=3, 同持期/卖出/整手)
+ 主板等权同期。历史证伪: 追涨停/首板次日已多次证伪(LESSONS),
本项只做事件统计复核, 不宣称新策略, 不报过线, 未分半不称候选, 正式过线=0。
试验数: 3持期x(30种子+1000随机), 3成本同交易集, 无参数搜索。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); W=os.path.expanduser("~/workspace/18w-work")
F1=f"{W}/data/cache_full5_v2.npz"; F2=f"{W}/bs_aligned_v2.npz"; LINES=[]
def log(*a):
 s=" ".join(str(x) for x in a); LINES.append(s); print(s,flush=True)
for f in (F1,F2):
 h=hashlib.sha256()
 with open(f,"rb") as fh:
  for chunk in iter(lambda:fh.read(1<<20),b""): h.update(chunk)
 log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
d=np.load(F1,allow_pickle=True); O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(F2,allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
s0=days.index("2021-01-04"); e0=days.index("2026-11-30"); COSTS=np.array([0.0025,0.005,0.01])
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS holds=3 actual=3x30seeds random=3x1000sims costs=3_same_trades param_search=0")
log("NOTE 历史证伪方向只做事件复核; 不宣称新策略; 正式过线=0; 未分半不称候选")
m_eq=main&traded&~bad
mret=np.array([Rc[t,m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw=np.cumprod(1+mret[s0:e0+1]); eqw_ext=np.concatenate([[1.0],eqw])
eqw_mdd=float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
eqw_year={y:float(np.prod(1+mret[[i for i in range(s0,e0+1) if yrs[i]==y][0]:[i for i in range(s0,e0+1) if yrs[i]==y][-1]+1])) for y in range(2021,2027)}
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} years="+" ".join(f"{y}={eqw_year[y]:.4f}" for y in eqw_year))
def exit_defer(en,i,x):
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
def lot_f(p):
 if not np.isfinite(p) or p<=0: return 0.0
 sh=int(10000//(p*100))*100; return sh*p/10000 if sh>0 else 0.0
# 漏斗
sig={}; n_first=n_susp=n_openlu=n_oneword=n_st_en=0
for en in range(s0+1,e0):
 t=en-1
 cand=np.where(LU[t]&~LU[t-1]&main&valid[t]&~ISST[t]&(Cf[t]>=3))[0]
 n_first+=len(cand)
 for i in cand:
  if ISST[en,i]: n_st_en+=1; continue
  if not (np.isfinite(O[en,i]) and O[en,i]>0 and np.nan_to_num(V[en,i])>0): n_susp+=1; continue
  og=O[en,i]/Cf[t,i]-1
  if og>=0.095:
   n_openlu+=1
   if max(abs(H[en,i]-O[en,i]),abs(L[en,i]-O[en,i]),abs(C[en,i]-O[en,i]))/O[en,i]<=0.001: n_oneword+=1
   continue
  sig.setdefault(en,[]).append(int(i))
sig={en:np.array(v) for en,v in sig.items()}
n_sig=sum(len(v) for v in sig.values())
log(f"FUNNEL first_board={n_first} excl_ST_en={n_st_en} excl_suspended_en={n_susp} excl_open_gain>=9.5pct={n_openlu} (of_which_oneword={n_oneword} {n_oneword/max(n_first,1):.4f}) buyable_signals={n_sig} signal_days={len(sig)}")
def run_actual(hold,seeds=range(30)):
 runs=[]
 for sd in seeds:
  rng=np.random.default_rng(sd); tl=[]; free=s0
  for en in sorted(sig):
   if en<free: continue
   idx=sig[en][np.isfinite(O[en,sig[en]])]
   if len(idx)==0: continue
   i=int(idx[rng.integers(len(idx))]); x=exit_defer(en,i,en+hold)
   if x is None or x<=en: continue
   tl.append((en,x,i)); free=x+1
  taken=[]; free2=s0
  for en,x,i in tl:
   if en<free2: continue
   f=lot_f(O[en,i])
   if f<=0: continue
   taken.append(dict(en=en,ex=x,i=i,f=f,r=C[x,i]/O[en,i]-1,yr=int(yrs[en]))); free2=x+1
  runs.append(dict(seed=sd,trades=taken))
 return runs
def run_random1000(pool,hold,S=1000,seed=2432):
 rng=np.random.default_rng(seed); pool_fin={en:pool[en][np.isfinite(O[en,pool[en]])] for en in pool}
 free=np.full(S,s0,dtype=int); cap=np.ones((S,len(COSTS))); ntr=np.zeros(S,dtype=int)
 year_log=np.zeros((S,6,len(COSTS))); trades=[[] for _ in range(S)]
 for en in sorted(pool_fin):
  cand=pool_fin[en]
  if len(cand)==0: continue
  active=en>=free
  if not active.any(): continue
  sub=np.where(active)[0]; iis=cand[rng.integers(0,len(cand),size=len(sub))]
  exs=np.full(len(sub),en+hold,dtype=int)
  while True:
   act=exs<T
   if not act.any(): break
   defer=np.zeros(len(sub),bool); ea,ia=exs[act],iis[act]
   defer[act]=(~np.isfinite(C[ea,ia]))|(valid[ea,ia]&(R[ea,ia]<=-0.095))
   if not defer.any(): break
   exs[defer]+=1
  vex=(exs<T)&(exs>en); vex[vex]&=np.isfinite(C[exs[vex],iis[vex]])
  if not vex.any(): continue
  free[sub[vex]]=exs[vex]+1; p=O[en,iis]
  with np.errstate(invalid="ignore",divide="ignore"):
   sh=np.where(np.isfinite(p)&(p>0),(10000//(p*100))*100,0)
  f=np.where(sh>0,sh*p/10000,0.0); taken=vex&(f>0)
  if not taken.any(): continue
  tsub,ti,tex,tf=sub[taken],iis[taken],exs[taken],f[taken]
  r=C[tex,ti]/O[en,ti]-1; factor=1+tf[:,None]*(r[:,None]-COSTS[None,:]); base=cap[tsub].copy()
  cap[tsub]*=factor; ntr[tsub]+=1; year_log[tsub,int(yrs[en])-2021]+=np.log(factor)
  for k in range(len(tsub)): trades[tsub[k]].append((en,int(tex[k]),int(ti[k]),float(tf[k]),float(r[k]),base[k].copy(),factor[k].copy()))
 curves=np.ones((S,e0-s0+1,len(COSTS)))
 for s_ in range(S):
  cur=np.ones(len(COSTS)); last=0
  for en,ex,i,f,r,base,factor in trades[s_]:
   curves[s_,last:en-s0]=cur
   for tt in range(en,min(ex,e0+1)): curves[s_,tt-s0]=base*(1-f+f*Cf[tt,i]/O[en,i])
   if ex<=e0: cur=base*factor; curves[s_,ex-s0]=cur; last=ex-s0+1
   else: last=e0-s0+1
  if last<=e0-s0: curves[s_,last:]=cur
 return curves,cap,ntr,year_log
def basket_curves(runs,cost):
 curves=[]
 for r_ in runs:
  eq=np.ones(e0-s0+1); cap=1.0; ti=0; tr=sorted(r_["trades"],key=lambda z:z["en"]); cur=None
  for tt in range(s0,e0+1):
   while ti<len(tr) and tr[ti]["en"]==tt: cur=(tr[ti],cap); ti+=1
   if cur is not None:
    z,base=cur
    if tt<z["ex"]: eq[tt-s0]=base*(1-z["f"]+z["f"]*Cf[tt,z["i"]]/O[z["en"],z["i"]])
    elif tt==z["ex"]: cap=base*(1+z["f"]*(z["r"]-cost)); eq[tt-s0]=cap; cur=None
    else: eq[tt-s0]=cap
   else: eq[tt-s0]=cap
  curves.append(eq)
 return np.array(curves)
dts=days[s0:e0+1]
wk=pd.Series(dts).str[:4]+"-"+pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS=list(wk.groupby(wk).indices.values()); wk_of_day={}
for gi,g in enumerate(GROUPS):
 for idx in g: wk_of_day[s0+idx]=gi
def weekly(curves):
 ext=np.hstack([np.ones((len(curves),1)),curves])
 return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
W_EQW=weekly(eqw[None,:])[0]
def tstat_rows(w): return w.mean(1)/(w.std(1,ddof=1)/np.sqrt(w.shape[1]))
def seg_year(runs,cost):
 def med(lo,hi):
  vals=[float(np.prod([1+t["f"]*(t["r"]-cost) for t in r["trades"] if lo<=t["yr"]<=hi])) if any(lo<=t["yr"]<=hi for t in r["trades"]) else np.nan for r in runs]
  return float(np.nanmedian(vals))
 return [med(2021,2023),med(2024,2026)],[med(y,y) for y in range(2021,2027)]
results=dict(task="2432 首板次日开盘买持1/2/3日事件复核(历史证伪方向,不宣称新策略,正式过线=0,未分半)",
 panel=dict(T=T,N=N,first=days[0],last=days[-1],main=int(main.sum()),nav_start=days[s0],nav_end=days[e0]),
 costs=[float(c) for c in COSTS],trials="3 holds x (30 seeds + 1000 random sims); 3 costs same trades; no param search",
 funnel=dict(first_board=int(n_first),excl_ST_en=int(n_st_en),excl_suspended=int(n_susp),excl_open_lu=int(n_openlu),oneword=int(n_oneword),buyable=int(n_sig),signal_days=len(sig)),
 eqw=dict(terminal=float(eqw[-1]),mdd=eqw_mdd,years={str(y):eqw_year[y] for y in eqw_year}),
 nweeks=len(GROUPS),rolling_oos="未核实（本项未做）",holds={})
pool={en:np.where(main&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3))[0] for en in sig}
for hold in (1,2,3):
 ev_r=[]; ev_yr=[]; ev_wk=[]
 for en in sorted(sig):
  for i in sig[en]:
   x=exit_defer(en,int(i),en+hold)
   if x is None or x<=en: continue
   ev_r.append(C[x,i]/O[en,i]-1); ev_yr.append(int(yrs[en])); ev_wk.append(wk_of_day.get(en,-1))
 ev_r=np.array(ev_r); ev_yr=np.array(ev_yr); ev_wk=np.array(ev_wk)
 # 周聚合t: 周内事件净收益(0.5%)均值, 单样本t
 wk_means=np.array([ (ev_r[ev_wk==g]-0.005).mean() for g in sorted(set(ev_wk)) if g>=0 and (ev_wk==g).sum()>=3])
 wk_t_ev=float(wk_means.mean()/(wk_means.std(ddof=1)/np.sqrt(len(wk_means)))) if len(wk_means)>1 else float("nan")
 runs=run_actual(hold); rcurves,rterm,rntr,ryear_log=run_random1000(pool,hold,seed=2432+hold)
 ntr_med=float(np.median([len(r["trades"]) for r in runs]))
 log(f"HOLD{hold} signals={n_sig} signal_days={len(sig)} actual_trades_med={ntr_med:.0f} rand1000_trades_med={np.median(rntr):.0f}")
 log(f"EVENT hold={hold} n={len(ev_r)} gross_mean={ev_r.mean():+.4f} gross_med={np.median(ev_r):+.4f} win={float((ev_r>0).mean()):.4f} net_mean_0.25={ev_r.mean()-0.0025:+.4f} net_mean_0.5={ev_r.mean()-0.005:+.4f} net_mean_1={ev_r.mean()-0.01:+.4f} wk_agg_t_net0.5={wk_t_ev:.3f} wk_n={len(wk_means)} seg21-23_net0.5={ev_r[(ev_yr>=2021)&(ev_yr<=2023)].mean()-0.005:+.4f}(n={int(((ev_yr>=2021)&(ev_yr<=2023)).sum())}) seg24-26_net0.5={ev_r[ev_yr>=2024].mean()-0.005:+.4f}(n={int((ev_yr>=2024).sum())}) by_year_n="+",".join(f"{y}:{int((ev_yr==y).sum())}" for y in range(2021,2027))+" by_year_gross_mean="+",".join(f"{y}:{(ev_r[ev_yr==y].mean() if (ev_yr==y).any() else float('nan')):+.4f}" for y in range(2021,2027)))
 hout=dict(event=dict(n=int(len(ev_r)),gross_mean=float(ev_r.mean()),gross_med=float(np.median(ev_r)),win=float((ev_r>0).mean()),wk_agg_t=wk_t_ev,wk_n=int(len(wk_means)),
   seg_net05=[float(ev_r[(ev_yr>=2021)&(ev_yr<=2023)].mean()-0.005),float(ev_r[ev_yr>=2024].mean()-0.005)]),
  actual_trades_med=ntr_med,rand_trades_med=float(np.median(rntr)),costs={})
 for ci,cost in enumerate(COSTS):
  cur=basket_curves(runs,float(cost)); fin=cur[:,-1]; rc=rcurves[:,:,ci]; rfin=rterm[:,ci]
  ext=np.hstack([np.ones((len(cur),1)),cur]); mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
  rext=np.hstack([np.ones((len(rc),1)),rc]); rmdd=(rext/np.maximum.accumulate(rext,1)-1).min(1)
  w=weekly(cur); wr=weekly(rc); t0=tstat_rows(w); te=tstat_rows(w-W_EQW[None,:])
  ac=w-w.mean(1,keepdims=True); rcc=wr-wr.mean(1,keepdims=True); cov=ac@rcc.T/(w.shape[1]-1)
  var_d=w.var(1,ddof=1)[:,None]+wr.var(1,ddof=1)[None,:]-2*cov
  t_pairs=(w.mean(1)[:,None]-wr.mean(1)[None,:])/(np.sqrt(np.maximum(var_d,1e-18))/np.sqrt(w.shape[1]))
  segs,yrs_out=seg_year(runs,float(cost)); yl=ryear_log[:,:,ci]
  rsegs=[float(np.median(np.exp(yl[:,:3].sum(1)))),float(np.median(np.exp(yl[:,3:].sum(1))))]
  med=float(np.median(fin))
  rec=dict(med=med,p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),
   mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yrs_out,
   wk_t_vs0_med=float(np.median(t0)),wk_t_vsEQW_med=float(np.median(te)),
   diff_vs_eqw=float(med-eqw[-1]),ratio_vs_eqw=float(med/eqw[-1]),
   rand_p5=float(np.percentile(rfin,5)),rand_p50=float(np.percentile(rfin,50)),rand_p95=float(np.percentile(rfin,95)),rand_max=float(rfin.max()),
   rand_mdd_med=float(np.median(rmdd)),rand_segs=rsegs,
   actual_med_percentile=float((rfin<med).mean()*100),rand_ge_actual_share_pct=float((rfin>=med).mean()*100),
   wk_t_vsRAND_med=float(np.median(t_pairs)),wk_t_vsRAND_p10=float(np.percentile(t_pairs,10)),wk_t_vsRAND_p90=float(np.percentile(t_pairs,90)))
  hout["costs"][str(float(cost))]=rec
  log(f"HOLD{hold} cost={float(cost)} actual_med={med:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} yrs="+",".join(f"{2021+i}:{y:.4f}" for i,y in enumerate(yrs_out))+f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} rand_p5={rec['rand_p5']:.4f} rand_p50={rec['rand_p50']:.4f} rand_p95={rec['rand_p95']:.4f} rand_max={rec['rand_max']:.4f} actual_pctile={rec['actual_med_percentile']:.2f} rand_ge={rec['rand_ge_actual_share_pct']:.2f}% wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}({rec['wk_t_vsRAND_p10']:.3f},{rec['wk_t_vsRAND_p90']:.3f}) rand_segs={rsegs[0]:.4f}/{rsegs[1]:.4f}")
 results["holds"][str(hold)]=hout
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
with open(f"{HERE}/results.json","w") as fh: json.dump(results,fh,ensure_ascii=False,indent=1)
log("DONE wrote output.txt results.json")
# 回写output含DONE行
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
