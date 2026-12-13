#!/usr/bin/env python3
"""2044 未核实6只量能放大时点: amt放大起始距最后有价日天数与价格同步性逐只.
名单/口径/数据沿2039: 未核实6=中航机电/经纬纺机/玉龙股份/中航产融/中国重工/德邦股份,
v2面板1500x3446主板含退市, 末日真实成交/从未isST/末价>=3. 只描述, 不猜退市类型, 回收率未核实, 不报过线.
定义(描述性, 非选股规则, 阈值2/3倍为记述标尺不扫阈值):
 基线 base = 面板日 L-59..L-20 共40日 amt>0 中位 (L=最后有价日); 比值 r_t=amt_t/base.
 备选基线 base_alt = L-119..L-20 共100日 amt>0 中位, 仅核对末段连跑起始是否漂移.
 窗口 = 末60面板日 L-59..L. first2/first3 = 窗内首个 r>=2 / r>=3 的有价日.
 final_run_start = 以L结尾、逐面板日连续(缺价日断开)且每日 r>=2 的连跑首日 = 末段持续放大起始.
 sustained5_start = 窗内首个 t, 使 t起连续5个有价日中>=4日 r>=2 (无则na).
 价格同步: 起始日收益(对前一有价日)、前一有价日收盘->L、起始收盘->L、起始前5有价日收益;
  corr(log amt, 日收益) 与 corr(log amt, |日收益|) 末60/末20; 高量日(r>=2)vs低量日平均日收益(末60).
 缺价日=面板C非有限(停牌代理, 原因未核实). 无参数/无交易."""
import hashlib, numpy as np, csv, statistics, math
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
C=d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
b=np.load(f'{W}/bs_aligned_v2.npz'); IS=b['isST'].astype(bool); AMT=b['amt'].astype(float)
ck('align',b['days'].tolist()==days and b['syms'].tolist()==syms)
meta={r['code'].replace('.',''):r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}
UNVER=['sz002013','sz000666','sh601028','sh600705','sh601989','sh603056']
EXP_LAST={'sz002013':'2023-02-07','sz000666':'2023-08-31','sh601028':'2025-03-26',
'sh600705':'2025-04-02','sh601989':'2025-08-12','sh603056':'2026-01-20'}
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} unverified6={UNVER} window=last60panel base=L-59..L-20med40")
def corr(x,y):
 x,y=np.array(x,float),np.array(y,float)
 if len(x)<3 or x.std()==0 or y.std()==0: return float('nan')
 return float(np.corrcoef(x,y)[0,1])
