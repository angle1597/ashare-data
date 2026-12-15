#!/usr/bin/env python3
"""4317 财报季前后30天窗口收益差异(Q1/62): 只描述不择时, formal_pass=0.

财报季窗口定义写死(trial_count=1, 不扫窗口宽度/月份): 对每个日历年的披露月
M in {4,8,10}, 取区间 [该月1日-30自然日, 该月末日+30自然日](含两端), 三区间
取并集; 交易日日期落在并集内记窗内, 否则窗外。日历事先可知(PIT), 不用实际
披露日/收益选窗。由此每年的并集恒为 03-02..05-30 与 07-02..11-30
(8月窗07-02..09-30与10月窗09-01..11-30重叠合并), 窗外为12-01..03-01与
05-31..07-01。窗内占全年约三分之二, 这是宽口径日历代理, 不是逐股披露事件窗。

Q1复用4301原Q1引擎日净收益: 每月末以PIT真实市值(fin_bs的totalShare按
pubDate<=形成日取最近一期, 乘close_bs未复权收盘)取最小市值int(0.2*elig)只,
次月组内每日等权, 成本=单边费率x月度单边换手月末扣(首日建仓/末日清仓未扣)。
62复用4305全池BASE引擎日净收益中位口径: 8槽持10日, T+1收盘买, 爆发日
(信号日候选>20)不进槽, 往返成本退出时一次性扣, 空槽现金, 持仓粗复权盯市,
30种子0-29; 主口径=逐日取30种子当日净收益的中位构成合成日收益序列
(其连乘终值不必等于30种子终值中位2.7307), 另报种子层核对(每种子先算
窗内/窗外累计与周t再取中位)。两口径不可混。

日净收益: r[0]=NAV[0]/1-1, r[i]=NAV[i]/NAV[i-1]-1, 窗口2021-01-04..2026-11-30
共1431日。窗内/窗外报日数/占比/日均收益/日收益中位与std/累计因子与累计收益/
正收益日占比; 累计=该子集日因子连乘(只在该子集在场的假设连乘, 非实际净值路径
一段), 窗内因子x窗外因子=全窗因子(Q1为净终值; 62合成序列为其连乘终值)。
周t: ISO周一为键取周内最后交易日净NAV, 相邻周末NAV之比为周收益(全窗302个),
按该周收益的周末交易日日期归窗内/窗外(跨界周整周收益归周末所在侧, 为写死
归属约定), t=mean/(std(ddof=1)/sqrt(n))。62周t主口径由合成中位日收益连乘的
合成NAV算, 种子层周t中位作核对。
主档成本0.5%(Q1单边/62往返, 名义同值计费基数不同), 另三档成本0.25%/0.5%/1%
报全窗锚点与窗内/窗外累计; 两段2021-2023/2024-2026报窗内/窗外拆分
(取自全窗日收益序列切片)及段锚点(Q1净NAV切分乘积=全窗; 62子段独立重跑
各自从1起算, 乘积不必=全窗, 与切片口径不同)。
锚点须复现: Q1毛2.6658/净0.5% 2.4461(4301), 62净中位0.5% 2.7307、
两段中位1.5217/1.7074(4305)。
只描述不择时: 不据窗内/窗外差异造进出场规则, 不报过线、不跑五线/奇偶分半,
formal_pass=0。数据源仅本地 cache_full5_v2.npz + bs_aligned_v2.npz + fin_bs.csv.gz。
"""
import warnings, hashlib, datetime, time, calendar
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
t0=time.time()
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'fin_bs',sha(f'{W}/data/fin_bs.csv.gz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
COSTS=[0.0025,0.005,0.01]
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
s,e=idx[0],idx[-1]
months=sorted({days[t][:7] for t in idx})
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window={days[s]}..{days[e]} hold_days={len(idx)} months={len(months)} trial_count=1 main_cost=0.5% cost_grid=0.25%/0.5%/1%')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} seg1_days={seg1_end+1} seg2_days={len(idx)-seg1_end-1}')
# ---------- 财报季窗口(写死, PIT日历) ----------
def in_window(datestr):
 dt=datetime.date.fromisoformat(datestr)
 for y in (dt.year-1,dt.year,dt.year+1):
  for m in (4,8,10):
   first=datetime.date(y,m,1); last=datetime.date(y,m,calendar.monthrange(y,m)[1])
   if first-datetime.timedelta(days=30)<=dt<=last+datetime.timedelta(days=30):
    return True
 return False
