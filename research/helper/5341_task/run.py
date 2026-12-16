#!/usr/bin/env python3
"""5341 涨停封死买不进比例分年: 三主线 62/548/632 候选入场日封死比例分年统计.
冻结口径复用 5270/5336:
 62 = 冷门8槽, T信号 T+1收盘买, 封死=入场日收盘封涨停 luS
      (traded & R>=9.5% & 收盘>=最高价*0.999), 候选>20爆发日不进槽(不入分母),
      分母=非爆发日信号且en日traded+elig候选.
 548= 季报epsTTM负转正x低位冷票, pubDate后首日开盘买, 封死=开盘封板
      O[en]>=1.095*Cf[en-1], 分母=含封板假买池(incl, 即5270口径154笔;
      no_open/ST/低价等前置剔除不入分母), 持5日.
 632= 中标后31-365日增持plan x低位冷票, 公告日开盘买, 封死同548,
      分母=含封板假买池(35笔), 持5日.
补充对照(非冻结主读数): 62开盘封板分年; 548/632入场日收盘封板luS分年;
 62含爆发日全部候选封死分年; 548/632原始信号数分年.
年份=入场日en所在自然年. 本地缓存只有OCHLV, 无封单/盘口/排队成交字段,
真实封死与能否买进未核实, 均为面板代理. ST入场先剔除, 阈值只作用非ST主板.
formal_pass=0: 只审计记录事实, 不改冻结、不立过滤、不报过线候选.
"""
import hashlib, json, glob, bisect, datetime as dt, math
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W='/home/hatch/workspace'; WORK=W+'/18w-work'; DATA=WORK+'/data'
ANN=W+'/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
CAP=10000.0; COST=0.005
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{WORK}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED')
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
s=days.index('2021-01-04'); e=days.index('2026-11-30')
open_sealed=np.zeros((T,N),bool); open_sealed[1:]=np.isfinite(O[1:])&(O[1:]>=1.095*Cf[:-1])
print('FUNNEL panel',T,N,days[0],days[-1],'open_sealed_cells',int(open_sealed[s:e+1].sum()))

def weekly_t(ev):
 # ev: list of (en, net_r); ISO周等权均值t
 wk={}
 for en,r in ev:
  k=dt.date.fromisoformat(days[en]).isocalendar()[:2]; wk.setdefault(k,[]).append(r)
 vals=np.array([np.mean(v) for k,v in sorted(wk.items())])
 if len(vals)<3: return len(vals),None
 return len(vals),round(float(vals.mean()/(vals.std(ddof=1)/math.sqrt(len(vals)))),4)

# ================= 62 冷门爆发日不进槽 (3071 verbatim engine) =================
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~isST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P=np.full_like(x,np.nan)
 for t in range(T):
  ii=np.where(elig[t])[0]
  if len(ii)<300: continue
  o=np.argsort(np.argsort(x[t,ii])); P[t,ii]=(o+0.5)/len(ii)
 return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P_coarse=np.cumprod(1+Rc,axis=0)
def cand62(mode):
 # mode: frozen(剔收盘封) incl(不剔) openexcl(收盘封+开盘封都剔)
 out={}
 for t in range(s,e):
  if int(mask[t-1].sum())>20: continue
  mm=mask[t-1]&traded[t]&elig[t]
  if mode in ('frozen','openexcl'): mm=mm&~luS[t]
  if mode=='openexcl': mm=mm&~open_sealed[t]
  ii=np.where(mm)[0]
  if len(ii): out[t]=ii
 return out
