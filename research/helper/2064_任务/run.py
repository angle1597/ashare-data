#!/usr/bin/env python3
"""2064 首商股份中置放量形态: 峰r8.0832 off=-29/末段占比0.4548/final_run长13 的末60日
价量路径 vs 海通前置/末段组同口径, 只描述不猜类型, 回收率未核实.
名单沿2059 A组9只去重: 已证换股2(葛洲坝sh600068/海通sh600837,2034标题证据)
 +首商sh600723(仅预案提及完成未证)+未核实6(sz002013/sz000666/sh601028/sh600705/
 sh601989/sh603056,类型未核实). 末段组=A9中峰off落[-9,0]的7只(葛洲坝+未核实6);
 A9全体峰off中位-2(2059锚点,本脚本复核),末段7只自身中位另报,不混用.
口径逐字沿2059/2054: L=最后有价日,窗=末60面板日L-59..L,off=L为0;
 base=L-59..L-20共40面板日amt>0中位,r=amt/base(量比口径); base_alt=L-119..L-20
 共100日中位仅核漂移; final_run=以L结尾逐面板日连续(缺价断开)且每日r>=2连跑
 (末日r<2则na); 高量日r>=2; ret=相对上一有价面板日收盘收益;
 corr logamt~ret/|ret| 末60/末20; 6x10/3x20块 r中位/峰/r>=2计数/amt占比/块收益;
 logamt对off OLS斜率每10面板日(末60/末40). 无参数搜索,trials=0,不报策略过线."""
import hashlib, os, numpy as np, csv, statistics, math
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
print("MANIFEST trials=0")
for p in [f'{W}/data/cache_full5_v2.npz',f'{W}/bs_aligned_v2.npz',f'{W}/data/meta.csv']:
 print(f"MANIFEST sha256={sha(p)} bytes={os.path.getsize(p)} path={p}")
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
SS='sh600723'; HT='sh600837'
A9=['sh600068','sh600723','sz002013','sz000666','sh600837','sh601028','sh600705','sh601989','sh603056']
UNVER=['sz002013','sz000666','sh601028','sh600705','sh601989','sh603056']
EXP_LAST={'sh600068':'2021-09-01','sh600723':'2021-09-15','sz002013':'2023-02-07',
'sz000666':'2023-08-31','sh600837':'2025-02-05','sh601028':'2025-03-26',
'sh600705':'2025-04-02','sh601989':'2025-08-12','sh603056':'2026-01-20'}
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} A9={A9} shoushang={SS} haitong={HT} unverified6={UNVER} "
 f"window=last60panel base=L-59..L-20med40 trials=0")
def corr(x,y):
 x,y=np.array(x,float),np.array(y,float)
 if len(x)<3 or x.std()==0 or y.std()==0: return float('nan')
 return float(np.corrcoef(x,y)[0,1])
