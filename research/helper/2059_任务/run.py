#!/usr/bin/env python3
"""2059 前置放量形态普查: A组9只+未核实6只按海通口径算峰值r时点off分布.
名单去重口径(2034/2039/2049/2054): A组9只=已证换股2(葛洲坝sh600068/海通sh600837)
 +首商股份sh600723(仅预案提及,完成未证)+未核实6(sz002013/sz000666/sh601028/
 sh600705/sh601989/sh603056); TODO字面'A组9只+未核实6只'=15条目,未核实6为A组子集,
 去重后唯一9只,本普查按唯一9只计,未核实6另列子集分布,不重复计数.
口径逐字沿2054/2049/2044: L=最后有价日,窗=末60面板日L-59..L,off=L为0(距最后有价日
 面板日偏移); base=L-59..L-20共40面板日amt>0中位,r=amt/base(amt放大倍数);
 base_alt=L-119..L-20共100日中位仅核漂移; final_run=以L结尾逐面板日连续(缺价断开)
 且每日r>=2连跑首日(末日r<2则na); 高量日r>=2.
前置放量只作描述分桶(沿2054的20面板日段,无参数搜索): 峰值off落入
 [-59,-40]/[-39,-20]/[-19,-10]/[-9,0]四桶计数; 另记首段[-59,-40]与末段[-19,0]的
 amt占比孰高、末20日r>=2计数、末次r>=2的off、尾部r<2连跑. 不设新阈值救活结论.
只描述不猜类型,全部回收率未核实,不报策略过线,trials=0."""
import hashlib, os, numpy as np, csv, statistics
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
PROVEN=['sh600068','sh600837']; REF=['sh600723']
UNVER=['sz002013','sz000666','sh601028','sh600705','sh601989','sh603056']
A9=['sh600068','sh600723','sz002013','sz000666','sh600837','sh601028','sh600705','sh601989','sh603056']
HT='sh600837'; GZB='sh600068'
EXP_LAST={'sh600068':'2021-09-01','sh600723':'2021-09-15','sz002013':'2023-02-07',
'sz000666':'2023-08-31','sh600837':'2025-02-05','sh601028':'2025-03-26',
'sh600705':'2025-04-02','sh601989':'2025-08-12','sh603056':'2026-01-20'}
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} A9={A9} proven2={PROVEN} ref_plan_only={REF} unverified6={UNVER} "
 f"todo_literal_entries={len(A9)+len(UNVER)} overlap_unver_in_A9={len(set(A9)&set(UNVER))} unique_dedup={len(set(A9+UNVER))} "
 f"window=last60panel base=L-59..L-20med40 trials=0")
ck('dedup_A9_plus_unver6_eq15entries_unique9_overlap6',
   len(A9)==9 and len(UNVER)==6 and len(A9)+len(UNVER)==15 and len(set(A9+UNVER))==9 and set(UNVER)<=set(A9))