rows={}
for code in UNVER:
 j=syms.index(code); priced=np.where(np.isfinite(C[:,j]))[0]; L=int(priced[-1])
 w=np.arange(L-59,L+1)                      # 末60面板日
 cw,aw=C[w,j],AMT[w,j]; ok=np.isfinite(cw)&np.isfinite(aw)&(aw>0)
 base=float(np.median(AMT[L-59:L-19,j][np.isfinite(AMT[L-59:L-19,j])&(AMT[L-59:L-19,j]>0)]))  # L-59..L-20
 alt=AMT[L-119:L-19,j]; base_alt=float(np.median(alt[np.isfinite(alt)&(alt>0)]))              # L-119..L-20
 r=np.where(ok,aw/base,np.nan); r_alt=np.where(ok,aw/base_alt,np.nan)
 # 日收益: 对前一有价日(跨缺价段为复牌跳空, 单独标注在SEQ)
 ret=np.full(60,np.nan); prev=None
 for i in range(60):
  if ok[i]:
   if prev is not None: ret[i]=cw[i]/cw[prev]-1
   prev=i
 def first_ge(thr):
  idx=[i for i in range(60) if ok[i] and r[i]>=thr]
  return idx[0] if idx else None
 def final_run(rr):
  if not (ok[59] and rr[59]>=2): return None
  i=59
  while i-1>=0 and ok[i-1] and rr[i-1]>=2: i-=1
  return i
 f2,f3,fr,fr_alt=first_ge(2),first_ge(3),final_run(r),final_run(r_alt)
 priced_idx=[i for i in range(60) if ok[i]]
 sus=None
 for k in range(len(priced_idx)-4):
  seg=priced_idx[k:k+5]
  if sum(1 for i in seg if r[i]>=2)>=4: sus=seg[0]; break
 peak=int(np.nanargmax(r))
 # 起始(fr)价格同步
 pre=[i for i in priced_idx if i<fr][-1] if fr is not None and any(i<fr for i in priced_idx) else None
 pre5=[i for i in priced_idx if i<fr][-6] if fr is not None and len([i for i in priced_idx if i<fr])>=6 else None
 # 相关: 有收益的有价日
 def corrs(lo):
  idx=[i for i in range(lo,60) if ok[i] and np.isfinite(ret[i])]
  la=[math.log(aw[i]) for i in idx]; rr=[ret[i] for i in idx]
  return corr(la,rr),corr(la,[abs(x) for x in rr]),len(idx)
 c60,ca60,n60=corrs(0); c20,ca20,n20=corrs(40)
 hi=[ret[i] for i in range(60) if ok[i] and np.isfinite(ret[i]) and r[i]>=2]
 lo_=[ret[i] for i in range(60) if ok[i] and np.isfinite(ret[i]) and r[i]<2]
 def share(lo,thr=2):
  idx=[i for i in range(lo,60) if ok[i]]
  return sum(1 for i in idx if r[i]>=thr),len(idx)
 s20,s10,s5=share(40),share(50),share(55)
 row=dict(code=code,name=meta[code]['name'],last=days[L],lastprice=float(C[L,j]),base=base,base_alt=base_alt,
  f2=f2,f3=f3,fr=fr,fr_alt=fr_alt,sus=sus,peak=peak,priced60=int(ok.sum()),miss60=int(60-ok.sum()),
  isst_ever=int(IS[:,j].sum()),amt_last=float(AMT[L,j]),r_last=float(r[59]))
 rows[code]=row
 def fmt(i):
  if i is None: return "na"
  rs=f"{ret[i]:+.4f}" if np.isfinite(ret[i]) else "na"
  return f"{days[w[i]]}(off={i-59},cal_to_L={(date.fromisoformat(days[L])-date.fromisoformat(days[w[i]])).days},r={r[i]:.4f},ret={rs},close={cw[i]:.2f})"
 print(f"STOCK {code} {row['name']} last={row['last']} lastprice={row['lastprice']:.2f} priced60={row['priced60']} miss60={row['miss60']} "
  f"isST_ever={row['isst_ever']} base_med40={base:.0f} base_alt_med100={base_alt:.0f} amt_last={row['amt_last']:.0f} r_last={r[59]:.4f} "
  f"first_rge2={fmt(f2)} first_rge3={fmt(f3)} final_run_start={fmt(fr)} final_run_len_panel={60-fr if fr is not None else 'na'} "
  f"final_run_start_altbase_off={fr_alt-59 if fr_alt is not None else 'na'} sustained5_start={fmt(sus)} peak_r={fmt(peak)} "
  f"share_rge2_last20={s20[0]}/{s20[1]} last10={s10[0]}/{s10[1]} last5={s5[0]}/{s5[1]} "
  f"delist_type=未核实 recovery=未核实")
 if fr is not None and pre is not None:
  print(f"  SYNC {code} onset={days[w[fr]]} off={fr-59} pre_priced={days[w[pre]]} pre_close={cw[pre]:.2f} onset_close={cw[fr]:.2f} "
   f"ret_onset={cw[fr]/cw[pre]-1:+.4f} ret_pre_to_L={C[L,j]/cw[pre]-1:+.4f} ret_onset_to_L={C[L,j]/cw[fr]-1:+.4f} "
   f"ret_5priced_before_onset={cw[pre]/cw[pre5]-1:+.4f}({days[w[pre5]]}->{days[w[pre]]})" if pre5 is not None else
   f"  SYNC {code} onset={days[w[fr]]} ret_onset={cw[fr]/cw[pre]-1:+.4f}")
  # 放大段内逐日方向
  seg=[i for i in range(fr,60) if ok[i]]
  up=sum(1 for i in seg if np.isfinite(ret[i]) and ret[i]>0.0005); dn=sum(1 for i in seg if np.isfinite(ret[i]) and ret[i]<-0.0005)
  print(f"  SYNC2 {code} corr60_logamt_ret={c60:+.4f} corr60_logamt_absret={ca60:+.4f} n60={n60} corr20_logamt_ret={c20:+.4f} "
   f"corr20_logamt_absret={ca20:+.4f} n20={n20} hi_days={len(hi)} hi_mean_ret={np.mean(hi):+.4f} lo_days={len(lo_)} lo_mean_ret={np.mean(lo_):+.4f} "
   f"final_run_up/down={up}/{dn} amt_share_last5_in60={aw[55:][ok[55:]].sum()/aw[ok].sum():.4f}")
 # 逐日比值序列末60(压缩: 日期:off:r:ret), 缺价标MISS
 seq=[]
 for i in range(60):
  seq.append(f"{days[w[i]][5:]}({i-59}):r{r[i]:.2f}/{ret[i]:+.4f}" if ok[i] and np.isfinite(ret[i]) else
             (f"{days[w[i]][5:]}({i-59}):r{r[i]:.2f}/na" if ok[i] else f"{days[w[i]][5:]}({i-59}):MISS"))
 print(f"  SEQ60 {code} "+" ".join(seq))
ck('last_dates_match_2039',all(rows[c]['last']==EXP_LAST[c] for c in EXP_LAST))
ck('all_never_isST',all(rows[c]['isst_ever']==0 for c in rows))
ck('all_last_amt_pos_price_ge3',all(rows[c]['amt_last']>0 and rows[c]['lastprice']>=3 for c in rows))
ck('all_final_run_exists',all(rows[c]['fr'] is not None for c in rows))
ck('all_r_last_ge2',all(rows[c]['r_last']>=2 for c in rows))
# 组描述: 起始距L
for k in ['f2','f3','fr','sus','peak']:
 offs=[rows[c][k]-59 for c in UNVER if rows[c][k] is not None]
 print(f"GROUP {k}_off: n={len(offs)} median={statistics.median(offs):.4f} min={min(offs)} max={max(offs)} vals="+" ".join(str(x) for x in offs))
lens=[60-rows[c]['fr'] for c in UNVER]
print(f"GROUP final_run_len_panel: median={statistics.median(lens):.4f} min={min(lens)} max={max(lens)} vals="+" ".join(str(x) for x in lens))
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)}")
assert all(v for _,v in checks)
print('2044 DONE')
