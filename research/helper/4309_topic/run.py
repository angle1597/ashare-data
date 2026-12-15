#!/usr/bin/env python3
"""4309 全市场主板等权基准K2重算复核(含退市)并与各组合同窗对照(formal_pass=0, 基准项)。
等权=K2三口径(全复用4223/4104): 每日等权再平衡, valid=C有限且|R|<=0.25(|R|>0.25记0,
 Cf前向填充粗复权); ALL不滤ST/价(最接近全主板含 distressed); FILT=当日非ST且Cf>=3
 (含前视, 沿4104/4157, 锚点毛1.5202/0.5%成本1.4123); PIT=资格取t-1日(有成交&非ST&
 Cf>=3, 规范锚)。窗口2021-01-04..2026-11-30。
成本=单边费率(0.25%/0.5%/1%) x 月度单边换手, 月末扣(4223/4301引擎; 首日建仓与末日
 清仓未扣)。净NAV日序列=毛NAV x 累计成本因子(4301 metrics口径); 回撤=净NAV最大回撤
 (另报毛回撤对4223); 周t=ISO周一为键、周内最后交易日净NAV之比,
 t=mean/(std(ddof=1)/sqrt(n)); 两段=2021-2023段净NAV(2023末交易日)/1、
 2024-2026段净NAV(末日)/净NAV(2023末交易日), 两段乘积=全窗净终值(4301口径)。
含退市口径: 面板3446列为窗口内主板宇宙(含其后消失/退市列, 不按现存名单删史);
 但消失当日valid=False不计入当日均值(隐含权重再分配), 末次成交价到退市清算/归零的
 损失未计, 官方退市日未核实——终值偏高, 见NOTE。面板内消失以末次成交日代理计数,
 长停牌与真退市不可分, 只作漏斗不作官方退市数。
对照锚点(同窗, 引既有output不重跑): Q1=4301原Q1(单边成本x月度换手, 与K2同成本模型);
 62=4305全池BASE 30种子中位(往返成本退出时一次性扣, 与K2/Q1单边成本定义不同,
 终值只作各自冻结成本模型下对照, 不作同费率排序; 62两段为子段重跑各自从1起算,
 乘积不必等于全窗, 与K2/Q1两段乘积=全窗口径不同)。
数据源仅本地 cache_full5_v2.npz + bs_aligned_v2.npz。trial_count=1(基准重算,
 成本三档/分段为同组合描述量, 不扫参、不设门、不跑五线与奇偶分半)。只判定不调参。"""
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
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
COSTS=[0.0025,0.005,0.01]; YEARS=['2021','2022','2023','2024','2025','2026']
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 cost_grid_oneway=0.25%/0.5%/1% segments=2021-2023/2024-2026')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
s,e=idx[0],idx[-1]
# ---------- 含退市漏斗(面板列宇宙, 末次成交代理) ----------
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
first=np.array([int(np.argmax(traded[:,j])) if traded[:,j].any() else -1 for j in range(N)])
last=np.array([T-1-int(np.argmax(traded[::-1,j])) if traded[:,j].any() else -1 for j in range(N)])
never=int((first<0).sum())
new_in=int(((first>=s)&(first<=e)).sum())
gone_in=int(((last>=s)&(last<e)).sum())          # 窗口内有成交、末次成交早于窗口末日
gone20=int(((last>=s)&(last<=e-20)).sum())      # 且窗口末20个交易日无成交
alive_end=int((last>=e).sum())
by_year=collections.Counter(days[t][:4] for t in last if s<=t<e)
print(f'UNIVERSE cols={N} never_traded_panel={never} first_trade_in_window={new_in} last_trade_in_window_before_end={gone_in} no_trade_last20_window_days={gone20} last_trade_on_or_after_window_end={alive_end} traded_on_window_end={int(traded[e].sum())} daily_traded_min={int(traded[idx].sum(1).min())} daily_traded_median={float(np.median(traded[idx].sum(1))):.1f} daily_traded_max={int(traded[idx].sum(1).max())}')
print('DISAPPEAR_BY_LAST_TRADE_YEAR '+' '.join(f'{y}={by_year.get(y,0)}' for y in YEARS)+' (末次成交代理, 长停牌/真退市不可分, 非官方退市数)')
# ---------- EW K2 (4223引擎逐字口径, 另存gnav/tm供净NAV) ----------
def ew(mask_fn):
 rets=[]; ns=[]; tm={}; pw=None; pt=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); gnav=np.cumprod(1+rets)
 gdd=float((np.concatenate([[1],gnav])/np.maximum.accumulate(np.concatenate([[1],gnav]))-1).min())
 yearly={y:float(np.prod(1+rets[[i for i,t in enumerate(idx) if days[t][:4]==y]])) for y in YEARS}
 return dict(gnav=gnav,tm=tm,days=len(idx),dn=float(np.mean(ns)),dn_min=int(np.min(ns)),dn_max=int(np.max(ns)),
             gross=float(gnav[-1]),gdd=gdd,yearly=yearly,turn=float(sum(tm.values())),n_months=len(tm))
