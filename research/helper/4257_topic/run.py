#!/usr/bin/env python3
"""4257 小市值Q1纸面双账启动判定(续4252规格, 只判定+干跑, 不下单不入账)。
4252冻结规格: A账=理论复刻(每日等权再平衡/分数股), B账=可执行纸面(本金100万/贪心整手/
月度调仓后漂移/不日再平衡); 每月最后一个交易日收盘形成, 首个形成日=冻结(2026-12-15)后
首个月末交易日(2026-12月末, 确切交易日未核实), 次月起计入观察期; 操作判据: B账覆盖率>=90%
且现金<=5%(连续2次形成不达标才暂停, 本项只看单次干跑可生成性)。
本项判定: 今天2026-12-15是否满足正式启动(形成日)条件; 条件未满足标HOLD不下单。
干跑: 用4252同口径面板(cache_full5_v2+bs_aligned_v2+fin_bs, PIT真实市值=fin_bs totalShare
按pubDate<=形成日取最近一期 x close_bs未复权; 资格=主板&当日有成交&非ST&Cf>=3&市值有限>0;
Q1=最小市值int(0.2*elig)只)对最近一次可形成名单(面板内最近完整月末)做100万贪心整手清单
可生成性干跑(贪心算法同4252: 先向下取整, 残差逐手加给deficit/lot_cost最大且加手后绝对偏离
减小者, 即deficit>0.5*lot_cost且残差够付一手)。干跑非正式启动, 清单不入账、不下单、不输出
逐只清单(只报汇总+清单哈希供复跑核对)。formal_pass=0(启动判定类), 不跑五线/分半, 不扫参数。
"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
TODAY='2026-12-15'
CAPITAL=1000000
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
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} today={TODAY} trial_count=1')
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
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
print(f'FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()}')
mcap=close_bs*share
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]

# ---- 启动条件判定 ----
panel_last=days[-1]
# 面板内各月最后一个交易日; 最近完整月末 = 最后一个 < today所在月 的月末交易日
month_last={}
for t,x in enumerate(days): month_last[x[:7]]=t
complete_months=[mo for mo in sorted(month_last) if mo<TODAY[:7]]
dry_mo=complete_months[-1]; dry_t=month_last[dry_mo]
prev_mo=complete_months[-2]; prev_t=month_last[prev_mo]
today_in_panel=TODAY in days
dec_month_end_in_panel=any(x[:7]==TODAY[:7] and x>TODAY for x in days)
gap_days=(pd.Timestamp(TODAY)-pd.Timestamp(panel_last)).days
fin_age_days=(pd.Timestamp(TODAY)-pd.Timestamp(fin.pubDate.max())).days
print(f'START_CHECK today={TODAY}({pd.Timestamp(TODAY).day_name()}) today_in_panel={today_in_panel} panel_last={panel_last} gap_calendar_days={gap_days}')
print(f'START_CHECK first_formation=2026-12月末交易日(确切日未核实) dec_month_end_in_panel={dec_month_end_in_panel} is_formation_day_today=False reason=今天非12月末形成日且面板未覆盖12月末')
print(f'START_CHECK fin_latest_pubDate={fin.pubDate.max()} age_days_at_today={fin_age_days} quarter_pause_triggered={fin_age_days>92} note=4252判据: fin_bs超过一个季度无新pubDate才暂停形成, 12月末形成时须复核')
print(f'DRYRUN_FORMATION month={dry_mo} form_day={days[dry_t]} prev_formation={days[prev_t]} note=最近一次可形成名单(面板内最近完整月末), 干跑非正式启动/清单不入账')

def form_q1(ft):
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
 return ii,order[:n1]

def alloc_lots(equity,p,greedy):
 # 同4252 alloc_lots, 原样复制算法
 n=len(p); tgt=equity/n; lot_cost=100*p
 lots=np.floor(tgt/lot_cost)
 if greedy:
  while True:
   deficit=tgt-lots*lot_cost; residual=equity-float(np.sum(lots*lot_cost))
   cand=np.where((deficit>0.5*lot_cost)&(lot_cost<=residual))[0]
   if len(cand)==0: break
   j=cand[np.argmax(deficit[cand]/lot_cost[cand])]; lots[j]+=1
 return lots

def lot_stats(tag,ft,pick):
 p=close_bs[ft,pick]; n=len(p)
 out={}
 for greedy in (False,True):
  lots=alloc_lots(CAPITAL,p,greedy); w=lots*100*p/CAPITAL
  cov=float(np.mean(lots>=1)); cash=float(1-w.sum()); l1=float(0.5*np.abs(w-1/n).sum())
  wn=w/w.sum() if w.sum()>0 else w
  effn=float(1.0/np.sum(wn**2)) if w.sum()>0 else 0.0
  name='greedy' if greedy else 'floor'
  out[name]=(lots,w,cov,cash,l1,effn)
  print(f'{tag}_{name} capital={CAPITAL} target_per_name={CAPITAL/n:.2f} covered={int((lots>=1).sum())}/{n} coverage={cov*100:.2f}% invested_yuan={float(np.sum(lots*100*p)):.2f} cash_yuan={CAPITAL-float(np.sum(lots*100*p)):.2f} cash={cash*100:.2f}% weight_L1half={l1*100:.2f}% mad_bp={np.abs(w-1/n).mean()*10000:.4f} max_weight={w.max()*100:.4f}% effN={effn:.1f} total_lots={int(lots.sum())} total_shares={int(lots.sum()*100)}')
 return out

elig_ii,pick=form_q1(dry_t)
p=close_bs[dry_t,pick]; n=len(p); mc=mcap[dry_t,pick]
print(f'FUNNEL form_day={days[dry_t]} mainboard={int(main.sum())} elig={len(elig_ii)} q1_n={n} q1_share_of_elig={n/len(elig_ii)*100:.2f}%')
print(f'Q1_MCAP_yi min={mc.min()/1e8:.4f} median={np.median(mc)/1e8:.4f} max_cutoff={mc.max()/1e8:.4f}')
print(f'Q1_PRICE p10={np.percentile(p,10):.4f} median={np.median(p):.4f} p90={np.percentile(p,90):.4f} max={p.max():.4f} share_gt20yuan={np.mean(p>20)*100:.2f}% min_capital_1lot_each_yuan={float(np.sum(100*p)):.2f}')
stats=lot_stats('DRYRUN_LOT',dry_t,pick)
lots,w,cov,cash,l1,effn=stats['greedy']
unc=np.where(lots<1)[0]
print(f'DRYRUN_UNCOVERED n={len(unc)} price_median={np.median(p[unc]) if len(unc) else float("nan"):.4f} price_min={p[unc].min() if len(unc) else float("nan"):.4f} lot_cost_median={np.median(100*p[unc]) if len(unc) else float("nan"):.2f} target_per_name={CAPITAL/n:.2f} note=未覆盖=贪心规则下加一手后绝对偏离不减小或残差不够, 非剔除')
for k in (0,1,2,3):
 cnt=int((lots==k).sum()) if k<3 else int((lots>=3).sum())
 print(f'DRYRUN_LOTS_DIST lots{"=" if k<3 else ">="}{k} names={cnt} share={cnt/n*100:.2f}%')
list_str=';'.join(f'{syms[j]}:{int(l)}:{close_bs[dry_t,j]:.4f}' for j,l in zip(pick,lots))
print(f'DRYRUN_LIST_SHA256 {hashlib.sha256(list_str.encode()).hexdigest()[:16]} names={n} note=仅哈希供复跑核对, 逐只清单不输出/不入账/非订单')
# A账对照(分数股理论): 等权全覆盖
print(f'DRYRUN_A_ACCOUNT fractional coverage=100.00% covered={n}/{n} cash=0.00% weight_each={100/n:.4f}% note=A账为理论复刻分数股, 不可直接下单')
# 与上一次形成(2026-10-30, 4252最后一次形成)对照: 名单重叠 + 同口径贪心
_,pick_prev=form_q1(prev_t)
stats_prev=lot_stats('PREV_LOT',prev_t,pick_prev)
sa,sb=set(pick_prev.tolist()),set(pick.tolist())
print(f'ROTATION_REF prev_form={days[prev_t]} prev_q1_n={len(pick_prev)} continuing={len(sa&sb)} entrants={len(sb-sa)} exits={len(sa-sb)} overlap_pct={len(sa&sb)/n*100:.2f}% note=仅轮换规模参照; 正式首建无存量持仓, 首建买入笔数=覆盖只数')
print(f'REF_4252 greedy_1000000_71formations coverage_mean=98.19% cash_mean=0.07% weight_L1half_mean=8.21% effN_mean=539.6 note=4252报告值, 本项干跑单次与之对照')
# 操作判据(单次干跑)
op_cov_ok=cov>=0.90; op_cash_ok=cash<=0.05
print(f'OP_CHECK coverage>={90}%: {op_cov_ok}({cov*100:.2f}%) cash<={5}%: {op_cash_ok}({cash*100:.2f}%) single_dryrun_generable={op_cov_ok and op_cash_ok}')
print('DECISION HOLD formal_start=False booked=0 orders=0 real_money=0 reasons=今天2026-12-15非12月末形成日; 面板止于2026-12-08未覆盖12月末; 首个形成日为2026-12月末交易日(确切日未核实)')
print('NEXT_STEP 12月末交易日收盘后: 价格面板延伸至形成日+fin_bs新鲜度复核后, 用同脚本口径正式形成A/B双账首期名单并入纸面账(首月建仓成本按4252规格不扣并标注), 次月起计入观察期; 在此之前不提前启动/不回填11月末干跑名单')
print('NOTE 未核实: 2026-12月末确切交易日(假期安排); 真实冲击/盘口深度; 执行日与形成日价差; 停牌涨跌停顺延成交; 零股卖出规则; 分红送转纸面数据源')
print('formal_pass=0')
