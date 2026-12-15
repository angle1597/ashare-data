#!/usr/bin/env python3
"""4315 极端行情月(跌幅最大5个月)下Q1与62的表现拆解: 只描述不择时, formal_pass=0.
选月写死(事后选月): 以4309 K2等权FILT月净收益(0.5%单边成本档, 主档)对窗口
2021-01-04..2026-11-30共71个月排序, 取月收益最小的5个月; 月末才知道该月是否入选,
不是事前信号、不可据此择时/避险。另打印毛/0.25%/1%口径最差5月集合是否相同作核对,
不换口径选月。
月收益定义: 月净NAV因子=该月最后交易日净NAV/上月最后交易日净NAV(首月上月=1),
月收益=因子-1。K2 FILT=4309引擎(每日等权, 当日非ST且Cf>=3含前视过滤, valid=C有限
且|R|<=0.25, |R|>0.25记0, Cf前填粗复权); Q1=4301原Q1引擎(每月末PIT市值最小五分位,
次月组内每日等权); 二者成本=单边费率x月度单边换手月末扣(换手归属沿引擎: 跨月首日
目标权重换手记入前月并在前月末扣; 首日建仓/末日清仓未扣)。
62=4305全池BASE引擎(8槽持10日, T+1收盘买, 爆发日不进槽, 往返成本退出时扣, 空槽现金,
持仓粗复权盯市跨月不断), 30种子0-29。中位口径写明: 逐月收益=30种子各自该月
月因子-1后取中位(另报p10/p90与正收益种子数); 5月累计另有两种中位不可混:
 (a)逐月收益中位连乘, (b)每种子先连乘5个月因子再对30种子取中位(p10/p90);
二者不必相等, 全窗锚点2.7307为30种子终值中位, 亦不必等于逐月收益中位连乘。
三档成本0.25%/0.5%/1%: K2/Q1为单边费率, 62为往返成本, 名义同值计费基数不同,
不作同费率优劣排序; 主表月收益用0.5%档, 5月累计另报三档。
两段: 2021-2023/2024-2026。K2/Q1段值=净NAV切分(乘积=全窗); 62段锚点=4305口径
子段独立重跑各自从1起算(乘积不必=全窗); 另报最差5月落在两段的个数与段内子集累计
(取自全窗NAV月因子, 与62子段重跑锚点口径不同)。
锚点须复现: K2 FILT毛1.5202/净0.5% 1.4123(4309), Q1毛2.6658/净0.5% 2.4461(4301),
62净中位0.5% 2.7307(4305)。trial_count=1(选月规则写死, 描述性拆解)。
只描述不择时: 不报过线、不跑五线/奇偶分半、不据事后最差月造避险规则, formal_pass=0。
数据源仅本地 cache_full5_v2.npz + bs_aligned_v2.npz + fin_bs.csv.gz。"""
import warnings, hashlib, datetime, time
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
month_end_pos={mo:max(i for i,t in enumerate(idx) if days[t][:7]==mo) for mo in months}
month_ndays={mo:sum(1 for t in idx if days[t][:7]==mo) for mo in months}
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window={days[s]}..{days[e]} hold_days={len(idx)} months={len(months)} {months[0]}..{months[-1]} trial_count=1 select=worst5_by_K2_FILT_monthly_net0.5pct_expost main_cost=0.5% cost_grid=0.25%/0.5%/1%')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} seg1_days={seg1_end+1} seg2_days={len(idx)-seg1_end-1}')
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
# ---------- 等权引擎(K2 FILT=4309 / Q1=4301, 同一引擎两种成员定义) ----------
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
K2=ew(lambda t:(~isST[t])&(Cf[t]>=3))
Q1=ew(lambda t:QM[t])
print(f'FUNNEL elig_mean={np.mean(elig_n):.1f} q1_n_mean={np.mean([len(v) for v in q1_by.values()]):.1f} formations={len(months)} K2_FILT_daily_n={K2["daily_n"]:.1f} Q1_daily_n={Q1["daily_n"]:.1f} K2_turnover={K2["turn"]:.4f} Q1_turnover={Q1["turn"]:.4f}')
def net_nav(eng,cost):  # 4301/4309 metrics口径的净NAV日序列
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in eng['tm']: cum*=(1-cost*eng['tm'][mo])
  cf[i]=cum
 return eng['gnav']*cf
def monthly_factors(nav):  # nav与idx等长; 首月基准1
 out={}; prev=1.0
 for mo in months:
  v=float(nav[month_end_pos[mo]]); out[mo]=v/prev; prev=v
 return out