masks={'ALL':lambda t:np.ones(N,bool),'FILT':lambda t:(~isST[t])&(Cf[t]>=3),
 'PIT':lambda t:np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)}
EW={nm:ew(mf) for nm,mf in masks.items()}
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} seg1_days={seg1_end+1} seg2_days={len(idx)-seg1_end-1} def=seg1_netNAV_end/1,seg2_netNAV_final/netNAV_seg1end,product=full_net')
def metrics(eng,cost):  # 4301 metrics口径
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
 return dict(net=float(nnav[-1]),dd=dd,wt=wt,nweeks=len(wr),wmean=float(wr.mean()),
             wstd=float(wr.std(ddof=1)),seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]))
M={(nm,c):metrics(EW[nm],c) for nm in masks for c in COSTS}
for nm in masks:
 k=EW[nm]
 print(f"EW {nm} days={k['days']} daily_n={k['dn']:.1f} daily_n_min={k['dn_min']} daily_n_max={k['dn_max']} gross={k['gross']:.4f} gross_maxDD={k['gdd']:.4f} turnover_oneway={k['turn']:.4f} turnover_months={k['n_months']}")
 print(f"EW_YEARLY_GROSS {nm} "+" ".join(f"{y}={k['yearly'][y]:.4f}" for y in YEARS)+f" prod_yearly={np.prod(list(k['yearly'].values())):.4f}")
 for c in COSTS:
  m=M[(nm,c)]
  print(f"ROW K2_{nm} cost_oneway={c*100:.2f}% net={m['net']:.4f} maxDD_net={m['dd']:.4f} weekly_t={m['wt']:+.4f} n_weeks={m['nweeks']} weekly_mean={m['wmean']:+.6f} weekly_std={m['wstd']:.6f} seg1_2021-2023_net={m['seg1']:.4f} seg2_2024-2026_net={m['seg2']:.4f} seg_product={m['seg1']*m['seg2']:.4f}")
# 锚点对账(4223零漂移)
f=EW['FILT']; f05=M[('FILT',0.005)]
print(f"K2_CHECK FILT_gross={f['gross']:.4f} vs4223_anchor=1.5202 diff={f['gross']-1.5202:+.4f} FILT_net0.5={f05['net']:.4f} vs4223_cost0.5=1.4123 diff={f05['net']-1.4123:+.4f} FILT_gross_maxDD={f['gdd']:.4f} vs4223=-0.2963 diff={f['gdd']-(-0.2963):+.4f} FILT_turnover={f['turn']:.4f} vs4223=14.7230 diff={f['turn']-14.7230:+.4f}")
print(f"K2_CHECK ALL_gross={EW['ALL']['gross']:.4f} vs4223=1.3631 diff={EW['ALL']['gross']-1.3631:+.4f} PIT_gross={EW['PIT']['gross']:.4f} vs4223=1.3400 diff={EW['PIT']['gross']-1.3400:+.4f} ALL_net0.5={M[('ALL',0.005)]['net']:.4f} vs4223=1.2799 diff={M[('ALL',0.005)]['net']-1.2799:+.4f} PIT_net0.5={M[('PIT',0.005)]['net']:.4f} vs4223=1.2452 diff={M[('PIT',0.005)]['net']-1.2452:+.4f}")
assert round(f['gross'],4)==1.5202 and round(f05['net'],4)==1.4123
assert round(EW['ALL']['gross'],4)==1.3631 and round(EW['PIT']['gross'],4)==1.3400
# ---------- 同窗对照(Q1=4301锚点, 62=4305锚点; 引既有output) ----------
# Q1: gross/net三档/DD_net/周t/两段/换手/日均持仓 (4301 output.txt)
Q1=dict(gross=2.6658,net={0.0025:2.5536,0.005:2.4461,0.01:2.2443},dd=-0.4080,wt=1.8096,
        seg1=1.8760,seg2=1.3039,turn=17.1900,daily_n=570.5)
# 62全池BASE 30种子中位: net三档(往返成本)/DD中位/周t中位/两段中位(子段重跑)/交易中位 (4305 output.txt); 毛终值未跑=NA
S62=dict(gross=None,net={0.0025:3.5975,0.005:2.7307,0.01:1.5725},
         dd={0.0025:-0.2471,0.005:-0.2797,0.01:-0.3617},wt={0.0025:2.4942,0.005:2.0457,0.01:1.0673},
         seg1=1.5217,seg2=1.7074,trades_med=911)
