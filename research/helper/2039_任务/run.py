#!/usr/bin/env python3
"""2039 A组6只未核实退市末段形态 vs 已证换股2只(2034分组).
未核实6=中航机电/经纬纺机/玉龙股份/中航产融/中国重工/德邦股份;
已证换股2=葛洲坝/海通证券(2034标题完成证据); 首商股份仅预案提及完成未证,单列参考不计入6.
只描述末20个面板交易日(最后有价日L往前含L共20日)价量/缺价形态,不猜退市类型,回收率未核实.
缺价日=面板C非有限(停牌代理,面板无停牌标志字段,原因未核实). 无参数/无交易/不报过线."""
import hashlib, numpy as np, csv, statistics
from datetime import date
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
checks=[]
def ck(n,ok): checks.append((n,bool(ok))); print(f"CHECK {n}: {'PASS' if ok else 'FAIL'}")
ck('sha_cache',sha(f'{W}/data/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605')
ck('sha_bs',sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')
d=np.load(f'{W}/data/cache_full5_v2.npz')
O,C,H,Lp,V=[d[k].astype(float) for k in('O','C','H','L','V')]
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
b=np.load(f'{W}/bs_aligned_v2.npz'); IS=b['isST'].astype(bool); AMT=b['amt'].astype(float)
ck('align',b['days'].tolist()==days and b['syms'].tolist()==syms)
meta={r['code'].replace('.',''):r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}
UNVER=['sz002013','sz000666','sh601028','sh600705','sh601989','sh603056']
PROVEN=['sh600068','sh600837']
REF=['sh600723']
EXP_LAST={'sh600068':'2021-09-01','sh600723':'2021-09-15','sz002013':'2023-02-07','sz000666':'2023-08-31',
'sh600837':'2025-02-05','sh601028':'2025-03-26','sh600705':'2025-04-02','sh601989':'2025-08-12','sh603056':'2026-01-20'}
ck('groups_6_2_1_disjoint_total9',len(UNVER)==6 and len(PROVEN)==2 and len(set(UNVER+PROVEN+REF))==9)
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} unverified6={UNVER} proven2={PROVEN} ref_plan_only={REF}")
rows={}
for grp,codes in [('unverified6',UNVER),('proven2',PROVEN),('ref_shoushang',REF)]:
 for code in codes:
  j=syms.index(code); priced=np.where(np.isfinite(C[:,j]))[0]; L=int(priced[-1])
  w=np.arange(L-19,L+1)  # 末20面板交易日含L
  cw, vw, aw = C[w,j], V[w,j], AMT[w,j]
  ok=np.isfinite(cw)
  # 日收益: 窗内相邻面板日且两日均有价
  rets=np.array([cw[i]/cw[i-1]-1 for i in range(1,20) if ok[i] and ok[i-1]])
  ret20=float(C[L,j]/C[priced[-21],j]-1)  # 对齐2029: 前20有价日
  ret_win=float(cw[ok][-1]/cw[ok][0]-1)
  ret5=float(C[L,j]/C[priced[-6],j]-1)
  lastret=float(C[L,j]/C[priced[-2],j]-1)
  amt_ok=aw[np.isfinite(aw)&(aw>0)]
  # 末5面板日 vs 前15面板日 amt均值(仅amt>0日)
  def amean(a):
   a=a[np.isfinite(a)&(a>0)]; return float(a.mean()) if len(a) else float('nan')
  amt_last5, amt_prior15 = amean(aw[-5:]), amean(aw[:15])
  # 最长缺价连段(窗内) 与末60面板日缺价数
  run=mx=0
  for x in ok:
   run=0 if x else run+1; mx=max(mx,run)
  miss60=int((~np.isfinite(C[L-59:L+1,j])).sum())
  rng=(H[w,j]-Lp[w,j])/cw
  gap=(date.fromisoformat(meta[code]['outDate'])-date.fromisoformat(days[L])).days
  # L之后到outDate(含)面板交易日数
  after=sum(1 for t in range(L+1,len(days)) if days[t]<=meta[code]['outDate'])
  r=dict(code=code,name=meta[code]['name'],grp=grp,last=days[L],lastprice=float(C[L,j]),out=meta[code]['outDate'],
   gap=gap,after=after,priced20=int(ok.sum()),miss20=int((~ok).sum()),maxmiss=mx,miss60=miss60,
   vpos20=int((np.isfinite(vw)&(vw>0)).sum()),amtpos20=int((np.isfinite(aw)&(aw>0)).sum()),
   isst20=int(IS[w,j].sum()),isst_ever=int(IS[:,j].sum()),
   ret20=ret20,ret_win=ret_win,ret5=ret5,lastret=lastret,
   rmean=float(rets.mean()),rstd=float(rets.std(ddof=1)),rmax=float(rets.max()),rmin=float(rets.min()),
   up=int((rets>0.0005).sum()),down=int((rets<-0.0005).sum()),flat=int((np.abs(rets)<=0.0005).sum()),
   big=int((np.abs(rets)>=0.095).sum()),
   himax=float(np.nanmax(cw)/C[L,j]),lomin=float(np.nanmin(cw)/C[L,j]),
   amt_med=float(np.median(amt_ok)),amt_last=float(AMT[L,j]),amt_ratio_last_med=float(AMT[L,j]/np.median(amt_ok)),
   amt_last5=amt_last5,amt_prior15=amt_prior15,amt_5v15=amt_last5/amt_prior15,
   range_last=float((H[L,j]-Lp[L,j])/C[L,j]),range_mean=float(np.nanmean(rng)))
  rows[code]=r
  print(f"STOCK {code} {r['name']} grp={grp} last={r['last']} lastprice={r['lastprice']:.2f} outDate={r['out']} gap_cal={gap} panel_days_after_to_out={after} "
   f"priced20={r['priced20']} miss20={r['miss20']} maxmiss_run20={mx} miss60={miss60} Vpos20={r['vpos20']} amtpos20={r['amtpos20']} isST20={r['isst20']} isST_ever={r['isst_ever']} "
   f"ret20_priced={ret20:+.4f} ret_win20={ret_win:+.4f} ret5_priced={ret5:+.4f} last_ret={lastret:+.4f} daily_mean={r['rmean']:+.4f} daily_std={r['rstd']:.4f} "
   f"daily_max={r['rmax']:+.4f} daily_min={r['rmin']:+.4f} up/down/flat={r['up']}/{r['down']}/{r['flat']} absret_ge9.5pct={r['big']} "
   f"win_hi/last={r['himax']:.4f} win_lo/last={r['lomin']:.4f} amt_med20={r['amt_med']:.0f} amt_last={r['amt_last']:.0f} amt_last/med={r['amt_ratio_last_med']:.4f} "
   f"amt_last5mean={amt_last5:.0f} amt_prior15mean={amt_prior15:.0f} amt_5v15={r['amt_5v15']:.4f} range_last={r['range_last']:.4f} range_mean20={r['range_mean']:.4f} "
   f"delist_type=未核实 recovery=未核实")
  # 逐日序列(描述用): 日期 收盘 日收益 amt
  seq=[]
  for i,t in enumerate(w):
   rr=f"{cw[i]/cw[i-1]-1:+.4f}" if i>0 and ok[i] and ok[i-1] else "na"
   seq.append(f"{days[t]}:{cw[i]:.2f}/{rr}/{aw[i]:.0f}" if ok[i] and np.isfinite(aw[i]) else f"{days[t]}:MISS")
  print(f"  SEQ20 {code} "+" ".join(seq))
  # 缺价段(停牌代理)及复牌跳空: 段前后有价日收盘比
  i=0
  while i<20:
   if not ok[i]:
    a=i
    while i<20 and not ok[i]: i+=1
    pre=C[w[a-1],j] if a>0 else float('nan'); post=C[w[i],j] if i<20 else float('nan')
    print(f"  MISS_EP {code} {days[w[a]]}..{days[w[i-1]]} len={i-a} pre_close={pre:.2f} post_close={post:.2f} jump={post/pre-1:+.4f} post_amt={AMT[w[i],j]:.0f}")
   else: i+=1
ck('last_dates_match_2029',all(rows[c]['last']==EXP_LAST[c] for c in EXP_LAST))
ck('all_never_isST',all(rows[c]['isst_ever']==0 for c in rows))
ck('all_last_amt_pos',all(rows[c]['amt_last']>0 for c in rows))
ck('all_lastprice_ge3',all(rows[c]['lastprice']>=3 for c in rows))
# 组间描述性对照: 中位与区间(小样本,只描述不检验)
KEYS=['priced20','miss20','miss60','gap','after','ret20','ret5','lastret','rstd','big','amt_ratio_last_med','amt_5v15','range_mean','amt_med','amt_last']
for grp,codes in [('unverified6',UNVER),('proven2',PROVEN)]:
 for k in KEYS:
  vals=[rows[c][k] for c in codes]
  print(f"GROUP {grp} {k}: median={statistics.median(vals):.4f} min={min(vals):.4f} max={max(vals):.4f} vals="+" ".join(f"{v:.4f}" for v in vals))
# 区间重叠计数(未核实6落在已证2区间内几只)
for k in KEYS:
 lo,hi=min(rows[c][k] for c in PROVEN),max(rows[c][k] for c in PROVEN)
 inside=sum(1 for c in UNVER if lo<=rows[c][k]<=hi)
 print(f"OVERLAP {k}: proven2_range=[{lo:.4f},{hi:.4f}] unverified6_inside={inside}/6")
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)}")
assert all(v for _,v in checks)
print('2039 DONE')
