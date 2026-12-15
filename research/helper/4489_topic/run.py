#!/usr/bin/env python3
"""4489 数据缺口审计: 缺失日期/复权/退市股票覆盖率清单.
机制一句: 数据缺口决定哪些结论可信 -- 缺口在尾部/退市/ST/复权处, 结论就只能在缺口之外成立.
只读本地面板 cache_full5_v2.npz + bs_aligned_v2.npz + fin_bs.csv.gz, 不改任何数据.
口径: traded=isfinite(C)&V>0; 主板前缀600/601/603/605/000/001/002/003 (同4485);
 收益=前向填充收盘Cf日收益 (同4485 Rc前口径), 另报相邻双有限原始收益对照.
 复权: 4417结论粗复权只调送转不调现金分红 -- 本脚本只能核异常跳变分布, 不能从面板内
 识别现金分红除息日, 该项标未核实(脚本内). formal_pass=0.
复跑: python3 run.py > output.txt
"""
import pathlib, datetime, collections
import numpy as np, pandas as pd
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
dt=[datetime.date.fromisoformat(x) for x in days]
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nonmain={int((~main).sum())} audit_date=2026-12-15 trials_new=0")
for name,arr in [('cache',d),('bs',bs)]:
    print("KEYS",name,[(k,tuple(arr[k].shape),str(arr[k].dtype)) for k in arr.files])

# ---- 日期轴 ----
print(f"DATES dup={T-len(set(days))} sorted={days==sorted(days)} span_calendar_days={(dt[-1]-dt[0]).days+1}")
wd=collections.Counter(x.weekday() for x in dt)  # Mon=0
print("DATES weekday_counts Mon..Sun",[wd.get(i,0) for i in range(7)])
gaps=np.array([(dt[i+1]-dt[i]).days for i in range(T-1)])
print("DATES gap_hist",sorted(collections.Counter(gaps.tolist()).items()))
long=[(days[i],days[i+1],int(gaps[i])) for i in range(T-1) if gaps[i]>=5]
print(f"DATES long_gaps>=5caldays n={len(long)} list={long}")
# 自然周一至五粗对照: 区间内周一~周五总数 vs 面板日数 (差=节假日+缺失, 不可分, 只报粗数)
allwd=[dt[0]+datetime.timedelta(days=i) for i in range((dt[-1]-dt[0]).days+1)]
monfri=[x for x in allwd if x.weekday()<5]
print(f"DATES monfri_in_span={len(monfri)} panel_days={T} monfri_not_in_panel={len(monfri)-sum(1 for x in dt if x.weekday()<5)} (holidays+missing, inseparable without exchange calendar)")
byyr=collections.Counter(x[:4] for x in days)
mfyr=collections.Counter(str(x.year) for x in monfri)
print("DATES per_year panel/monfri",{y:(byyr[y],mfyr[y]) for y in sorted(byyr)})
after=[dt[-1]+datetime.timedelta(days=i) for i in range(1,(datetime.date(2026,12,15)-dt[-1]).days+1)]
print(f"DATES tail_gap panel_end={days[-1]} audit=2026-12-15 weekdays_after_end={[str(x) for x in after if x.weekday()<5]}")
# 每日横截面成交股数
perday=traded.sum(1); perday_main=traded[:,main].sum(1)
for lab,pd_ in [('all',perday),('main',perday_main)]:
    print(f"PERDAY {lab} traded min={pd_.min()}@{days[int(pd_.argmin())]} p5={np.percentile(pd_,5):.0f} med={np.median(pd_):.0f} p95={np.percentile(pd_,95):.0f} max={pd_.max()}@{days[int(pd_.argmax())]} first={pd_[0]} last={pd_[-1]}")
print("PERDAY main by_year_mean",{y:round(float(perday_main[[i for i,x in enumerate(days) if x[:4]==y]].mean()),1) for y in sorted(byyr)})

