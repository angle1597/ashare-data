#!/usr/bin/env python3
"""HELPER_TODO #41 股权激励草案公告: 行权价相对现价/业绩考核目标分档, 测20/60/120日.
核心变量审计: helper-04 原始公告表(2,235,859行)字段仅 art_code/code/name/title/
type_name/type_code/notice_date/display_time/ei_time/source, 无行权价/授予价、
无业绩考核目标、无激励股数/占比; 标题亦不含价格. akshare 本地版仅有巨潮公告分类
category_gqjl_szsh, 无结构化行权价接口(已查). 故两核心分档 n=0, 标未核实, 不以代理冒充.
可执行基线: 原始公告中 type_name 含'股权激励计划' 且标题含'草案' 的公告,
同股同signal_date去重(草案+摘要同日只计1次), t0=披露后首个可交易日
(盘前披露当日, 盘中/盘后次一交易日, 同04 classify口径)开盘买
(开盘涨>=9.5%买不进, T+1可执行), t0+20/60/120收盘卖, 成本0.25/0.5/1%.
观察性分档(非行权价/考核替代): 工具类型(限制性股票/股票期权/其他)、
修订稿vs首版、事前20日收益五分位、入场前5日均成交额五分位.
对照: 主板等权同期 + 同日随机安慰剂; 逐周t; 单票非重叠篮子30种子.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 research/helper/41_incentive/run.py
  (需本地04原始公告分片与v2面板, ANN_DIR/CACHE/BS可覆盖)
"""
import glob, json, os, re
import numpy as np, pandas as pd

ANN=os.environ.get("ANN_DIR","/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE=os.environ.get("CACHE","/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS=os.environ.get("BS","/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
OUT=os.path.dirname(os.path.abspath(__file__))
HOLDS=[20,60,120]; COSTS=[0.0025,0.005,0.01]

d=np.load(CACHE); O,C=d["O"].astype(float),d["C"].astype(float)
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
b=np.load(BS); isST=b["isST"].astype(bool); amt=b["amt"].astype(float)
assert list(b["days"])==days and list(b["syms"])==syms
T,N=C.shape; di={x:i for i,x in enumerate(days)}; ci={s[-6:]:i for i,s in enumerate(syms)}
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
elig=np.isfinite(C)&np.vstack([np.zeros((1,N),bool),C[:-1]>=3])&~isST
mkt=np.where(elig.sum(1)>0,(R*elig).sum(1)/np.maximum(elig.sum(1),1),0.0)
bench_cum=float(np.prod(1+mkt[di["2021-01-04"]:di["2026-11-30"]+1]))
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} bench_ew_gross_20210104_20261130={bench_cum:.4f} amt_median_yuan={np.nanmedian(amt[amt>0]):.0f}")

raw=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))],ignore_index=True)
print(f"ANN_RAW rows={len(raw)} cols={list(raw.columns)} notice {raw.notice_date.min()}..{raw.notice_date.max()}")
t=raw.title.fillna(""); tn=raw.type_name.fillna("")
draft=raw[tn.str.contains("股权激励计划")&t.str.contains("草案")].copy()
esop=int(draft.title.str.contains("员工持股",na=False).sum())
draft=draft[~draft.title.str.contains("员工持股",na=False)].copy()
print(f"FUNNEL exclude_esop_titles={esop} (员工持股计划非股权激励, type_name同类目)")
print(f"FUNNEL draft_rows_type_and_title={len(draft)} type={draft.type_name.value_counts().head(6).to_dict()}")
keys=["price","exercise","target","考核","行权","授予价","业绩目标","amount","share"]
found=[c for c in raw.columns if any(k in c.lower() for k in keys)]
print(f"FIELD_AUDIT exercise_or_target_columns={found} draft_title_with_yuan_per_share={int(draft.title.str.contains('元/股',na=False).sum())} draft_title_with_digit={int(draft.title.str.contains(r'[0-9]',na=False).sum())}")
print("CORE_BINS exercise_price_vs_spot n=0 UNVERIFIED; performance_target_level n=0 UNVERIFIED")

def signal_date(row):
    ts=""
    for col in ("ei_time","display_time"):
        v=str(row.get(col) or "").strip().replace("T"," ")
        m=re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})",v)
        if m: ts=f"{m.group(1)} {m.group(2)}"; break
        m=re.match(r"(\d{4}-\d{2}-\d{2})",v)
        if m: ts=f"{m.group(1)} 15:00:00"; break
    if not ts:
        nd=str(row.get("notice_date") or "")[:10]
        ts=f"{nd} 15:00:00" if nd else ""
    if not ts: return None,"unknown"
    dd,tm=ts[:10],ts[11:19]
    bucket="pre" if tm<"09:15:00" else ("intra" if "09:30:00"<=tm<"15:00:00" else "post")
    if dd not in di: bucket="post"
    if bucket=="pre" and dd in di: return dd,bucket
    nxt=[x for x in days if x>dd]
    return (nxt[0] if nxt else None),bucket

