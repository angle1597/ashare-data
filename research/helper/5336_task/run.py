#!/usr/bin/env python3
"""5336 62冷门池逐周命中率稳定性: 按ISO周(入场日en所在周)统计候选/命中/封死买不进,只记录事实.
formal_pass=0,新增试验0,不改冻结/不立过滤/不选优.
冻结口径复用5270/5271/5264逐字: 主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=Pr(r20)>0.6+Pa(amt20)<=0.2+Po(off60)<=0.2(当日elig内分位); T信号/T+1收盘买(en=T+1),
信号日候选>20爆发日不进槽; 入场复核 traded+elig, 收盘封涨停luS(R>=9.5%且收盘>=最高*0.999)买不进剔除.
命中沿62原定义(5270): Cf[en+10]/Cf[en]-1>=0.5 (入场后第10交易日收盘,非10日内最高; en+10超出面板者不可评,单列).
分母: 候选=非爆发日信号且en日traded+elig者(5270 ev62口径,6382锚); 命中率主报可买(非封)可评者,另报含封假买.
周=入场日ISO年-周; 两段按入场年2021-23/2024-26. 窗en 2021-01-04起、en<2026-11-30索引(沿5270/5271 range(s,e)).
P2篮子数由同脚本8槽/持10日/种子0-29复算,复现门2.7307. 对照/滚动OOS本项未跑=未核实.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz (双SHA门沿5270)
"""
import os, hashlib, datetime as dt, math, warnings
warnings.filterwarnings("ignore")
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W=os.path.expanduser("~/workspace/18w-work")
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f"{W}/data/cache_full5_v2.npz")=="d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"
assert sha(f"{W}/bs_aligned_v2.npz")=="9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"
print("SHA GATE PASSED")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
s=days.index("2021-01-04"); e=days.index("2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} entry_window {days[s]}..{days[e-1]} (en<2026-11-30 idx,沿5270)")
main=np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P=np.full_like(x,np.nan)
 for t in range(T):
  idx=np.where(elig[t])[0]
  if len(idx)<300: continue
  o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
 return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
cand_n=mask.sum(1)
P=np.cumprod(1+Rc,axis=0)

# ---- funnel + events ----
sig_total=sig_burst=sig_nonburst=drop_en=0; burst_days=sig_days=0
ev=[]  # (en,i,sealed,hit_or_None,net10_or_None)
for en in range(s,e):
 sig_days+=1; n_sig=int(cand_n[en-1]); sig_total+=n_sig
 if n_sig>20:
  burst_days+=1; sig_burst+=n_sig; continue
 sig_nonburst+=n_sig
 ii=np.where(mask[en-1])[0]
 keep=np.where(mask[en-1]&traded[en]&elig[en])[0]
 drop_en+=len(ii)-len(keep)
 for i in keep:
  i=int(i); sealed=bool(luS[en,i])
  if en+10<T:
   hit=bool(Cf[en+10,i]/Cf[en,i]-1>=0.5); net=float(P[en+10,i]/P[en,i]-1-0.005)
  else:
   hit=None; net=None
  ev.append((en,i,sealed,hit,net))
cand=len(ev); sealed_n=sum(x[2] for x in ev); buy=[x for x in ev if not x[2]]
buy_eval=[x for x in buy if x[3] is not None]; all_eval=[x for x in ev if x[3] is not None]
print(f"FUNNEL sig_days={sig_days} burst_days={burst_days} sig_cand_total={sig_total} burst_excluded={sig_burst} "
      f"nonburst_sig={sig_nonburst} drop_en_not_traded_or_elig={drop_en} cand_en={cand} sealed_luS={sealed_n} "
      f"buyable={len(buy)} buyable_hit_evaluable={len(buy_eval)} buyable_hit_unevaluable={len(buy)-len(buy_eval)} "
      f"all_hit_evaluable={len(all_eval)}")
assert cand==6382 and sealed_n==124, (cand,sealed_n)  # 5270锚
assert sum(x[3] for x in buy_eval)==18 and len(buy_eval)==6256
assert sum(x[3] for x in all_eval)==20 and len(all_eval)==6380