# ---- 每股覆盖 ----
cnt=traded.sum(0); cntC=np.isfinite(C).sum(0)
first=np.where(cnt>0,np.argmax(traded,0),-1); last=np.where(cnt>0,T-1-np.argmax(traded[::-1],0),-1)
span=np.where(cnt>0,last-first+1,0); cov_span=np.where(span>0,cnt/np.maximum(span,1),np.nan)
for lab,m in [('all',np.ones(N,bool)),('main',main)]:
    c=cnt[m]
    print(f"COVER {lab} n={int(m.sum())} traded_days quantiles min={c.min()} p5={np.percentile(c,5):.0f} p25={np.percentile(c,25):.0f} med={np.median(c):.0f} p75={np.percentile(c,75):.0f} p95={np.percentile(c,95):.0f} max={c.max()} mean={c.mean():.1f}")
    print(f"COVER {lab} buckets never={int((c==0).sum())} 1-59={int(((c>=1)&(c<60)).sum())} 60-119={int(((c>=60)&(c<120)).sum())} 120-749={int(((c>=120)&(c<750)).sum())} 750-1499={int(((c>=750)&(c<T)).sum())} full{T}={int((c==T).sum())}")
    cs=cov_span[m]; cs=cs[np.isfinite(cs)]
    print(f"COVER {lab} within_first_last_span traded_frac med={np.median(cs):.4f} p5={np.percentile(cs,5):.4f} min={cs.min():.4f} frac<0.90={int((cs<0.90).sum())} frac<0.50={int((cs<0.50).sum())}")
pref=collections.Counter(s[:5] for s in syms)
print("SYMS prefix5",sorted(pref.items()))
print(f"SYMS dup={N-len(set(syms))} nonmain_prefixes={sorted(collections.Counter(s[:5] for s in np.array(syms)[~main]).items())}")

# ---- 退市/尾部代理 (面板内无退市标记, 只能用最后成交日代理) ----
tail=np.where(cnt>0,T-1-last,T)
for lab,m in [('all',np.ones(N,bool)),('main',main)]:
    t=tail[m]
    print(f"TAIL {lab} last_traded_on_final_day={int((t==0).sum())} tail1-20={int(((t>=1)&(t<=20)).sum())} 21-60={int(((t>20)&(t<=60)).sum())} 61-250={int(((t>60)&(t<=250)).sum())} >250={int((t>250).sum())} never={int((cnt[m]==0).sum())}")
    ly=collections.Counter(days[int(last[i])][:4] for i in np.where(m&(cnt>0))[0])
    print(f"TAIL {lab} last_traded_year {sorted(ly.items())}")
    fy=collections.Counter(days[int(first[i])][:4] for i in np.where(m&(cnt>0))[0])
    print(f"HEAD {lab} first_traded_year {sorted(fy.items())} (2020=panel_start_left_censor, later=new_listing_or_entry)")
# 尾部>250且曾有>=120成交日: 最像退市/长期停牌的主板股清单计数+示例
cand=np.where(main&(tail>250)&(cnt>=120))[0]
print(f"TAIL main tail>250&cnt>=120 n={len(cand)} examples={[(syms[i],days[int(last[i])],int(cnt[i])) for i in cand[:15]]}")
# 内部长停牌: span内最长连续未成交 (抽样全算, 向量化逐股)
maxgap=np.zeros(N,int)
for i in range(N):
    if cnt[i]==0: continue
    seg=~traded[first[i]:last[i]+1,i]
    if seg.any():
        idx=np.flatnonzero(np.diff(np.concatenate(([0],seg.view(np.int8),[0]))))
        maxgap[i]=(idx[1::2]-idx[0::2]).max()
for lab,m in [('all',np.ones(N,bool)),('main',main)]:
    g=maxgap[m]
    print(f"SUSPEND {lab} max_internal_gap_days med={np.median(g):.0f} p95={np.percentile(g,95):.0f} max={g.max()} stocks_gap>60={int((g>60).sum())} >250={int((g>250).sum())}")

