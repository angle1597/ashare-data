#!/usr/bin/env python3
"""4316 行业集中度审计: Q1(4301引擎)与62(4305引擎)各自前三行业占比与剔除最大行业后终值.
只审计不调参, formal_pass=0. 不推仓库.

行业源(本地既有, 非新拉): ~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv
(与 helper-71/71_industry_neutral、helper-270 同文件同 md5; 18w-work 24_ta30_crowding 与
helper 432/444 用的同一新浪行业静态快照). 2986行/唯一代码2981/49类含'次新股',
按432/444口径剔'次新股'后48行业, 重复5代码取首次出现. 该源为~2026静态快照:
非PIT、幸存者偏差(退市/已摘牌股大概率缺失)、行业变更史未核实. 申万一级成分映射
本地不存在(444核查), meta.csv/fin_bs 无行业列. 故本项所有行业结论只在该代理覆盖内成立,
未映射占比单独报, 最大行业身份=已映射子集内事后最大, 未映射若同属一行业可推翻之.

口径写死:
- Q1: 4301/4279引擎逐字复用(每月末形成Q1=int(0.2*elig)最小PIT市值, 次月持有每日等权,
  成本单边费率x月度单边换手月末扣, 窗口2021-01-04..2026-11-30). 行业占比分母双报:
  (a)全部形成成员实例(71次形成池化计数, 形成时等权故=形成权重占比池化);
  (b)已映射成员实例. 另报月均占比. 最大行业=池化计数最大的已映射行业(事后标注).
  剔除版=每月Q1去掉该行业成员(未映射保留), 其余同引擎. 三档成本0.25/0.5/1%单边;
  两段同4301(净NAV比, 两段乘积=全窗). 锚点原Q1净2.4461 assert.
- 62: 4305/4222引擎逐字复用(爆发日变体, 8槽持10日, T+1收盘买, 往返成本退出扣,
  30种子0-29). 行业占比=入场候选实例(爆发日跳过+T+1复核后)池化计数双分母.
  最大行业=池化计数最大的已映射行业(事后). 剔除版=候选去掉该行业(未映射保留)
  独立走同一8槽引擎. 三档往返成本0.25/0.5/1%; 两段同4305(子段各自从1起算).
  锚点全池0.5%终值中位2.7307 assert.
- 两组合最大行业各定各的(不强求同一行业); 不扫行业/不剔top2/top3选优/不改规则.
  HHI仅已映射内描述. 周t同4279(ISO周一键周末净NAV比)."""
import warnings, hashlib, csv, collections, datetime, time, pathlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
t0=time.time()
W=pathlib.Path.home()/"workspace"
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
IND_PATH=W/"goals/goal-4/hidden_files/helper-45/sina_industry_members.csv"
print('SHA cache_full5_v2',sha(W/"18w-work/data/cache_full5_v2.npz"),'bs_aligned_v2',sha(W/"18w-work/bs_aligned_v2.npz"),
      'fin_bs',sha(W/"18w-work/data/fin_bs.csv.gz"),'sina_industry_members',sha(IND_PATH))
