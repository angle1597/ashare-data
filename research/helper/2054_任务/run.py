#!/usr/bin/env python3
"""2054 海通证券无末段放大形态: 末60日价量路径与葛洲坝/未核实6只同口径对照.
口径逐字沿2049/2044: base=L-59..L-20共40面板日amt>0中位, r=amt/base;
 base_alt=L-119..L-20共100日中位仅核漂移; 窗=末60面板日L-59..L, off=L为0;
 final_run=以L结尾逐面板日连续(缺价断开)且每日r>=2连跑首日(末日r<2则na);
 corr logamt~ret/|ret| 末60/末20; 高量日r>=2.
新增仅描述性分段(无参数搜索): 6x10面板日块与3x20面板日段的r中位/峰值/r>=2计数/
 amt占比/块首末收盘收益; 末次r>=2/1.5/1时点与尾部r<2连跑长; logamt对off的OLS斜率
 (每10面板日, 末60与末40); 窗内收盘峰/谷时点与L相对收益.
海通sh600837/葛洲坝sh600068为2034标题证据已证换股2只(沿2049分组);
 未核实6只类型未核实; 全部回收率未核实. 只描述不猜类型, 不报策略过线, trials=0."""
import hashlib, numpy as np, csv, statistics, math
from datetime import date
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
print("MANIFEST trials=0")
for p in [f'{W}/data/cache_full5_v2.npz',f'{W}/bs_aligned_v2.npz',f'{W}/data/meta.csv']:
 print(f"MANIFEST sha256 {p} {sha(p)}")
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
HT='sh600837'; GZB='sh600068'
UNVER=['sz002013','sz000666','sh601028','sh600705','sh601989','sh603056']
ALL=[HT,GZB]+UNVER
EXP_LAST={'sh600068':'2021-09-01','sh600837':'2025-02-05','sz002013':'2023-02-07',
'sz000666':'2023-08-31','sh601028':'2025-03-26','sh600705':'2025-04-02',
'sh601989':'2025-08-12','sh603056':'2026-01-20'}
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} haitong={HT} gezhouba={GZB} unverified6={UNVER} window=last60panel base=L-59..L-20med40 trials=0")
def corr(x,y):
 x,y=np.array(x,float),np.array(y,float)
 if len(x)<3 or x.std()==0 or y.std()==0: return float('nan')
 return float(np.corrcoef(x,y)[0,1])
