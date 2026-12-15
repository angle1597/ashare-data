#!/usr/bin/env python3
"""4319 低价股3-5元段单独检验: 月末形成篮子净终值/回撤/周t与退市占比(formal_pass=0)。
背景: 4230日形成低价(3-5元)篮子毛1.9367/净(0.5%)1.4013, 4242五线全样本仅2/5
 (奇半1/5/偶半3/5)已降级观察不报过线。本项只判定月末形成一格(写死不调参):
 每月末形成日(次月持有, 4279 form_day口径)资格=主板&形成日有成交(C有限&V>0)
 &非ST&Cf in [3,5](4230价段/资格口径, Cf前填粗复权价), 次月组内每日等权再平衡,
 valid=C有限且|R|<=0.25(|R|>0.25记0, Rc=Cf前填粗复权, 同4230/4279)。
 窗口2021-01-04..2026-11-30(71次形成/1431持有日)。
成本=单边费率(0.25%/0.5%/1%三档) x 月度单边换手月末扣(日等权再平衡+成员更替,
 4279/4309引擎; 首日建仓/末日清仓未扣)。净NAV=毛NAV x 累计成本因子;
 回撤=净NAV最大回撤; 周t=ISO周一键/周内最后交易日净NAV之比,
 t=mean/(std(ddof=1)/sqrt(n)); 两段=2021-2023净NAV段/2024-2026段(乘积=全窗, 4309口径)。
对照: (a)4230日形成低价篮子同引擎复现锚点(毛1.9367/净0.5% 1.4013/换手64.5582);
 (b)K2等权FILT(4309: 当日非ST&Cf>=3每日等权, 含当日过滤前视, 净0.5%锚1.4123)。
疑似退市占比沿4313口径: 窗口内有成交且窗口末20个交易日无成交=174只(事后标签,
 长停牌与真退市不可分, 非官方退市数); 报月末篮子形成实例/持仓股日/曾入篮代码占比,
 及日形成低价篮子/K2同口径对照。两版均未计退市归零, 终值偏高。
价口径审计(4237): Cf为前复权式缩放价, 形成实例中Cf in [3,5]但close_bs(未复权)
 >5/<3的混入占比, 及close_bs in [3,5]合格票被Cf口径漏掉的占比, 只量化不改口径。
trial_count=1(月末形成一格写死, 不扫价段/形成频率); 组合因子非单票候选,
 不重跑五线/奇偶分半救活, 只判定不报过线, formal_pass=0。"""
import warnings, hashlib, collections
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
COSTS=[0.0025,0.005,0.01]
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 costs_oneway=0.25%/0.5%/1% cell=month_end_form_low3to5')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']; s,e=idx[0],idx[-1]
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'SEGMENTS seg1={days[s]}..{days[idx[seg1_end]]} days={seg1_end+1} seg2={days[idx[seg1_end+1]]}..{days[e]} days={len(idx)-seg1_end-1} hold_days={len(idx)}')
# ---------- 疑似退市事后标签(4313口径) ----------
last=np.array([T-1-int(np.argmax(traded[::-1,j])) if traded[:,j].any() else -1 for j in range(N)])
sus=(last>=s)&(last<=e-20)
print(f'SUSPECT def=traded_in_window_and_no_trade_last20_window_days n={int(sus.sum())} last20_window={days[e-19]}..{days[e]} share_of_cols={sus.mean():.4f} (4313口径, 事后标签非官方退市数)')
assert int(sus.sum())==174
# ---------- 通用日等权引擎(4279/4309) ----------
def engine(M):
 rets=[];ns=[];sus_ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); sus_ns.append(int((m&sus).sum()))
  r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); gnav=np.cumprod(1+rets)
 held=(M[idx]&valid[idx])
 out=dict(gross=float(gnav[-1]),gdd=float((np.concatenate([[1],gnav])/np.maximum.accumulate(np.concatenate([[1],gnav]))-1).min()),
  turn=float(sum(tm.values())),turn_months=len(tm),daily_n=float(np.mean(ns)),
  daily_n_min=int(np.min(ns)),daily_n_max=int(np.max(ns)),stock_days=int(sum(ns)),
  sus_stock_days=int(sum(sus_ns)),sus_daily_mean=float(np.mean(sus_ns)),
  ever_held=int(held.any(0).sum()),sus_ever_held=int((held.any(0)&sus).sum()))
 for cost in COSTS:
  cf=np.ones(len(idx)); cum=1.0
  for i,t in enumerate(idx):
   mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
   if nxt!=mo and mo in tm: cum*=(1-cost*tm[mo])
   cf[i]=cum
  nnav=gnav*cf
  wk={}
  for i,t in enumerate(idx):
   ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=nnav[i]
  wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
  out[cost]=dict(net=float(nnav[-1]),seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]),
   dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min()),
   wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))),nweeks=len(wr),
   wmean=float(wr.mean()),wstd=float(wr.std(ddof=1)))
 return out
