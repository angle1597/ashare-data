#!/usr/bin/env python3
"""HELPER_TODO #42 定增/限售解禁前后20日(反向信号候选).
数据源: 东财datacenter RPT_LIFT_STAGE(结构化, FREE_DATE/FREE_SHARES_TYPE/
 CURRENT_FREE_SHARES万股/TOTAL_RATIO占总股本/FREE_RATIO占解禁前流通股/
 LIFT_MARKET_CAP万元). 口径为源站字段, 未与公告逐条核对=未核实;
 源站B20/A20_ADJCHRATE不用, 全部用本地v2面板重算. 403/429立即停.
缓存 unlock_cache.csv 存在则不联网.
事件: t0=FREE_DATE当日(非交易日顺延至下一交易日, 解禁日历事前已知).
 描述: pre20=C[t0-1]/C[t0-21]-1, post20=C[t0+20]/C[t0-1]-1, 均减同期主板等权.
 可执行(T+1): 入场偏移 off in {-20,-1,0,+1,+5} 开盘买(涨>=9.5%买不进),
  持20日(entry+20收盘卖); off=+20持20作邻域. 反向候选=大解禁(TOTAL_RATIO>=5%)
  压力释放后 t0+1/t0+5 买; 回避价值=pre/post超额为负.
分组: 类型(定增/首发/股权激励/其他) x 规模(TOTAL_RATIO <1/1-5/5-10/>=10%).
宇宙: 主板v2面板, t0-1 PIT非ST, 前收>=3; 财报亏损无字段未做(未核实).
对照: 主板等权 + 同入场日随机安慰剂; 逐周t; 单票非重叠篮子30种子.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 research/helper/42_unlock/run.py
"""
import json, os, time, urllib.parse, urllib.request
import numpy as np, pandas as pd
OUT=os.path.dirname(os.path.abspath(__file__))
CACHE_P=os.environ.get("CACHE","/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS=os.environ.get("BS","/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
COSTS=[0.0025,0.005,0.01]; OFFS=[-20,-1,0,1,5,20]
def fetch():
    rows=[]
    for y in range(2021,2027):
        page=1
        while True:
            p={"reportName":"RPT_LIFT_STAGE","columns":"ALL","pageNumber":str(page),"pageSize":"5000",
               "sortColumns":"FREE_DATE","sortTypes":"1","source":"WEB","client":"WEB",
               "filter":f"(FREE_DATE>='{y}-01-01')(FREE_DATE<='{y}-12-31')"}
            url="https://datacenter-web.eastmoney.com/api/data/v1/get?"+urllib.parse.urlencode(p)
            req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"})
            try:
                with urllib.request.urlopen(req,timeout=30) as r: body=json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                print(f"STOP http={e.code} year={y} page={page}"); raise SystemExit(1)
            res=body.get("result") or {}; data=res.get("data") or []
            print(f"FETCH year={y} page={page} pages={res.get('pages')} rows={len(data)}")
            rows+=data
            if page>=int(res.get("pages") or 1): break
            page+=1; time.sleep(0.5)
        time.sleep(0.5)
    df=pd.DataFrame(rows); df.to_csv(f"{OUT}/unlock_cache.csv",index=False); return df
cache=f"{OUT}/unlock_cache.csv"
raw=pd.read_csv(cache,dtype={"SECURITY_CODE":str}) if os.path.exists(cache) else fetch()
print(f"RAW rows={len(raw)} cols={list(raw.columns)}")
raw["code6"]=raw.SECURITY_CODE.astype(str).str.zfill(6)
raw["free_date"]=raw.FREE_DATE.astype(str).str[:10]
MAIN=("600","601","603","605","000","001","002","003")
print(f"FUNNEL raw={len(raw)} mainboard_prefix={int(raw.code6.str.startswith(MAIN).sum())} date_range={raw.free_date.min()}..{raw.free_date.max()}")
print(f"TYPES_ALL {raw.FREE_SHARES_TYPE.value_counts().head(20).to_dict()}")
def typ(s):
    s=str(s)
    if "定向增发" in s or "非公开发行" in s or "定增" in s: return "dingzeng"
    if "首发" in s: return "ipo"
    if "股权激励" in s: return "incentive"
    return "other"
raw["type"]=raw.FREE_SHARES_TYPE.map(typ)
mb=raw[raw.code6.str.startswith(MAIN)].copy()
print(f"FUNNEL mainboard={len(mb)} type={mb.type.value_counts().to_dict()}")
print(f"SIZE total_ratio_quantiles={mb.TOTAL_RATIO.quantile([0,.25,.5,.75,.9,.99,1]).round(6).to_dict()} free_ratio_median={mb.FREE_RATIO.median():.6f} missing_total_ratio={int(mb.TOTAL_RATIO.isna().sum())}")
# dedup same code+date+type aggregate size
agg=mb.groupby(["code6","free_date","type"],as_index=False).agg(total_ratio=("TOTAL_RATIO","sum"),free_ratio=("FREE_RATIO","sum"),
    lift_cap_wan=("LIFT_MARKET_CAP","sum"),cur_free_wan=("CURRENT_FREE_SHARES","sum"),n_rows=("code6","size"),
    type_raw=("FREE_SHARES_TYPE","first"))
print(f"FUNNEL dedup_code_date_type={len(agg)} type={agg.type.value_counts().to_dict()}")
d=np.load(CACHE_P); O,C=d["O"].astype(float),d["C"].astype(float)
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
b=np.load(BS); isST=b["isST"].astype(bool); amt=b["amt"].astype(float)
assert list(b["days"])==days and list(b["syms"])==syms
T,N=C.shape; di={x:i for i,x in enumerate(days)}; ci={s[-6:]:i for i,s in enumerate(syms)}
day_arr=np.array(days)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
elig=np.isfinite(C)&np.vstack([np.zeros((1,N),bool),C[:-1]>=3])&~isST
mkt=np.where(elig.sum(1)>0,(R*elig).sum(1)/np.maximum(elig.sum(1),1),0.0)
bench_cum=float(np.prod(1+mkt[di["2021-01-04"]:di["2026-11-30"]+1]))
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} bench_ew_gross_20210104_20261130={bench_cum:.4f}")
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
    eq=np.array(eq); return cap,float((eq/np.maximum.accumulate(eq)-1).min()),taken