d=np.load(W/"18w-work/data/cache_full5_v2.npz"); b=np.load(W/"18w-work/bs_aligned_v2.npz")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=d['C'].shape
assert days==[str(x)[:10] for x in b['days']] and syms==[str(s) for s in b['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
isST=b['isST'].astype(bool); ISSTf=b['isST'].astype(float); close_bs=b['close_bs'].astype(float)
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 audit_only_no_tuning')

# ---------- 行业映射 ----------
rows=list(csv.DictReader(open(IND_PATH,encoding='utf-8')))
ind_by_code={}
for r in rows:
 if r['sector_name']=='次新股': continue
 ind_by_code.setdefault(r['code'],r['sector_name'])  # 重复取首次
ind_of=np.array([ind_by_code.get(s[-6:]) for s in syms],dtype=object)
mapped_panel=np.array([x is not None for x in ind_of])
print(f"INDUSTRY_SRC rows={len(rows)} unique_codes={len(set(r['code'] for r in rows))} labels={len(set(r['sector_name'] for r in rows))} "
      f"excl_cixin_labels={len(set(ind_by_code.values()))} dup_codes_first_wins=5 panel_mapped={int(mapped_panel.sum())}/{N} "
      f"panel_mapped_share={mapped_panel.mean():.4f} static_snapshot_nonPIT_survivorship=YES")

# ---------- 公共面板量 ----------
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
s=idx[0]; e=idx[-1]
e1=max(i for i in range(T) if days[i]<='2023-12-31')
s2=next(i for i in range(T) if days[i]>='2024-01-01')
COSTS=[0.0025,0.005,0.01]

def conc_report(tag, inst_idx_list):
 """inst_idx_list: list of arrays of stock indices (instances). Returns (counter_mapped,total,mapped_n)."""
 tot=sum(len(a) for a in inst_idx_list)
 cnt=collections.Counter()
 for a in inst_idx_list:
  for i in a:
   if ind_of[i] is not None: cnt[ind_of[i]]+=1
 mapped=sum(cnt.values()); un=tot-mapped
 top=cnt.most_common(5)
 hhi=sum((v/mapped)**2 for v in cnt.values()) if mapped else float('nan')
 print(f"{tag}_CONC instances={tot} mapped={mapped} mapped_share={mapped/tot:.4f} unmapped={un} unmapped_share={un/tot:.4f} "
       f"industries_present={len(cnt)} HHI_mapped={hhi:.4f} eff_industries_mapped={1/hhi:.2f} "
       f"top1_share_all={top[0][1]/tot:.4f} top3_share_all={sum(v for _,v in top[:3])/tot:.4f} "
       f"top1_share_mapped={top[0][1]/mapped:.4f} top3_share_mapped={sum(v for _,v in top[:3])/mapped:.4f}")
 for rank,(name,v) in enumerate(top,1):
  print(f"{tag}_TOP{rank} industry={name} n={v} share_all={v/tot:.4f} share_mapped={v/mapped:.4f}")
 return cnt,tot,mapped

# ================= Q1 (4301引擎) =================
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
sidx={x:i for i,x in enumerate(syms)}; day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
share=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val=g['totalShare'].values.astype(float)
 k=np.searchsorted(pub,day_ord,side='right')-1; ok=k>=0; share[ok,j]=val[k[ok]]
mcap=close_bs*share
months=sorted({days[t][:7] for t in idx})
form_day={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold_days={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
q1_by={}
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; q1_by[mo]=order[:int(0.2*len(order))]
q1_lists=[q1_by[mo] for mo in months]
cnt_q1,tot_q1,map_q1=conc_report('Q1',q1_lists)
q1_max_ind=cnt_q1.most_common(1)[0][0]
# 月均占比(top3+未映射)
for name in [n for n,_ in cnt_q1.most_common(3)]:
 ms=np.mean([np.mean([ind_of[i]==name for i in q1_by[mo]]) for mo in months])
 print(f"Q1_MONTHLY_MEAN_SHARE industry={name} share_all_monthly_mean={ms:.4f}")
ms_un=np.mean([np.mean([ind_of[i] is None for i in q1_by[mo]]) for mo in months])
print(f"Q1_MONTHLY_MEAN_SHARE industry=UNMAPPED share_all_monthly_mean={ms_un:.4f}")
# 分段覆盖(形成月<=2023-12 为段1)
for seg,mos in [('2021-2023',[m for m in months if m<='2023-12']),('2024-2026',[m for m in months if m>='2024-01'])]:
 tt=sum(len(q1_by[m]) for m in mos); mm=sum(int(mapped_panel[q1_by[m]].sum()) for m in mos)
 cc=collections.Counter(ind_of[i] for m in mos for i in q1_by[m] if ind_of[i] is not None)
 print(f"Q1_SEG_CONC seg={seg} formations={len(mos)} instances={tt} mapped_share={mm/tt:.4f} top1={cc.most_common(1)[0][0]} top1_n={cc.most_common(1)[0][1]} top1_share_all={cc.most_common(1)[0][1]/tt:.4f}")
q1_excl_by={mo:np.array([i for i in q1_by[mo] if ind_of[i]!=q1_max_ind]) for mo in months}
drop_mean=np.mean([len(q1_by[mo])-len(q1_excl_by[mo]) for mo in months])
print(f"Q1_EXCL largest_mapped_industry_expost={q1_max_ind} drop_per_month_mean={drop_mean:.1f} excl_n_mean={np.mean([len(v) for v in q1_excl_by.values()]):.1f} orig_n_mean={np.mean([len(v) for v in q1_lists]):.1f} formations={len(months)} unmapped_retained=YES")

def q1_engine(pick_by):
 M=np.zeros((T,N),bool)
 for mo,pick in pick_by.items(): M[np.ix_(hold_days[mo],pick)]=True
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); gnav=np.cumprod(1+rets)
 turn_m=np.array([tm.get(mo,0.0) for mo in months])
 return dict(gnav=gnav,tm=tm,gross=float(gnav[-1]),turn=float(turn_m.sum()),daily_n=float(np.mean(ns)))
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
def q1_metrics(eng,cost):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in eng['tm']: cum*=(1-cost*eng['tm'][mo])
  cf[i]=cum
 nnav=eng['gnav']*cf
 dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min())
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 return dict(net=float(nnav[-1]),dd=dd,wt=wt,nweeks=len(wr),seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]))
q1_engs={'ORIG_Q1':q1_engine(q1_by),'EXCL_MAXIND_Q1':q1_engine(q1_excl_by)}
for tag,eng in q1_engs.items():
 m=q1_metrics(eng,0.005)
 print(f"Q1_ROW {tag} gross={eng['gross']:.4f} net_0.5pct={m['net']:.4f} maxDD_net={m['dd']:.4f} weekly_t={m['wt']:+.4f} n_weeks={m['nweeks']} turnover_total_oneway={eng['turn']:.4f} daily_n_mean={eng['daily_n']:.1f} seg1_2021-2023={m['seg1']:.4f} seg2_2024-2026={m['seg2']:.4f} seg_product={m['seg1']*m['seg2']:.4f}")
