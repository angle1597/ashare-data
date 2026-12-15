#!/usr/bin/env python3
"""4310 月度换仓vs周度换仓: Q1与62各自净终值与t值对比(预注册写死不调参,只判定不选优)。
Q1月度版=4301 ORIG_Q1逐字口径(每月末形成,次月每日等权,锚点净2.4461周t+1.8096);
Q1周度版写死: 每周末(该ISO周最后交易日)同资格同Q1定义形成(资格=主板&有成交&非ST&
Cf>=3&PIT市值有限>0,Q1=最小市值int(0.2*elig)只),次周每日等权,成本=单边费率x周度单边
换手周末扣(换手含日等权再平衡+成员更替,归属/扣除时点同4301月度引擎的周期版;首日建仓/
末日清仓未扣)。窗口2021-01-04..2026-11-30,周t=ISO周一键周内最后交易日净NAV之比。
62原规格(4305引擎,锚点2.7307): 非周期换仓组合——每日信号、T+1收盘进空槽、8槽等权、
每仓固定持有10个交易日收盘卖、封跌停/停牌顺延、往返成本退出时扣、爆发日不进槽。
其轮换由各仓入场日+10日逐仓滚动决定,不存在月末/周末统一形成日;把信号/进场限制到
周末或月末、或把持有期改到周/月对齐,都须新造规则(信号日取舍、槽位冲突、持有期长度
至少三处任意选择),与原规格不兼容且非唯一可定义。故62只做可定义的一格=原规格本身,
月度/周度两格记不可定义,不硬造变体。62成本=往返成本退出扣,与Q1单边x换手口径不同,
三档数字不可直接同义比较。两策略x频率报净终值/回撤/周t、三档成本、两段
(Q1两段=净NAV切分乘积=全窗;62两段=4305口径子段独立起算,乘积不等于全窗)。
只判定不选优,formal_pass=0,不报过线、不做奇偶分半救活。trial_count=1(Q1周度一格)。"""
import sys, os, time, pathlib, warnings, hashlib, datetime
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pandas as pd
t0=time.time(); W=pathlib.Path.home()/"workspace"
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(W/"18w-work/data/cache_full5_v2.npz"),'bs_aligned_v2',sha(W/"18w-work/bs_aligned_v2.npz"),'fin_bs',sha(W/"18w-work/data/fin_bs.csv.gz"))
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy(); isST=ISST.astype(bool); close_bs=bs['close_bs'].astype(float).copy()
T,N=C.shape
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 q1_weekly_one_cell_preregistered 62_monthly_weekly=not_definable_original_spec_only')
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
sidx={s:i for i,s in enumerate(syms)}; day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
share=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val=g['totalShare'].values.astype(float)
 k=np.searchsorted(pub,day_ord,side='right')-1
 ok=k>=0; share[ok,j]=val[k[ok]]
print(f'FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} syms_with_fin={int(np.isfinite(share).any(0).sum())}/{N}')
mcap=close_bs*share
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
def monday(x):
 dt=datetime.date.fromisoformat(x); return (dt-datetime.timedelta(days=dt.weekday())).isoformat()
week_key=[monday(x) for x in days]

# ---------- Q1: 月度(4301) 与周度(写死) 同引擎周期版 ----------
def build_periods(keyfn):
 keys=sorted({keyfn(days[t]) for t in idx})
 # 形成日=该周期开始前最后一个交易日(月度=上月末,周度=上周最后交易日)
 form={k:max(t for t in range(T) if keyfn(days[t])<k) for k in keys}
 hold={k:[t for t in idx if keyfn(days[t])==k] for k in keys}
 pick={}; elig_n={}
 for k in keys:
  ft=form[k]
  elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
  ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]
  pick[k]=order[:int(0.2*len(order))]; elig_n[k]=len(ii)
 return keys,form,hold,pick,elig_n
def q1_engine(keys,hold,pick,keyfn):
 M=np.zeros((T,N),bool)
 for k in keys: M[np.ix_(hold[k],pick[k])]=True
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0)
   pk=keyfn(days[pt]); tm[pk]=tm.get(pk,0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 gnav=np.cumprod(1+np.array(rets)); turn=np.array([tm.get(k,0.0) for k in keys])
 return dict(gnav=gnav,tm=tm,gross=float(gnav[-1]),turn=float(turn.sum()),
             turn_period_mean=float(turn.mean()),daily_n=float(np.mean(ns)))
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'SEGMENTS_Q1 seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} def=seg1_netNAV_end/1,seg2_netNAV_final/netNAV_seg1end,product=full_net')
def q1_metrics(eng,cost,keyfn):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  k=keyfn(days[t]); nxt=keyfn(days[idx[i+1]]) if i+1<len(idx) else None
  if nxt!=k and k in eng['tm']: cum*=(1-cost*eng['tm'][k])
  cf[i]=cum
 nnav=eng['gnav']*cf
 dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min())
 wk={}
 for i,t in enumerate(idx): wk[week_key[t]]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 return dict(net=float(nnav[-1]),dd=dd,wt=wt,nweeks=len(wr),wmean=float(wr.mean()),
             wstd=float(wr.std(ddof=1)),seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]))
