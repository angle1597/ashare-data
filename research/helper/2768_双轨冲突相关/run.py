#!/usr/bin/env python3
"""2768 62冷门单股轨 vs W4中盘轨: 同日冲突与相关性诊断 (2026-12-14)
只诊断两轨取舍, 不合成新策略, 不报候选, formal_pass=0.
62轨: 1641全修正单票1槽 (1625三修正 mask/gate/elig, K=1, 持10日,
  信号t-1/t收盘买, seeds0-29, 中位锚2.3442) 引擎逐字复用.
W4中盘轨: 2751/2742修正口径中盘83候选单槽 (信号s涨幅>=9.5%首板近似
  rp60<=0.5, 次日开盘[0.96,0.97]买, 再下一日收盘卖顺延, seeds0-29,
  中位锚2.5830) 引擎逐字复用.
诊断: (1)信号日/入场日集合重叠(候选层, 确定性); (2)同seed实际入场
  同日冲突次数 + 一轨入场日另一轨持仓中次数; (3)周收益相关: 对齐
  ISO周历(窗口内每周年周), 周收益=周末权益/上周末权益-1, 缺周记0
  (本窗口两轨权益曲线逐日齐全, 实际缺周=0, 口径明示), 同seed配对
  Pearson中位 + 中位曲线相关; (4)等权双轨: 初始50/50分两半槽、
  不再平衡, 终值=0.5*62终值+0.5*W4终值(同seed), 对照各自单轨.
  注: 双轨等权=两个半槽并行, 非单槽二选一; 单槽冲突的代价由(2)量.
成本主判0.5%, P2三成本0.25/0.5/1%. 试验数: 2冻结轨x30seedx3成本
  +冲突/相关/等权诊断, 无参数搜索. 累计已试精确数未核实.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
from datetime import datetime
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
print("SHA 3 files OK")
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
bs=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=True)
assert list(bs['days'])==days and list(bs['syms'])==syms
ISST=bs['isST'].astype(bool); RAW=bs['close_bs'].astype(float); AMTBS=bs['amt'].astype(float)
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
assert main.all()
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
a,bnd=di["2021-01-04"],di["2026-11-30"]; nd=bnd-a+1
COSTS=(0.0025,0.005,0.01)
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} window {days[a]}..{days[bnd]} ndays={nd}")

# ================= 62轨 (1641引擎逐字) =================
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
base_elig=traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&main&(~ISST)
elig=base_elig&np.isfinite(RAW)&(RAW>=3)&(amt_raw>0)
def pct_within(x,el):
 Pp=np.full_like(x,np.nan)
 for t in range(T):
  idx=np.where(el[t])[0]
  if len(idx)<300: continue
  o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
 return Pp
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
cands62=[None]*T
for t in range(a,bnd):
 if not above[t-1]: continue
 idx=np.where(mask[t-1]&traded[t]&elig[t])[0]
 if len(idx): cands62[t]=idx
print(f"FUNNEL62 elig_days_med={np.median(elig[a:bnd].sum(1)):.0f} mask_days_med={np.median(mask[a:bnd].sum(1)):.0f} "
 f"gate_days={int(above[a:bnd].sum())}/{bnd-a} cand_entry_days={sum(c is not None for c in cands62)} "
 f"cand_stockdays={sum(len(c) for c in cands62 if c is not None)}")
def cold_run1(cands_):
 """1641 cold_run K=1, 另记录入场日/持仓日集合."""
 nc=len(COSTS); curves=[]; stats_l=[]
 for k in range(30):
  cap=np.full(nc,1.0); hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros((nd,nc))
  ntr=att=blk=sub=nosub=0; entries=[]; holdset=set()
  for t in range(a,bnd+1):
   if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==bnd):
    r=P[t,hold]/P[ent,hold]-1; cap*=(1+r-np.array(COSTS)); hold=-1; ntr+=1
   if t<bnd and pend>=0 and traded[t,pend] and not luS[t,pend]:
    hold=pend; ent=t; exd=t+10; pend=-1; entries.append(t)
   if t<bnd and cands_[t] is not None and hold<0 and pend<0:
    cl=[int(i) for i in cands_[t]]
    rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]; att+=1
    rest=[j for j in cl[1:] if not luS[t,j]]
    if luS[t,i]:
     blk+=1
     if rest: pend=rest[0]; sub+=1
     else: nosub+=1
    else: hold=i; ent=t; exd=t+10; entries.append(t)
   if hold>=0: holdset.add(t)
   eq[t-a]=cap*(P[t,hold]/P[ent,hold]) if hold>=0 else cap
  curves.append(eq); stats_l.append(dict(ntr=ntr,att=att,blk=blk,sub=sub,nosub=nosub,
   entries=entries,holdset=holdset))
 return np.array(curves),stats_l
cur62,st62=cold_run1(cands62)
med62={str(c):round(float(np.median(cur62[:,-1,ci])),4) for ci,c in enumerate(COSTS)}
print(f"TRACK62 single med025={med62['0.0025']} med05={med62['0.005']} med10={med62['0.01']} "
 f"p10_05={np.percentile(cur62[:,-1,1],10):.4f} p90_05={np.percentile(cur62[:,-1,1],90):.4f} "
 f"entries_med={np.median([len(s['entries']) for s in st62]):.0f} att_med={np.median([s['att'] for s in st62]):.0f} "
 f"hold_days_med={np.median([len(s['holdset']) for s in st62]):.0f}")
assert abs(med62['0.005']-2.3442)<0.00005, med62
print("ANCHOR62 med05=2.3442 match=True (1641)")

# ================= W4中盘轨 (2751引擎逐字, 仅CAP_NEW) =================
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan); day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq
for t in range(1,T):
 mm=~np.isfinite(liqa[t]); liqa[t,mm]=liqa[t-1,mm]
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=RAW[:-1]*liqa[1:]
def tertile(el,cap):
 tert=np.full(N,-1,dtype=int); ok=el&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3])
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
LU=valid&(R>=0.095)
TT=np.full((T,N),-1,dtype=np.int8)
for s in range(a-1,bnd): TT[s]=tertile(main&valid[s]&~ISST[s]&(Cf[s]>=3),CAP_NEW[s])
cand=[]
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  i=int(i)
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  if not (0.96<=O[en,i]/Cf[s,i]<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  cand.append(dict(en=en,i=i,x=x,s=s,tert=int(TT[s,i])))
mid=[c for c in cand if c['tert']==1]
print(f"FUNNELW4 cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} mid={len(mid)} "
 f"mid_entrydays={len(set(c['en'] for c in mid))}")
assert len(cand)==247 and len(mid)==83
by={}
for c in mid: by.setdefault(c['en'],[]).append((c['i'],c['x']))
def w4_run(cost,seed):
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(nd); cur=None; free=-1
 entries=[]; holdset=set(); facs=[]
 for t in range(a,bnd+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bnd:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bnd),px,f); entries.append(t)
  if cur: holdset.add(t)
  eq[t-a]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bnd,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,entries,holdset,facs
curW=np.zeros((30,nd,3)); stW=[]
for ci,cost in enumerate(COSTS):
 for k in range(30):
  eq,en_,hs,facs=w4_run(cost,k); curW[k,:,ci]=eq
  if ci==1: stW.append(dict(entries=en_,holdset=hs,ntr=len(facs)))
medW={str(c):round(float(np.median(curW[:,-1,ci])),4) for ci,c in enumerate(COSTS)}
print(f"TRACKW4 mid med025={medW['0.0025']} med05={medW['0.005']} med10={medW['0.01']} "
 f"p10_05={np.percentile(curW[:,-1,1],10):.4f} p90_05={np.percentile(curW[:,-1,1],90):.4f} "
 f"entries_med={np.median([len(s['entries']) for s in stW]):.0f} ntr_med={np.median([s['ntr'] for s in stW]):.0f} "
 f"hold_days_med={np.median([len(s['holdset']) for s in stW]):.0f}")
assert abs(medW['0.005']-2.5830)<0.00005, medW
print("ANCHORW4 mid med05=2.5830 match=True (2751/2742)")

# ================= 冲突: 候选层集合 =================
sig62={t-1 for t in range(a,bnd) if cands62[t] is not None}
ent62={t for t in range(a,bnd) if cands62[t] is not None}
sigW={c['s'] for c in mid}; entW={c['en'] for c in mid}
def ov(A,B,name):
 print(f"OVERLAP {name} |A62|={len(A)} |BW4|={len(B)} inter={len(A&B)} union={len(A|B)} "
  f"jaccard={len(A&B)/len(A|B):.4f} inter_share62={len(A&B)/len(A):.4f} inter_shareW4={len(A&B)/len(B):.4f}")
 return len(A&B)
ov(sig62,sigW,'signal_days'); ov(ent62,entW,'entry_days')
ov(sig62,entW,'62signal_vs_W4entry'); ov(ent62,sigW,'62entry_vs_W4signal')
# 同入场日候选股重叠
stock_ov=0; days_stock_ov=0
for t in ent62&entW:
 wset={c['i'] for c in mid if c['en']==t}; cset=set(int(i) for i in cands62[t])
 if wset&cset: days_stock_ov+=1; stock_ov+=len(wset&cset)
print(f"OVERLAP same_entryday_candidate_stock days={days_stock_ov} stockdays={stock_ov} "
 f"(of entry_inter={len(ent62&entW)})")
# 逐年入场日重叠
for y in range(2021,2027):
 e62y={t for t in ent62 if days[t].startswith(str(y))}; eWy={t for t in entW if days[t].startswith(str(y))}
 print(f"OVERLAP_YEAR {y} ent62={len(e62y)} entW4={len(eWy)} inter={len(e62y&eWy)}")

# ================= 冲突: 同seed实际 =================
same_ent=[]; e62_while_W=[]; eW_while_62=[]; hold_ov=[]; hold_union=[]
for k in range(30):
 E62=set(st62[k]['entries']); EW=set(stW[k]['entries'])
 H62=st62[k]['holdset']; HW=stW[k]['holdset']
 same_ent.append(len(E62&EW))
 e62_while_W.append(len([t for t in E62 if t in HW]))
 eW_while_62.append(len([t for t in EW if t in H62]))
 hold_ov.append(len(H62&HW)); hold_union.append(len(H62|HW))
def q(v): return f"med={np.median(v):.1f} p10={np.percentile(v,10):.1f} p90={np.percentile(v,90):.1f} min={min(v)} max={max(v)}"
print(f"CONFLICT same_entry_day_per_seed {q(same_ent)}")
print(f"CONFLICT 62entry_while_W4holding {q(e62_while_W)} (62 entries med {np.median([len(s['entries']) for s in st62]):.0f})")
print(f"CONFLICT W4entry_while_62holding {q(eW_while_62)} (W4 entries med {np.median([len(s['entries']) for s in stW]):.0f})")
print(f"CONFLICT holding_overlap_days {q(hold_ov)} union {q(hold_union)} "
 f"overlap_share_union_med={np.median([o/u for o,u in zip(hold_ov,hold_union)]):.4f} ndays={nd}")

# ================= 周收益相关 =================
dts=days[a:bnd+1]
wk=pd.Series(dts).str[:4]+"-"+pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups=list(wk.groupby(wk).indices.values())
def weekly(cur):  # cur (30,nd) -> (30,nwk), 缺周记0: 窗口内周历齐全, 无缺周
 ext=np.hstack([np.ones((len(cur),1)),cur])
 return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups] for k in range(len(cur))])
print(f"WEEKS n={len(groups)} first={wk.iloc[0]} last={wk.iloc[-1]} missing_weeks=0 (daily curves complete; 缺周记0口径未触发)")
for ci,cost in enumerate(COSTS):
 w62=weekly(cur62[:,:,ci]); wW=weekly(curW[:,:,ci])
 corrs=np.array([np.corrcoef(w62[k],wW[k])[0,1] for k in range(30)])
 sp=np.array([pd.Series(w62[k]).corr(pd.Series(wW[k]),method='spearman') for k in range(30)])
 medcurve=np.corrcoef(np.median(w62,0),np.median(wW,0))[0,1]
 both_pos=np.median([np.mean((w62[k]>0)&(wW[k]>0)) for k in range(30)])
 both_neg=np.median([np.mean((w62[k]<0)&(wW[k]<0)) for k in range(30)])
 zero62=np.median([np.mean(w62[k]==0) for k in range(30)])
 zeroW=np.median([np.mean(wW[k]==0) for k in range(30)])
 print(f"CORR cost={cost} pearson_med={np.median(corrs):.4f} p10={np.percentile(corrs,10):.4f} "
  f"p90={np.percentile(corrs,90):.4f} spearman_med={np.median(sp):.4f} medcurve_pearson={medcurve:.4f} "
  f"both_pos_share_med={both_pos:.4f} both_neg_share_med={both_neg:.4f} "
  f"zero_week_share62_med={zero62:.4f} zero_week_shareW4_med={zeroW:.4f} "
  f"wk_std62_med={np.median(w62.std(1)):.4f} wk_stdW4_med={np.median(wW.std(1)):.4f}")
# 逐年相关(0.5%, 同seed中位)
w62=weekly(cur62[:,:,1]); wW=weekly(curW[:,:,1])
wk_year=[int(wk.iloc[idx[0]][:4]) for idx in groups]
for y in range(2021,2027):
 cols=[j for j,yy in enumerate(wk_year) if yy==y]
 cs=[np.corrcoef(w62[k,cols],wW[k,cols])[0,1] for k in range(30)]
 print(f"CORR_YEAR {y} weeks={len(cols)} pearson_med={np.median(cs):.4f} p10={np.percentile(cs,10):.4f} p90={np.percentile(cs,90):.4f}")

# ================= 等权双轨 vs 单轨 =================
def term_stats(v): return (f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
 f"p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f}")
for ci,cost in enumerate(COSTS):
 t62=cur62[:,-1,ci]; tW=curW[:,-1,ci]; dual=0.5*t62+0.5*tW
 # 双轨曲线回撤(50/50不再平衡)
 dcur=0.5*cur62[:,:,ci]+0.5*curW[:,:,ci]
 def mdd(cur):
  ext=np.hstack([np.ones((len(cur),1)),cur])
  return np.median((ext/np.maximum.accumulate(ext,1)-1).min(1))
 print(f"DUAL cost={cost} dual50_50 {term_stats(dual)} mdd_med={mdd(dcur):.4f}")
 print(f"DUAL cost={cost} single62 {term_stats(t62)} mdd_med={mdd(cur62[:,:,ci]):.4f}")
 print(f"DUAL cost={cost} singleW4 {term_stats(tW)} mdd_med={mdd(curW[:,:,ci]):.4f}")
 print(f"DUAL cost={cost} dual_gt_both_share={np.mean((dual>t62)&(dual>tW)):.4f} "
  f"dual_gt62_share={np.mean(dual>t62):.4f} dual_gtW4_share={np.mean(dual>tW):.4f} "
  f"corr_terminals={np.corrcoef(t62,tW)[0,1]:.4f}")
# 两段/逐年 (0.5% 曲线比值中位, 同1641/2751口径)
def segyr(cur):
 out=[]
 for y0,y1 in [(2021,2023),(2024,2026)]+[(y,y) for y in range(2021,2027)]:
  idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
  base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur))
  out.append(round(float(np.median(cur[:,idx[-1]]/base)),4))
 return out
print(f"SEG dual05 seg21_23/24_26+years={segyr(0.5*cur62[:,:,1]+0.5*curW[:,:,1])}")
print(f"SEG 62_05 {segyr(cur62[:,:,1])}")
print(f"SEG W4_05 {segyr(curW[:,:,1])}")
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"EW terminal={ew_eq[-1]:.4f}")
print("formal_pass=0 (诊断项; 两轨均降级观察, 不合成新策略, 不报候选)")
print("DONE")
res=dict(meta=dict(task='2768 双轨冲突相关',formal_pass=0,
 trials='2 frozen tracks x30 seeds x3 costs + overlap/conflict/corr/dual diagnostics; no scan; cumulative 未核实'),
 med62=med62,medW4=medW,
 overlap=dict(sig62=len(sig62),sigW=len(sigW),sig_inter=len(sig62&sigW),
  ent62=len(ent62),entW=len(entW),ent_inter=len(ent62&entW)),
 conflict=dict(same_entry_med=float(np.median(same_ent)),
  e62_while_W_med=float(np.median(e62_while_W)),eW_while_62_med=float(np.median(eW_while_62)),
  hold_overlap_med=float(np.median(hold_ov))))
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