rows={}
for code in A9:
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
 def final_run(rr):
  if not (ok[59] and rr[59]>=2): return None
  i=59
  while i-1>=0 and ok[i-1] and rr[i-1]>=2: i-=1
  return i
 fr,fr_alt=final_run(r),final_run(r_alt)
 peak=int(np.nanargmax(r)); peak_alt=int(np.nanargmax(r_alt))
 def ge_idx(thr): return [i for i in range(60) if ok[i] and r[i]>=thr]
 lg2=ge_idx(2)[-1] if ge_idx(2) else None
 fg2=ge_idx(2)[0] if ge_idx(2) else None
 tail=0; i=59
 while i>=0 and ok[i] and r[i]<2: tail+=1; i-=1
 def block(lo,hi):
  idx=[i for i in range(lo,hi) if ok[i]]
  return dict(n=len(idx),med_r=float(np.median([r[i] for i in idx])),
   max_r=float(max(r[i] for i in idx)),ge2=sum(1 for i in idx if r[i]>=2),
   amt_share=float(aw[idx].sum()/aw[ok].sum()),
   c_first=float(cw[idx[0]]),c_last=float(cw[idx[-1]]),
   ret_fl=float(cw[idx[-1]]/cw[idx[0]]-1))
 blocks10=[block(k*10,k*10+10) for k in range(6)]
 blocks20=[block(k*20,k*20+20) for k in range(3)]
 def slope(lo):
  idx=[i for i in range(lo,60) if ok[i]]
  return float(np.polyfit(np.array([i-59 for i in idx],float),np.log(aw[idx]),1)[0]*10)
 def corrs(lo):
  idx=[i for i in range(lo,60) if ok[i] and np.isfinite(ret[i])]
  la=[math.log(aw[i]) for i in idx]; rr=[ret[i] for i in idx]
  return corr(la,rr),corr(la,[abs(x) for x in rr])
 c60,ca60=corrs(0); c20,ca20=corrs(40)
 pidx=[i for i in range(60) if ok[i]]
 i_cmax=max(pidx,key=lambda i:cw[i]); i_cmin=min(pidx,key=lambda i:cw[i])
 def share(lo):
  idx=[i for i in range(lo,60) if ok[i]]
  return sum(1 for i in idx if r[i]>=2),len(idx)
 row=dict(code=code,name=meta[code]['name'],last=days[L],lastprice=float(C[L,j]),
  base=base,base_alt=base_alt,fr=fr,fr_alt=fr_alt,fr_len=(60-fr if fr is not None else None),
  peak=peak,peak_off=peak-59,peak_r=float(r[peak]),peak_alt_off=peak_alt-59,
  peak_r_alt=float(r_alt[peak_alt]),lg2=lg2,fg2=fg2,tail=tail,
  blocks10=blocks10,blocks20=blocks20,slope60=slope(0),slope40=slope(20),
  priced60=int(ok.sum()),miss60=int(60-ok.sum()),isst_ever=int(IS[:,j].sum()),
  amt_last=float(AMT[L,j]),r_last=float(r[59]),
  med_r_last20=float(np.median([r[i] for i in range(40,60) if ok[i]])),
  max_r_last20=float(max(r[i] for i in range(40,60) if ok[i])),
  c60=c60,ca60=ca60,c20=c20,ca20=ca20,
  share_first20=share(0) and (blocks20[0]['ge2'],blocks20[0]['n']),
  share_mid20=(blocks20[1]['ge2'],blocks20[1]['n']),share20=share(40),
  amt_share_first20=blocks20[0]['amt_share'],amt_share_mid20=blocks20[1]['amt_share'],
  amt_share_last20=blocks20[2]['amt_share'],
  amt_share5=float(aw[55:][ok[55:]].sum()/aw[ok].sum()),
  i_cmax=i_cmax,i_cmin=i_cmin,ret_win=float(cw[59]/cw[pidx[0]]-1),
  ret_L_vs_cmax=float(cw[59]/cw[i_cmax]-1),
  ret_last20=float(cw[59]/cw[[i for i in pidx if i>=40][0]]-1),
  ge2_total=len(ge_idx(2)))
 rows[code]=row
 def fmt(i):
  return "na" if i is None else f"{days[w[i]]}(off={i-59},r={r[i]:.4f},close={cw[i]:.2f})"
 print(f"STOCK {code} {row['name']} last={row['last']} lastprice={row['lastprice']:.2f} priced60={row['priced60']} miss60={row['miss60']} "
  f"isST_ever={row['isst_ever']} base_med40={base:.0f} base_alt_med100={base_alt:.0f} amt_last={row['amt_last']:.0f} r_last={r[59]:.4f} "
  f"peak_r={fmt(peak)} peak_r_altbase_off={row['peak_alt_off']} peak_r_altbase={row['peak_r_alt']:.4f} "
  f"first_rge2={fmt(fg2)} last_rge2={fmt(lg2)} tail_rlt2_run_panel={tail} ge2_total60={row['ge2_total']}/{row['priced60']} "
  f"final_run_start={fmt(fr)} final_run_len_panel={row['fr_len'] if fr is not None else 'na'} final_run_alt_off={fr_alt-59 if fr_alt is not None else 'na'} "
  f"share_rge2_first20={row['share_first20'][0]}/{row['share_first20'][1]} mid20={row['share_mid20'][0]}/{row['share_mid20'][1]} last20={row['share20'][0]}/{row['share20'][1]} "
  f"med_r_last20={row['med_r_last20']:.4f} max_r_last20={row['max_r_last20']:.4f} "
  f"amt_share_first20={row['amt_share_first20']:.4f} amt_share_mid20={row['amt_share_mid20']:.4f} amt_share_last20={row['amt_share_last20']:.4f} amt_share_last5={row['amt_share5']:.4f} "
  f"slope_logamt_per10d_60={row['slope60']:+.4f} slope40={row['slope40']:+.4f} "
  f"corr60_ret={c60:+.4f} corr60_absret={ca60:+.4f} corr20_ret={c20:+.4f} corr20_absret={ca20:+.4f} "
  f"close_max={fmt(i_cmax)} close_min={fmt(i_cmin)} ret_window={row['ret_win']:+.4f} ret_L_vs_cmax={row['ret_L_vs_cmax']:+.4f} ret_last20={row['ret_last20']:+.4f} recovery=未核实")
 for k,bl in enumerate(blocks10):
  print(f"  BLOCK10 {code} off[{k*10-59},{k*10-50}] n={bl['n']} med_r={bl['med_r']:.4f} max_r={bl['max_r']:.4f} rge2={bl['ge2']}/{bl['n']} amt_share={bl['amt_share']:.4f} close_first={bl['c_first']:.2f} close_last={bl['c_last']:.2f} ret_first_to_last={bl['ret_fl']:+.4f}")
 for k,bl in enumerate(blocks20):
  print(f"  BLOCK20 {code} off[{k*20-59},{k*20-40}] n={bl['n']} med_r={bl['med_r']:.4f} max_r={bl['max_r']:.4f} rge2={bl['ge2']}/{bl['n']} amt_share={bl['amt_share']:.4f} close_first={bl['c_first']:.2f} close_last={bl['c_last']:.2f} ret_first_to_last={bl['ret_fl']:+.4f}")
 if code in (SS,HT):
  for i in range(60):
   if ok[i]:
    print(f"  DAY {code} {days[w[i]]} off={i-59} close={cw[i]:.2f} ret={ret[i]:+.4f}" if np.isfinite(ret[i]) else
          f"  DAY {code} {days[w[i]]} off={i-59} close={cw[i]:.2f} ret=na",end="")
    print(f" amt={aw[i]:.0f} r={r[i]:.4f} rge2={int(r[i]>=2)}")
   else:
    print(f"  DAY {code} {days[w[i]]} off={i-59} MISS")
  seq=[f"{days[w[i]][5:]}({i-59}):r{r[i]:.2f}/{ret[i]:+.4f}" if ok[i] and np.isfinite(ret[i]) else
       (f"{days[w[i]][5:]}({i-59}):r{r[i]:.2f}/na" if ok[i] else f"{days[w[i]][5:]}({i-59}):MISS") for i in range(60)]
  print(f"  SEQ60 {code} "+" ".join(seq))