def weekly_t(nav):
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=nav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 return float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))),len(wr)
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
 wk={}
 for k,t in enumerate(range(s_,e_+1)): wk[week_key[t]]=nav[k]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))) if len(wr)>1 and wr.std(ddof=1)>0 else float('nan')
 return nav,terminal,ntr,maxdd(nav),wt,len(wr)
# 62全窗三档成本x30种子(存日NAV供月因子); 两段0.5%子段重跑锚点
S62={}   # cost -> dict(nav_list, term_med, dd_med, wt_med, trades_med)
for cost in COSTS:
 navs,terms,ntrs,dds,wts=[],[],[],[],[]
 for sd in range(30):
  nav,term,ntr,dd,wt,nw=run62(sd,strat_cands,cost,s,e)
  navs.append(nav); terms.append(term); ntrs.append(ntr); dds.append(dd); wts.append(wt)
 S62[cost]=dict(navs=navs,terms=np.array(terms),term_med=float(np.median(terms)),
                dd_med=float(np.median(dds)),wt_med=float(np.median(wts)),trades_med=float(np.median(ntrs)))
e1=max(i for i,x in enumerate(days) if x<='2023-12-31')
s2=days.index(next(x for x in days if x>='2024-01-01'))
seg62={}
for nm,ws,we in [('2021-2023',s,e1),('2024-2026',s2,e)]:
 terms=[run62(sd,strat_cands,0.005,ws,we)[1] for sd in range(30)]
 seg62[nm]=float(np.median(terms))
# ---------- 全窗三档成本锚点+两段锚点 ----------
navs_eq={('K2_FILT',c):net_nav(K2,c) for c in COSTS}
navs_eq.update({('Q1',c):net_nav(Q1,c) for c in COSTS})
for nm,eng in [('K2_FILT',K2),('Q1',Q1)]:
 for c in COSTS:
  nav=navs_eq[(nm,c)]; wt,nw=weekly_t(nav)
  print(f'ANCHOR {nm} gross={eng["gross"]:.4f} cost_oneway={c*100:.2f}% net={nav[-1]:.4f} maxDD_net={maxdd(nav):.4f} weekly_t={wt:+.4f} n_weeks={nw} seg1_2021-2023_net={nav[seg1_end]:.4f} seg2_2024-2026_net={nav[-1]/nav[seg1_end]:.4f} seg_product={nav[seg1_end]*(nav[-1]/nav[seg1_end]):.4f} turnover={eng["turn"]:.4f}')
for c in COSTS:
 g=S62[c]
 print(f'ANCHOR S62_BASE_med gross=NA cost_roundtrip={c*100:.2f}% net_med={g["term_med"]:.4f} term_p10={np.percentile(g["terms"],10):.4f} term_p90={np.percentile(g["terms"],90):.4f} maxDD_med={g["dd_med"]:.4f} weekly_t_med={g["wt_med"]:+.4f} trades_med={g["trades_med"]:.0f}')
print(f'ANCHOR S62_SEG cost_roundtrip=0.50% seg1_2021-2023_med={seg62["2021-2023"]:.4f} seg2_2024-2026_med={seg62["2024-2026"]:.4f} seg_product={seg62["2021-2023"]*seg62["2024-2026"]:.4f} full_med={S62[0.005]["term_med"]:.4f} (子段独立重跑各自从1起算, 乘积不必=全窗)')
assert round(K2['gross'],4)==1.5202 and round(navs_eq[('K2_FILT',0.005)][-1],4)==1.4123
assert round(Q1['gross'],4)==2.6658 and round(navs_eq[('Q1',0.005)][-1],4)==2.4461
assert abs(S62[0.005]['term_med']-2.7307)<0.0001
print(f'ANCHOR_CHECK K2_FILT_gross={K2["gross"]:.4f} vs4309=1.5202 diff={K2["gross"]-1.5202:+.4f} K2_net0.5={navs_eq[("K2_FILT",0.005)][-1]:.4f} vs4309=1.4123 diff={navs_eq[("K2_FILT",0.005)][-1]-1.4123:+.4f} Q1_gross={Q1["gross"]:.4f} vs4301=2.6658 diff={Q1["gross"]-2.6658:+.4f} Q1_net0.5={navs_eq[("Q1",0.005)][-1]:.4f} vs4301=2.4461 diff={navs_eq[("Q1",0.005)][-1]-2.4461:+.4f} S62_net0.5_med={S62[0.005]["term_med"]:.4f} vs4305=2.7307 diff={S62[0.005]["term_med"]-2.7307:+.4f} S62_seg1_med={seg62["2021-2023"]:.4f} vs4305=1.5217 diff={seg62["2021-2023"]-1.5217:+.4f} S62_seg2_med={seg62["2024-2026"]:.4f} vs4305=1.7074 diff={seg62["2024-2026"]-1.7074:+.4f}')
# ---------- 月因子(各成本)与选月 ----------
mf_eq={(nm,c):monthly_factors(navs_eq[(nm,c)]) for nm in ('K2_FILT','Q1') for c in COSTS}
mf_gross={'K2_FILT':monthly_factors(K2['gnav']),'Q1':monthly_factors(Q1['gnav'])}
# 62: cost -> seed x month 因子矩阵
mf62={}
for c in COSTS:
 mf62[c]=np.array([[monthly_factors(nav)[mo] for mo in months] for nav in S62[c]['navs']])