for cost in COSTS:
 o=q1_metrics(q1_engs['ORIG_Q1'],cost); x=q1_metrics(q1_engs['EXCL_MAXIND_Q1'],cost)
 print(f"Q1_COST cost_oneway={cost*100:.2f}% orig_net={o['net']:.4f} excl_net={x['net']:.4f} diff={x['net']-o['net']:+.4f} ratio={x['net']/o['net']:.4f} orig_maxDD={o['dd']:.4f} excl_maxDD={x['dd']:.4f} orig_weekly_t={o['wt']:+.4f} excl_weekly_t={x['wt']:+.4f}")
o5=q1_metrics(q1_engs['ORIG_Q1'],0.005); x5=q1_metrics(q1_engs['EXCL_MAXIND_Q1'],0.005)
print(f"Q1_DIFF_0.5pct excl_minus_orig net={x5['net']-o5['net']:+.4f} net_ratio={x5['net']/o5['net']:.4f} maxDD={x5['dd']-o5['dd']:+.4f} weekly_t={x5['wt']-o5['wt']:+.4f} seg1_diff={x5['seg1']-o5['seg1']:+.4f} seg2_diff={x5['seg2']-o5['seg2']:+.4f}")
print(f"ANCHOR_Q1 orig_net_0.5pct={o5['net']:.4f} vs4301=2.4461 diff={o5['net']-2.4461:+.4f}")
assert abs(o5['net']-2.4461)<0.0001,"Q1 replica failed, stop"

# ================= 62 (4305引擎) =================
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(np.abs(R)>0.25,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig62=main&traded&(nhist>=120)&(Cf>=3)&(ISSTf<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P_=np.full_like(x,np.nan)
 for t in range(T):
  ii=np.where(elig62[t])[0]
  if len(ii)<300: continue
  o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
 return P_
mask=elig62&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
sig=list(range(s,e)); cn=np.array([int(mask[t].sum()) for t in sig])
burst=[t for t in sig if int(mask[t].sum())>20]
print(f"62_FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())} burst_days={len(burst)} burst_cand={int(sum(int(mask[t].sum()) for t in burst))}")
strat_cands={}
for t in range(s,e):
 if int(mask[t-1].sum())>20: continue
 ii=np.where(mask[t-1]&traded[t]&elig62[t]&~luS[t])[0]
 if len(ii): strat_cands[t]=ii
entry_days=sorted(strat_cands)
print(f"62_ENTRY entry_days={len(entry_days)} strat_cand_total={int(sum(len(v) for v in strat_cands.values()))}")
cnt_62,tot_62,map_62=conc_report('62',[strat_cands[t] for t in entry_days])
ind62_max=cnt_62.most_common(1)[0][0]
for seg,lo,hi in [('2021-2023',s,e1),('2024-2026',s2,e)]:
 lists=[strat_cands[t] for t in entry_days if lo<=t<hi]
 tt=sum(len(a) for a in lists); mm=sum(int(mapped_panel[a].sum()) for a in lists)
 cc=collections.Counter(ind_of[i] for a in lists for i in a if ind_of[i] is not None)
 print(f"62_SEG_CONC seg={seg} instances={tt} mapped_share={mm/tt:.4f} top1={cc.most_common(1)[0][0]} top1_n={cc.most_common(1)[0][1]} top1_share_all={cc.most_common(1)[0][1]/tt:.4f}")
excl_cands={}
for t in entry_days:
 sel=np.array([i for i in strat_cands[t] if ind_of[i]!=ind62_max])
 if len(sel): excl_cands[t]=sel
print(f"62_EXCL largest_mapped_industry_expost={ind62_max} excl_cand_total={int(sum(len(v) for v in excl_cands.values()))} excl_entry_days={len(excl_cands)} dropped_instances={tot_62-int(sum(len(v) for v in excl_cands.values()))} unmapped_retained=YES")
week_key=[(datetime.date.fromisoformat(x)-datetime.timedelta(days=datetime.date.fromisoformat(x).weekday())).isoformat() for x in days]
def run62(seed,cands,cost,s_,e_):
 rng=np.random.default_rng(seed); K,Hd=8,10
 cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
 ntr=0; nav=np.empty(e_-s_+1)
 for t in range(s_,e_+1):
  for j in range(K):
   i=hold[j]
   if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
    cap[j]*=(1+P[t,i]/P[ent[j],i]-1-cost); hold[j]=-1; ntr+=1
  if t<e_ and t in cands:
   free=[j for j in range(K) if hold[j]<0]
   if free:
    held=set(h for h in hold if h>=0)
    cl=[i for i in cands[t] if i not in held]
    if cl:
     pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
     for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
  nav[t-s_]=sum(cap[j] if hold[j]<0 else cap[j]*P[t,hold[j]]/P[ent[j],hold[j]] for j in range(K))
 v=cap.copy()
 for j in range(K):
  if hold[j]>=0: v[j]=cap[j]*P[e_,hold[j]]/P[ent[j],hold[j]]
 terminal=float(v.sum()); assert abs(nav[-1]-terminal)<1e-9
 nav1=np.concatenate([[1.0],nav]); dd=float((nav1/np.maximum.accumulate(nav1)-1).min())
 wk={}
 for k,t in enumerate(range(s_,e_+1)): wk[week_key[t]]=nav[k]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))) if len(wr)>1 and wr.std(ddof=1)>0 else float('nan')
 return terminal,ntr,dd,wt,len(wr)