print('TABLE_COMPARE same_window=2021-01-04..2026-11-30 cols=gross net0.25 net0.5 net1 maxDD_net0.5 weekly_t0.5 seg1_net0.5 seg2_net0.5 (K2/Q1成本=单边x月度换手; 62成本=往返退出扣/30种子中位, 定义不同)')
for nm in masks:
 m=M[(nm,0.005)]
 print(f"CMP K2_{nm} gross={EW[nm]['gross']:.4f} net0.25={M[(nm,0.0025)]['net']:.4f} net0.5={m['net']:.4f} net1={M[(nm,0.01)]['net']:.4f} maxDD_net0.5={m['dd']:.4f} weekly_t0.5={m['wt']:+.4f} seg1={m['seg1']:.4f} seg2={m['seg2']:.4f} turnover={EW[nm]['turn']:.4f} daily_n={EW[nm]['dn']:.1f}")
print(f"CMP Q1_4301 gross={Q1['gross']:.4f} net0.25={Q1['net'][0.0025]:.4f} net0.5={Q1['net'][0.005]:.4f} net1={Q1['net'][0.01]:.4f} maxDD_net0.5={Q1['dd']:.4f} weekly_t0.5={Q1['wt']:+.4f} seg1={Q1['seg1']:.4f} seg2={Q1['seg2']:.4f} turnover={Q1['turn']:.4f} daily_n={Q1['daily_n']:.1f}")
print(f"CMP S62_4305BASE_med gross=NA net0.25={S62['net'][0.0025]:.4f} net0.5={S62['net'][0.005]:.4f} net1={S62['net'][0.01]:.4f} maxDD_net0.5={S62['dd'][0.005]:.4f} weekly_t0.5={S62['wt'][0.005]:+.4f} seg1={S62['seg1']:.4f} seg2={S62['seg2']:.4f} trades_med={S62['trades_med']} seg_product={S62['seg1']*S62['seg2']:.4f} (子段重跑, 乘积不必=全窗{S62['net'][0.005]:.4f})")
for base in ('FILT','PIT'):
 bm=M[(base,0.005)]
 print(f"DIFF Q1_minus_K2_{base} net0.5={Q1['net'][0.005]-bm['net']:+.4f} net_ratio={Q1['net'][0.005]/bm['net']:.4f} maxDD={Q1['dd']-bm['dd']:+.4f} weekly_t={Q1['wt']-bm['wt']:+.4f} seg1={Q1['seg1']-bm['seg1']:+.4f} seg2={Q1['seg2']-bm['seg2']:+.4f}")
 print(f"DIFF S62_minus_K2_{base} net0.5={S62['net'][0.005]-bm['net']:+.4f} net_ratio={S62['net'][0.005]/bm['net']:.4f} maxDD={S62['dd'][0.005]-bm['dd']:+.4f} weekly_t={S62['wt'][0.005]-bm['wt']:+.4f} seg1={S62['seg1']-bm['seg1']:+.4f} seg2={S62['seg2']-bm['seg2']:+.4f} (62段为子段重跑口径)")
print(f"DIFF K2_FILT_minus_PIT gross={EW['FILT']['gross']-EW['PIT']['gross']:+.4f} net0.5={M[('FILT',0.005)]['net']-M[('PIT',0.005)]['net']:+.4f} K2_FILT_minus_ALL gross={EW['FILT']['gross']-EW['ALL']['gross']:+.4f} net0.5={M[('FILT',0.005)]['net']-M[('ALL',0.005)]['net']:+.4f} (FILT含当日ST/价<3前视过滤, 差值含前视与过滤效应不可分)")
print('NOTE 含退市口径: 面板列含窗口内消失股(不按现存名单删史, 无幸存者删列); 但消失当日valid=False不计入均值=权重隐含再分配, 末次成交后到退市清算/归零损失未计(退市归零未计), 官方退市日/清算价未核实, 各终值偏高; ALL/FILT/PIT同此处理, Q1/62亦同类未核实(4301/4305)')
print('NOTE 未核实: 粗复权(Cf前填)vs精确复权; |R|>0.25记0的影响; isST缺失默认False的面板对齐; 涨跌停/停牌不可成交与真实冲击未核实, 线性单边成本x换手不含冲击非线性; 首日建仓/末日清仓成本未扣(K2/Q1口径); 面板仅主板3446列, 非全A股(创业板/科创板/北交所不在内)')
print('NOTE 对照口径差: K2=每日全仓等权再平衡(日均2861.5只FILT); Q1=月度形成最小市值五分位组内日等权(日均570.5只); 62=8槽持10日30种子中位(交易中位911笔)。成本定义K2/Q1同(单边x月度换手), 62为往返成本退出扣, 三档费率名义同值但计费基数不同, 不作同费率优劣排序; 周t为描述性读数不作显著性申报')
print('NOTE 基准复核项, 不报过线、不跑五线/奇偶分半; 只判定不调参')
print('formal_pass=0')