rng0=np.random.default_rng(0); recs=[]; skips={}
for _,r in agg.iterrows():
    t=int(np.searchsorted(day_arr,r.free_date))  # first trading day >= free_date
    if r.code6 not in ci or t>=T:
        skips["not_in_universe_or_calendar"]=skips.get("not_in_universe_or_calendar",0)+1; continue
    i=ci[r.code6]
    if t-21<0 or t+40>=T:
        skips["incomplete_window_t-21_t+40"]=skips.get("incomplete_window_t-21_t+40",0)+1; continue
    prev=C[t-1,i]
    if not np.isfinite(prev) or prev<3:
        skips["prev_lt3_or_missing"]=skips.get("prev_lt3_or_missing",0)+1; continue
    if isST[t-1,i]:
        skips["st_pit_tminus1"]=skips.get("st_pit_tminus1",0)+1; continue
    rec=dict(code=r.code6,free_date=r.free_date,t0_date=days[t],year=int(r.free_date[:4]),type=r.type,type_raw=r.type_raw,
             total_ratio=r.total_ratio,free_ratio=r.free_ratio,lift_cap_wan=r.lift_cap_wan,t0=t,
             amt5=float(np.nanmean(amt[t-5:t,i])) if np.isfinite(amt[t-5:t,i]).any() else np.nan)
    rec["pre20"]=Cf[t-1,i]/Cf[t-21,i]-1; rec["pre20_bench"]=float(np.prod(1+mkt[t-20:t])-1)
    rec["pre20_exc"]=rec["pre20"]-rec["pre20_bench"]
    rec["post20"]=Cf[t+20,i]/Cf[t-1,i]-1; rec["post20_bench"]=float(np.prod(1+mkt[t:t+21])-1)
    rec["post20_exc"]=rec["post20"]-rec["post20_bench"]
    rec["gap0"]=O[t,i]/prev-1 if np.isfinite(O[t,i]) else np.nan
    for off in OFFS:
        en,ex=t+off,t+off+20; tag=f"off{off:+d}"
        ok=(np.isfinite(O[en,i]) and np.isfinite(C[ex,i]) and np.isfinite(C[en-1,i]) and C[en-1,i]>=3
            and not isST[en-1,i] and -0.095<O[en,i]/C[en-1,i]-1<0.095)
        rec[f"{tag}_ret"]=C[ex,i]/O[en,i]-1 if ok else np.nan
        rec[f"{tag}_bench"]=float(np.prod(1+mkt[en:ex+1])-1)
        rec[f"{tag}_exc"]=rec[f"{tag}_ret"]-rec[f"{tag}_bench"] if np.isfinite(rec[f"{tag}_ret"]) else np.nan
        pool=np.where(elig[en-1]&np.isfinite(O[en])&np.isfinite(C[ex]))[0]
        j=pool[rng0.integers(len(pool))] if len(pool) else -1
        rec[f"{tag}_plac"]=C[ex,j]/O[en,j]-1 if j>=0 else np.nan
        rec[f"{tag}_entry"]=en
    recs.append(rec)