# 分组与独有性计数
TAIL7=[c for c in A9 if -9<=rows[c]['peak_off']<=0]
MID=[c for c in A9 if -39<=rows[c]['peak_off']<=-20]
FRONT=[c for c in A9 if -59<=rows[c]['peak_off']<=-40]
print(f"GROUPS front_peak[-59,-40]={FRONT} mid_peak[-39,-20]={MID} tail_peak[-9,0]={TAIL7} "
 f"A9_peak_off_sorted={sorted(rows[c]['peak_off'] for c in A9)} A9_peak_off_median={statistics.median([rows[c]['peak_off'] for c in A9]):.4f} "
 f"tail7_peak_off_sorted={sorted(rows[c]['peak_off'] for c in TAIL7)} tail7_peak_off_median={statistics.median([rows[c]['peak_off'] for c in TAIL7]):.4f}")
for name,fn in [('peak_off',lambda c:float(rows[c]['peak_off'])),('peak_r',lambda c:rows[c]['peak_r']),
 ('amt_share_first20',lambda c:rows[c]['amt_share_first20']),('amt_share_mid20',lambda c:rows[c]['amt_share_mid20']),
 ('amt_share_last20',lambda c:rows[c]['amt_share_last20']),('amt_share_last5',lambda c:rows[c]['amt_share5']),
 ('fr_len',lambda c:float(rows[c]['fr_len']) if rows[c]['fr_len'] is not None else None),
 ('r_last',lambda c:rows[c]['r_last']),('med_r_last20',lambda c:rows[c]['med_r_last20']),
 ('max_r_last20',lambda c:rows[c]['max_r_last20']),('slope60',lambda c:rows[c]['slope60']),
 ('slope40',lambda c:rows[c]['slope40']),('ge2_total60',lambda c:float(rows[c]['ge2_total'])),
 ('ret_window',lambda c:rows[c]['ret_win']),('ret_L_vs_cmax',lambda c:rows[c]['ret_L_vs_cmax']),
 ('ret_last20',lambda c:rows[c]['ret_last20']),('corr60_absret',lambda c:rows[c]['ca60']),
 ('corr20_absret',lambda c:rows[c]['ca20']),('tail_rlt2',lambda c:float(rows[c]['tail']))]:
 sv,hv=fn(SS),fn(HT); tv=[fn(c) for c in TAIL7 if fn(c) is not None]
 av=[fn(c) for c in A9 if fn(c) is not None]
 rank_desc=1+sum(1 for x in av if x>sv) if sv is not None else None
 print(f"COMPARE {name}: shoushang={sv:.4f} haitong={'na' if hv is None else f'{hv:.4f}'} tail7_median={statistics.median(tv):.4f} "
  f"tail7_range=[{min(tv):.4f},{max(tv):.4f}] shoushang_in_tail7_range={'YES' if min(tv)<=sv<=max(tv) else 'NO'} "
  f"shoushang_rank_desc_in_A9_nonNA={rank_desc}/{len(av)} tail7_vals="+" ".join(f"{x:.4f}" for x in tv))