rows={}
for code in ALL:
 grp='haitong' if code==HT else ('gezhouba' if code==GZB else 'unverified')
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
 peak=int(np.nanargmax(r))
 def last_ge(thr):
  idx=[i for i in range(60) if ok[i] and r[i]>=thr]
  return idx[-1] if idx else None
 lg2,lg15,lg1=last_ge(2),last_ge(1.5),last_ge(1.0)
 # 尾部 r<2 连跑: 从L往回逐面板日 ok且r<2
 tail=0; i=59
 while i>=0 and ok[i] and r[i]<2: tail+=1; i-=1
 def block(lo,hi): # 面板下标 [lo,hi)
  idx=[i for i in range(lo,hi) if ok[i]]
  return dict(n=len(idx),med_r=float(np.median([r[i] for i in idx])),
   max_r=float(max(r[i] for i in idx)),ge2=sum(1 for i in idx if r[i]>=2),
   amt_share=float(aw[idx].sum()/aw[ok].sum()),
   c_first=float(cw[idx[0]]),c_last=float(cw[idx[-1]]),
   ret_fl=float(cw[idx[-1]]/cw[idx[0]]-1))
 blocks10=[block(k*10,k*10+10) for k in range(6)]
 blocks20=[block(k*20,k*20+20) for k in range(3)]
 def slope(lo): # logamt ~ off, 每10面板日
  idx=[i for i in range(lo,60) if ok[i]]
  x=np.array([i-59 for i in idx],float); y=np.log(aw[idx])
  return float(np.polyfit(x,y,1)[0]*10)
 def corrs(lo):
  idx=[i for i in range(lo,60) if ok[i] and np.isfinite(ret[i])]
  la=[math.log(aw[i]) for i in idx]; rr=[ret[i] for i in idx]
  return corr(la,rr),corr(la,[abs(x) for x in rr]),len(idx)
 c60,ca60,n60=corrs(0); c20,ca20,n20=corrs(40)
 priced_idx=[i for i in range(60) if ok[i]]
 i_cmax=max(priced_idx,key=lambda i:cw[i]); i_cmin=min(priced_idx,key=lambda i:cw[i])
 def share(lo):
  idx=[i for i in range(lo,60) if ok[i]]
  return sum(1 for i in idx if r[i]>=2),len(idx)
 row=dict(grp=grp,code=code,name=meta[code]['name'],last=days[L],lastprice=float(C[L,j]),
  base=base,base_alt=base_alt,fr=fr,fr_alt=fr_alt,peak=peak,lg2=lg2,lg15=lg15,lg1=lg1,tail_lt2=tail,
  blocks10=blocks10,blocks20=blocks20,slope60=slope(0),slope40=slope(20),
  priced60=int(ok.sum()),miss60=int(60-ok.sum()),isst_ever=int(IS[:,j].sum()),
  amt_last=float(AMT[L,j]),r_last=float(r[59]),peak_r=float(r[peak]),
  med_r_last20=float(np.median([r[i] for i in range(40,60) if ok[i]])),
  max_r_last20=float(max(r[i] for i in range(40,60) if ok[i])),
  med_r_last10=float(np.median([r[i] for i in range(50,60) if ok[i]])),
  max_r_last5=float(max(r[i] for i in range(55,60) if ok[i])),
  c60=c60,ca60=ca60,c20=c20,ca20=ca20,
  amt_share5=float(aw[55:][ok[55:]].sum()/aw[ok].sum()),
  amt_share20=float(aw[40:][ok[40:]].sum()/aw[ok].sum()),
  i_cmax=i_cmax,i_cmin=i_cmin,
  ret_win=float(cw[59]/cw[priced_idx[0]]-1),
  ret_L_vs_cmax=float(cw[59]/cw[i_cmax]-1),
  ret_last20=float(cw[59]/cw[[i for i in priced_idx if i>=40][0]]-1),
  share20=share(40),share10=share(50),share5=share(55))
 rows[code]=row
 def fmt(i):
  if i is None: return "na"
  return f"{days[w[i]]}(off={i-59},r={r[i]:.4f},close={cw[i]:.2f})"
 typ='换股吸收合并(2034标题证据)' if grp in('haitong','gezhouba') else '未核实'
 print(f"STOCK {grp} {code} {row['name']} last={row['last']} lastprice={row['lastprice']:.2f} priced60={row['priced60']} miss60={row['miss60']} "
  f"isST_ever={row['isst_ever']} base_med40={base:.0f} base_alt_med100={base_alt:.0f} amt_last={row['amt_last']:.0f} r_last={r[59]:.4f} "
  f"final_run_start={fmt(fr)} final_run_len_panel={60-fr if fr is not None else 'na'} final_run_alt_off={fr_alt-59 if fr_alt is not None else 'na'} "
  f"peak_r={fmt(peak)} last_rge2={fmt(lg2)} last_rge1.5={fmt(lg15)} last_rge1={fmt(lg1)} tail_rlt2_run_panel={tail} "
  f"share_rge2_last20={row['share20'][0]}/{row['share20'][1]} last10={row['share10'][0]}/{row['share10'][1]} last5={row['share5'][0]}/{row['share5'][1]} "
  f"med_r_last20={row['med_r_last20']:.4f} max_r_last20={row['max_r_last20']:.4f} med_r_last10={row['med_r_last10']:.4f} max_r_last5={row['max_r_last5']:.4f} "
  f"slope_logamt_per10d_60={row['slope60']:+.4f} slope40={row['slope40']:+.4f} "
  f"corr60_ret={c60:+.4f} corr60_absret={ca60:+.4f} corr20_ret={c20:+.4f} corr20_absret={ca20:+.4f} "
  f"amt_share_last20={row['amt_share20']:.4f} amt_share_last5={row['amt_share5']:.4f} "
  f"close_max={fmt(i_cmax)} close_min={fmt(i_cmin)} ret_window_first_to_L={row['ret_win']:+.4f} ret_L_vs_close_max={row['ret_L_vs_cmax']:+.4f} ret_last20_first_to_L={row['ret_last20']:+.4f} "
  f"delist_type={typ} recovery=未核实")
 for k,bl in enumerate(blocks10):
  print(f"  BLOCK10 {code} off[{k*10-59},{k*10-50}] n={bl['n']} med_r={bl['med_r']:.4f} max_r={bl['max_r']:.4f} rge2={bl['ge2']}/{bl['n']} amt_share={bl['amt_share']:.4f} close_first={bl['c_first']:.2f} close_last={bl['c_last']:.2f} ret_first_to_last={bl['ret_fl']:+.4f}")
 for k,bl in enumerate(blocks20):
  print(f"  BLOCK20 {code} off[{k*20-59},{k*20-40}] n={bl['n']} med_r={bl['med_r']:.4f} max_r={bl['max_r']:.4f} rge2={bl['ge2']}/{bl['n']} amt_share={bl['amt_share']:.4f} close_first={bl['c_first']:.2f} close_last={bl['c_last']:.2f} ret_first_to_last={bl['ret_fl']:+.4f}")
 seq=[]
 for i in range(60):
  seq.append(f"{days[w[i]][5:]}({i-59}):r{r[i]:.2f}/{ret[i]:+.4f}" if ok[i] and np.isfinite(ret[i]) else
             (f"{days[w[i]][5:]}({i-59}):r{r[i]:.2f}/na" if ok[i] else f"{days[w[i]][5:]}({i-59}):MISS"))
 print(f"  SEQ60 {code} "+" ".join(seq))