inw=np.array([in_window(days[t]) for t in idx])
seg1_mask=np.zeros(len(idx),bool); seg1_mask[:seg1_end+1]=True
print('WINDOW_DEF disclosure_months=4,8,10 expand=+-30_calendar_days_each_side union_inclusive PIT_calendar=1 per_year_union=03-02..05-30,07-02..11-30 outside=12-01..03-01,05-31..07-01')
print(f'WINDOW_FUNNEL hold_days={len(idx)} in_days={int(inw.sum())} in_share={inw.mean():.4f} out_days={int((~inw).sum())} out_share={(~inw).mean():.4f} seg1_in={int((inw&seg1_mask).sum())}/{int(seg1_mask.sum())} seg1_out={int(((~inw)&seg1_mask).sum())} seg2_in={int((inw&~seg1_mask).sum())}/{int((~seg1_mask).sum())} seg2_out={int(((~inw)&~seg1_mask).sum())}')
# 每年窗内交易日计数(核对覆盖)
for y in range(2021,2027):
 sel=[i for i,t in enumerate(idx) if days[t][:4]==str(y)]
 print(f'WINDOW_YEAR {y} days={len(sel)} in={int(inw[sel].sum())} out={int((~inw[sel]).sum())} in_share={inw[sel].mean():.4f}')
# ---------- 公共收益层 ----------
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
# ---------- PIT市值(Q1形成用, 4301口径) ----------
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
sidx={x:i for i,x in enumerate(syms)}; day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
share=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val=g['totalShare'].values.astype(float)
 k=np.searchsorted(pub,day_ord,side='right')-1
 ok=k>=0; share[ok,j]=val[k[ok]]