ev=pd.DataFrame(recs)
ev["week"]=pd.to_datetime(ev.t0_date).dt.strftime("%G-W%V")
def size_bin(x):
    return "lt1" if x<0.01 else "1_5" if x<0.05 else "5_10" if x<0.10 else "ge10"
ev["size"]=ev.total_ratio.map(size_bin)
print(f"FUNNEL skips={json.dumps(skips)} events={len(ev)} weeks={ev.week.nunique()} type={ev.type.value_counts().to_dict()} size={ev['size'].value_counts().to_dict()}")
print(f"EVENTS year={ev.year.value_counts().sort_index().to_dict()} gap0_mean={ev.gap0.mean():.6f} gap0_median={ev.gap0.median():.6f}")
for cap in [100000,500000,2000000]:
    print(f"CAPACITY cap_yuan={cap} share_amt5_le_1pct={float((cap<=0.01*ev.amt5).mean()):.4f}")
rows=[]
def summ(name,sub,ret,exc,plac=None):
    v=sub[ret].dropna(); ex=sub[exc].dropna()
    nw,tt=wk_t(ex.to_numpy(),sub.loc[ex.index,"week"].to_numpy())
    row=dict(group=name,n=int(len(v)),weeks=int(nw),mean=round(float(v.mean()),6) if len(v) else None,
        median=round(float(v.median()),6) if len(v) else None,win=round(float((v>0).mean()),4) if len(v) else None,
        exc_mean=round(float(ex.mean()),6) if len(ex) else None,t_week_exc=round(tt,3))
    if plac:
        _,tp=wk_t((sub[ret]-sub[plac]).to_numpy(),sub.week.to_numpy())
        row["placebo_mean"]=round(float(sub[plac].mean()),6); row["t_week_vs_placebo"]=round(tp,3)
        for c in COSTS: row[f"net{int(c*10000)}bp"]=round(float(v.mean()-c),6) if len(v) else None
    rows.append(row); print("SUMM",json.dumps(row,ensure_ascii=False)); return row
# descriptive pre/post
for nm,sub in [("ALL",ev)]+[(f"type_{t}",ev[ev.type==t]) for t in ["dingzeng","ipo","incentive","other"]]+[(f"size_{s}",ev[ev["size"]==s]) for s in ["lt1","1_5","5_10","ge10"]]+[("big_ge5",ev[ev.total_ratio>=0.05]),("dingzeng_big_ge5",ev[(ev.type=="dingzeng")&(ev.total_ratio>=0.05)])]:
    summ(f"{nm}_pre20",sub,"pre20","pre20_exc"); summ(f"{nm}_post20",sub,"post20","post20_exc")