draft[["signal_date","bucket"]]=draft.apply(lambda r: pd.Series(signal_date(r)),axis=1)
draft["code6"]=draft.code.astype(str).str.zfill(6)
draft["is_summary"]=draft.title.str.contains("摘要",na=False).astype(int)
draft=draft.sort_values(["signal_date","code6","is_summary"]).drop_duplicates(["code6","signal_date"],keep="first")
print(f"FUNNEL dedup_code_signaldate={len(draft)} bucket={draft.bucket.value_counts().to_dict()}")

def wk_t(vals,weeks):
    s=pd.DataFrame({"v":vals,"w":weeks}).dropna().groupby("w").v.mean()
    if len(s)<3 or s.std(ddof=1)==0: return len(s),float("nan")
    return len(s),float(s.mean()/(s.std(ddof=1)/np.sqrt(len(s))))

def basket(by_day,cost,seed):
    rng=np.random.default_rng(seed); cap,free,eq,taken=1.0,-1,[1.0],0
    for en in sorted(by_day):
        if en<=free: continue
        ex,ret=by_day[en][rng.integers(len(by_day[en]))]
        cap*=(1+ret-cost); free=ex; eq.append(cap); taken+=1
    eq=np.array(eq); dd=float((eq/np.maximum.accumulate(eq)-1).min())
    return cap,dd,taken

rng0=np.random.default_rng(0); recs=[]; skips={}
for _,r in draft.iterrows():
    sd=str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci:
        skips["not_in_calendar_or_universe"]=skips.get("not_in_calendar_or_universe",0)+1; continue
    tt,i=di[sd],ci[r.code6]
    if tt-21<0 or tt+20>=T:
        skips["incomplete_window20"]=skips.get("incomplete_window20",0)+1; continue
    prev=C[tt-1,i]
    if not np.isfinite(prev) or prev<3:
        skips["prev_lt3_or_missing"]=skips.get("prev_lt3_or_missing",0)+1; continue
    if isST[tt-1,i]:
        skips["st_pit_tminus1"]=skips.get("st_pit_tminus1",0)+1; continue
    gap=O[tt,i]/prev-1 if np.isfinite(O[tt,i]) else np.nan
    buyable=bool(np.isfinite(gap) and -0.095<gap<0.095)
    title=str(r.title)
    tool="restricted" if "限制性股票" in title else ("option" if "股票期权" in title else "other")
    rec=dict(code=r.code6,signal_date=sd,year=int(sd[:4]),bucket=str(r.bucket),tool=tool,
             revised=int("修订" in title),t0=tt,gap=gap,buyable=buyable,prev_close=prev,
             pre20=Cf[tt-1,i]/Cf[tt-21,i]-1,
             amt5=float(np.nanmean(amt[tt-5:tt,i])) if np.isfinite(amt[tt-5:tt,i]).any() else np.nan,
             title=title)
    for h in HOLDS:
        ok=buyable and tt+h<T and np.isfinite(C[tt+h,i])
        rec[f"ret{h}"]=C[tt+h,i]/O[tt,i]-1 if ok else np.nan
        rec[f"bench{h}"]=float(np.prod(1+mkt[tt:tt+h+1])-1) if tt+h<T else np.nan
        rec[f"exc{h}"]=rec[f"ret{h}"]-rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        if tt+h<T:
            pool=np.where(elig[tt-1]&np.isfinite(O[tt])&np.isfinite(C[tt+h]))[0]
            j=pool[rng0.integers(len(pool))] if len(pool) else -1
            rec[f"plac{h}"]=C[tt+h,j]/O[tt,j]-1 if j>=0 else np.nan
        else:
            rec[f"plac{h}"]=np.nan
    recs.append(rec)
ev=pd.DataFrame(recs)
print(f"FUNNEL skips={json.dumps(skips)} events={len(ev)} tool={ev.tool.value_counts().to_dict()} revised={int(ev.revised.sum())}")
ev["week"]=pd.to_datetime(ev.signal_date).dt.strftime("%G-W%V")
ev["pre20_q"]=pd.qcut(ev.pre20,5,labels=["Q1跌最深","Q2","Q3","Q4","Q5涨最多"])
ev["amt5_q"]=pd.qcut(ev.amt5,5,labels=["A1最小额","A2","A3","A4","A5最大额"])
print(f"ALL n={len(ev)} weeks={ev.week.nunique()} buyable_share={ev.buyable.mean():.4f} gap_mean={ev.gap.mean():.6f} gap_median={ev.gap.median():.6f}")
print(f"ALL pre20_mean={ev.pre20.mean():.6f} amt5_median={ev.amt5.median():.0f} years={ev.year.value_counts().sort_index().to_dict()}")
for cap in [100000,500000,2000000]:
    print(f"CAPACITY cap_yuan={cap} share_amt5_le_1pct={float((cap<=0.01*ev.amt5).mean()):.4f}")