q1={}
for tag,keyfn in [('Q1_MONTHLY',lambda x:x[:7]),('Q1_WEEKLY',monday)]:
 keys,form,hold,pick,elig_n=build_periods(keyfn)
 eng=q1_engine(keys,hold,pick,keyfn); met=q1_metrics(eng,0.005,keyfn)
 q1[tag]=(eng,met,keyfn)
 print(f"FUNNEL {tag} formations={len(keys)} elig_mean={np.mean(list(elig_n.values())):.1f} elig_min={min(elig_n.values())} elig_max={max(elig_n.values())} q1_n_mean={np.mean([len(v) for v in pick.values()]):.1f} q1_n_min={min(len(v) for v in pick.values())} q1_n_max={max(len(v) for v in pick.values())} hold_days={len(idx)} daily_n_mean={eng['daily_n']:.1f} first_form={days[form[keys[0]]]} first_hold={days[hold[keys[0]][0]]} last_form={days[form[keys[-1]]]} last_hold={days[hold[keys[-1]][-1]]}")
 print(f"{tag} gross_terminal={eng['gross']:.4f} net_terminal_0.5pct={met['net']:.4f} maxDD_net={met['dd']:.4f} weekly_t={met['wt']:+.4f} n_weeks={met['nweeks']} weekly_mean={met['wmean']:+.6f} weekly_std={met['wstd']:.6f} turnover_total_oneway={eng['turn']:.4f} turnover_per_period_mean={eng['turn_period_mean']:.4f}")
me,mm,_=q1['Q1_MONTHLY']; we,wm,_=q1['Q1_WEEKLY']
print(f"DIFF Q1_WEEKLY_minus_MONTHLY gross={we['gross']-me['gross']:+.4f} net={wm['net']-mm['net']:+.4f} net_ratio={wm['net']/mm['net']:.4f} maxDD_net={wm['dd']-mm['dd']:+.4f} weekly_t={wm['wt']-mm['wt']:+.4f} turnover={we['turn']-me['turn']:+.4f} turnover_ratio={we['turn']/me['turn']:.4f}")
print(f"ANCHOR_Q1 monthly_net={mm['net']:.4f} vs4301=2.4461 diff={mm['net']-2.4461:+.4f} monthly_weekly_t={mm['wt']:+.4f} vs4301=+1.8096 diff={mm['wt']-1.8096:+.4f}")
assert abs(mm['net']-2.4461)<0.0001 and abs(mm['wt']-1.8096)<0.0001,"Q1 monthly replica failed, stop"
print('TABLE_Q1_COST portfolio net_0.25pct_oneway net_0.5pct_oneway net_1pct_oneway maxDD_0.5pct weekly_t_0.5pct')
for tag in ('Q1_MONTHLY','Q1_WEEKLY'):
 eng,met,keyfn=q1[tag]; nets=[q1_metrics(eng,c,keyfn)['net'] for c in (0.0025,0.005,0.01)]
 print(f"COSTROW {tag} {nets[0]:.4f} {nets[1]:.4f} {nets[2]:.4f} {met['dd']:.4f} {met['wt']:+.4f}")
print('TABLE_Q1_SEGMENT portfolio seg1_2021-2023_net seg2_2024-2026_net product full_net_0.5pct product_minus_full')
for tag in ('Q1_MONTHLY','Q1_WEEKLY'):
 met=q1[tag][1]; prod=met['seg1']*met['seg2']
 print(f"SEGROW {tag} {met['seg1']:.4f} {met['seg2']:.4f} {prod:.4f} {met['net']:.4f} {prod-met['net']:+.4f}")

# ---------- 62: 原规格一格(4305引擎信号层+组合引擎逐字) ----------
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig62=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P_=np.full_like(x,np.nan)
 for t in range(T):
  ii=np.where(elig62[t])[0]
  if len(ii)<300: continue
  o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
 return P_
