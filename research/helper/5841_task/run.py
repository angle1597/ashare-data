"""5841 632最远>180组top2机制核查:5836 top2(sh600039 2022-04-22 / sz000534 2023-08-28)
公告催化/量价/市场同期核,只报告不立过滤,formal_pass=0。
本地源:v2冻结面板(18w-work/data/cache_full5_v2.npz,SHA门同5836)+公告分类目录(5836同源)。
data-3y日线始于2023-12-12,覆盖不了2022-04/2023-08两窗,故量价用v2面板(与5836引擎同源)。
锚:5836 output.txt top2 r/f/fac/ew_win_fac 逐项assert复现后才做机制核查。
机制核查三问:(1)中标->增持间隔的时点结构(最远vs最近/边界/中间公告);
(2)入场前后量价(前20/60日涨幅,pos60,入场跳空,持仓逐日涨幅与量比,涨停日);
(3)同期主板等权(5793口径本地代理,非指数)窗收益与超额。
公告内容金额/增持比例等正文细节本地分类表无字段,未核实;板块同期无本地源,未核实。
"""
import csv, datetime as dt, glob, hashlib, math, pathlib, time
import numpy as np, pandas as pd

t0=time.time()
W=pathlib.Path.home()/"workspace"; WORK=W/"18w-work"; DATA=WORK/"data"
ANN=str(W/"goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
print('SHA GATE PASSED v2',flush=True)
d=np.load(DATA/'cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
print(f'v2 T={T} N={N} window 2021-01-04..2026-11-30 note=data-3y_starts_2023-12-12_not_covering_both_windows',flush=True)
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
main=np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); bad=np.abs(R)>0.25
# 主板等权代理(5793/5836同口径:main&traded[t]&traded[t-1]&~bad,等权日收益;非指数未核实)
mkt_ret=np.zeros(T); mkt_n=np.zeros(T,int)
for t in range(1,T):
    msk=main&traded[t]&traded[t-1]&~bad[t]
    mkt_n[t]=int(msk.sum()); mkt_ret[t]=float(np.mean(R[t,msk])) if msk.any() else 0.0

# 公告分类表(5836同源同过滤口径)
rows=[]
for fpath in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv')):
    rows.append(pd.read_csv(fpath,usecols=['code','name','announce_date','signal_date','category','stage','title'],dtype={'code':str}))
ann=pd.concat(rows,ignore_index=True)
ann['code']=ann.code.astype(str).str.zfill(6)
ann['signal_date']=ann.signal_date.astype(str).str[:10]
ann['announce_date']=ann.announce_date.astype(str).str[:10]
print(f'ANN rows={len(ann)} files={len(rows)}',flush=True)

# 5836 top2 锚(output.txt RANK/TRADE_GAP行原样)
TOP2=[
 dict(rank=1,sym='sh600039',entry='2022-04-22',exit='2022-04-28',r=0.1429,f=0.9623,
      gap_far=365,gap_near=114,nqual=3,fac={0.0025:1.1351,0.005:1.1327,0.01:1.1278},ew=0.9030),
 dict(rank=2,sym='sz000534',entry='2023-08-28',exit='2023-09-01',r=0.1067,f=0.9600,
      gap_far=273,gap_near=273,nqual=1,fac={0.0025:1.1000,0.005:1.0976,0.01:1.0928},ew=1.0373),
]
res=[]
for tr in TOP2:
    en,ex,i=day_idx[tr['entry']],day_idx[tr['exit']],code_idx[tr['sym'][-6:]]
    assert syms[i]==tr['sym']
    r=float(C[ex,i]/O[en,i]-1)
    ew=float(np.prod(1+mkt_ret[en:ex+1]))
    assert abs(r-tr['r'])<5e-5,(tr['sym'],r)
    assert abs(ew-tr['ew'])<5e-5,(tr['sym'],ew)
    facs={}
    for cost in (0.0025,0.005,0.01):
        facs[cost]=1+tr['f']*(r-cost)   # frac=1(5836),整手f沿用5836
        assert abs(facs[cost]-tr['fac'][cost])<5e-5,(tr['sym'],cost,facs[cost])
    print(f"ANCHOR rank={tr['rank']} sym={tr['sym']} entry={tr['entry']} exit={tr['exit']} r={r:+.4f} f={tr['f']:.4f} "
          f"fac_0.25pct={facs[0.0025]:.4f} fac_0.5pct={facs[0.005]:.4f} fac_1pct={facs[0.01]:.4f} ew_win_fac={ew:.4f} "
          f"excess_r_minus_ew={r-(ew-1):+.4f} gap_far={tr['gap_far']} gap_near={tr['gap_near']} nqual={tr['nqual']} assert_vs_5836=OK",flush=True)
    res.append(dict(tr,en=en,ex=ex,i=i,r=r,ew=ew,facs=facs))

for x in res:
    en,ex,i=x['en'],x['ex'],x['i']; code=x['sym'][-6:]
    sub=ann[ann.code==code].sort_values('signal_date')
    name=sub.name.iloc[0] if len(sub) else '未核实'
    print(f"\n== TOP{x['rank']} {x['sym']} name_in_ann={name} entry={x['entry']} exit={x['exit']} ==",flush=True)
    # --- 公告时点:合格中标(31..365日,5836同过滤)与增持计划 ---
    entry_d=dt.date.fromisoformat(x['entry'])
    bids=sub[(sub.category=='contract')&(sub.title.str.contains('中标',na=False))
             &(~sub.title.str.contains('终止|取消|候选人|预中标|拟中标',na=False))]
    qual=[]
    for _,row in bids.iterrows():
        gap=(entry_d-dt.date.fromisoformat(row.signal_date)).days
        if 31<=gap<=365: qual.append((gap,row))
    qual.sort(key=lambda z:-z[0])
    assert len(qual)==x['nqual'] and qual[0][0]==x['gap_far'] and qual[-1][0]==x['gap_near'],(code,[(g,r.signal_date) for g,r in qual])
    for gap,row in qual:
        print(f"BID_QUAL sym={x['sym']} signal_date={row.signal_date} announce_date={row.announce_date} gap_days={gap} "
              f"boundary_365={gap==365} title={row.title}",flush=True)
    inc=sub[(sub.category=='increase')&(sub.stage=='plan')&(sub.signal_date==x['entry'])]
    assert len(inc)>=1
    for _,row in inc.iterrows():
        print(f"INC_PLAN sym={x['sym']} signal_date={row.signal_date} announce_date={row.announce_date} "
              f"announce_to_entry_days={(entry_d-dt.date.fromisoformat(row.announce_date)).days} title={row.title}",flush=True)
    # 最远中标之后至离场之间的全部公告(中间催化/混杂)
    far_date=qual[0][1].signal_date
    mid=sub[(sub.signal_date>far_date)&(sub.signal_date<=x['exit'])]
    print(f"ANN_BETWEEN_FAR_BID_AND_EXIT sym={x['sym']} from_excl={far_date} to_incl={x['exit']} n={len(mid)}",flush=True)
    for _,row in mid.iterrows():
        tag='HOLD_WINDOW' if x['entry']<=row.signal_date<=x['exit'] else ('PRE_ENTRY_30D' if (entry_d-dt.date.fromisoformat(row.signal_date)).days<=30 else '')
        print(f"ANN_MID sym={x['sym']} signal_date={row.signal_date} announce_date={row.announce_date} "
              f"days_before_entry={(entry_d-dt.date.fromisoformat(row.signal_date)).days} cat={row.category} stage={row.stage} {tag} title={row.title}",flush=True)
    # --- 量价 ---
    def ret_win(a,b): return float(Cf[b,i]/Cf[a,i]-1)  # a->b收盘对收盘
    pre20=ret_win(en-21,en-1); pre60=ret_win(en-61,en-1); pre5=ret_win(en-6,en-1)
    ew_pre20=float(np.prod(1+mkt_ret[en-20:en])-1); ew_pre60=float(np.prod(1+mkt_ret[en-60:en])-1)
    w60=Cf[en-60:en,i]; pos60=float((Cf[en-1,i]-np.nanmin(w60))/(np.nanmax(w60)-np.nanmin(w60)))
    gap_open=float(O[en,i]/Cf[en-1,i]-1)
    vol_prior20=float(np.nanmean(V[en-20:en,i]))
    vol_hold=float(np.nanmean(V[en:ex+1,i])); vol_entry=float(V[en,i])
    hold_daily=[float(R[t,i]) for t in range(en,ex+1)]
    ew_daily=[float(mkt_ret[t]) for t in range(en,ex+1)]
    n_limit=sum(1 for v in hold_daily if v>=0.095)
    post5=float(Cf[min(ex+5,T-1),i]/C[ex,i]-1)
    x.update(pre20=pre20,pre60=pre60,pre5=pre5,ew_pre20=ew_pre20,ew_pre60=ew_pre60,pos60=pos60,
             gap_open=gap_open,vol_ratio_hold=vol_hold/vol_prior20,vol_ratio_entry=vol_entry/vol_prior20,
             hold_daily=hold_daily,ew_daily=ew_daily,n_limit=n_limit,post5=post5)
    print(f"PRICE sym={x['sym']} close_pre_entry={Cf[en-1,i]:.4f} open_entry={O[en,i]:.4f} close_exit={C[ex,i]:.4f} "
          f"gap_open={gap_open:+.4f} pre5_ret={pre5:+.4f} pre20_ret={pre20:+.4f} pre60_ret={pre60:+.4f} pos60={pos60:.4f}",flush=True)
    print(f"VOL sym={x['sym']} vol_prior20_mean={vol_prior20:.0f} vol_entry={vol_entry:.0f} vol_ratio_entry={vol_entry/vol_prior20:.4f} "
          f"vol_hold_mean={vol_hold:.0f} vol_ratio_hold={vol_hold/vol_prior20:.4f} note=V_unit_as_in_panel_unverified",flush=True)
    print(f"HOLD_DAILY sym={x['sym']} stock_rets={','.join(format(v,'+.4f') for v in hold_daily)} "
          f"ew_rets={','.join(format(v,'+.4f') for v in ew_daily)} n_limit_up_close_ge9.5pct={n_limit} post5_ret_after_exit={post5:+.4f}",flush=True)
    print(f"MARKET sym={x['sym']} ew_pre20_ret={ew_pre20:+.4f} ew_pre60_ret={ew_pre60:+.4f} ew_win_fac={x['ew']:.4f} "
          f"excess_hold={x['r']-(x['ew']-1):+.4f} excess_pre20={pre20-ew_pre20:+.4f} mkt_n_entry={mkt_n[en]}",flush=True)
    for t in range(en-10,ex+6):
        print(f"DAY sym={x['sym']} date={days[t]} rel={t-en:+d} O={O[t,i]:.4f} C={C[t,i]:.4f} ret={R[t,i]:+.4f} "
              f"V={V[t,i]:.0f} vol_ratio_vs_prior20={V[t,i]/float(np.nanmean(V[t-20:t,i])):.4f} ew_ret={mkt_ret[t]:+.4f}",flush=True)

# --- top2 合成(P2表用,2笔描述性) ---
for cost in (0.0025,0.005,0.01):
    facs=np.array([x['facs'][cost] for x in res]); prod=float(np.prod(facs))
    eq=np.concatenate([[1.0],np.cumprod(facs)])
    dd=float(np.min(eq/np.maximum.accumulate(eq)-1))
    # 逐日盯市(5836口径:持仓内按收盘/入场开盘标记不扣成本,离场日扣成本;两笔不重叠顺序复利)
    eqd=[1.0]; cap=1.0
    for x in res:
        for t in range(x['en'],x['ex']+1):
            if t==x['ex']: eqd.append(cap*x['facs'][cost])
            else: eqd.append(cap*(1+x['f']*(Cf[t,x['i']]/O[x['en'],x['i']]-1)))
        cap*=x['facs'][cost]
    eqd=np.array(eqd); ddd=float(np.min(eqd/np.maximum.accumulate(eqd)-1))
    print(f"TOP2 cost={cost:.4f} n=2 facs={','.join(format(v,'.4f') for v in facs)} prod={prod:.4f} "
          f"median_fac={np.median(facs):.4f} p10_fac={np.percentile(facs,10):.4f} p90_fac={np.percentile(facs,90):.4f} "
          f"tradeorder_dd={dd:.4f} daily_mtm_dd={ddd:.4f}",flush=True)
ew_prod=float(np.prod([x['ew'] for x in res]))
print(f"TOP2_EW ew_win_prod={ew_prod:.4f} ew_facs={','.join(format(x['ew'],'.4f') for x in res)} note=EW_no_cost_f_frac_not_same_caliber",flush=True)
wk=[math.log(x['facs'][0.01]) for x in res]
print(f"TOP2_WEEKLY weeks=2 logfac_1pct={','.join(format(v,'+.4f') for v in wk)} weekly_t=NA_n2_descriptive_only",flush=True)
print("NOTE mechanism_check_only_no_filter_no_threshold; ann_title_level_only_amounts_ratios_unverified; "
      "sector同期_unverified_no_local_source; EW=local_mainboard_equal_weight_proxy_not_index_unverified; "
      "n=2 ex_post_top_selected_no_inference_no_OOS; 632_cumulative_trials=632_not_recomputed")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5841')
