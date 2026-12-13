#!/usr/bin/env python3
"""2069 首商双峰熄火段对照: 中段爆发后熄火10日价量路径 vs 末段组7只峰后回落段同口径,
只描述不猜类型, 回收率未核实.
出处/口径逐字沿2064(其沿2059/2054): A组9只去重名单, L=最后有价日, 窗=末60面板日
L-59..L, off=L为0; base=L-59..L-20共40面板日amt>0中位, r=amt/base; 高量日r>=2;
ret=相对上一有价面板日收盘收益. 末段组=A9中峰off落[-9,0]的7只(葛洲坝+未核实6只).
本项分段(2064已定位, 非新扫阈值):
 首商爆发段 B=off[-29,-23](峰日-29起, 含1缺价日-24), 熄火段 Q=off[-22,-13]共10面板日
 (2064: 该10日r全<2), 其后 final_run F=off[-12,0]共13面板日(r全>=2)仅作上下文;
 末段组每只峰后回落段 Post=off[peak_off+1,0](峰日次面板日至L), 峰日在off[-3,0]故
 Post长0..3面板日, 被L截断, k=距峰日面板日数. 同口径指标对Q/Post逐段+合并日池计算;
 事件对齐k=0..16报首商与末段组可观测只数/r中位/相对峰日收盘累计收益中位.
无参数搜索, trials=0, 不换分半, 不报策略过线; 类型/回收率未核实不赋值."""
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
SS='sh600723'
A9=['sh600068','sh600723','sz002013','sz000666','sh600837','sh601028','sh600705','sh601989','sh603056']
UNVER=['sz002013','sz000666','sh601028','sh600705','sh601989','sh603056']
EXP_LAST={'sh600068':'2021-09-01','sh600723':'2021-09-15','sz002013':'2023-02-07',
'sz000666':'2023-08-31','sh600837':'2025-02-05','sh601028':'2025-03-26',
'sh600705':'2025-04-02','sh601989':'2025-08-12','sh603056':'2026-01-20'}
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} A9={A9} shoushang={SS} unverified6={UNVER} "
 f"window=last60panel base=L-59..L-20med40 Q=off[-22,-13] Post=off[peak+1,0] trials=0")
def corr(x,y):
 x,y=np.array(x,float),np.array(y,float)
 if len(x)<3 or x.std()==0 or y.std()==0: return float('nan')
 return float(np.corrcoef(x,y)[0,1])
def f4(x): return 'na' if x is None or (isinstance(x,float) and not math.isfinite(x)) else f"{x:.4f}"
def sf4(x): return 'na' if x is None or (isinstance(x,float) and not math.isfinite(x)) else f"{x:+.4f}"
S={}
for code in A9:
 j=syms.index(code); priced=np.where(np.isfinite(C[:,j]))[0]; L=int(priced[-1])
 w=np.arange(L-59,L+1); cw,aw=C[w,j],AMT[w,j]
 ok=np.isfinite(cw)&np.isfinite(aw)&(aw>0)
 seg=AMT[L-59:L-19,j]; base=float(np.median(seg[np.isfinite(seg)&(seg>0)]))
 r=np.where(ok,aw/base,np.nan)
 ret=np.full(60,np.nan); prev=None
 for i in range(60):
  if ok[i]:
   if prev is not None: ret[i]=cw[i]/cw[prev]-1
   prev=i
 peak=int(np.nanargmax(r))
 S[code]=dict(j=j,L=L,w=w,cw=cw,aw=aw,ok=ok,base=base,r=r,ret=ret,peak=peak,
  peak_off=peak-59,peak_r=float(r[peak]),name=meta[code]['name'],last=days[L],
  lastprice=float(C[L,j]),isst_ever=int(IS[:,j].sum()),amt_last=float(AMT[L,j]))
TAIL7=[c for c in A9 if -9<=S[c]['peak_off']<=0]
print(f"GROUPS tail7_peak[-9,0]={TAIL7} tail7_peak_off_sorted={sorted(S[c]['peak_off'] for c in TAIL7)} "
 f"shoushang_peak_off={S[SS]['peak_off']} haitong_peak_off={S['sh600837']['peak_off']}")
