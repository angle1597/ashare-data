#!/usr/bin/env python3
"""2049 量价同步同口径对照: 已证换股2只 vs 未核实6只, 按2044口径.
已证2=葛洲坝sh600068/海通证券sh600837 (2034收购方标题换股吸收合并完成证据;
 2039同分组); 未核实6=中航机电/经纬纺机/玉龙股份/中航产融/中国重工/德邦股份
 (2034标题检索无证据). 首商股份仅预案提及完成未证, 不入任一组.
口径逐字沿2044: base=L-59..L-20共40面板日amt>0中位, r=amt/base;
 base_alt=L-119..L-20共100日中位仅核漂移; 窗=末60面板日L-59..L, off=L为0;
 first_rge2/3=窗内首个r>=2/3有价日; final_run=以L结尾逐面板日连续(缺价断开)
 且每日r>=2连跑首日(末日r<2则na, 不强行定义); sustained5=首个其后连续5有价日
 >=4日r>=2窗口首日; corr logamt~ret/|ret| 末60/末20; 高量日r>=2均收益.
 只描述不猜类型; 未核实6类型/回收率未核实, 已证2回收率数值未核实; 不报过线.
 n=2 vs 6 只描述中位/区间/落入计数, 不做显著性检验."""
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
CONF=['sh600068','sh600837']
UNVER=['sz002013','sz000666','sh601028','sh600705','sh601989','sh603056']
EXP_LAST={'sh600068':'2021-09-01','sh600837':'2025-02-05','sz002013':'2023-02-07',
'sz000666':'2023-08-31','sh601028':'2025-03-26','sh600705':'2025-04-02',
'sh601989':'2025-08-12','sh603056':'2026-01-20'}
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} confirmed2={CONF} unverified6={UNVER} window=last60panel base=L-59..L-20med40")
def corr(x,y):
 x,y=np.array(x,float),np.array(y,float)
 if len(x)<3 or x.std()==0 or y.std()==0: return float('nan')
 return float(np.corrcoef(x,y)[0,1])
rows={}
for grp,codes in [('confirmed',CONF),('unverified',UNVER)]:
 for code in codes:
  j=syms.index(code); priced=np.where(np.isfinite(C[:,j]))[0]; L=int(priced[-1])
  w=np.arange(L-59,L+1); cw,aw=C[w,j],AMT[w,j]
  ok=np.isfinite(cw)&np.isfinite(aw)&(aw>0)
  seg=AMT[L-59:L-19,j]; base=float(np.median(seg[np.isfinite(seg)&(seg>0)]))
  alt=AMT[L-119:L-19,j]; base_alt=float(np.median(alt[np.isfinite(alt)&(alt>0)]))
  r=np.where(ok,aw/base,np.nan); r_alt=np.where(ok,aw/base_alt,np.nan)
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
   s=priced_idx[k:k+5]
   if sum(1 for i in s if r[i]>=2)>=4: sus=s[0]; break
  peak=int(np.nanargmax(r))
  pre=[i for i in priced_idx if i<fr][-1] if fr is not None and any(i<fr for i in priced_idx) else None
  pre5=[i for i in priced_idx if i<fr][-6] if fr is not None and len([i for i in priced_idx if i<fr])>=6 else None
  def corrs(lo):
   idx=[i for i in range(lo,60) if ok[i] and np.isfinite(ret[i])]
   la=[math.log(aw[i]) for i in idx]; rr=[ret[i] for i in idx]
   return corr(la,rr),corr(la,[abs(x) for x in rr]),len(idx)
  c60,ca60,n60=corrs(0); c20,ca20,n20=corrs(40)
  hi=[ret[i] for i in range(60) if ok[i] and np.isfinite(ret[i]) and r[i]>=2]
  lo_=[ret[i] for i in range(60) if ok[i] and np.isfinite(ret[i]) and r[i]<2]
  def share(lo):
   idx=[i for i in range(lo,60) if ok[i]]
   return sum(1 for i in idx if r[i]>=2),len(idx)
  s20,s10,s5=share(40),share(50),share(55)
  row=dict(grp=grp,code=code,name=meta[code]['name'],last=days[L],lastprice=float(C[L,j]),
   base=base,base_alt=base_alt,f2=f2,f3=f3,fr=fr,fr_alt=fr_alt,sus=sus,peak=peak,
   priced60=int(ok.sum()),miss60=int(60-ok.sum()),isst_ever=int(IS[:,j].sum()),
   amt_last=float(AMT[L,j]),r_last=float(r[59]),peak_r=float(r[peak]),
   c60=c60,ca60=ca60,c20=c20,ca20=ca20,
   hi_n=len(hi),hi_mean=float(np.mean(hi)) if hi else float('nan'),
   lo_n=len(lo_),lo_mean=float(np.mean(lo_)) if lo_ else float('nan'),
   amt_share5=float(aw[55:][ok[55:]].sum()/aw[ok].sum()),
   ret_onset=float(cw[fr]/cw[pre]-1) if fr is not None and pre is not None else None,
   ret_pre_L=float(C[L,j]/cw[pre]-1) if pre is not None else None,
   ret_onset_L=float(C[L,j]/cw[fr]-1) if fr is not None else None,
   ret_5pre=float(cw[pre]/cw[pre5]-1) if pre is not None and pre5 is not None else None)
  rows[code]=row
  def fmt(i):
   if i is None: return "na"
   rs=f"{ret[i]:+.4f}" if np.isfinite(ret[i]) else "na"
   return f"{days[w[i]]}(off={i-59},cal_to_L={(date.fromisoformat(days[L])-date.fromisoformat(days[w[i]])).days},r={r[i]:.4f},ret={rs},close={cw[i]:.2f})"
  typ='换股吸收合并(2034标题证据)' if grp=='confirmed' else '未核实'
  print(f"STOCK {grp} {code} {row['name']} last={row['last']} lastprice={row['lastprice']:.2f} priced60={row['priced60']} miss60={row['miss60']} "
   f"isST_ever={row['isst_ever']} base_med40={base:.0f} base_alt_med100={base_alt:.0f} amt_last={row['amt_last']:.0f} r_last={r[59]:.4f} "
   f"first_rge2={fmt(f2)} first_rge3={fmt(f3)} final_run_start={fmt(fr)} final_run_len_panel={60-fr if fr is not None else 'na'} "
   f"final_run_start_altbase_off={fr_alt-59 if fr_alt is not None else 'na'} sustained5_start={fmt(sus)} peak_r={fmt(peak)} "
   f"share_rge2_last20={s20[0]}/{s20[1]} last10={s10[0]}/{s10[1]} last5={s5[0]}/{s5[1]} "
   f"delist_type={typ} recovery=未核实")
  if fr is not None and pre is not None:
   print(f"  SYNC {code} onset={days[w[fr]]} off={fr-59} pre_priced={days[w[pre]]} pre_close={cw[pre]:.2f} onset_close={cw[fr]:.2f} "
    f"ret_onset={row['ret_onset']:+.4f} ret_pre_to_L={row['ret_pre_L']:+.4f} ret_onset_to_L={row['ret_onset_L']:+.4f} "
    f"ret_5priced_before_onset={row['ret_5pre']:+.4f}({days[w[pre5]]}->{days[w[pre]]})")
  else:
   print(f"  SYNC {code} onset=na(final_run不存在,末日r={r[59]:.4f}) ret_onset=na ret_pre_to_L=na ret_onset_to_L=na ret_5priced_before_onset=na")
  seg_idx=[i for i in range(fr,60) if ok[i]] if fr is not None else []
  up=sum(1 for i in seg_idx if np.isfinite(ret[i]) and ret[i]>0.0005)
  dn=sum(1 for i in seg_idx if np.isfinite(ret[i]) and ret[i]<-0.0005)
  print(f"  SYNC2 {code} corr60_logamt_ret={c60:+.4f} corr60_logamt_absret={ca60:+.4f} n60={n60} corr20_logamt_ret={c20:+.4f} "
   f"corr20_logamt_absret={ca20:+.4f} n20={n20} hi_days={len(hi)} hi_mean_ret={row['hi_mean']:+.4f} lo_days={len(lo_)} lo_mean_ret={row['lo_mean']:+.4f} "
   f"final_run_up/down={up}/{dn} amt_share_last5_in60={row['amt_share5']:.4f}")
  seq=[]
  for i in range(60):
   seq.append(f"{days[w[i]][5:]}({i-59}):r{r[i]:.2f}/{ret[i]:+.4f}" if ok[i] and np.isfinite(ret[i]) else
              (f"{days[w[i]][5:]}({i-59}):r{r[i]:.2f}/na" if ok[i] else f"{days[w[i]][5:]}({i-59}):MISS"))
  print(f"  SEQ60 {code} "+" ".join(seq))