# ---- isST ----
print(f"ISST values={sorted(collections.Counter(ISST.ravel().tolist()).items())} nan={int(np.isnan(ISST).sum())}")
st_day=ISST.sum(1); st_day_main=ISST[:,main].sum(1)
print(f"ISST perday all first={st_day[0]:.0f} med={np.median(st_day):.0f} last={st_day[-1]:.0f} min={st_day.min():.0f} max={st_day.max():.0f}; main first={st_day_main[0]:.0f} med={np.median(st_day_main):.0f} last={st_day_main[-1]:.0f}")
ever=(ISST>0.5).any(0); ever_main=ever&main
print(f"ISST ever_ST all={int(ever.sum())} main={int(ever_main.sum())} ST_on_last_day_main={int(ISST[-1,main].sum())} ST_and_traded_last_day_main={int((traded[-1]&main&(ISST[-1]>0.5)).sum())}")
trans=int((np.abs(np.diff(ISST,axis=0))>0.5).sum())
print(f"ISST transitions_total={trans} stocks_with_transition={int((np.abs(np.diff(ISST,axis=0))>0.5).any(0).sum())}")
print(f"ISST coverage ends {days[-1]} same as panel; 2026-12-09 onward absent (no rows), PIT filter cannot run past panel end")

# ---- OHLCV 缺失/异常 ----
tot=T*N
for k,arr in [('O',O),('C',C),('H',H),('L',L),('V',V)]:
    fin=np.isfinite(arr)
    print(f"MISS {k} finite={int(fin.sum())}/{tot} finite_frac={fin.mean():.4f} nan_frac={1-fin.mean():.4f} main_finite_frac={fin[:,main].mean():.4f}")
finC=np.isfinite(C)
print(f"MISS cond_on_finiteC O_nan={int((finC&~np.isfinite(O)).sum())} H_nan={int((finC&~np.isfinite(H)).sum())} L_nan={int((finC&~np.isfinite(L)).sum())} V_nan={int((finC&~np.isfinite(V)).sum())} V_zero={int((finC&(V==0)).sum())} V_zero_frac_of_finiteC={float((finC&(V==0)).sum()/finC.sum()):.4f}")
print(f"MISS V_zero_overall={int((V==0).sum())} V_neg={int((V<0).sum())} V_finite_zero_frac={float((V==0).sum()/np.isfinite(V).sum()):.4f}")
for k,arr in [('O',O),('C',C),('H',H),('L',L)]:
    print(f"PRICE {k} le0_finite={int((np.isfinite(arr)&(arr<=0)).sum())} min_finite={np.nanmin(arr):.4f} max_finite={np.nanmax(arr):.2f}")
both=finC&np.isfinite(H)&np.isfinite(L)
print(f"OHLC H<L={int((both&(H<L)).sum())} C>H*1.001={int((both&(C>H*1.001)).sum())} C<L*0.999={int((both&(C<L*0.999)).sum())} of_both={int(both.sum())}")
amt=bs['amt'].astype(float); cbs=bs['close_bs'].astype(float)
print(f"BS amt finite_frac={np.isfinite(amt).mean():.4f} close_bs finite_frac={np.isfinite(cbs).mean():.4f} close_bs_vs_C both_finite={int((finC&np.isfinite(cbs)).sum())} rel_diff_gt1pct={int((finC&np.isfinite(cbs)&(np.abs(cbs/C-1)>0.01)).sum())} gt25pct={int((finC&np.isfinite(cbs)&(np.abs(cbs/C-1)>0.25)).sum())}")

# ---- 收益异常/复权跳变 ----
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
act=traded.copy(); act[0]=False  # 当日有成交才算可实现跳变
for thr in (0.11,0.21,0.25,0.50):
    print(f"RET |R|>{thr} all_cells={int((np.abs(R)>thr).sum())} on_traded_day={int((act&(np.abs(R)>thr)).sum())} main_traded={int((act&main&(np.abs(R)>thr)).sum())} stocks_affected_main={int((act&main&(np.abs(R)>thr)).any(0).sum())}")