def seg_metrics(code,lo_off,hi_off,label):
 """段=off[lo,hi]含端点; 指标同口径. pre=段前最后一个有价面板日收盘."""
 s=S[code]; idx=[i for i in range(lo_off+59,hi_off+60) if s['ok'][i]]
 n_panel=hi_off-lo_off+1
 pre_idx=[i for i in range(lo_off+59) if s['ok'][i]]
 pre_c=float(s['cw'][pre_idx[-1]]) if pre_idx else None
 m=dict(code=code,label=label,lo=lo_off,hi=hi_off,n_panel=n_panel,n=len(idx),idx=idx,pre_c=pre_c)
 if idx:
  rs=[float(s['r'][i]) for i in idx]; rets=[float(s['ret'][i]) for i in idx if math.isfinite(s['ret'][i])]
  m.update(r_med=statistics.median(rs),r_min=min(rs),r_max=max(rs),r_mean=sum(rs)/len(rs),
   ge2=sum(1 for x in rs if x>=2),amt_share=float(s['aw'][idx].sum()/s['aw'][s['ok']].sum()),
   c_first=float(s['cw'][idx[0]]),c_last=float(s['cw'][idx[-1]]),
   c_min=float(min(s['cw'][i] for i in idx)),c_max=float(max(s['cw'][i] for i in idx)),
   ret_fl=float(s['cw'][idx[-1]]/s['cw'][idx[0]]-1),
   ret_vs_pre=float(s['cw'][idx[-1]]/pre_c-1) if pre_c else None,
   path_min_vs_pre=float(min(s['cw'][i] for i in idx)/pre_c-1) if pre_c else None,
   path_max_vs_pre=float(max(s['cw'][i] for i in idx)/pre_c-1) if pre_c else None,
   ret_med=statistics.median(rets) if rets else None,
   absret_med=statistics.median([abs(x) for x in rets]) if rets else None,
   absret_max=max(abs(x) for x in rets) if rets else None,
   up=sum(1 for x in rets if x>0),down=sum(1 for x in rets if x<0),flat=sum(1 for x in rets if x==0),
   r_med_over_peak=statistics.median(rs)/s['peak_r'],r_last_over_peak=rs[-1]/s['peak_r'],
   slope10=float(np.polyfit(np.array([i for i in idx],float),np.log(s['aw'][idx]),1)[0]*10) if len(idx)>=3 else None,
   corr_abs=corr([math.log(s['aw'][i]) for i in idx if math.isfinite(s['ret'][i])],
                 [abs(s['ret'][i]) for i in idx if math.isfinite(s['ret'][i])]))
  m['amt_share_per_day']=m['amt_share']/len(idx)
 else:
  m.update({k:None for k in ['r_med','r_min','r_max','r_mean','amt_share','amt_share_per_day',
   'c_first','c_last','c_min','c_max','ret_fl','ret_vs_pre','path_min_vs_pre','path_max_vs_pre',
   'ret_med','absret_med','absret_max','r_med_over_peak','r_last_over_peak','slope10','corr_abs']},
   ge2=0,up=0,down=0,flat=0)
 print(f"SEG {label} {code} {s['name']} off[{lo_off},{hi_off}] n_panel={n_panel} n_priced={m['n']} "
  f"peak_off={s['peak_off']} peak_r={s['peak_r']:.4f} pre_close={f4(pre_c)} "
  f"r_med={f4(m['r_med'])} r_range=[{f4(m['r_min'])},{f4(m['r_max'])}] r_mean={f4(m['r_mean'])} "
  f"rge2={m['ge2']}/{m['n']} amt_share60={f4(m['amt_share'])} amt_share_per_priced_day={f4(m['amt_share_per_day'])} "
  f"close_first={f4(m['c_first'])} close_last={f4(m['c_last'])} close_range=[{f4(m['c_min'])},{f4(m['c_max'])}] "
  f"ret_first_to_last={sf4(m['ret_fl'])} ret_last_vs_pre={sf4(m['ret_vs_pre'])} "
  f"path_vs_pre=[{sf4(m['path_min_vs_pre'])},{sf4(m['path_max_vs_pre'])}] "
  f"daily_ret_med={sf4(m['ret_med'])} absret_med={f4(m['absret_med'])} absret_max={f4(m['absret_max'])} "
  f"up_down_flat={m['up']}/{m['down']}/{m['flat']} r_med_over_peakr={f4(m['r_med_over_peak'])} "
  f"r_last_over_peakr={f4(m['r_last_over_peak'])} slope_logamt_per10d={sf4(m['slope10'])} "
  f"corr_logamt_absret={sf4(m['corr_abs'])} recovery=未核实")
 return m
