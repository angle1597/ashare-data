#!/usr/bin/env python3
"""4313 退市风险票剔除前后差异审计(被剔票名单与影响, formal_pass=0, 只审计不作过滤规则)。
背景4225/4309: 窗口2021-01-04..2026-11-30内末次成交后消失175只, 退市归零未计。
风险定义写死:
 (a) PIT可知风险=形成/入场时ST或价<3: Q1形成资格/62 elig/等权PIT(t-1资格)已在资格外,
     故三组合入场时此类占比按构造=0(代码内计数核对), 本项不另设PIT过滤;
 (b) 疑似退市(事后标签, 仅审计不作信号)=窗口内有成交且窗口末20个交易日无成交
     (末次成交<=窗口末日序号-20; 4309口径174只, 另报末次成交早于窗口末日的175只)。
     长停牌与真退市不可分, 非官方退市数, 官方退市日/清算价未核实。
审计: Q1(4279/4241口径)/等权PIT(4309 K2规范锚)/62全池BASE(4305冻结引擎,30种子中位)
 三组合原版 vs 事后剔除疑似退市版(未来函数, 标注): Q1每月成员中删疑似票不补位、
 等权每日成分中删疑似票、62候选池删疑似票(同种子重抽, 含种子噪声)。
 报: 持仓/候选/交易中疑似票占比、净终值差、三档成本(Q1/等权单边0.25/0.5/1% x月度换手;
 62往返0.25/0.5/1%退出扣, 定义不同不作同费率排序)、两段(Q1/等权净NAV分段乘积=全窗;
 62子段重跑各自从1起算)、名单计数(全名单附output末尾)。
 两版均未计退市归零(消失当日不计入均值/盯市前填), 剔除差!=归零损失。
 trial_count=1(审计), 不跑五线/奇偶分半, 不报过线, formal_pass=0。"""
import sys, os, warnings, hashlib, datetime, collections
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pandas as pd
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
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 costs=0.25%/0.5%/1%')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']; s,e=idx[0],idx[-1]
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
e1=idx[seg1_end]; s2=idx[seg1_end+1]
print(f'SEGMENTS seg1={days[s]}..{days[e1]} days={seg1_end+1} seg2={days[s2]}..{days[e]} days={len(idx)-seg1_end-1}')
# ---------- 疑似退市事后标签 ----------
last=np.array([T-1-int(np.argmax(traded[::-1,j])) if traded[:,j].any() else -1 for j in range(N)])
gone175=(last>=s)&(last<e)                 # 4309: 窗口内消失175
sus=(last>=s)&(last<=e-20)                 # 主定义: 末20个交易日无成交
sus_idx=np.where(sus)[0]
by_year=collections.Counter(days[t][:4] for t in last[sus])
print(f'SUSPECT def=traded_in_window_and_no_trade_last20_window_days n={int(sus.sum())} gone_before_end175={int(gone175.sum())} diff={int(gone175.sum()-sus.sum())} last20_window={days[e-19]}..{days[e]} share_of_cols={sus.mean():.4f}')
print('SUSPECT_BY_LAST_TRADE_YEAR '+' '.join(f'{y}={by_year.get(y,0)}' for y in ['2021','2022','2023','2024','2025','2026']))
# 末次成交日PIT状态(消失时点可知, 非入场时点)
lt=last[sus_idx]
print(f'SUSPECT_AT_LAST_TRADE isST_n={int(isST[lt,sus_idx].sum())}/{len(sus_idx)} share={isST[lt,sus_idx].mean():.4f} price_lt3_n={int((Cf[lt,sus_idx]<3).sum())}/{len(sus_idx)} share={(Cf[lt,sus_idx]<3).mean():.4f} either_n={int((isST[lt,sus_idx]|(Cf[lt,sus_idx]<3)).sum())}/{len(sus_idx)}')
# ---------- 通用日等权引擎(Q1/等权, 4279/4309口径) ----------
months=sorted({days[t][:7] for t in idx})
def engine(M):
 rets=[];ns=[];sus_ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); sus_ns.append(int((m&sus).sum()))
  r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); gnav=np.cumprod(1+rets); out={'gross':float(gnav[-1]),'turn':float(sum(tm.values())),
  'daily_n':float(np.mean(ns)),'stock_days':int(sum(ns)),'sus_stock_days':int(sum(sus_ns)),
  'sus_daily_mean':float(np.mean(sus_ns)),'ever_held':int((M[idx]&valid[idx]).any(0).sum()),
  'sus_ever_held':int(((M[idx]&valid[idx]).any(0)&sus).sum())}
 for cost in COSTS:
  cf=np.ones(len(idx)); cum=1.0
  for i,t in enumerate(idx):
   mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
   if nxt!=mo and mo in tm: cum*=(1-cost*tm[mo])
   cf[i]=cum
  nnav=gnav*cf
  out[cost]=dict(net=float(nnav[-1]),seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]),
   dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min()))
 return out