rows=[]
def summ(name,sub):
    for h in HOLDS:
        v=sub[f"ret{h}"].dropna(); exc=sub[f"exc{h}"].dropna()
        nw,tt=wk_t(exc.to_numpy(),sub.loc[exc.index,"week"].to_numpy())
        diff=(sub[f"ret{h}"]-sub[f"plac{h}"])
        _,tp=wk_t(diff.to_numpy(),sub.week.to_numpy())
        row=dict(group=name,hold=h,n=int(len(v)),weeks=int(nw),
                 mean=round(float(v.mean()),6) if len(v) else None,
                 median=round(float(v.median()),6) if len(v) else None,
                 win=round(float((v>0).mean()),4) if len(v) else None,
                 exc_mean=round(float(exc.mean()),6) if len(exc) else None,
                 t_week_exc=round(tt,3),t_week_vs_placebo=round(tp,3),
                 placebo_mean=round(float(sub[f"plac{h}"].mean()),6) if sub[f"plac{h}"].notna().any() else None,
                 breakeven=round(float(v.mean()),6) if len(v) else None)
        for c in COSTS: row[f"net{int(c*10000)}bp"]=round(float(v.mean()-c),6) if len(v) else None
        rows.append(row); print("SUMM",json.dumps(row,ensure_ascii=False))

summ("ALL",ev)
for tool in ["restricted","option","other"]: summ(f"tool_{tool}",ev[ev.tool==tool])
summ("revised",ev[ev.revised==1]); summ("first_draft",ev[ev.revised==0])
for q,g in ev.groupby("pre20_q",observed=True): summ(f"pre20_{q}",g)
for q,g in ev.groupby("amt5_q",observed=True): summ(f"amt5_{q}",g)
for seg,m in [("2021-23",ev.year<=2023),("2024-26",ev.year>=2024)]: summ(f"ALL_{seg}",ev[m])
for y in range(2021,2027): summ(f"ALL_{y}",ev[ev.year==y])
for y in [2024,2025,2026]:
    prior=ev[ev.year.between(y-3,y-1)]; cur=ev[ev.year==y]
    print(f"ROLLING test={y} prior3y_exc20={prior.exc20.mean():.6f} test_exc20={cur.exc20.mean():.6f} test_n={int(cur.ret20.notna().sum())} prior3y_exc60={prior.exc60.mean():.6f} test_exc60={cur.exc60.mean():.6f} test_n60={int(cur.ret60.notna().sum())} prior3y_exc120={prior.exc120.mean():.6f} test_exc120={cur.exc120.mean():.6f} test_n120={int(cur.ret120.notna().sum())}")
for h in HOLDS:
    by_day={}
    sub=ev[ev[f"ret{h}"].notna()]
    for _,r in sub.iterrows(): by_day.setdefault(int(r.t0),[]).append((int(r.t0)+h,float(r[f"ret{h}"])))
    for c in COSTS:
        caps,dds,tks=zip(*[basket(by_day,c,s) for s in range(30)])
        print(f"BASKET ALL hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
ev["month"]=ev.signal_date.str[:7]
for h in HOLDS:
    ms=ev.groupby("month")[f"exc{h}"].sum().sort_values(ascending=False); pos=ms[ms>0].sum()
    print(f"CONC exc{h}_sum={ev[f'exc{h}'].sum():.4f} top3months={list(ms.index[:3])} top3_share_of_pos={ms.iloc[:3].sum()/pos:.4f} mean_ex_top3months={ev[~ev.month.isin(ms.index[:3])][f'exc{h}'].mean():.6f} mean_all={ev[f'exc{h}'].mean():.6f}")
print("TRIALS core_bins=2(exercise_vs_spot,target_level) both n=0 unverified; executed groups: ALL+3tool+2revised+5pre20+5amt5+2seg+6year=24 groups x holds3 =72 cells; costs3; basket_seeds30; placebo1_per_event; quintiles full-sample descriptive")
ev.drop(columns=["t0"]).to_csv(f"{OUT}/events_draft.csv",index=False)
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv",index=False)
print("DONE")