groups={'BASE62':strat_cands,'EXCL_MAXIND62':excl_cands}
windows=[('FULL',s,e),('2021-2023',s,e1),('2024-2026',s2,e)]
results={}
for g,cands in groups.items():
 for wname,ws,we in windows:
  n_inst=int(sum(len(v) for t,v in cands.items() if ws<=t<we))
  n_days=int(sum(1 for t in cands if ws<=t<we))
  for cost in COSTS:
   terms,ntrs,dds,wts,nw=[],[],[],[],0
   for sd in range(30):
    f,n,dd,wt,nw=run62(sd,cands,cost,ws,we)
    terms.append(f); ntrs.append(n); dds.append(dd); wts.append(wt)
   terms,dds,wts=np.array(terms),np.array(dds),np.array(wts)
   results[(g,wname,cost)]=float(np.median(terms))
   print(f"62_ROW {g} {wname} cost_roundtrip={cost*100:.2f}% cand={n_inst} entry_days={n_days} term_med={np.median(terms):.4f} "
         f"term_p10={np.percentile(terms,10):.4f} term_p90={np.percentile(terms,90):.4f} maxDD_med={np.median(dds):.4f} "
         f"weekly_t_med={np.median(wts):+.4f} n_weeks={nw} trades_med={np.median(ntrs):.0f}")
for wname,ws,we in windows:
 for cost in COSTS:
  o=results[('BASE62',wname,cost)]; x=results[('EXCL_MAXIND62',wname,cost)]
  print(f"62_DIFF {wname} cost_roundtrip={cost*100:.2f}% excl_minus_base_med={x-o:+.4f} ratio={x/o:.4f}")
anchor=results[('BASE62','FULL',0.005)]
print(f"ANCHOR_62 base_full_cost0.5 term_med={anchor:.4f} vs4305=2.7307 diff={anchor-2.7307:+.4f}")
assert abs(anchor-2.7307)<0.0001,"62 replica failed, stop"
print("NOTE 行业源=新浪静态快照(非PIT/幸存者偏差/变更史未核实), 申万一级本地不存在; 最大行业=已映射子集内事后最大, 未映射占比见CONC行, 未映射若同属一行业可推翻最大行业身份; 剔除版保留未映射")
print("NOTE Q1成本=单边x月度换手(4301口径, 首日建仓/末日清仓未扣), 两段=净NAV比乘积=全窗; 62成本=往返退出扣(4305口径, 期末未平仓盯市不扣卖出), 两段各自从1起算; 两者成本/分段口径不同不可直接横比")
print("NOTE 未核实: 退市末段损失(Q1持仓消失隐含再分配/62沿引擎未单独核实); 粗复权vs精确复权; 涨跌停停牌不可成交与真实冲击/滑点; totalShare季报陈旧; 行业快照时点与覆盖选择性(小票/退市股缺失程度)")
print("NOTE 只审计不调参: 不扫行业/不剔top2top3选优/不改任何主线规则; 未跑五线/奇偶分半(审计非新候选申报); 纸面only")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