print(f"RET R>0.25_traded={int((act&(R>0.25)).sum())} R<-0.25_traded={int((act&(R<-0.25)).sum())} main_R>0.25={int((act&main&(R>0.25)).sum())} main_R<-0.25={int((act&main&(R<-0.25)).sum())}")
bad=act&(np.abs(R)>0.25)
byyr_bad=collections.Counter(days[t][:4] for t in np.where(bad.any(1))[0] for _ in range(int(bad[t].sum())))
print("RET |R|>25pct_traded_by_year",sorted(byyr_bad.items()))
idx=np.argwhere(bad&main)
if len(idx):
    vals=R[bad&main]; order=np.argsort(-np.abs(vals))[:10]
    print("RET top_abs_main_examples",[(days[int(idx[j,0])],syms[int(idx[j,1])],round(float(vals[j]),4)) for j in order])
# 相邻双有限原始收益 (不前向填充) 对照
raw=np.full_like(C,np.nan); raw[1:]=C[1:]/C[:-1]-1
print(f"RET raw_adjacent_bothfinite |R|>0.25={int((np.isfinite(raw)&(np.abs(raw)>0.25)).sum())} main={int((np.isfinite(raw)&main&(np.abs(raw)>0.25)).sum())}")
# 跳变形态: 接近送转未调的-50%/-33%簇 vs 涨跌停外正跳
for lo,hi in [(-0.55,-0.45),(-0.38,-0.28),(-0.25,-0.11),(0.11,0.25),(0.25,1.0),(1.0,99)]:
    print(f"RET bin[{lo},{hi}) traded_main={int((act&main&(R>=lo)&(R<hi)).sum())}")
print("ADJ note: cash-dividend ex-dates not identifiable inside panel; 4417 coarse-adjustment claim (splits only, no cash div) = 未核实 by this script, only jump distribution above is script evidence")

# ---- fin_bs ----
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
print(f"FIN rows={len(fin)} cols={list(fin.columns)} codes={fin.code.nunique()}")
for col in ('pubDate','statDate'):
    s=pd.to_datetime(fin[col],errors='coerce')
    print(f"FIN {col} min={s.min()} max={s.max()} nan={int(s.isna().sum())}")
pub=pd.to_datetime(fin.pubDate,errors='coerce')
print("FIN pubDate_max_by_pub_year",{int(y):str(pub[pub.dt.year==y].max().date()) for y in sorted(pub.dt.year.dropna().unique())})
print(f"FIN epsTTM nan={int(fin.epsTTM.isna().sum()) if 'epsTTM' in fin else 'no_col'}")
panel6=set(s[-6:] for s in syms); main6=set(s[-6:] for s in np.array(syms)[main])
fincodes=set(fin.code.astype(str).str[-6:])
print(f"FIN code_overlap panel={len(fincodes&panel6)}/{len(fincodes)} main_panel_codes_in_fin={len(main6&fincodes)}/{len(main6)}")
never=np.where(cnt==0)[0]
print(f"NEVER n={len(never)} examples={[syms[i] for i in never[:20]]} everST={int(ever[never].sum())} finiteC_cells={int(np.isfinite(C[:,never]).sum())} close_bs_finite_cells={int(np.isfinite(cbs[:,never]).sum())} amt_finite_cells={int(np.isfinite(amt[:,never]).sum())}")
print(f"DATES gap2_list={[(days[i],days[i+1]) for i in range(T-1) if gaps[i]==2]} gap4_n={int((gaps==4).sum())}")
ratio=np.where(finC&np.isfinite(cbs)&(C>0),cbs/C,np.nan)
print(f"BS ratio close_bs/C quantiles p5={np.nanpercentile(ratio,5):.4f} med={np.nanmedian(ratio):.4f} p95={np.nanpercentile(ratio,95):.4f} (systematic level diff = different adjustment basis, direction only)")
print("formal_pass=0 (data-gap audit only; no strategy tested, no optimum, gaps listed for credibility bounds)")