def agg(rows):
 c=len(rows); se=sum(x[2] for x in rows); b=[x for x in rows if not x[2]]
 be=[x for x in b if x[3] is not None]; ae=[x for x in rows if x[3] is not None]
 hb=sum(x[3] for x in be); ha=sum(x[3] for x in ae)
 return dict(cand=c,sealed=se,sealed_pct=round(se/c*100,2) if c else None,buyable=len(b),
  buy_eval=len(be),hit_buy=hb,hit_buy_pct=round(hb/len(be)*100,3) if be else None,
  all_eval=len(ae),hit_all=ha,hit_all_pct=round(ha/len(ae)*100,3) if ae else None,
  uneval_buy=len(b)-len(be))
def show(tag,rows):
 a=agg(rows); print(f"{tag} {a}"); return a
show("ALL",ev)
show("SEG 2021-23",[x for x in ev if int(days[x[0]][:4])<=2023])
show("SEG 2024-26",[x for x in ev if int(days[x[0]][:4])>=2024])
for y in range(2021,2027):
 show(f"YEAR {y}",[x for x in ev if int(days[x[0]][:4])==y])

# ---- weekly (ISO week of entry day; all trading weeks in window incl zero-cand) ----
def wkkey(en):
 iso=dt.date.fromisoformat(days[en]).isocalendar(); return (iso[0],iso[1])
all_weeks=sorted(set(wkkey(en) for en in range(s,e)))
bywk={k:[] for k in all_weeks}
for x in ev: bywk[wkkey(x[0])].append(x)
print(f"WEEKS trading_iso_weeks={len(all_weeks)} weeks_with_cand={sum(1 for k in all_weeks if bywk[k])} "
      f"weeks_zero_cand={sum(1 for k in all_weeks if not bywk[k])}")
print("[WEEKLY iso_week cand sealed sealed_pct buyable buy_eval hit_buy hit_buy_pct hit_all uneval_buy]")
for k in all_weeks:
 a=agg(bywk[k])
 print(f"  {k[0]}-W{k[1]:02d} cand={a['cand']} sealed={a['sealed']} sealed_pct={a['sealed_pct']} "
       f"buyable={a['buyable']} buy_eval={a['buy_eval']} hit_buy={a['hit_buy']} hit_buy_pct={a['hit_buy_pct']} "
       f"hit_all={a['hit_all']} uneval_buy={a['uneval_buy']}")
def stability(tag,keys):
 rows=[agg(bywk[k]) for k in keys]
 cn=np.array([r['cand'] for r in rows],float)
 sp=np.array([r['sealed_pct'] for r in rows if r['cand']>0],float)
 hr=np.array([r['hit_buy_pct'] for r in rows if r['buy_eval']>0],float)
 hb=np.array([r['hit_buy'] for r in rows],float)
 q=lambda a,p: round(float(np.percentile(a,p)),3) if len(a) else None
 print(f"STABILITY {tag} weeks={len(keys)} cand_per_week mean={cn.mean():.2f} med={np.median(cn):.1f} "
       f"p10={q(cn,10)} p90={q(cn,90)} max={int(cn.max())} zero_cand_weeks={int((cn==0).sum())}")
 print(f"STABILITY {tag} sealed_pct_weekly(cand>0,n={len(sp)}) med={q(sp,50)} p90={q(sp,90)} max={q(sp,100)} "
       f"weeks_sealed0={int((sp==0).sum())}/{len(sp)}")
 print(f"STABILITY {tag} hit_buy_pct_weekly(buy_eval>0,n={len(hr)}) med={q(hr,50)} p90={q(hr,90)} max={q(hr,100)} "
       f"weeks_hit0={int((hr==0).sum())}/{len(hr)} weeks_with_hit={int((hb>0).sum())} total_hits={int(hb.sum())} "
       f"max_hits_in_week={int(hb.max())}")