# 首商三段上下文
mB=seg_metrics(SS,-29,-23,'SS_burst_B')
mQ=seg_metrics(SS,-22,-13,'SS_quiet_Q')
mF=seg_metrics(SS,-12,0,'SS_finalrun_F')
# 首商熄火段逐日路径(相对段前收盘=off-23收盘)
s=S[SS]
for i in mQ['idx']:
 print(f"  QDAY {SS} {days[s['w'][i]]} off={i-59} k_after_peak={i-s['peak']} close={s['cw'][i]:.2f} "
  f"ret={s['ret'][i]:+.4f} close_vs_preQ={s['cw'][i]/mQ['pre_c']-1:+.4f} "
  f"close_vs_peakclose={s['cw'][i]/s['cw'][s['peak']]-1:+.4f} amt={s['aw'][i]:.0f} r={s['r'][i]:.4f} r_over_peakr={s['r'][i]/s['peak_r']:.4f}")
# 末段组峰后段逐只+逐日
posts={}
for code in TAIL7:
 s=S[code]
 posts[code]=seg_metrics(code,s['peak_off']+1,0,'TAIL7_post') if s['peak_off']<0 else \
  seg_metrics(code,1,0,'TAIL7_post_empty')
 for i in range(s['peak'],60):
  if s['ok'][i]:
   print(f"  POSTDAY {code} {s['name']} {days[s['w'][i]]} off={i-59} k_after_peak={i-s['peak']} "
    f"close={s['cw'][i]:.2f} ret={s['ret'][i]:+.4f} close_vs_peakclose={s['cw'][i]/s['cw'][s['peak']]-1:+.4f} "
    f"amt={s['aw'][i]:.0f} r={s['r'][i]:.4f} r_over_peakr={s['r'][i]/s['peak_r']:.4f}")
  else:
   print(f"  POSTDAY {code} {s['name']} {days[s['w'][i]]} off={i-59} k_after_peak={i-s['peak']} MISS")
# 末段组峰后合并日池(日非独立, 仅描述)与逐只分布
pool=[(c,i) for c in TAIL7 for i in posts[c]['idx']]
prs=[float(S[c]['r'][i]) for c,i in pool]
prets=[float(S[c]['ret'][i]) for c,i in pool if math.isfinite(S[c]['ret'][i])]
pcum=[float(S[c]['cw'][i]/S[c]['cw'][S[c]['peak']]-1) for c,i in pool]
pratio=[float(S[c]['r'][i]/S[c]['peak_r']) for c,i in pool]
print(f"POOL tail7_post_days n_days={len(pool)} n_stocks_with_post={sum(1 for c in TAIL7 if posts[c]['n']>0)}/7 "
 f"post_len_panel_sorted={sorted(posts[c]['n_panel'] if posts[c]['lo']<=0 else 0 for c in TAIL7)} "
 f"r_med={statistics.median(prs):.4f} r_range=[{min(prs):.4f},{max(prs):.4f}] r_mean={sum(prs)/len(prs):.4f} "
 f"rge2={sum(1 for x in prs if x>=2)}/{len(prs)} daily_ret_med={statistics.median(prets):+.4f} "
 f"absret_med={statistics.median([abs(x) for x in prets]):.4f} absret_max={max(abs(x) for x in prets):.4f} "
 f"close_vs_peakclose_med={statistics.median(pcum):+.4f} range=[{min(pcum):+.4f},{max(pcum):+.4f}] "
 f"r_over_peakr_med={statistics.median(pratio):.4f} range=[{min(pratio):.4f},{max(pratio):.4f}] "
 f"amt_share_per_priced_day_med={statistics.median([posts[c]['amt_share_per_day'] for c in TAIL7 if posts[c]['n']>0]):.4f}")
for fld in ['n_panel','r_med','r_min','r_max','amt_share','amt_share_per_day','ret_vs_pre',
            'path_min_vs_pre','path_max_vs_pre','absret_med','r_med_over_peak','r_last_over_peak']:
 tv=[posts[c][fld] for c in TAIL7 if posts[c]['n']>0 and posts[c][fld] is not None]
 print(f"COMPARE_SEG {fld}: SS_quiet_Q={f4(mQ[fld])} tail7_post_median={f4(statistics.median(tv) if tv else None)} "
  f"tail7_post_range=[{f4(min(tv) if tv else None)},{f4(max(tv) if tv else None)}] n_tail7_nonempty={len(tv)} "
  f"SS_Q_in_tail7_range={'YES' if tv and min(tv)<=mQ[fld]<=max(tv) else 'NO'}")
