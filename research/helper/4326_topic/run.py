#!/usr/bin/env python3
"""4326 高换手Q5排除对Q1预注册一格检验(固定不调参, 只作排除判定)。
机制: 4231证最高换手五分位(Q5)事后1日/5日期望显著为负、6/6年一致, 只作排除标记;
若该排除在小市值Q1组合内有效, 形成时剔除Q1内形成日换手最高五分位后, 净终值/回撤/周t
应不劣于(或优于)原Q1; 若明显变差, 则高换手排除不迁移到Q1月度组合、或Q1收益恰含高换手成分。
预注册一格(写死): 每月形成时在4241/4301 Q1内, 按形成日turn降序剔除最高 int(0.2*len(Q1)) 只
(向下取整, 即Q1内换手最高五分位); turn口径沿4231=daily_bs.parquet的turn列(baostock, 单位%),
对齐到面板[形成日,股]; turn缺失/非有限/<=0者不参与排序、保留在组合内并计数(不剔)。
不扫剔除比例/换手窗/阈值, trial_count=1。对照=原Q1同引擎同成本。
Q1构造/引擎完全沿4241/4279/4301: PIT真实市值(fin_bs totalShare按pubDate<=形成日取最近一期
x close_bs未复权), 每月末形成Q1=int(0.2*elig)只最小市值, 资格=主板&有成交&非ST&Cf>=3&市值有限>0,
次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30, Rc=Cf前填粗复权|R|>0.25记0,
valid=C有限&|R|<=0.25, 成本=单边费率x月度单边换手月末扣(首日建仓/末日清仓未扣, 4241口径),
周t=ISO周一键、周内最后交易日净NAV之比, t=mean/(std(ddof=1)/sqrt(n))。
主表成本0.5%单边; 另补三档成本0.25%/0.5%/1%净终值与两段净终值(2021-2023/2024-2026,
2023年12月成本计入前段, 两段乘积=全窗净终值), 同4301描述口径。
锚点须复现4301: 原Q1净2.4461周t+1.8096。组合因子非单票候选, 不报过线、不做奇偶分半救活、
只作排除判定不调参, formal_pass=0。需pyarrow读parquet, 用.venv-realtime的python(同4231)。"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'fin_bs',sha(f'{W}/data/fin_bs.csv.gz'),'daily_bs',sha(f'{W}/data/daily_bs.parquet'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
COSTS=[0.0025,0.005,0.01]
# ---- turn matrix aligned to panel (4231口径) ----
bs=pd.read_parquet(f'{W}/data/daily_bs.parquet',columns=['date','code','turn'])
bs['sym']=bs['code'].str.replace('.','',regex=False)
didx={x:i for i,x in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
bs=bs[bs['date'].isin(didx)&bs['sym'].isin(sidx)]
turn=np.full((T,N),np.nan)
turn[bs['date'].map(didx).values,bs['sym'].map(sidx).values]=bs['turn'].values.astype(float)
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 preregistered_one_cell=drop_top_turnover_quintile_within_Q1_k=int(0.2*len(Q1)) turn=daily_bs.turn_baostock_pct_4231 turn_rows_aligned={len(bs)} main_cost_oneway=0.5% cost_grid=0.25%/0.5%/1% segments=2021-2023/2024-2026')
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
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
months=sorted({days[t][:7] for t in idx})
form_day={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold_days={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
elig_by={}; q1_by={}; excl_by={}; drop_n={}; miss_n={}; cut_turn={}; kept_turn_max={}
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
 q1=order[:n1]
 elig_by[mo]=ii; q1_by[mo]=q1
 tv=turn[ft,q1]; ok=np.isfinite(tv)&(tv>0)
 miss_n[mo]=int((~ok).sum())
 k=int(0.2*len(q1))  # 预注册一格: 剔Q1内形成日换手最高k只
 ranked=q1[ok][np.argsort(tv[ok],kind='stable')]  # turn升序
 drop=set(ranked[-k:].tolist()) if k>0 else set()
 excl_by[mo]=np.array([j for j in q1 if j not in drop])
 drop_n[mo]=len(drop)
 cut_turn[mo]=float(turn[ft,ranked[-k]]) if k>0 else float('nan')  # 被剔组最低turn=分界
 kept_valid=[j for j in excl_by[mo] if np.isfinite(turn[ft,j]) and turn[ft,j]>0]
 kept_turn_max[mo]=float(np.max(turn[ft,kept_valid])) if kept_valid else float('nan')
def run_engine(pick_by):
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
 return dict(gnav=gnav,tm=tm,gross=float(gnav[-1]),turn=float(turn_m.sum()),
             turn_m_mean=float(turn_m.mean()),daily_n=float(np.mean(ns)))
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} seg1_hold_days={seg1_end+1} seg2_hold_days={len(idx)-seg1_end-1} def=seg1_netNAV_end/1,seg2_netNAV_final/netNAV_seg1end,product=full_net')
def metrics(eng,cost):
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
 return dict(net=float(nnav[-1]),dd=dd,wt=wt,nweeks=len(wr),
             wmean=float(wr.mean()),wstd=float(wr.std(ddof=1)),
             seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]))
ports=[('ORIG_Q1',q1_by),('EXCL_Q1_drop_top_turnover_quintile',excl_by)]
engs={tag:run_engine(pick) for tag,pick in ports}
main_m={tag:metrics(engs[tag],0.005) for tag,_ in ports}
elig_mean=float(np.mean([len(elig_by[mo]) for mo in months]))
q1_mean=float(np.mean([len(q1_by[mo]) for mo in months]))
q1_total=int(sum(len(v) for v in q1_by.values())); miss_total=int(sum(miss_n.values()))
print(f'FUNNEL universe_mainboard={int(main.sum())} elig_mean={elig_mean:.1f} elig_min={min(len(v) for v in elig_by.values())} elig_max={max(len(v) for v in elig_by.values())} q1_n_mean={q1_mean:.1f} formations={len(months)} hold_days={len(idx)} daily_n_mean_orig={engs["ORIG_Q1"]["daily_n"]:.1f}')
print(f'FUNNEL_EXCL drop_n_mean={np.mean(list(drop_n.values())):.1f} drop_n_min={min(drop_n.values())} drop_n_max={max(drop_n.values())} kept_n_mean={np.mean([len(v) for v in excl_by.values()]):.1f} daily_n_mean={engs["EXCL_Q1_drop_top_turnover_quintile"]["daily_n"]:.1f} turn_missing_in_Q1_total={miss_total} turn_missing_per_formation_mean={miss_total/len(months):.4f} turn_missing_months_with_any={sum(1 for v in miss_n.values() if v>0)} q1_stock_formations={q1_total} turn_missing_pct={miss_total/q1_total*100:.4f}')
cuts=np.array(list(cut_turn.values())); kmax=np.array(list(kept_turn_max.values()))
print(f'TURN_CUT dropped_group_min_turn_pct median={np.median(cuts):.4f} min={cuts.min():.4f} max={cuts.max():.4f} kept_group_max_turn_pct median={np.median(kmax):.4f} min={kmax.min():.4f} max={kmax.max():.4f} (turn单位%, 形成日Q1内分界)')
for tag,_ in ports:
 e,m=engs[tag],main_m[tag]
 print(f"{tag} gross_terminal={e['gross']:.4f} net_terminal_0.5pct={m['net']:.4f} maxDD_net={m['dd']:.4f} weekly_t={m['wt']:+.4f} n_weeks={m['nweeks']} weekly_mean={m['wmean']:+.6f} weekly_std={m['wstd']:.6f} turnover_total_oneway={e['turn']:.4f} turnover_monthly_mean={e['turn_m_mean']:.4f}")
orig_e,orig_m=engs['ORIG_Q1'],main_m['ORIG_Q1']
e,m=engs['EXCL_Q1_drop_top_turnover_quintile'],main_m['EXCL_Q1_drop_top_turnover_quintile']
print(f"DIFF EXCL_minus_orig gross={e['gross']-orig_e['gross']:+.4f} net={m['net']-orig_m['net']:+.4f} net_ratio={m['net']/orig_m['net']:.4f} maxDD_net={m['dd']-orig_m['dd']:+.4f} weekly_t={m['wt']-orig_m['wt']:+.4f} turnover={e['turn']-orig_e['turn']:+.4f}")
print(f"ANCHOR orig_net={orig_m['net']:.4f} vs4301=2.4461 diff={orig_m['net']-2.4461:+.4f} orig_weekly_t={orig_m['wt']:+.4f} vs4301=+1.8096 diff={orig_m['wt']-1.8096:+.4f}")
print('TABLE_MAIN portfolio gross net_0.5pct maxDD_net weekly_t turnover')
for tag,_ in ports:
 e,m=engs[tag],main_m[tag]
 print(f"ROW {tag} {e['gross']:.4f} {m['net']:.4f} {m['dd']:.4f} {m['wt']:+.4f} {e['turn']:.4f}")
print('TABLE_COST portfolio net_0.25pct net_0.5pct net_1pct')
for tag,_ in ports:
 nets=[metrics(engs[tag],c)['net'] for c in COSTS]
 print(f"COSTROW {tag} {nets[0]:.4f} {nets[1]:.4f} {nets[2]:.4f}")
print('TABLE_SEGMENT portfolio seg1_2021-2023_net seg2_2024-2026_net product full_net_0.5pct product_minus_full')
for tag,_ in ports:
 m=main_m[tag]; prod=m['seg1']*m['seg2']
 print(f"SEGROW {tag} {m['seg1']:.4f} {m['seg2']:.4f} {prod:.4f} {m['net']:.4f} {prod-m['net']:+.4f}")
print('NOTE 预注册一格写死: Q1内剔形成日turn最高int(0.2*len(Q1))只, turn缺失/非有限/<=0保留并计数; 不扫比例/换手窗/阈值, 只作排除判定不调参; 成本三档同毛NAV同月度换手仅改单边费率; 分段2023年12月成本计入前段; 首日建仓与末日清仓成本未扣(4241口径); trial_count=1')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 两组合终值均偏高、高换手组退市集中度差异未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; turn为baostock口径(流通股本分母)与官方换手率差; 涨跌停无法成交/停牌无法调仓/小票真实冲击成本未核实, 线性成本不含冲击非线性; 4231的Q5负效应为全市场日频1日/5日口径, 与本项Q1月度组合的期限/截面不同, 迁移性正是本项所测')
print('NOTE 组合因子非单票候选, 不报过线、不做奇偶分半救活; 只作排除判定')
print('formal_pass=0')