sel_basis=mf_eq[('K2_FILT',0.005)]
ranked=sorted(months,key=lambda mo:sel_basis[mo])
worst5_rank=ranked[:5]; worst5=sorted(worst5_rank)  # 时序
print('SELECT basis=K2_FILT_monthly_net_return_cost0.5pct_oneway ex_post=1 (月末才知入选, 非事前信号, 不可择时) n_months='+str(len(months)))
for r,mo in enumerate(ranked[:6],1):
 tag='WORST5' if r<=5 else 'NEXT6TH_not_selected'
 print(f'RANK {r} {tag} month={mo} ndays={month_ndays[mo]} K2_FILT_ret0.5={sel_basis[mo]-1:+.4f}')
for label,mf in [('gross',mf_gross['K2_FILT']),('net0.25',mf_eq[('K2_FILT',0.0025)]),('net1',mf_eq[('K2_FILT',0.01)])]:
 alt=sorted(sorted(months,key=lambda mo:mf[mo])[:5])
 print(f'SELECT_CHECK basis={label} worst5={",".join(alt)} same_as_net0.5={int(alt==worst5)}')
# 全71月分布描述(0.5%档)
def mstats(name,rets):
 rets=np.array(rets)
 print(f'MONTH_STATS {name} n={len(rets)} neg_months={int((rets<0).sum())} median_ret={np.median(rets):+.4f} mean_ret={rets.mean():+.4f} min_ret={rets.min():+.4f} max_ret={rets.max():+.4f}')
mstats('K2_FILT_net0.5',[mf_eq[('K2_FILT',0.005)][mo]-1 for mo in months])
mstats('Q1_net0.5',[mf_eq[('Q1',0.005)][mo]-1 for mo in months])
mstats('S62_monthly_median_net0.5',list(np.median(mf62[0.005],axis=0)-1))
# ---------- 最差5月逐月表(0.5%主档, 时序) ----------
print('TABLE_WORST5 cost_main=0.5% (K2/Q1单边; 62往返30种子逐月收益中位) cols=month rank ndays K2_ret Q1_ret S62_ret_med S62_ret_p10 S62_ret_p90 S62_pos_seeds Q1_minus_K2 S62med_minus_K2')
cum_k2=cum_q1=cum_62med=1.0
for mo in worst5:
 j=months.index(mo)
 k2r=mf_eq[('K2_FILT',0.005)][mo]-1; q1r=mf_eq[('Q1',0.005)][mo]-1
 s62rets=mf62[0.005][:,j]-1; s62med=float(np.median(s62rets))
 cum_k2*=1+k2r; cum_q1*=1+q1r; cum_62med*=1+s62med
 print(f'ROW {mo} rank={worst5_rank.index(mo)+1} ndays={month_ndays[mo]} K2_ret={k2r:+.4f} Q1_ret={q1r:+.4f} S62_ret_med={s62med:+.4f} S62_ret_p10={np.percentile(s62rets,10):+.4f} S62_ret_p90={np.percentile(s62rets,90):+.4f} S62_pos_seeds={int((s62rets>0).sum())}/30 Q1_minus_K2={q1r-k2r:+.4f} S62med_minus_K2={s62med-k2r:+.4f} cum_K2={cum_k2-1:+.4f} cum_Q1={cum_q1-1:+.4f} cum_S62_monthlymed_prod={cum_62med-1:+.4f}')
# 5月累计: 三档成本(K2/Q1确定值; 62两种中位)
for c in COSTS:
 ck=float(np.prod([mf_eq[('K2_FILT',c)][mo] for mo in worst5]))
 cq=float(np.prod([mf_eq[('Q1',c)][mo] for mo in worst5]))
 jj=[months.index(mo) for mo in worst5]
 seed_cum=np.prod(mf62[c][:,jj],axis=1)
 med_prod=float(np.prod(np.median(mf62[c][:,jj],axis=0)))
 print(f'CUM5 cost={c*100:.2f}% K2_factor={ck:.4f} K2_cumret={ck-1:+.4f} Q1_factor={cq:.4f} Q1_cumret={cq-1:+.4f} S62_monthlymed_prod_factor={med_prod:.4f} S62_monthlymed_prod_cumret={med_prod-1:+.4f} S62_seedcum_med_factor={np.median(seed_cum):.4f} S62_seedcum_med_cumret={np.median(seed_cum)-1:+.4f} S62_seedcum_p10_factor={np.percentile(seed_cum,10):.4f} S62_seedcum_p90_factor={np.percentile(seed_cum,90):.4f} S62_seedcum_pos_seeds={int((seed_cum>1).sum())}/30 Q1_minus_K2_cumret={(cq-1)-(ck-1):+.4f} S62seedmed_minus_K2_cumret={(np.median(seed_cum)-1)-(ck-1):+.4f}')