def report(tag,orig,ex):
 print(f"{tag} orig gross={orig['gross']:.4f} turn={orig['turn']:.4f} daily_n={orig['daily_n']:.1f} stock_days={orig['stock_days']} sus_stock_days={orig['sus_stock_days']} sus_stockday_share={orig['sus_stock_days']/orig['stock_days']:.4f} sus_daily_mean={orig['sus_daily_mean']:.2f} ever_held={orig['ever_held']} sus_ever_held={orig['sus_ever_held']} sus_ever_share={orig['sus_ever_held']/orig['ever_held']:.4f}")
 print(f"{tag} exsus gross={ex['gross']:.4f} turn={ex['turn']:.4f} daily_n={ex['daily_n']:.1f} stock_days={ex['stock_days']} sus_stock_days={ex['sus_stock_days']} ever_held={ex['ever_held']}")
 for c in COSTS:
  o,x=orig[c],ex[c]
  print(f"ROW {tag} cost_oneway={c*100:.2f}% net_orig={o['net']:.4f} net_exsus={x['net']:.4f} diff_ex_minus_orig={x['net']-o['net']:+.4f} ratio={x['net']/o['net']:.4f} seg1_orig={o['seg1']:.4f} seg1_exsus={x['seg1']:.4f} seg1_diff={x['seg1']-o['seg1']:+.4f} seg2_orig={o['seg2']:.4f} seg2_exsus={x['seg2']:.4f} seg2_diff={x['seg2']-o['seg2']:+.4f} maxDD_net_orig={o['dd']:.4f} maxDD_net_exsus={x['dd']:.4f}")
# ---------- Q1(4279口径) ----------
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
sidx={s_:i for i,s_ in enumerate(syms)}; day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
share=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val=g['totalShare'].values.astype(float)
 k=np.searchsorted(pub,day_ord,side='right')-1; ok=k>=0; share[ok,j]=val[k[ok]]