stability("ALL",all_weeks)
# segment weeks by ISO year (entry-year segment summary above is by calendar year; weekly split by ISO year,边界周可能差1周)
stability("ISO2021-23",[k for k in all_weeks if k[0]<=2023])
stability("ISO2024-26",[k for k in all_weeks if k[0]>=2024])
hit_weeks=[(k,agg(bywk[k])) for k in all_weeks if agg(bywk[k])['hit_buy']>0]
print("HIT_WEEKS "+" ".join(f"{k[0]}-W{k[1]:02d}:hit{a['hit_buy']}/eval{a['buy_eval']}" for k,a in hit_weeks))
sealed_top=sorted(((agg(bywk[k])['sealed'],k,agg(bywk[k])) for k in all_weeks),reverse=True)[:5]
print("SEALED_TOP_WEEKS "+" ".join(f"{k[0]}-W{k[1]:02d}:sealed{se}/cand{a['cand']}({a['sealed_pct']}%)" for se,k,a in sealed_top))
cand_top=sorted(((agg(bywk[k])['cand'],k) for k in all_weeks),reverse=True)[:5]
print("CAND_TOP_WEEKS "+" ".join(f"{k[0]}-W{k[1]:02d}:cand{c}" for c,k in cand_top))

# weekly t (event net, buyable evaluable, ISO周等权; 沿5270)
wk={}
for en,i,se,hit,net in buy_eval: wk.setdefault(wkkey(en),[]).append(net)
wm=np.array([np.mean(v) for k,v in sorted(wk.items())])
wt=float(wm.mean()/(wm.std(ddof=1)/math.sqrt(len(wm))))
print(f"WEEKLY_T buyable_events weeks={len(wm)} t={wt:.4f} ev_mean_net={np.mean([x[4] for x in buy_eval]):.4f}")

# ---- P2 basket replica (5271 engine, 8槽/持10日/种子0-29) ----
COSTS=[0.0025,0.005,0.01]
def run62(start,end,nsim=30):
 ss=days.index(next(x for x in days if x>=start)); ee=max(i for i,x in enumerate(days) if x<=end)
 cands={}
 for t in range(ss,ee):
  if int(cand_n[t-1])>20: continue
  idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
  if len(idx): cands[t]=idx
 fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); ntr=np.zeros(nsim)
 for k in range(nsim):
  rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
  eq=np.zeros((ee-ss+1,3)); ntl=0
  for t in range(ss,ee+1):
   for j in range(8):
    i=hold[j]
    if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==ee):
     r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
   if t<ee and t in cands:
    free=[j for j in range(8) if hold[j]<0]
    if free:
     held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
     pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
     for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
   v=cap.copy()
   for j in range(8):
    if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
   eq[t-ss]=v.sum(0)
  fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=ntl
 return fin,mdd,ntr
fin,mdd,ntr=run62("2021-01-04","2026-11-30")
med=lambda a: round(float(np.median(a)),4)
print(f"BASKET costs_med 0.25%={med(fin[:,0])} 0.5%={med(fin[:,1])} 1%={med(fin[:,2])} "
      f"p10={round(float(np.percentile(fin[:,1],10)),4)} p90={round(float(np.percentile(fin[:,1],90)),4)} "
      f"mdd_med={med(mdd[:,1])} ntr_med={int(np.median(ntr))}")
assert abs(np.median(fin[:,1])-2.7307)<5e-4,"replica 2.7307 fail"
for lab,a,b in [("SEG21-23","2021-01-04","2023-12-31"),("SEG24-26","2024-01-01","2026-11-30")]:
 f2,_,_=run62(a,b); print(f"BASKET {lab} med@0.5%={med(f2[:,1])}")
yr=[]
for y in range(2021,2027):
 f2,_,_=run62(f"{y}-01-01",f"{y}-12-31" if y<2026 else "2026-11-30"); yr.append(med(f2[:,1]))
print(f"BASKET yearly_med@0.5% {yr}")
print("NOTE 周=入场日ISO周;命中=Cf[en+10]/Cf[en]-1>=50%(62原定义,非10日内最高);封死=luS收盘封涨停代理,真实封单/排队未核实; "
      "en+10超面板不可评单列;对照组/滚动OOS本项未跑=未核实;粗复权沿冻结,精确复权未核实;纸面HOLD 0/30")
print("trials this item: 0 new (audit only)")
print("formal_pass=0")
print("DONE 5336")