def run62(seed,cost,cands,s_=None,e_=None):
 s_=s if s_ is None else s_; e_=e if e_ is None else e_
 rng=np.random.default_rng(seed); K,Hd=8,10
 cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
 eq=np.zeros(e_-s_+1); trades=[]
 for t in range(s_,e_+1):
  for j in range(K):
   i=hold[j]
   if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
    r=P_coarse[t,i]/P_coarse[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
    trades.append((ent[j],t,int(i),r))
  if t<e_ and t in cands:
   free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
   cl=[i for i in cands[t] if i not in held]
   if free and cl:
    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
  v=cap.copy()
  for j in range(K):
   if hold[j]>=0: v[j]=cap[j]*P_coarse[t,hold[j]]/P_coarse[ent[j],hold[j]]
  eq[t-s_]=v.sum()
 return eq,trades
def stats62(cands,cost=0.005,s_=None,e_=None):
 terms=[];dds=[];ntr=[]
 for sd in range(30):
  eq,tr=run62(sd,cost,cands,s_,e_); terms.append(eq[-1]); ntr.append(len(tr))
  dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
 terms=np.array(terms)
 return dict(med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
  p90=round(float(np.percentile(terms,90)),4),dd=round(float(np.median(dds)),4),
  ntr=int(np.median(ntr)))
# 62事件层: 非爆发日候选入场(elig/traded后), 分封板状态
ev62=dict(cand=0,close_sealed=0,open_sealed=0,open_only=0,both=0)
yr62={y:dict(cand=0,close_sealed=0,open_sealed=0,open_only=0,both=0) for y in range(2021,2027)}
yr62all={y:dict(cand=0,close_sealed=0,open_sealed=0) for y in range(2021,2027)}
hits62={k:[0,0] for k in ('incl','frozen','openexcl')}  # [hits,n]
net62={k:[] for k in hits62}
for t in range(s,e):
 if int(mask[t-1].sum())>20: continue
 ii=np.where(mask[t-1]&traded[t]&elig[t])[0]
 for i in ii:
  ev62['cand']+=1; cs=bool(luS[t,i]); os_=bool(open_sealed[t,i])
  ev62['close_sealed']+=cs; ev62['open_sealed']+=os_
  ev62['open_only']+=os_ and not cs; ev62['both']+=os_ and cs
  yy=int(days[t][:4]); d62=yr62[yy]
  d62['cand']+=1; d62['close_sealed']+=cs; d62['open_sealed']+=os_
  d62['open_only']+=os_ and not cs; d62['both']+=os_ and cs
  if t+10>=T: continue
  hit=bool(Cf[t+10,i]/Cf[t,i]-1>=0.5); net=float(P_coarse[t+10,i]/P_coarse[t,i]-1-COST)
  for k,keep in (('incl',True),('frozen',not cs),('openexcl',not cs and not os_)):
   if keep: hits62[k][0]+=hit; hits62[k][1]+=1; net62[k].append((t,net))
print('62 FUNNEL',ev62)
for t in range(s,e):
 ii=np.where(mask[t-1]&traded[t]&elig[t])[0]
 yy=int(days[t][:4])
 for i in ii:
  yr62all[yy]['cand']+=1; yr62all[yy]['close_sealed']+=bool(luS[t,i]); yr62all[yy]['open_sealed']+=bool(open_sealed[t,i])
def pctstr(a,b): return f"{100*a/b:.4f}%" if b else "NA"
for y in range(2021,2027):
 d62=yr62[y]; da=yr62all[y]
 print(f"YEAR62 {y} cand={d62['cand']} close_sealed={d62['close_sealed']} pct={pctstr(d62['close_sealed'],d62['cand'])} open_sealed={d62['open_sealed']} open_pct={pctstr(d62['open_sealed'],d62['cand'])} open_only={d62['open_only']} both={d62['both']} | ALLincl_burst cand={da['cand']} close_sealed={da['close_sealed']} pct={pctstr(da['close_sealed'],da['cand'])} open_sealed={da['open_sealed']}")
for lab,ys in [('2021-23',[2021,2022,2023]),('2024-26',[2024,2025,2026]),('ALL',list(range(2021,2027)))]:
 c=sum(yr62[y]['cand'] for y in ys); cs_=sum(yr62[y]['close_sealed'] for y in ys); os_=sum(yr62[y]['open_sealed'] for y in ys)
 ca=sum(yr62all[y]['cand'] for y in ys); csa=sum(yr62all[y]['close_sealed'] for y in ys)
 print(f"SEG62 {lab} cand={c} close_sealed={cs_} pct={pctstr(cs_,c)} open_sealed={os_} open_pct={pctstr(os_,c)} | ALLincl_burst cand={ca} close_sealed={csa} pct={pctstr(csa,ca)}")
assert ev62['cand']==6382 and ev62['close_sealed']==124 and ev62['open_sealed']==22 and ev62['open_only']==12 and ev62['both']==10
res62={}
for mode in ('frozen',):
 c=cand62(mode); st=stats62(c); h,n=hits62[mode]; wk,wt=weekly_t(net62[mode])
 costs={str(cst):stats62(c,cst)['med'] for cst in (0.0025,0.005,0.01)}
 seg={}
 for lab,a,bb in [('21-23','2021-01-04','2023-12-31'),('24-26','2024-01-01','2026-11-30')]:
  ss=days.index(next(x for x in days if x>=a)); ee=max(i for i,x in enumerate(days) if x<=bb)
  cc={t:v for t,v in c.items() if ss<=t<ee}
  seg[lab]=stats62(cc,0.005,ss,ee)['med']
 yearly={}
 for y in range(2021,2027):
  ss=days.index(next(x for x in days if x>=f'{y}-01-01'))
  ee=max(i for i,x in enumerate(days) if x<=(f'{y}-12-31' if y<2026 else '2026-11-30'))
  cc={t:v for t,v in c.items() if ss<=t<ee}
  yearly[y]=stats62(cc,0.005,ss,ee)['med']
 res62[mode]=dict(**st,hit10_hits=h,hit10_n=n,hit10=round(h/n,4) if n else None,
  ev_mean_net=round(float(np.mean([r for _,r in net62[mode]])),4),weeks=wk,weekly_t=wt,
  costs=costs,seg=seg,yearly=yearly)
 print('62',mode,json.dumps(res62[mode],ensure_ascii=False))
assert abs(res62['frozen']['med']-2.7307)<0.00005,'62 replica 2.7307 failed'

# ================= 548 / 632 通用单只篮子 =================
_sell=np.isfinite(C)&(R>-0.095)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
 _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
 ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
 return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
def build(sig,sig_days,hold,incl_sealed):
 by={}; sk=dict(no_open=0,st_en=0,sealed=0,lot0=0,exit_void=0,lowprice=0); sealed_ev=[]
 for t in sig_days:
  en=t; ex_tgt=en+hold-1
  if ex_tgt>=T: continue
  ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); lst=[]
  for i in np.where(sig[t])[0]:
   o=O[en,i]
   if not np.isfinite(o) or o<=0: sk['no_open']+=1; continue
   if isST[en,i]: sk['st_en']+=1; continue
   if Cf[t-1,i]<3: sk['lowprice']+=1; continue
   sealed=bool(o>=1.095*Cf[t-1,i])
   if sealed and not incl_sealed: sk['sealed']+=1; sealed_ev.append((days[t],syms[i],round(float(o/Cf[t-1,i]-1),4))); continue
   sh=int(CAP//(o*100))*100
   if sh<=0: sk['lot0']+=1; continue
   if not ok[i]: sk['exit_void']+=1; continue
   lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),sym=syms[i],sealed=sealed,
    f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
  if lst: by[t]=lst
 return by,sk,sealed_ev