print(f"COMPARE_SEG rge2_share: SS_quiet_Q={mQ['ge2']}/{mQ['n']} tail7_post_pool={sum(1 for x in prs if x>=2)}/{len(prs)} "
 f"tail7_post_each="+" ".join(f"{c}:{posts[c]['ge2']}/{posts[c]['n']}" for c in TAIL7))
# 事件对齐 k=0..16: 首商 vs 末段组可观测
for k in range(0,17):
 si=S[SS]['peak']+k
 s_ok=si<60 and S[SS]['ok'][si]
 tr=[]; tcum=[]; tn=0
 for c in TAIL7:
  i=S[c]['peak']+k
  if i<60 and S[c]['ok'][i]:
   tn+=1; tr.append(float(S[c]['r'][i])); tcum.append(float(S[c]['cw'][i]/S[c]['cw'][S[c]['peak']]-1))
 print(f"EVENT k={k} SS_off={si-59} SS_r={f4(float(S[SS]['r'][si])) if s_ok else 'na'} "
  f"SS_close_vs_peakclose={sf4(float(S[SS]['cw'][si]/S[SS]['cw'][S[SS]['peak']]-1)) if s_ok else 'na'} "
  f"tail7_n_observable={tn}/7 tail7_r_median={f4(statistics.median(tr) if tr else None)} "
  f"tail7_r_range=[{f4(min(tr) if tr else None)},{f4(max(tr) if tr else None)}] "
  f"tail7_close_vs_peakclose_median={sf4(statistics.median(tcum) if tcum else None)} "
  f"tail7_rge2={sum(1 for x in tr if x>=2)}/{tn}")
# 熄火段在首商自身三段中的位置(量级对照, 同一基线)
print(f"SS_CONTEXT burst_B r_med={mB['r_med']:.4f} rge2={mB['ge2']}/{mB['n']} amt_share60={mB['amt_share']:.4f} "
 f"ret_last_vs_pre={mB['ret_vs_pre']:+.4f} | quiet_Q r_med={mQ['r_med']:.4f} rge2={mQ['ge2']}/{mQ['n']} "
 f"amt_share60={mQ['amt_share']:.4f} ret_last_vs_pre={mQ['ret_vs_pre']:+.4f} | finalrun_F r_med={mF['r_med']:.4f} "
 f"rge2={mF['ge2']}/{mF['n']} amt_share60={mF['amt_share']:.4f} ret_last_vs_pre={mF['ret_vs_pre']:+.4f} "
 f"Q_r_med_over_B_r_med={mQ['r_med']/mB['r_med']:.4f} Q_r_med_over_F_r_med={mQ['r_med']/mF['r_med']:.4f} "
 f"Q_amt_share_per_day_over_B={mQ['amt_share_per_day']/mB['amt_share_per_day']:.4f} "
 f"Q_amt_share_per_day_over_F={mQ['amt_share_per_day']/mF['amt_share_per_day']:.4f}")
# 锚点复现断言(2064)与本项分段断言
ck('last_dates_match',all(S[c]['last']==EXP_LAST[c] for c in EXP_LAST))
ck('all9_never_isST_last_amt_pos_price_ge3',
   all(S[c]['isst_ever']==0 and S[c]['amt_last']>0 and S[c]['lastprice']>=3 for c in A9))
ck('anchor_shoushang_peak8.0832_off-29',f"{S[SS]['peak_r']:.4f}"=='8.0832' and S[SS]['peak_off']==-29)
ck('tail7_peak_off_sorted_-3_-2_-2_-1_0_0_0',
   sorted(S[c]['peak_off'] for c in TAIL7)==[-3,-2,-2,-1,0,0,0] and len(TAIL7)==7)
ck('SS_Q_10panel_10priced_all_r_lt2',mQ['n_panel']==10 and mQ['n']==10 and mQ['ge2']==0 and mQ['r_max']<2)
ck('SS_B_priced6_all_rge2_1miss',mB['n_panel']==7 and mB['n']==6 and mB['ge2']==6)
ck('SS_F_13panel_all_rge2',mF['n_panel']==13 and mF['n']==13 and mF['ge2']==13)
ck('tail7_post_len_sorted_0_0_0_1_2_2_3_pool8days',
   sorted(posts[c]['n'] for c in TAIL7)==[0,0,0,1,2,2,3] and len(pool)==8)
ck('tail7_post_all8_rge2',all(x>=2 for x in prs))
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)} trials=0")
assert all(v for _,v in checks)
print('2069 DONE')