ck('groups_partition_A9',sorted(PROVEN+REF+UNVER)==sorted(A9))
rows={}
for code in A9:
 grp='proven' if code in PROVEN else ('ref_plan_only' if code in REF else 'unverified')
 j=syms.index(code); priced=np.where(np.isfinite(C[:,j]))[0]; L=int(priced[-1])
 w=np.arange(L-59,L+1); cw,aw=C[w,j],AMT[w,j]
 ok=np.isfinite(cw)&np.isfinite(aw)&(aw>0)
 seg=AMT[L-59:L-19,j]; base=float(np.median(seg[np.isfinite(seg)&(seg>0)]))
 alt=AMT[L-119:L-19,j]; base_alt=float(np.median(alt[np.isfinite(alt)&(alt>0)]))
 r=np.where(ok,aw/base,np.nan); r_alt=np.where(ok,aw/base_alt,np.nan)
 def final_run(rr):
  if not (ok[59] and rr[59]>=2): return None
  i=59
  while i-1>=0 and ok[i-1] and rr[i-1]>=2: i-=1
  return i
 fr,fr_alt=final_run(r),final_run(r_alt)
 peak=int(np.nanargmax(r)); peak_alt=int(np.nanargmax(r_alt))
 def last_ge(thr):
  idx=[i for i in range(60) if ok[i] and r[i]>=thr]
  return idx[-1] if idx else None
 def first_ge(thr):
  idx=[i for i in range(60) if ok[i] and r[i]>=thr]
  return idx[0] if idx else None
 lg2,fg2=last_ge(2),first_ge(2)
 tail=0; i=59
 while i>=0 and ok[i] and r[i]<2: tail+=1; i-=1
 def block(lo,hi):
  idx=[i for i in range(lo,hi) if ok[i]]
  return dict(n=len(idx),med_r=float(np.median([r[i] for i in idx])),
   max_r=float(max(r[i] for i in idx)),ge2=sum(1 for i in idx if r[i]>=2),
   amt_share=float(aw[idx].sum()/aw[ok].sum()))
 blocks20=[block(k*20,k*20+20) for k in range(3)]
 def share(lo):
  idx=[i for i in range(lo,60) if ok[i]]
  return sum(1 for i in idx if r[i]>=2),len(idx)
 slope60=float(np.polyfit(np.array([i-59 for i in range(60) if ok[i]],float),
                          np.log(aw[ok]),1)[0]*10)
 row=dict(grp=grp,code=code,name=meta[code]['name'],last=days[L],lastprice=float(C[L,j]),
  base=base,base_alt=base_alt,fr=fr,fr_alt=fr_alt,peak=peak,peak_off=peak-59,
  peak_r=float(r[peak]),peak_alt_off=peak_alt-59,peak_r_alt=float(r_alt[peak_alt]),
  lg2=lg2,fg2=fg2,tail=tail,blocks20=blocks20,slope60=slope60,
  priced60=int(ok.sum()),miss60=int(60-ok.sum()),isst_ever=int(IS[:,j].sum()),
  amt_last=float(AMT[L,j]),r_last=float(r[59]),
  med_r_last20=float(np.median([r[i] for i in range(40,60) if ok[i]])),
  max_r_last20=float(max(r[i] for i in range(40,60) if ok[i])),
  share20=share(40),share_first20=(blocks20[0]['ge2'],blocks20[0]['n']),
  amt_share_first20=blocks20[0]['amt_share'],amt_share_mid20=blocks20[1]['amt_share'],
  amt_share_last20=blocks20[2]['amt_share'])
 rows[code]=row
 def fmt(i):
  return "na" if i is None else f"{days[w[i]]}(off={i-59},r={r[i]:.4f},close={cw[i]:.2f})"
 typ={'proven':'换股吸收合并(2034标题证据)','ref_plan_only':'预案提及完成未证(2034)','unverified':'未核实'}[grp]
 print(f"STOCK {grp} {code} {row['name']} last={row['last']} lastprice={row['lastprice']:.2f} priced60={row['priced60']} miss60={row['miss60']} "
  f"isST_ever={row['isst_ever']} base_med40={base:.0f} base_alt_med100={base_alt:.0f} amt_last={row['amt_last']:.0f} r_last={r[59]:.4f} "
  f"peak_r={fmt(peak)} peak_r_altbase_off={row['peak_alt_off']} peak_r_altbase={row['peak_r_alt']:.4f} "
  f"first_rge2={fmt(fg2)} last_rge2={fmt(lg2)} tail_rlt2_run_panel={tail} "
  f"final_run_start={fmt(fr)} final_run_len_panel={60-fr if fr is not None else 'na'} final_run_alt_off={fr_alt-59 if fr_alt is not None else 'na'} "
  f"share_rge2_first20={row['share_first20'][0]}/{row['share_first20'][1]} share_rge2_last20={row['share20'][0]}/{row['share20'][1]} "
  f"med_r_last20={row['med_r_last20']:.4f} max_r_last20={row['max_r_last20']:.4f} "
  f"amt_share_first20={row['amt_share_first20']:.4f} amt_share_mid20={row['amt_share_mid20']:.4f} amt_share_last20={row['amt_share_last20']:.4f} "
  f"slope_logamt_per10d_60={slope60:+.4f} delist_type={typ} recovery=未核实")
 for k,bl in enumerate(blocks20):
  print(f"  BLOCK20 {code} off[{k*20-59},{k*20-40}] n={bl['n']} med_r={bl['med_r']:.4f} max_r={bl['max_r']:.4f} rge2={bl['ge2']}/{bl['n']} amt_share={bl['amt_share']:.4f}")