mcap=close_bs*share
form_day={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold_days={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
q1_by={}; elig_n=[]; pit_risk_in_q1=0; q1_inst=0; q1_sus_inst=0
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; elig_n.append(len(ii))
 order=ii[np.argsort(mcap[ft,ii])]; q1=order[:int(0.2*len(order))]; q1_by[mo]=q1
 pit_risk_in_q1+=int((isST[ft,q1]|(Cf[ft,q1]<3)).sum()); q1_inst+=len(q1); q1_sus_inst+=int(sus[q1].sum())
print(f'Q1_FUNNEL formations={len(months)} elig_mean={np.mean(elig_n):.1f} q1_inst={q1_inst} q1_n_mean={q1_inst/len(months):.1f} q1_sus_inst={q1_sus_inst} q1_sus_inst_share={q1_sus_inst/q1_inst:.4f} q1_sus_monthly_mean={q1_sus_inst/len(months):.2f} pit_risk_ST_or_lt3_at_formation_in_q1={pit_risk_in_q1}')
def mask_from(pick_by):
 M=np.zeros((T,N),bool)
 for mo,pick in pick_by.items(): M[np.ix_(hold_days[mo],pick)]=True
 return M
q1_orig=engine(mask_from(q1_by))
q1_ex=engine(mask_from({mo:q[~sus[q]] for mo,q in q1_by.items()}))
report('Q1',q1_orig,q1_ex)
print(f"ANCHOR Q1 net0.5={q1_orig[0.005]['net']:.4f} vs4279=2.4461 diff={q1_orig[0.005]['net']-2.4461:+.4f}")
assert round(q1_orig[0.005]['net'],4)==2.4461
# ---------- 等权PIT(4309 K2规范锚) ----------
Mew=np.zeros((T,N),bool)
for t in idx: Mew[t]=np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)
ew_orig=engine(Mew); Mew_ex=Mew.copy(); Mew_ex[:,sus]=False; ew_ex=engine(Mew_ex)
report('EW_PIT',ew_orig,ew_ex)
print(f"ANCHOR EW_PIT net0.5={ew_orig[0.005]['net']:.4f} vs4309=1.2452 diff={ew_orig[0.005]['net']-1.2452:+.4f}")
assert round(ew_orig[0.005]['net'],4)==1.2452
# ---------- 62全池BASE(4305冻结引擎逐字信号层) ----------
ISST=isST.astype(float); Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
bad=np.abs(R)>0.25
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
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
mask62=elig62&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
strat={}
for t in range(s,e):
 if int(mask62[t-1].sum())>20: continue
 ii=np.where(mask62[t-1]&traded[t]&elig62[t]&~luS[t])[0]
 if len(ii): strat[t]=ii
strat_ex={t:ii[~sus[ii]] for t,ii in strat.items()}
strat_ex={t:ii for t,ii in strat_ex.items() if len(ii)}
cand_inst=sum(len(v) for v in strat.values()); cand_sus=sum(int(sus[v].sum()) for v in strat.values())
cand_codes=set(np.concatenate(list(strat.values())).tolist()); cand_sus_codes=[j for j in cand_codes if sus[j]]
pit_risk62=sum(int((isST[t,v]|(Cf[t,v]<3)).sum()) for t,v in strat.items())
print(f'S62_FUNNEL entry_days={len(strat)} cand_inst={cand_inst} cand_sus_inst={cand_sus} cand_sus_share={cand_sus/cand_inst:.4f} cand_codes={len(cand_codes)} cand_sus_codes={len(cand_sus_codes)} cand_sus_code_share={len(cand_sus_codes)/len(cand_codes):.4f} entry_days_exsus={len(strat_ex)} pit_risk_ST_or_lt3_at_entry_cand={pit_risk62}')
def run62(seed,cands,cost,s_,e_):
 rng=np.random.default_rng(seed); K,Hd=8,10
 cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int); ntr=0; ntr_sus=0
 for t in range(s_,e_+1):
  for j in range(K):
   i=hold[j]
   if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
    cap[j]*=(1+P[t,i]/P[ent[j],i]-1-cost); hold[j]=-1; ntr+=1
  if t<e_ and t in cands:
   free=[j for j in range(K) if hold[j]<0]
   if free:
    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
    if cl:
     pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
     for j,i in zip(free,pick):
      hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; ntr_sus+=int(sus[i])
 v=cap.copy()
 for j in range(K):
  if hold[j]>=0: v[j]=cap[j]*P[e_,hold[j]]/P[ent[j],hold[j]]
 return float(v.sum()),ntr,ntr_sus