# 汇总计数(0.5%主档, 供report引用)
q1_worse=sum(1 for mo in worst5 if mf_eq[('Q1',0.005)][mo]<mf_eq[('K2_FILT',0.005)][mo])
s62_better=sum(1 for mo in worst5 if np.median(mf62[0.005][:,months.index(mo)])>mf_eq[('K2_FILT',0.005)][mo])
s62_neg=sum(1 for mo in worst5 if np.median(mf62[0.005][:,months.index(mo)])<1)
print(f'SUMMARY worst5 Q1_worse_than_K2_months={q1_worse}/5 S62med_better_than_K2_months={s62_better}/5 S62med_negative_months={s62_neg}/5 rank5_minus_rank6_K2_ret={(sel_basis[ranked[4]]-1)-(sel_basis[ranked[5]]-1):+.4f}')
# ---------- 两段分布: 最差5月落点与段内子集累计(0.5%, 全窗NAV月因子) ----------
seg_of={mo:('2021-2023' if mo<='2023-12' else '2024-2026') for mo in months}
for seg in ('2021-2023','2024-2026'):
 sub=[mo for mo in worst5 if seg_of[mo]==seg]
 n_seg=sum(1 for mo in months if seg_of[mo]==seg)
 if sub:
  ck=float(np.prod([mf_eq[('K2_FILT',0.005)][mo] for mo in sub]))
  cq=float(np.prod([mf_eq[('Q1',0.005)][mo] for mo in sub]))
  jj=[months.index(mo) for mo in sub]
  seed_cum=np.prod(mf62[0.005][:,jj],axis=1)
  med_prod=float(np.prod(np.median(mf62[0.005][:,jj],axis=0)))
  print(f'SEG_DIST seg={seg} seg_months={n_seg} worst5_in_seg={len(sub)} months={",".join(sub)} K2_sub_cumret={ck-1:+.4f} Q1_sub_cumret={cq-1:+.4f} S62_monthlymed_prod_cumret={med_prod-1:+.4f} S62_seedcum_med_cumret={np.median(seed_cum)-1:+.4f}')
 else:
  print(f'SEG_DIST seg={seg} seg_months={n_seg} worst5_in_seg=0 months=none')
print('NOTE 事后选月: 最差5月以全窗71个月K2 FILT月净收益排序选出, 月末前不可知, 只描述极端月内Q1/62相对K2的表现, 不构成择时/避险规则, 不外推到未来极端月; 5个月样本小, 逐月差不作显著性申报')
print('NOTE 中位口径: 62逐月收益中位=30种子各自月收益的中位; S62_monthlymed_prod=逐月收益中位连乘; S62_seedcum_med=每种子5月因子连乘后取中位; 三者与全窗终值中位2.7307互不必相等, 不可混用。K2/Q1为单组合确定值无种子分布')
print('NOTE 成本定义差: K2/Q1=单边费率x月度换手月末扣(首日建仓/末日清仓未扣); 62=往返成本退出时扣(期末未平仓盯市不扣卖出成本); 三档名义同值计费基数不同, 不作同费率优劣排序。62月收益含跨月持仓盯市与空槽现金, 退出成本记入退出月')
print('NOTE 未核实: 官方退市日/退市归零损失(消失当日不计入均值=隐含再分配, K2/Q1终值偏高; 62退市末段沿引擎未单独核实); totalShare季报陈旧与两期股本变动(Q1市值); 粗复权(Cf前填, |R|>0.25记0)与精确复权差; isST缺失默认False的面板对齐; K2 FILT当日ST/价<3过滤含前视(选月基准含此口径, 规范锚PIT未在本项选月); 涨跌停/停牌不可成交与真实冲击/滑点未核实, 线性成本不含冲击非线性; 面板仅主板3446列非全A股')
print('NOTE 只描述不择时: 不报过线、不跑五线/奇偶分半、不据事后最差月调参或造规则; Q1为组合因子、62定级不变, 纸面only')
print('formal_pass=0')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