def report(tag,k):
 print(f"{tag} gross={k['gross']:.4f} gross_maxDD={k['gdd']:.4f} turnover_oneway={k['turn']:.4f} turnover_months={k['turn_months']} turnover_monthly_mean={k['turn']/71:.4f} daily_n={k['daily_n']:.1f} daily_n_min={k['daily_n_min']} daily_n_max={k['daily_n_max']} stock_days={k['stock_days']} ever_held={k['ever_held']}")
 print(f"{tag}_SUSPECT sus_stock_days={k['sus_stock_days']}/{k['stock_days']} sus_stockday_share={k['sus_stock_days']/k['stock_days']:.4f} sus_daily_mean={k['sus_daily_mean']:.2f} sus_ever_held={k['sus_ever_held']}/{k['ever_held']} sus_ever_share={k['sus_ever_held']/k['ever_held']:.4f} sus_ever_of_174={k['sus_ever_held']}/174 share={k['sus_ever_held']/174:.4f}")
 for c in COSTS:
  m=k[c]
  print(f"ROW {tag} cost_oneway={c*100:.2f}% net={m['net']:.4f} maxDD_net={m['dd']:.4f} weekly_t={m['wt']:+.4f} n_weeks={m['nweeks']} weekly_mean={m['wmean']:+.6f} weekly_std={m['wstd']:.6f} seg1_2021-2023_net={m['seg1']:.4f} seg2_2024-2026_net={m['seg2']:.4f} seg_product={m['seg1']*m['seg2']:.4f}")