# 分布: 峰值off四桶 + 前置描述计数, 分 A9 / 未核实6子集 / 已证2 / 首商1
BUCKETS=[(-59,-40),(-39,-20),(-19,-10),(-9,0)]
def dist(label,codes):
 offs=[rows[c]['peak_off'] for c in codes]
 counts=[sum(1 for o in offs if lo<=o<=hi) for lo,hi in BUCKETS]
 front_peak=sum(1 for o in offs if o<=-40)
 front_share=sum(1 for c in codes if rows[c]['amt_share_first20']>rows[c]['amt_share_last20'])
 no_last20=sum(1 for c in codes if rows[c]['share20'][0]==0)
 both=sum(1 for c in codes if rows[c]['peak_off']<=-40 and rows[c]['share20'][0]==0)
 print(f"DIST {label} n={len(codes)} peak_off_sorted={sorted(offs)} peak_off_median={statistics.median(offs):.4f} "
  f"peak_off_range=[{min(offs)},{max(offs)}] "
  f"buckets_[-59,-40]/[-39,-20]/[-19,-10]/[-9,0]={counts[0]}/{counts[1]}/{counts[2]}/{counts[3]} "
  f"peak_in_first20_off_le_-40={front_peak}/{len(codes)} "
  f"amt_share_first20_gt_last20={front_share}/{len(codes)} "
  f"last20_rge2_zero={no_last20}/{len(codes)} "
  f"peak_first20_and_last20_zero={both}/{len(codes)} "
  f"codes_peak_first20={[c for c in codes if rows[c]['peak_off']<=-40]} "
  f"codes_amtshare_first_gt_last={[c for c in codes if rows[c]['amt_share_first20']>rows[c]['amt_share_last20']]} "
  f"codes_last20_zero={[c for c in codes if rows[c]['share20'][0]==0]}")
 return counts
cA=dist('A9_unique',A9); cU=dist('unverified6_subset',UNVER)
dist('proven2',PROVEN); dist('ref_shoushang1',REF)
for name,fn in [('peak_r',lambda c:rows[c]['peak_r']),('r_last',lambda c:rows[c]['r_last']),
 ('amt_share_first20',lambda c:rows[c]['amt_share_first20']),
 ('amt_share_last20',lambda c:rows[c]['amt_share_last20']),
 ('slope60',lambda c:rows[c]['slope60']),('tail_rlt2',lambda c:float(rows[c]['tail']))]:
 for label,codes in [('A9',A9),('unver6',UNVER)]:
  v=[fn(c) for c in codes]
  print(f"SUMMARY {label} {name}: median={statistics.median(v):.4f} range=[{min(v):.4f},{max(v):.4f}] vals="+" ".join(f"{c}:{fn(c):.4f}" for c in codes))
# 复现2054关键数断言
ck('last_dates_match_2034_2054',all(rows[c]['last']==EXP_LAST[c] for c in EXP_LAST))
ck('all9_never_isST',all(rows[c]['isst_ever']==0 for c in rows))
ck('all9_last_amt_pos_price_ge3',all(rows[c]['amt_last']>0 and rows[c]['lastprice']>=3 for c in rows))
ck('haitong_peak_r6.2544_off-58',f"{rows[HT]['peak_r']:.4f}"=='6.2544' and rows[HT]['peak_off']==-58)
ck('haitong_last20_rge2_0of20',rows[HT]['share20']==(0,20))
ck('haitong_last_rge2_off-54_tail54_rlast1.1577_nofinalrun',
   rows[HT]['lg2']-59==-54 and rows[HT]['tail']==54 and f"{rows[HT]['r_last']:.4f}"=='1.1577' and rows[HT]['fr'] is None)
ck('gezhouba_peak6.9944_off0_finalrun_off-4',
   f"{rows[GZB]['peak_r']:.4f}"=='6.9944' and rows[GZB]['peak_off']==0 and rows[GZB]['fr']-59==-4)
ck('unver6_peak_off_in_-3_0_all_finalrun',
   all(-3<=rows[c]['peak_off']<=0 for c in UNVER) and all(rows[c]['fr'] is not None for c in UNVER))
ck('bucket_counts_sum_n',sum(cA)==9 and sum(cU)==6)
ck('altbase_peak_off_unchanged_all9',all(rows[c]['peak_alt_off']==rows[c]['peak_off'] for c in A9))
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)} trials=0")
assert all(v for _,v in checks)
print('2059 DONE')