# tradable entries
groups=[("ALL",ev),("dingzeng",ev[ev.type=="dingzeng"]),("ipo",ev[ev.type=="ipo"]),("incentive",ev[ev.type=="incentive"]),
        ("other",ev[ev.type=="other"]),("big_ge5",ev[ev.total_ratio>=0.05]),("small_lt1",ev[ev.total_ratio<0.01]),
        ("dingzeng_big_ge5",ev[(ev.type=="dingzeng")&(ev.total_ratio>=0.05)])]
for nm,sub in groups:
    for off in OFFS:
        tag=f"off{off:+d}"; summ(f"{nm}_{tag}_hold20",sub,f"{tag}_ret",f"{tag}_exc",f"{tag}_plac")
for nm,sub in [("ALL",ev),("big_ge5",ev[ev.total_ratio>=0.05]),("dingzeng",ev[ev.type=="dingzeng"]),("dingzeng_big_ge5",ev[(ev.type=="dingzeng")&(ev.total_ratio>=0.05)])]:
    for seg,m in [("2021-23",sub.year<=2023),("2024-26",sub.year>=2024)]:
        summ(f"{nm}_post20_{seg}",sub[m],"post20","post20_exc")
        summ(f"{nm}_off+1_{seg}",sub[m],"off+1_ret","off+1_exc","off+1_plac")
    for y in range(2021,2027):
        summ(f"{nm}_off+1_{y}",sub[sub.year==y],"off+1_ret","off+1_exc","off+1_plac")
    for y in [2024,2025,2026]:
        prior=sub[sub.year.between(y-3,y-1)]; cur=sub[sub.year==y]
        print(f"ROLLING {nm} off+1 test={y} prior3y_exc={prior['off+1_exc'].mean():.6f} test_exc={cur['off+1_exc'].mean():.6f} test_n={int(cur['off+1_exc'].notna().sum())}")
def run_basket(name,sub,off):
    tag=f"off{off:+d}"; by_day={}
    for _,r in sub[sub[f"{tag}_ret"].notna()].iterrows():
        en=int(r[f"{tag}_entry"]); by_day.setdefault(en,[]).append((en+20,float(r[f"{tag}_ret"])))
    for c in COSTS:
        caps,dds,tks=zip(*[basket(by_day,c,s) for s in range(30)])
        print(f"BASKET {name} {tag} hold20 cost={c} term_p10={np.quantile(caps,.1):.4f} term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
for nm,sub in [("ALL",ev),("big_ge5",ev[ev.total_ratio>=0.05]),("dingzeng",ev[ev.type=="dingzeng"]),("dingzeng_big_ge5",ev[(ev.type=="dingzeng")&(ev.total_ratio>=0.05)])]:
    for off in [0,1,5]: run_basket(nm,sub,off)
for nm,sub in [("ALL",ev),("big_ge5",ev[ev.total_ratio>=0.05]),("dingzeng_big_ge5",ev[(ev.type=="dingzeng")&(ev.total_ratio>=0.05)])]:
    s=sub.copy(); s["month"]=s.t0_date.str[:7]
    ms=s.groupby("month")["off+1_exc"].sum().sort_values(ascending=False); pos=ms[ms>0].sum()
    print(f"CONC {nm} off+1 exc_sum={s['off+1_exc'].sum():.4f} top3months={list(ms.index[:3])} top3_share_of_pos={ms.iloc[:3].sum()/pos:.4f} mean_ex_top3months={s[~s.month.isin(ms.index[:3])]['off+1_exc'].mean():.6f} mean_all={s['off+1_exc'].mean():.6f}")
print(f"TRIALS summary_cells={len(rows)} (desc11x2 + tradable8groupsx6offs + seg/year48); costs3; basket4groupsx3offsx30seeds; placebo1_per_event_off; type/size/entry_rules_fixed_no_search")
ev.drop(columns=["t0"]+[f"off{o:+d}_entry" for o in OFFS]).to_csv(f"{OUT}/events.csv",index=False)
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv",index=False)
print("DONE")