print(f'FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} syms_with_fin={int(np.isfinite(share).any(0).sum())}/{N}')
mcap=close_bs*share
# ---------- Q1等权引擎(4301原Q1) ----------
form_day={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold_days={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
q1_by={}; elig_n=[]
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; elig_n.append(len(ii))
 q1_by[mo]=order[:int(0.2*len(order))]
QM=np.zeros((T,N),bool)
for mo,pick in q1_by.items(): QM[np.ix_(hold_days[mo],pick)]=True
def ew(mask_fn):
 rets=[]; ns=[]; tm={}; pw=None; pt=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 gnav=np.cumprod(1+np.array(rets))
 return dict(gnav=gnav,tm=tm,gross=float(gnav[-1]),turn=float(sum(tm.values())),daily_n=float(np.mean(ns)))
Q1=ew(lambda t:QM[t])
print(f'FUNNEL elig_mean={np.mean(elig_n):.1f} q1_n_mean={np.mean([len(v) for v in q1_by.values()]):.1f} formations={len(months)} Q1_daily_n={Q1["daily_n"]:.1f} Q1_turnover={Q1["turn"]:.4f}')
def net_nav(eng,cost):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in eng['tm']: cum*=(1-cost*eng['tm'][mo])
  cf[i]=cum
 return eng['gnav']*cf
def daily_rets(nav):
 r=np.empty(len(nav)); r[0]=nav[0]-1.0; r[1:]=nav[1:]/nav[:-1]-1.0
 return r
def weekly_series(nav):
 """周收益序列: (周末交易日在idx中的位置, 周收益); 首周无收益。"""
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=(i,nav[i])
 items=[wk[k] for k in sorted(wk)]
 pos=np.array([p for p,_ in items[1:]]); wr=np.array([items[i][1]/items[i-1][1]-1 for i in range(1,len(items))])
 return pos,wr
def tstat(x):
 x=np.asarray(x,float)
 if len(x)<2 or x.std(ddof=1)==0: return float('nan')
 return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def maxdd(nav):
 nav1=np.concatenate([[1.0],nav]); return float((nav1/np.maximum.accumulate(nav1)-1).min())
# ---------- 62信号层+引擎(4305逐字口径, 日NAV返回) ----------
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
elig62=main&traded&(nhist>=120)&(Cf>=3)&(~isST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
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
strat_cands={}
for t in range(s,e):
 if int(mask[t-1].sum())>20: continue
 ii=np.where(mask[t-1]&traded[t]&elig62[t]&~luS[t])[0]
 if len(ii): strat_cands[t]=ii
print(f'S62_FUNNEL cand_total={int(cn.sum())} burst_days={len(burst)} burst_cand={int(sum(int(mask[t].sum()) for t in burst))} entry_days={len(strat_cands)} strat_cand_total={int(sum(len(v) for v in strat_cands.values()))} seeds=30')
week_key=[]
for x in days:
 dt=datetime.date.fromisoformat(x); week_key.append((dt-datetime.timedelta(days=dt.weekday())).isoformat())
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
     for j,i in zip(free,pick):
      hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
  nav[t-s_]=sum(cap[j] if hold[j]<0 else cap[j]*P[t,hold[j]]/P[ent[j],hold[j]] for j in range(K))
 v=cap.copy()
 for j in range(K):
  if hold[j]>=0: v[j]=cap[j]*P[e_,hold[j]]/P[ent[j],hold[j]]
 terminal=float(v.sum()); assert abs(nav[-1]-terminal)<1e-9
 return nav,terminal,ntr
S62={}
for cost in COSTS:
 navs,terms,ntrs=[],[],[]
 for sd in range(30):
  nav,term,ntr=run62(sd,strat_cands,cost,s,e)
  navs.append(nav); terms.append(term); ntrs.append(ntr)
 seed_rets=np.array([daily_rets(nav) for nav in navs])   # 30 x 1431
 med_rets=np.median(seed_rets,axis=0)                    # 逐日中位合成序列
 S62[cost]=dict(navs=navs,terms=np.array(terms),term_med=float(np.median(terms)),
                trades_med=float(np.median(ntrs)),seed_rets=seed_rets,med_rets=med_rets,
                med_nav=np.cumprod(1+med_rets))
e1=max(i for i,x in enumerate(days) if x<='2023-12-31')
s2=days.index(next(x for x in days if x>='2024-01-01'))
seg62={}
for nm,ws,we in [('2021-2023',s,e1),('2024-2026',s2,e)]:
 terms=[run62(sd,strat_cands,0.005,ws,we)[1] for sd in range(30)]
 seg62[nm]=float(np.median(terms))
# ---------- 全窗三档成本锚点+两段锚点 ----------
q1_nav={c:net_nav(Q1,c) for c in COSTS}
for c in COSTS:
 nav=q1_nav[c]; pos,wr=weekly_series(nav)
 print(f'ANCHOR Q1 gross={Q1["gross"]:.4f} cost_oneway={c*100:.2f}% net={nav[-1]:.4f} maxDD_net={maxdd(nav):.4f} weekly_t={tstat(wr):+.4f} n_weekly_rets={len(wr)} seg1_2021-2023_net={nav[seg1_end]:.4f} seg2_2024-2026_net={nav[-1]/nav[seg1_end]:.4f} seg_product={nav[seg1_end]*(nav[-1]/nav[seg1_end]):.4f} turnover={Q1["turn"]:.4f}')
for c in COSTS:
 g=S62[c]
 seed_wt=[tstat(weekly_series(nav)[1]) for nav in g['navs']]
 seed_dd=[maxdd(nav) for nav in g['navs']]
 print(f'ANCHOR S62_BASE_med cost_roundtrip={c*100:.2f}% net_med={g["term_med"]:.4f} term_p10={np.percentile(g["terms"],10):.4f} term_p90={np.percentile(g["terms"],90):.4f} maxDD_med={np.median(seed_dd):.4f} weekly_t_med={np.median(seed_wt):+.4f} trades_med={g["trades_med"]:.0f} meddaily_synth_terminal={g["med_nav"][-1]:.4f}')
print(f'ANCHOR S62_SEG cost_roundtrip=0.50% seg1_2021-2023_med={seg62["2021-2023"]:.4f} seg2_2024-2026_med={seg62["2024-2026"]:.4f} seg_product={seg62["2021-2023"]*seg62["2024-2026"]:.4f} full_med={S62[0.005]["term_med"]:.4f} (子段独立重跑各自从1起算, 乘积不必=全窗)')
assert round(Q1['gross'],4)==2.6658 and round(q1_nav[0.005][-1],4)==2.4461
assert abs(S62[0.005]['term_med']-2.7307)<0.0001
print(f'ANCHOR_CHECK Q1_gross={Q1["gross"]:.4f} vs4301=2.6658 diff={Q1["gross"]-2.6658:+.4f} Q1_net0.5={q1_nav[0.005][-1]:.4f} vs4301=2.4461 diff={q1_nav[0.005][-1]-2.4461:+.4f} Q1_seg1={q1_nav[0.005][seg1_end]:.4f} vs4301=1.8760 diff={q1_nav[0.005][seg1_end]-1.8760:+.4f} Q1_seg2={q1_nav[0.005][-1]/q1_nav[0.005][seg1_end]:.4f} vs4301=1.3039 diff={q1_nav[0.005][-1]/q1_nav[0.005][seg1_end]-1.3039:+.4f} S62_net0.5_med={S62[0.005]["term_med"]:.4f} vs4305=2.7307 diff={S62[0.005]["term_med"]-2.7307:+.4f} S62_seg1_med={seg62["2021-2023"]:.4f} vs4305=1.5217 diff={seg62["2021-2023"]-1.5217:+.4f} S62_seg2_med={seg62["2024-2026"]:.4f} vs4305=1.7074 diff={seg62["2024-2026"]-1.7074:+.4f}')
# ---------- 窗内/窗外统计 ----------
def window_stats(rets,nav_for_weekly,extra_mask=None):
 """rets/nav_for_weekly与idx等长; extra_mask限定子集(如两段)。返回in/out dict。"""
 base=np.ones(len(idx),bool) if extra_mask is None else extra_mask
 pos,wr=weekly_series(nav_for_weekly)
 out={}
 for nm,wm in [('in',inw),('out',~inw)]:
  m=base&wm; r=rets[m]
  wsel=np.array([base[p] and wm[p] for p in pos]); w=wr[wsel]
  out[nm]=dict(ndays=int(m.sum()),share=float(m.sum()/base.sum()),daily_mean=float(r.mean()),
   daily_median=float(np.median(r)),daily_std=float(r.std(ddof=1)),
   cum_factor=float(np.prod(1+r)),pos_share=float((r>0).mean()),
   weekly_n=int(len(w)),weekly_mean=float(w.mean()) if len(w) else float('nan'),
   weekly_std=float(w.std(ddof=1)) if len(w)>1 else float('nan'),weekly_t=tstat(w))
 return out
def fmt_row(tag,st):
 return (f'{tag} ndays={st["ndays"]} share={st["share"]:.4f} daily_mean={st["daily_mean"]:+.6f} '
  f'daily_median={st["daily_median"]:+.6f} daily_std={st["daily_std"]:.6f} cum_factor={st["cum_factor"]:.4f} '
  f'cum_ret={st["cum_factor"]-1:+.4f} pos_day_share={st["pos_share"]:.4f} weekly_n={st["weekly_n"]} '
  f'weekly_mean={st["weekly_mean"]:+.6f} weekly_std={st["weekly_std"]:.6f} weekly_t={st["weekly_t"]:+.4f}')
# 主表 0.5%
q1_rets={c:daily_rets(q1_nav[c]) for c in COSTS}
print('TABLE_MAIN cost=0.5% (Q1单边; S62往返逐日30种子净收益中位合成序列) cols=ndays share daily_mean daily_median daily_std cum_factor cum_ret pos_day_share weekly_n weekly_mean weekly_std weekly_t')
main_stats={}
for nm,rets,nav in [('Q1',q1_rets[0.005],q1_nav[0.005]),
                    ('S62_meddaily',S62[0.005]['med_rets'],S62[0.005]['med_nav'])]:
 st=window_stats(rets,nav); main_stats[nm]=st
 print(fmt_row(f'ROW {nm}_in',st['in']))
 print(fmt_row(f'ROW {nm}_out',st['out']))
 print(f'DIFF {nm} in_minus_out daily_mean={st["in"]["daily_mean"]-st["out"]["daily_mean"]:+.6f} weekly_mean={st["in"]["weekly_mean"]-st["out"]["weekly_mean"]:+.6f} weekly_t={st["in"]["weekly_t"]-st["out"]["weekly_t"]:+.4f} cum_factor_ratio_in_over_out={st["in"]["cum_factor"]/st["out"]["cum_factor"]:.4f} (窗内/窗外天数不同, 累计不可直接比大小, 日均与周均才是同单位对照)')
 full_factor=float(np.prod(1+rets))
 print(f'CHECK {nm} in_factor_x_out_factor={st["in"]["cum_factor"]*st["out"]["cum_factor"]:.4f} full_factor_from_daily={full_factor:.4f} diff={st["in"]["cum_factor"]*st["out"]["cum_factor"]-full_factor:+.4f}')
print(f'CHECK S62_meddaily_synth_terminal={S62[0.005]["med_nav"][-1]:.4f} vs S62_term_med_anchor={S62[0.005]["term_med"]:.4f} diff={S62[0.005]["med_nav"][-1]-S62[0.005]["term_med"]:+.4f} (逐日中位合成序列连乘不必等于种子终值中位)')
# 三档成本窗内/窗外累计与日均
print('TABLE_COST_WINDOW cols=cost in_ndays in_daily_mean in_cum_factor in_cum_ret out_ndays out_daily_mean out_cum_factor out_cum_ret full_factor')
for c in COSTS:
 for nm,rets,nav in [('Q1',q1_rets[c],q1_nav[c]),('S62_meddaily',S62[c]['med_rets'],S62[c]['med_nav'])]:
  st=window_stats(rets,nav)
  print(f'COSTROW {nm} cost={c*100:.2f}% in_ndays={st["in"]["ndays"]} in_daily_mean={st["in"]["daily_mean"]:+.6f} in_cum_factor={st["in"]["cum_factor"]:.4f} in_cum_ret={st["in"]["cum_factor"]-1:+.4f} in_weekly_t={st["in"]["weekly_t"]:+.4f} out_ndays={st["out"]["ndays"]} out_daily_mean={st["out"]["daily_mean"]:+.6f} out_cum_factor={st["out"]["cum_factor"]:.4f} out_cum_ret={st["out"]["cum_factor"]-1:+.4f} out_weekly_t={st["out"]["weekly_t"]:+.4f} full_factor={st["in"]["cum_factor"]*st["out"]["cum_factor"]:.4f}')
# 两段窗内/窗外(0.5%, 全窗日收益切片)
print('TABLE_SEG_WINDOW cost=0.5% (全窗日收益序列按段切片; 与62子段重跑锚点口径不同)')
for seg,sm in [('2021-2023',seg1_mask),('2024-2026',~seg1_mask)]:
 for nm,rets,nav in [('Q1',q1_rets[0.005],q1_nav[0.005]),
                     ('S62_meddaily',S62[0.005]['med_rets'],S62[0.005]['med_nav'])]:
  st=window_stats(rets,nav,extra_mask=sm)
  print(fmt_row(f'SEGROW {seg} {nm}_in',st['in']))
  print(fmt_row(f'SEGROW {seg} {nm}_out',st['out']))
  print(f'SEGDIFF {seg} {nm} in_minus_out daily_mean={st["in"]["daily_mean"]-st["out"]["daily_mean"]:+.6f} weekly_mean={st["in"]["weekly_mean"]-st["out"]["weekly_mean"]:+.6f} weekly_t={st["in"]["weekly_t"]-st["out"]["weekly_t"]:+.4f}')
# 62种子层核对: 每种子先算再取中位(三档成本累计; 0.5%另报日均/周t)
print('TABLE_S62_SEEDLEVEL (每种子窗内/窗外累计因子后30种子中位/p10/p90; 与逐日中位合成口径不可混)')
for c in COSTS:
 sr=S62[c]['seed_rets']
 for nm,wm in [('in',inw),('out',~inw)]:
  fac=np.prod(1+sr[:,wm],axis=1); dm=sr[:,wm].mean(axis=1)
  wt=[]
  for nav in S62[c]['navs']:
   pos,wr=weekly_series(nav); wt.append(tstat(wr[np.array([wm[p] for p in pos])]))
  print(f'SEEDROW S62 cost={c*100:.2f}% {nm} cum_factor_med={np.median(fac):.4f} cum_factor_p10={np.percentile(fac,10):.4f} cum_factor_p90={np.percentile(fac,90):.4f} cum_ret_med={np.median(fac)-1:+.4f} daily_mean_med={np.median(dm):+.6f} weekly_t_med={np.median(wt):+.4f}')
print('NOTE 窗口为宽口径日历代理: 窗内含03-02..05-30与07-02..11-30共约三分之二交易日, 窗外为12-01..03-01与05-31..07-01; 窗内/窗外差混入季节/行情时段差异, 不是逐股披露事件效应, 不可据此择时进出场; 未扫窗口宽度/披露月组合, trial_count=1')
print('NOTE 归属约定: 日收益按当日日期归窗; Q1月度成本在月末日净收益中一次性体现、62往返成本在退出日体现, 成本落点所在侧承担该成本; 周收益按周末交易日归窗, 跨界周整周收益归周末所在侧。累计为子集日因子连乘(假设只在该子集在场), 窗内/窗外天数不同不可直接比累计大小')
print('NOTE 中位口径: S62_meddaily=逐日30种子净收益中位合成序列, 其累计/周t为合成序列读数, 连乘终值不必等于种子终值中位2.7307; SEEDROW=每种子先算后取中位, 两口径方向一致与否看两表对照, 不可混用。Q1为单组合确定值无种子分布')
print('NOTE 成本定义差: Q1=单边费率x月度换手月末扣(首日建仓/末日清仓未扣); 62=往返成本退出时扣(期末未平仓盯市不扣卖出成本); 三档名义同值计费基数不同, 不作同费率优劣排序')
print('NOTE 未核实: 实际逐股披露日分布与本日历窗的吻合度未核实(未用fin_bs pubDate逐股对窗); 年报/一季报在4月、半年报在8月、三季报在10月的披露集中假设为日历惯例, 1月业绩预告等窗外披露未纳入; 官方退市日/退市归零损失(消失不计入均值=隐含再分配, Q1终值偏高; 62退市末段沿引擎未单独核实); totalShare季报陈旧与两期股本变动; 粗复权(Cf前填, |R|>0.25记0)与精确复权差; isST缺失默认False的面板对齐; 涨跌停/停牌不可成交与真实冲击/滑点未核实, 线性成本不含冲击非线性; 面板仅主板3446列非全A股')
print('NOTE 只描述不择时: 不报过线、不跑五线/奇偶分半、不据窗内/窗外差调参或造进出场规则; Q1为组合因子、62定级不变, 纸面only')
print('formal_pass=0')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