def basket(by,seed,cost=COST):
 rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
 for t in sorted(by):
  if t<=free: continue
  lst=by[t]; tr=lst[int(rng.integers(len(lst)))]
  taken.append(tr); free=tr['ex']; cap*=1+tr['f']*(tr['r']-cost)
 return cap,taken
def eval_single(by):
 ev=[x for v in by.values() for x in v]
 hit=[Cf[min(x['en']+9,T-1),x['i']]/O[x['en'],x['i']]-1>=0.5 for x in ev]
 out={}
 for cost in (0.0025,0.005,0.01):
  terms=np.array([basket(by,sd,cost)[0] for sd in range(30)])
  out[str(cost)]=round(float(np.median(terms)),4)
 runs=[basket(by,sd) for sd in range(30)]; terms=np.array([r[0] for r in runs])
 seg={}
 for lab,m in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]:
  vals=[float(np.prod([1+x['f']*(x['r']-COST) for x in tr if m(x['yr'])])) if any(m(x['yr']) for x in tr) else np.nan for _,tr in runs]
  seg[lab]=round(float(np.nanmedian(vals)),4)
 yearly={}
 for y in range(2021,2027):
  vals=[float(np.prod([1+x['f']*(x['r']-COST) for x in tr if x['yr']==y])) if any(x['yr']==y for x in tr) else np.nan for _,tr in runs]
  yearly[y]=round(float(np.nanmedian(vals)),4) if np.isfinite(np.nanmedian(vals)) else None
 # maxDD: 中位seed逐笔净值
 med_run=runs[int(np.argsort(terms)[15])][1]
 eq=np.cumprod([1+x['f']*(x['r']-COST) for x in med_run]) if med_run else np.array([1.0])
 eq=np.r_[1.0,eq]; dd=float(np.min(eq/np.maximum.accumulate(eq)-1))
 wk,wt=weekly_t([(x['en'],x['r']-COST) for x in ev])
 return dict(n=len(ev),sealed_in=sum(x['sealed'] for x in ev),
  hit10_hits=int(sum(hit)),hit10=round(float(np.mean(hit)),4) if hit else None,
  ev_mean_net=round(float(np.mean([x['r']-COST for x in ev])),4),
  med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
  p90=round(float(np.percentile(terms,90)),4),dd=round(dd,4),
  ntr=int(np.median([len(tr) for _,tr in runs])),costs=out,seg=seg,yearly=yearly,
  weeks=wk,weekly_t=wt)