ck('last_dates_match_2049',all(rows[c]['last']==EXP_LAST[c] for c in EXP_LAST))
ck('all_never_isST',all(rows[c]['isst_ever']==0 for c in rows))
ck('all_last_amt_pos_price_ge3',all(rows[c]['amt_last']>0 and rows[c]['lastprice']>=3 for c in rows))
ck('haitong_no_final_run_last20_zero',rows[HT]['fr'] is None and rows[HT]['share20'][0]==0 and rows[HT]['r_last']<2)
ck('gezhouba_and_unver6_final_run',rows[GZB]['fr'] is not None and all(rows[c]['fr'] is not None for c in UNVER))
ck('haitong_peak_in_first6_panel',rows[HT]['peak']-59>=-59 and rows[HT]['peak']<=5)
# 对照: 海通 vs 葛洲坝单点 vs 未核实6中位/区间, 海通是否落入未核实区间
METRICS=[('r_last',lambda c:rows[c]['r_last']),('peak_r',lambda c:rows[c]['peak_r']),
 ('peak_off',lambda c:rows[c]['peak']-59),('last_rge2_off',lambda c:rows[c]['lg2']-59 if rows[c]['lg2'] is not None else None),
 ('tail_rlt2_run',lambda c:float(rows[c]['tail_lt2'])),
 ('med_r_last20',lambda c:rows[c]['med_r_last20']),('max_r_last20',lambda c:rows[c]['max_r_last20']),
 ('med_r_last10',lambda c:rows[c]['med_r_last10']),('max_r_last5',lambda c:rows[c]['max_r_last5']),
 ('slope60',lambda c:rows[c]['slope60']),('slope40',lambda c:rows[c]['slope40']),
 ('amt_share20',lambda c:rows[c]['amt_share20']),('amt_share5',lambda c:rows[c]['amt_share5']),
 ('ret_window',lambda c:rows[c]['ret_win']),('ret_L_vs_cmax',lambda c:rows[c]['ret_L_vs_cmax']),
 ('ret_last20',lambda c:rows[c]['ret_last20']),
 ('corr20_absret',lambda c:rows[c]['ca20']),('corr60_absret',lambda c:rows[c]['ca60'])]
for name,fn in METRICS:
 hv,gz=fn(HT),fn(GZB); uv=[fn(c) for c in UNVER if fn(c) is not None]
 inside='na' if hv is None or not uv else ('YES' if min(uv)<=hv<=max(uv) else 'NO')
 print(f"COMPARE {name}: haitong={hv:.4f} gezhouba={gz:.4f} unver6_median={statistics.median(uv):.4f} unver6_range=[{min(uv):.4f},{max(uv):.4f}] haitong_in_unver_range={inside} unver_vals="+" ".join(f"{x:.4f}" for x in uv))
for k in range(6):
 for fld in ['med_r','max_r','amt_share','ret_fl']:
  hv=rows[HT]['blocks10'][k][fld]; gz=rows[GZB]['blocks10'][k][fld]
  uv=[rows[c]['blocks10'][k][fld] for c in UNVER]
  print(f"COMPARE_BLOCK10 off[{k*10-59},{k*10-50}] {fld}: haitong={hv:.4f} gezhouba={gz:.4f} unver6_median={statistics.median(uv):.4f} unver6_range=[{min(uv):.4f},{max(uv):.4f}] haitong_in_unver_range={'YES' if min(uv)<=hv<=max(uv) else 'NO'}")
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)} trials=0")
assert all(v for _,v in checks)
print('2054 DONE')