mask=elig62&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
e1=max(i for i,x in enumerate(days) if x<='2023-12-31')
s2=days.index(next(x for x in days if x>='2024-01-01'))
sig=list(range(s,e)); cn=np.array([int(mask[t].sum()) for t in sig])
burst=[t for t in sig if int(mask[t].sum())>20]
print(f"WINDOW62 {days[s]}..{days[e]} days={e-s+1} sig_days={len(sig)} seg1={days[s]}..{days[e1]} seg2={days[s2]}..{days[e]}")
print(f"FUNNEL62 cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())} burst_days={len(burst)} burst_cand={int(sum(int(mask[t].sum()) for t in burst))}")
strat_cands={}
for t in range(s,e):
 if int(mask[t-1].sum())>20: continue
 ii=np.where(mask[t-1]&traded[t]&elig62[t]&~luS[t])[0]
 if len(ii): strat_cands[t]=ii
print(f"ENTRY62 entry_days={len(strat_cands)} strat_cand_total={int(sum(len(v) for v in strat_cands.values()))} cand/entryday_median={np.median([len(v) for v in strat_cands.values()]):.1f}")
print('SPEC62 original_only: daily_signal T+1_close_entry_into_free_slot 8_slots_equal 10_trading_day_hold_per_position rolling_by_entry_date exit_close dnS/suspension_defer burst_day_skip roundtrip_cost_at_exit; NO periodic formation/rebalance date exists')
print('CELL62 MONTHLY=not_definable WEEKLY=not_definable reason=forcing signal/entry to period-end or aligning hold to period needs new arbitrary rules (signal-day choice, slot conflicts, hold length), incompatible with frozen spec; only original-spec cell computed')
def run62(seed,cost,s_,e_):
 rng=np.random.default_rng(seed); K,Hd=8,10
 cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
 ntr=0; nav=np.empty(e_-s_+1)
 for t in range(s_,e_+1):
  for j in range(K):
   i=hold[j]
   if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
    cap[j]*=(1+P[t,i]/P[ent[j],i]-1-cost); hold[j]=-1; ntr+=1
  if t<e_ and t in strat_cands:
   free=[j for j in range(K) if hold[j]<0]
   if free:
    held=set(h for h in hold if h>=0)
    cl=[i for i in strat_cands[t] if i not in held]
    if cl:
     pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
     for j,i in zip(free,pick):
      hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
  nav[t-s_]=sum(cap[j] if hold[j]<0 else cap[j]*P[t,hold[j]]/P[ent[j],hold[j]] for j in range(K))
 terminal=float(nav[-1])
 nav1=np.concatenate([[1.0],nav]); dd=float((nav1/np.maximum.accumulate(nav1)-1).min())
 wk={}
 for k,t in enumerate(range(s_,e_+1)): wk[week_key[t]]=nav[k]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))) if len(wr)>1 and wr.std(ddof=1)>0 else float('nan')
 return terminal,ntr,dd,wt,len(wr)
res62={}
for wname,ws,we_ in [('FULL',s,e),('2021-2023',s,e1),('2024-2026',s2,e)]:
 for cost in (0.0025,0.005,0.01):
  terms,ntrs,dds,wts,nw=[],[],[],[],0
  for sd in range(30):
   f,n,dd,wt,nw=run62(sd,cost,ws,we_); terms.append(f); ntrs.append(n); dds.append(dd); wts.append(wt)
  terms,dds,wts=np.array(terms),np.array(dds),np.array(wts)
  res62[(wname,cost)]=float(np.median(terms))
  print(f"ROW62_ORIGINAL {wname} cost_roundtrip={cost*100:.2f}% term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} term_p90={np.percentile(terms,90):.4f} maxDD_med={np.median(dds):.4f} weekly_t_med={np.median(wts):+.4f} n_weeks={nw} trades_med={np.median(ntrs):.0f}")
anchor=res62[('FULL',0.005)]
print(f"ANCHOR62 original_full_cost0.5_roundtrip term_med={anchor:.4f} target=2.7307 diff={anchor-2.7307:+.4f}")
assert abs(anchor-2.7307)<0.0001,"62 replica failed, stop"
print('NOTE Q1周度为预注册一格: 不扫形成日/持有长度,不按本表在月/周间选优; Q1成本单边x换手与62往返成本口径不同,三档不可直接同义比较; Q1两段乘积=全窗,62两段独立起算乘积不等于全窗; Q1首日建仓/末日清仓未扣,62期末未平仓盯市不扣卖出成本')
print('NOTE 未核实: 官方退市日/退市末段归零损失(Q1持仓消失不计入均值=隐含再分配、62沿原引擎未单独核实,终值均偏高); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/停牌无法调仓/小票真实冲击与滑点未核实,线性成本不含冲击非线性,周度版换手更高时该缺口更大程度未核实; 62周/月变体若另行预注册定义其结果未核实(本项未造)')
print('NOTE 只判定不选优; Q1组合因子与62均非本项新候选申报,不报过线、不做奇偶分半救活')
print('formal_pass=0')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