ck('last_dates_match_2039_2044',all(rows[c]['last']==EXP_LAST[c] for c in EXP_LAST))
ck('all_never_isST',all(rows[c]['isst_ever']==0 for c in rows))
ck('all_last_amt_pos_price_ge3',all(rows[c]['amt_last']>0 and rows[c]['lastprice']>=3 for c in rows))
ck('unver6_final_run_exists_r_last_ge2',all(rows[c]['fr'] is not None and rows[c]['r_last']>=2 for c in UNVER))
ck('groups_2_vs_6_disjoint',len(CONF)==2 and len(UNVER)==6 and not set(CONF)&set(UNVER))
# 组对照: 中位/区间 + 未核实6落入已证2区间计数
def off(c,k): return rows[c][k]-59 if rows[c][k] is not None else None
METRICS=[('f2_off',lambda c:off(c,'f2')),('f3_off',lambda c:off(c,'f3')),
 ('fr_off',lambda c:off(c,'fr')),('fr_len',lambda c:60-rows[c]['fr'] if rows[c]['fr'] is not None else None),
 ('sus_off',lambda c:off(c,'sus')),('peak_off',lambda c:off(c,'peak')),
 ('r_last',lambda c:rows[c]['r_last']),('peak_r',lambda c:rows[c]['peak_r']),
 ('ret_onset',lambda c:rows[c]['ret_onset']),('ret_pre_L',lambda c:rows[c]['ret_pre_L']),
 ('ret_5pre',lambda c:rows[c]['ret_5pre']),
 ('corr60_ret',lambda c:rows[c]['c60']),('corr60_absret',lambda c:rows[c]['ca60']),
 ('corr20_ret',lambda c:rows[c]['c20']),('corr20_absret',lambda c:rows[c]['ca20']),
 ('hi_mean_ret',lambda c:rows[c]['hi_mean']),('amt_share5',lambda c:rows[c]['amt_share5'])]
for name,fn in METRICS:
 cv=[fn(c) for c in CONF if fn(c) is not None]; uv=[fn(c) for c in UNVER if fn(c) is not None]
 def st(v): return f"n={len(v)} median={statistics.median(v):.4f} min={min(v):.4f} max={max(v):.4f} vals="+" ".join(f"{x:.4f}" for x in v) if v else "n=0"
 ov=f"{sum(1 for x in uv if min(cv)<=x<=max(cv))}/{len(uv)}" if cv and uv else "na"
 print(f"GROUP {name}: confirmed2[{st(cv)}] unverified6[{st(uv)}] unver_in_conf_range={ov}")
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)}")
assert all(v for _,v in checks)
print('2049 DONE')