# ---------- 月末形成3-5元篮子(本项一格) ----------
months=sorted({days[t][:7] for t in idx})
form_day={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold_days={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
pick_by={}; form_ns=[]; sus_inst=0; inst=0
mix_hi=0; mix_lo=0; raw_low_elig=0; raw_low_missed=0; raw_low_missed_hi=0; raw_low_missed_lo=0
for mo in months:
 ft=form_day[mo]
 elig=main&traded[ft]&(~isST[ft])
 pick=np.where(elig&(Cf[ft]>=3)&(Cf[ft]<=5))[0]
 pick_by[mo]=pick; form_ns.append(len(pick)); inst+=len(pick); sus_inst+=int(sus[pick].sum())
 mix_hi+=int((close_bs[ft,pick]>5).sum()); mix_lo+=int((close_bs[ft,pick]<3).sum())
 raw=np.where(elig&(close_bs[ft]>=3)&(close_bs[ft]<=5))[0]
 raw_low_elig+=len(raw)
 missed=raw[(Cf[ft,raw]<3)|(Cf[ft,raw]>5)]
 raw_low_missed+=len(missed); raw_low_missed_lo+=int((Cf[ft,missed]<3).sum()); raw_low_missed_hi+=int((Cf[ft,missed]>5).sum())
form_ns=np.array(form_ns)
print(f'FUNNEL_MONTHLY formations={len(months)} form_n_mean={form_ns.mean():.1f} form_n_min={form_ns.min()} form_n_max={form_ns.max()} form_instances={inst} sus_form_instances={sus_inst} sus_form_share={sus_inst/inst:.4f} sus_form_monthly_mean={sus_inst/len(months):.2f}')
print(f'PRICE_CALIBER form_instances_Cf3to5={inst} close_bs_gt5_mixed_in={mix_hi} share={mix_hi/inst:.4f} close_bs_lt3_mixed_in={mix_lo} share={mix_lo/inst:.4f} raw_close_bs3to5_elig_instances={raw_low_elig} missed_by_Cf={raw_low_missed} missed_share_of_raw={raw_low_missed/raw_low_elig:.4f} missed_Cf_lt3={raw_low_missed_lo} missed_Cf_gt5={raw_low_missed_hi} (4237前复权价口径, 只量化不改口径)')
Mlow=np.zeros((T,N),bool)
for mo,pick in pick_by.items(): Mlow[np.ix_(hold_days[mo],pick)]=True
LOWM=engine(Mlow); report('LOW_MONTHLY_3to5',LOWM)
# ---------- 对照a: 4230日形成低价篮子锚点复现 ----------
Mday=np.zeros((T,N),bool)
for t in idx: Mday[t]=traded[t-1]&(~isST[t-1])&(Cf[t-1]>=3)&(Cf[t-1]<=5)
LOWD=engine(Mday); report('LOW_DAILY_4230',LOWD)
print(f"ANCHOR LOW_DAILY gross={LOWD['gross']:.4f} vs4230=1.9367 diff={LOWD['gross']-1.9367:+.4f} net0.5={LOWD[0.005]['net']:.4f} vs4230/4242=1.4013 diff={LOWD[0.005]['net']-1.4013:+.4f} turnover={LOWD['turn']:.4f} vs4230=64.5582 diff={LOWD['turn']-64.5582:+.4f} daily_n={LOWD['daily_n']:.1f} vs4230=417.3")
assert round(LOWD['gross'],4)==1.9367 and round(LOWD[0.005]['net'],4)==1.4013 and round(LOWD['turn'],4)==64.5582
# ---------- 对照b: K2等权FILT(4309锚1.4123) ----------
Mk2=np.zeros((T,N),bool)
for t in idx: Mk2[t]=(~isST[t])&(Cf[t]>=3)
K2=engine(Mk2); report('K2_FILT',K2)
print(f"ANCHOR K2_FILT gross={K2['gross']:.4f} vs4309=1.5202 diff={K2['gross']-1.5202:+.4f} net0.5={K2[0.005]['net']:.4f} vs4309=1.4123 diff={K2[0.005]['net']-1.4123:+.4f} weekly_t0.5={K2[0.005]['wt']:+.4f} vs4309=+0.9756 diff={K2[0.005]['wt']-0.9756:+.4f}")
assert round(K2['gross'],4)==1.5202 and round(K2[0.005]['net'],4)==1.4123
# ---------- 差值 ----------
for c in COSTS:
 a,dd_,k2=LOWM[c],LOWD[c],K2[c]
 print(f"DIFF cost_oneway={c*100:.2f}% monthly_minus_daily net={a['net']-dd_['net']:+.4f} net_ratio={a['net']/dd_['net']:.4f} weekly_t={a['wt']-dd_['wt']:+.4f} maxDD_net={a['dd']-dd_['dd']:+.4f} seg1={a['seg1']-dd_['seg1']:+.4f} seg2={a['seg2']-dd_['seg2']:+.4f}")
 print(f"DIFF cost_oneway={c*100:.2f}% monthly_minus_K2FILT net={a['net']-k2['net']:+.4f} net_ratio={a['net']/k2['net']:.4f} weekly_t={a['wt']-k2['wt']:+.4f} maxDD_net={a['dd']-k2['dd']:+.4f} seg1={a['seg1']-k2['seg1']:+.4f} seg2={a['seg2']-k2['seg2']:+.4f}")
print(f"DIFF gross monthly={LOWM['gross']:.4f} daily={LOWD['gross']:.4f} diff={LOWM['gross']-LOWD['gross']:+.4f} K2={K2['gross']:.4f} monthly_minus_K2={LOWM['gross']-K2['gross']:+.4f} turnover monthly={LOWM['turn']:.4f} daily={LOWD['turn']:.4f} diff={LOWM['turn']-LOWD['turn']:+.4f} K2={K2['turn']:.4f}")
print('TABLE basket gross net0.25 net0.5 net1 maxDD_net0.5 weekly_t0.5 seg1_net0.5 seg2_net0.5 turnover daily_n sus_stockday_share sus_ever_share')
for tag,k in [('LOW_MONTHLY_3to5',LOWM),('LOW_DAILY_4230',LOWD),('K2_FILT',K2)]:
 m=k[0.005]
 print(f"ROW_TABLE {tag} {k['gross']:.4f} {k[0.0025]['net']:.4f} {m['net']:.4f} {k[0.01]['net']:.4f} {m['dd']:.4f} {m['wt']:+.4f} {m['seg1']:.4f} {m['seg2']:.4f} {k['turn']:.4f} {k['daily_n']:.1f} {k['sus_stock_days']/k['stock_days']:.4f} {k['sus_ever_held']/k['ever_held']:.4f}")
print('NOTE 4242五线全样本2/5(奇1/5/偶3/5)已降级观察; 本项月末形成一格只判定, 不重跑五线/奇偶分半救活, 不扫价段与形成频率, trial_count=1')
print('NOTE 未核实: 官方退市日/退市归零损失未计(消失当日不计入均值=隐含再分配, 三篮终值均偏高、幅度未核实; 174只为末20日无成交事后代理, 长停牌与真退市不可分)')
print('NOTE 未核实: 价口径Cf为前复权式缩放(4237: 价>=3误杀30654格单向), 3-5元段为复权价口径非原始价, 混入/漏掉量见PRICE_CALIBER, close_bs原始口径本身未核实; 粗复权vs精确复权、|R|>0.25记0、isST bool无缺失编码(4237)未核实')
print('NOTE 未核实: 涨跌停/停牌不可成交与低价股真实滑点/最小价位(0.01元对3元股0.33%)冲击未核实, 线性单边成本x换手不含冲击非线性; 首日建仓/末日清仓成本未扣; K2_FILT含当日ST/价过滤前视(4309), 与月末篮子PIT形成口径不同')
print('formal_pass=0')