for k in range(6):
 for fld in ['med_r','max_r','amt_share','ret_fl']:
  sv=rows[SS]['blocks10'][k][fld]; hv=rows[HT]['blocks10'][k][fld]
  tv=[rows[c]['blocks10'][k][fld] for c in TAIL7]
  print(f"COMPARE_BLOCK10 off[{k*10-59},{k*10-50}] {fld}: shoushang={sv:.4f} haitong={hv:.4f} tail7_median={statistics.median(tv):.4f} "
   f"tail7_range=[{min(tv):.4f},{max(tv):.4f}] shoushang_in_tail7_range={'YES' if min(tv)<=sv<=max(tv) else 'NO'}")
# 锚点复现断言(2059/2054)
ck('last_dates_match',all(rows[c]['last']==EXP_LAST[c] for c in EXP_LAST))
ck('all9_never_isST_last_amt_pos_price_ge3',all(rows[c]['isst_ever']==0 and rows[c]['amt_last']>0 and rows[c]['lastprice']>=3 for c in A9))
ck('anchor_shoushang_peak8.0832_off-29',f"{rows[SS]['peak_r']:.4f}"=='8.0832' and rows[SS]['peak_off']==-29)
ck('anchor_shoushang_share_last0.4548',f"{rows[SS]['amt_share_last20']:.4f}"=='0.4548')
ck('anchor_shoushang_final_run_len13',rows[SS]['fr_len']==13 and rows[SS]['fr']-59==-12)
ck('anchor_haitong_peak6.2544_off-58',f"{rows[HT]['peak_r']:.4f}"=='6.2544' and rows[HT]['peak_off']==-58)
ck('anchor_haitong_last20_rge2_0_tail54_nofinalrun',rows[HT]['share20']==(0,20) and rows[HT]['tail']==54 and rows[HT]['fr'] is None)
ck('anchor_A9_peak_off_median-2_buckets1_1_0_7',
   statistics.median([rows[c]['peak_off'] for c in A9])==-2 and len(FRONT)==1 and len(MID)==1 and len(TAIL7)==7)
ck('mid_bucket_only_shoushang_front_only_haitong',MID==[SS] and FRONT==[HT])
ck('altbase_peak_off_unchanged_SS_HT',rows[SS]['peak_alt_off']==-29 and rows[HT]['peak_alt_off']==-58)
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)} trials=0")
assert all(v for _,v in checks)
print('2064 DONE')