# 548 signal (verbatim)
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
mm=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)]
mm=mm.sort_values('pubDate').drop_duplicates(subset=['code','statDate'],keep='first')
allr=sorted((c[-6:],p.strftime('%Y-%m-%d')) for c,p in zip(mm.code,mm.pubDate))
keep=[]; last={}
for c,sd in allr:
 dd=dt.date.fromisoformat(sd)
 if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
inc=np.zeros((T,N),bool)
for code,sd in keep:
 bi=bisect.bisect_right(days,sd)
 if bi<T and code in code_idx: inc[bi,code_idx[code]]=True
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
 w=sw(C[:,j0:j0+512],60,axis=0); mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
 pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
lowcold=np.zeros((T,N),bool); lowcold[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
sig548=inc&lowcold; sig548[:s]=False; sig548[e+1:]=False
sd548=[t for t in range(s,e+1) if sig548[t].any()]
print('548 FUNNEL signal',int(sig548.sum()),'days',len(sd548))
res548={}; by548={}
for mode,incl in [('frozen',False),('incl',True)]:
 by,sk,sev=build(sig548,sd548,5,incl); by548[mode]=by; res548[mode]=eval_single(by)
 print('548',mode,'skips',sk,'sealed_ev',sev,json.dumps(res548[mode],ensure_ascii=False))
assert res548['frozen']['n']==153 and abs(res548['frozen']['med']-1.9259)<0.00005

# 632 signal (verbatim)
rows=[]
for f in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv')):
 rows.append(pd.read_csv(f,usecols=['code','signal_date','category','stage','title'],dtype={'code':str}))
allann=pd.concat(rows,ignore_index=True)
allann['code']=allann.code.astype(str).str.zfill(6); allann['signal_date']=allann.signal_date.astype(str).str[:10]
prior=allann[(allann.category=='contract')&(allann.title.str.contains('中标',na=False))&(~allann.title.str.contains('终止|取消|候选人|预中标|拟中标',na=False))]
pmap={}
for c,sd in zip(prior.code,prior.signal_date): pmap.setdefault(c,[]).append(dt.date.fromisoformat(sd))
trig=allann[(allann.category=='increase')&(allann.stage=='plan')&(~allann.title.str.contains('终止|取消',na=False))].sort_values(['code','signal_date']).drop_duplicates(['code','signal_date'])
seq=[]
for _,row in trig.iterrows():
 dd=dt.date.fromisoformat(row.signal_date)
 if any(31<=(dd-d0).days<=365 for d0 in pmap.get(row.code,[])): seq.append((row.code,row.signal_date))
keep=[]; last={}
for c,sd in seq:
 dd=dt.date.fromisoformat(sd)
 if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
pos60b=np.full((T,N),np.nan)
for j0 in range(0,N,512):
 w=sw(Cf[:,j0:j0+512],60,axis=0); mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
 pos60b[59:,j0:j0+512]=np.where(mx>mn,(Cf[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
day_idx={x:i for i,x in enumerate(days)}
inc=np.zeros((T,N),bool)
for code,sd in keep:
 if sd not in day_idx or code not in code_idx: continue
 t=day_idx[sd]; i=code_idx[code]
 if t<61 or not (np.isfinite(pos60b[t-1,i]) and pos60b[t-1,i]<=0.40 and Cf[t-1,i]/Cf[t-21,i]-1<=0): continue
 inc[t,i]=True
sig632=inc.copy(); sig632[:s]=False; sig632[e+1:]=False
sd632=[t for t in range(s,e+1) if sig632[t].any()]
print('632 FUNNEL signal',int(sig632.sum()),'days',len(sd632))
res632={}; by632={}
for mode,incl in [('frozen',False),('incl',True)]:
 by,sk,sev=build(sig632,sd632,5,incl); by632[mode]=by; res632[mode]=eval_single(by)
 print('632',mode,'skips',sk,'sealed_ev',sev,json.dumps(res632[mode],ensure_ascii=False))
assert res632['frozen']['n']==35 and abs(res632['frozen']['med']-1.5274)<0.00005

def yearly_single(tag,by_incl,sig):
 ev=[x for v in by_incl.values() for x in v]
 for y in range(2021,2027):
  evy=[x for x in ev if x['yr']==y]
  sealed=sum(x['sealed'] for x in evy)
  close_sealed=sum(bool(luS[x['en'],x['i']]) for x in evy)
  sig_y=int(sig[[t for t in range(T) if int(days[t][:4])==y]].sum()) if False else sum(int(sig[t].sum()) for t in range(s,e+1) if int(days[t][:4])==y)
  print(f"YEAR{tag} {y} incl_cand={len(evy)} open_sealed={sealed} pct={pctstr(sealed,len(evy))} close_sealed_suppl={close_sealed} close_pct={pctstr(close_sealed,len(evy))} raw_signal={sig_y}")
 for lab,cond in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024),('ALL',lambda y:True)]:
  evy=[x for x in ev if cond(x['yr'])]
  sealed=sum(x['sealed'] for x in evy); close_sealed=sum(bool(luS[x['en'],x['i']]) for x in evy)
  print(f"SEG{tag} {lab} incl_cand={len(evy)} open_sealed={sealed} pct={pctstr(sealed,len(evy))} close_sealed_suppl={close_sealed} close_pct={pctstr(close_sealed,len(evy))}")
 sealed_ev=[(x['date'],x['sym']) for x in ev if x['sealed']]
 print(f"SEALED_EV{tag}",sealed_ev)
yearly_single('548',by548['incl'],sig548)
yearly_single('632',by632['incl'],sig632)
print('SUMMARY 62 close_sealed',ev62['close_sealed'],'/',ev62['cand'],pctstr(ev62['close_sealed'],ev62['cand']),
 'open_sealed',ev62['open_sealed'],'open_only',ev62['open_only'])
print('SUMMARY 548 sealed',res548['incl']['sealed_in'],'/',res548['incl']['n'],pctstr(res548['incl']['sealed_in'],res548['incl']['n']))
print('SUMMARY 632 sealed',res632['incl']['sealed_in'],'/',res632['incl']['n'],pctstr(res632['incl']['sealed_in'],res632['incl']['n']))
print('NOTE 年=入场日自然年;62封死=luS收盘封(冻结),548/632封死=开盘封(冻结);补充对照非主读数;真实封单/排队未核实;粗复权沿冻结;对照组/滚动OOS本项未跑=未核实;纸面HOLD 0/30')
print('trials this item: 0 new (audit only)')
print('formal_pass=0 (audit only; frozen candidates unchanged, no new pass claim)')
print('DONE 5341')