windows=[('FULL',s,e),('2021-2023',s,e1),('2024-2026',s2,e)]
res={}
for tag,cands in [('BASE',strat),('EXSUS',strat_ex)]:
 for wname,ws,we in windows:
  for cost in COSTS:
   terms=[];ntrs=[];nsus=[]
   for sd in range(30):
    f,n,ns_=run62(sd,cands,cost,ws,we); terms.append(f);ntrs.append(n);nsus.append(ns_)
   res[(tag,wname,cost)]=(float(np.median(terms)),float(np.median(ntrs)),float(np.median(nsus)),float(np.mean(nsus)))
   print(f"ROW S62 {tag} {wname} cost_roundtrip={cost*100:.2f}% term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} term_p90={np.percentile(terms,90):.4f} trades_med={np.median(ntrs):.0f} sus_entries_med={np.median(nsus):.0f} sus_entries_mean={np.mean(nsus):.2f} sus_entry_share_mean={np.mean(nsus)/np.mean(ntrs):.4f}")
for wname,ws,we in windows:
 for cost in COSTS:
  o=res[('BASE',wname,cost)]; x=res[('EXSUS',wname,cost)]
  print(f"DIFF S62 {wname} cost_roundtrip={cost*100:.2f}% net_med_orig={o[0]:.4f} net_med_exsus={x[0]:.4f} diff_ex_minus_orig={x[0]-o[0]:+.4f} ratio={x[0]/o[0]:.4f}")
print(f"ANCHOR S62 BASE FULL cost0.5 term_med={res[('BASE','FULL',0.005)][0]:.4f} vs4305=2.7307 diff={res[('BASE','FULL',0.005)][0]-2.7307:+.4f}")
assert round(res[('BASE','FULL',0.005)][0],4)==2.7307
# ---------- 名单(计数+全名单) ----------
q1_ever=set(np.concatenate(list(q1_by.values())).tolist())
ew_ever=set(np.where((Mew[idx]&valid[idx]).any(0))[0].tolist())
in_q1=[j for j in sus_idx if j in q1_ever]; in_ew=[j for j in sus_idx if j in ew_ever]
in_62=[j for j in sus_idx if j in cand_codes]
in_any=[j for j in sus_idx if j in q1_ever or j in ew_ever or j in cand_codes]
print(f'LIST_COUNT suspect={len(sus_idx)} ever_in_Q1={len(in_q1)} ever_in_EW_PIT={len(in_ew)} ever_62_cand={len(in_62)} ever_in_any={len(in_any)} never_in_any={len(sus_idx)-len(in_any)}')
print('LIST suspect_code last_trade_date in_Q1 in_EW_PIT in_62cand isST_at_last price_at_last')
for j in sus_idx:
 print(f"LISTROW {syms[j]} {days[last[j]]} {int(j in q1_ever)} {int(j in ew_ever)} {int(j in cand_codes)} {int(isST[last[j],j])} {Cf[last[j],j]:.2f}")
print('NOTE 事后剔除=未来函数(疑似标签用窗口末信息), 只量影响方向/量级, 不作过滤规则; PIT可知ST/价<3已在三组合资格外(入场占比按构造0, 见漏斗计数)')
print('NOTE 两版均未计退市归零: 消失当日valid=False不计入Q1/等权均值(权重隐含再分配), 62盯市前填/顺延退出; 剔除差含疑似票消失前收益的移除, 不等于归零损失, 真实终值偏高幅度未核实')
print('NOTE 未核实: 官方退市日/清算价/长停牌与真退市区分; 粗复权vs精确复权; |R|>0.25记0; isST面板对齐; 涨跌停/停牌不可成交与真实冲击; Q1/等权首日建仓末日清仓成本未扣; 62剔除版同种子重抽含种子噪声、期末未平仓盯市不扣卖出成本')
print('NOTE 成本定义差: Q1/等权单边x月度换手, 62往返退出扣, 三档名义同值计费基数不同不作同费率排序; 只审计不调参、不跑五线/奇偶分半')
print('formal_pass=0')
