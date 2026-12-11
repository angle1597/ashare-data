#!/usr/bin/env python3
"""HELPER_TODO #39 回购专项.
核心变量审计: 04公告表字段仅 code/name/日期/bucket/category/stage/title/type/art_code,
无回购金额上下限、无回购价上限、无总股本/市值 -> 金额占市值、价上限溢价两分档
在本地数据上不可构造(n=0),标未核实,不以代理冒充.
可执行部分: stage=plan(方案/预案)事件, t0=signal_date(披露后首个可交易日,
T+1可执行)开盘买(开盘涨>=9.5%买不进), t0+20/t0+60收盘卖, 成本0.25/0.5/1%.
观察性分档(非金额/溢价替代,仅刻画事件强度与环境): 事前20日收益五分位、
入场前5日均成交额五分位、250日内首次/重复回购、stage四类.
对照: 主板等权同期收益 + 同日随机安慰剂; 逐周t; 单票非重叠篮子30种子.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 research/helper/39_buyback/run.py
  (需本地04公告分片与v2面板, ANN_DIR/CACHE/BS可覆盖)
"""
import glob, json, os
import numpy as np, pandas as pd

ANN=os.environ.get("ANN_DIR","/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE=os.environ.get("CACHE","/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS=os.environ.get("BS","/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
OUT=os.path.dirname(os.path.abspath(__file__))
HOLDS=[20,60]; COSTS=[0.0025,0.005,0.01]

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

cl=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],ignore_index=True)
print(f"ANN rows={len(cl)} cols={list(cl.columns)}")
bb=cl[cl.category=="buyback"].copy(); bb["code6"]=bb.code.astype(str).str.zfill(6)
print(f"FUNNEL buyback_rows={len(bb)} stage={bb.stage.value_counts().to_dict()} bucket={bb.bucket.value_counts().to_dict()}")
# 核心字段审计: 任何金额/价格/股本类列名
keys=["amount","money","price","cap","share","mkt","value","金额","价格","上限","股本","市值"]
found=[c for c in cl.columns if any(k in c.lower() for k in keys)]
print(f"FIELD_AUDIT amount_or_cap_or_mktcap_columns={found} title_with_digit={int(bb.title.str.contains(r'[0-9]',na=False).sum())} (digit多为代码/年份,非金额)")
print("CORE_BINS amount_over_mktcap n=0 UNVERIFIED; cap_price_premium n=0 UNVERIFIED")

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

# 事件构建: 全stage留档, 主样本plan; 同股同日同stage去重
rng0=np.random.default_rng(0); recs=[]; skips={}
e=bb.sort_values(["signal_date","code6"]).drop_duplicates(["code6","signal_date","stage"],keep="first")
print(f"FUNNEL dedup_code_date_stage={len(e)}")
# 重复回购标记: 同股此前250交易日内有plan事件
plan_days={}
for _,r in e[e.stage=="plan"].iterrows():
    sd=str(r.signal_date)[:10]
    if sd in di: plan_days.setdefault(r.code6,[]).append(di[sd])
for _,r in e.iterrows():
    sd=str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci:
        skips["not_in_calendar_or_universe"]=skips.get("not_in_calendar_or_universe",0)+1; continue
    t,i=di[sd],ci[r.code6]
    if t-21<0 or t+60>=T:
        skips["incomplete_window"]=skips.get("incomplete_window",0)+1; continue
    prev=C[t-1,i]
    if not np.isfinite(prev) or prev<3:
        skips["prev_lt3_or_missing"]=skips.get("prev_lt3_or_missing",0)+1; continue
    if isST[t-1,i]:
        skips["st_pit_tminus1"]=skips.get("st_pit_tminus1",0)+1; continue
    gap=O[t,i]/prev-1 if np.isfinite(O[t,i]) else np.nan
    buyable=bool(np.isfinite(gap) and -0.095<gap<0.095)
    rec=dict(code=r.code6,signal_date=sd,year=int(sd[:4]),stage=str(r.stage),bucket=str(r.bucket),
             t0=t,gap=gap,buyable=buyable,prev_close=prev,
             pre20=Cf[t-1,i]/Cf[t-21,i]-1, pre60=Cf[t-1,i]/Cf[t-61,i]-1 if t>=61 else np.nan,
             amt5=float(np.nanmean(amt[t-5:t,i])) if np.isfinite(amt[t-5:t,i]).any() else np.nan,
             repeat250=int(any(0<t-x<=250 for x in plan_days.get(r.code6,[]))) if r.stage=="plan" else np.nan)
    for h in HOLDS:
        rec[f"ret{h}"]=C[t+h,i]/O[t,i]-1 if buyable and np.isfinite(C[t+h,i]) else np.nan
        rec[f"bench{h}"]=float(np.prod(1+mkt[t:t+h+1])-1)  # t0..t0+h 等权(近似同期)
        rec[f"exc{h}"]=rec[f"ret{h}"]-rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        # 同日随机安慰剂(合格池抽1只,同持有)
        pool=np.where(elig[t-1]&np.isfinite(O[t])&np.isfinite(C[t+h]))[0]
        j=pool[rng0.integers(len(pool))] if len(pool) else -1
        rec[f"plac{h}"]=C[t+h,j]/O[t,j]-1 if j>=0 else np.nan
    recs.append(rec)
ev=pd.DataFrame(recs)
print(f"FUNNEL skips={json.dumps(skips)} events={len(ev)} by_stage={ev.stage.value_counts().to_dict()}")
ev["week"]=pd.to_datetime(ev.signal_date).dt.strftime("%G-W%V")
plan=ev[ev.stage=="plan"].copy()
# 五分位(全样本分位,描述性;非事前定参,滚动段另报)
plan["pre20_q"]=pd.qcut(plan.pre20,5,labels=["Q1跌最深","Q2","Q3","Q4","Q5涨最多"])
plan["amt5_q"]=pd.qcut(plan.amt5,5,labels=["A1最小额","A2","A3","A4","A5最大额"])
print(f"PLAN n={len(plan)} weeks={plan.week.nunique()} buyable_share={plan.buyable.mean():.4f} gap_mean={plan.gap.mean():.6f} gap_median={plan.gap.median():.6f}")
print(f"PLAN pre20_mean={plan.pre20.mean():.6f} amt5_median={plan.amt5.median():.0f} repeat250_share={plan.repeat250.mean():.4f}")
for cap in [100000,500000,2000000]:
    print(f"CAPACITY cap_yuan={cap} share_amt5_le_1pct={float((cap<=0.01*plan.amt5).mean()):.4f}")

rows=[]
def summ(name,sub):
    for h in HOLDS:
        v=sub[f"ret{h}"].dropna(); exc=sub[f"exc{h}"].dropna()
        wks=sub.loc[exc.index,"week"]
        nw,tt=wk_t(exc.to_numpy(),wks.to_numpy())
        diff=(sub[f"ret{h}"]-sub[f"plac{h}"])
        _,tp=wk_t(diff.to_numpy(),sub.week.to_numpy())
        row=dict(group=name,hold=h,n=int(len(v)),weeks=int(nw),
                 mean=round(float(v.mean()),6) if len(v) else None,
                 median=round(float(v.median()),6) if len(v) else None,
                 win=round(float((v>0).mean()),4) if len(v) else None,
                 exc_mean=round(float(exc.mean()),6) if len(exc) else None,
                 t_week_exc=round(tt,3),t_week_vs_placebo=round(tp,3),
                 placebo_mean=round(float(sub[f"plac{h}"].mean()),6),
                 breakeven=round(float(v.mean()),6) if len(v) else None)
        for c in COSTS: row[f"net{int(c*10000)}bp"]=round(float(v.mean()-c),6) if len(v) else None
        rows.append(row); print("SUMM",json.dumps(row,ensure_ascii=False))

summ("plan_ALL",plan)
for st in ["other","progress","done"]: summ(f"stage_{st}",ev[ev.stage==st])
for q,g in plan.groupby("pre20_q",observed=True): summ(f"pre20_{q}",g)
for q,g in plan.groupby("amt5_q",observed=True): summ(f"amt5_{q}",g)
summ("repeat250_first",plan[plan.repeat250==0]); summ("repeat250_repeat",plan[plan.repeat250==1])
for seg,m in [("2021-23",plan.year<=2023),("2024-26",plan.year>=2024)]:
    summ(f"plan_{seg}",plan[m])
for y in range(2021,2027): summ(f"plan_{y}",plan[plan.year==y])
# 滚动样本外: 固定规则无定参, 报2024/25/26逐年(前3年仅作对照均值)
for y in [2024,2025,2026]:
    prior=plan[plan.year.between(y-3,y-1)]; cur=plan[plan.year==y]
    print(f"ROLLING test={y} prior3y_exc20={prior.exc20.mean():.6f} test_exc20={cur.exc20.mean():.6f} test_n={int(cur.ret20.notna().sum())} prior3y_exc60={prior.exc60.mean():.6f} test_exc60={cur.exc60.mean():.6f} test_n60={int(cur.ret60.notna().sum())}")
# 篮子 plan 持20/60 三档成本
for h in HOLDS:
    by_day={}
    sub=plan[plan[f"ret{h}"].notna()]
    for _,r in sub.iterrows(): by_day.setdefault(int(r.t0),[]).append((int(r.t0)+h,float(r[f"ret{h}"])))
    for c in COSTS:
        caps,dds,tks=zip(*[basket(by_day,c,s) for s in range(30)])
        print(f"BASKET plan hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
# 集中度: exc20按月
plan["month"]=plan.signal_date.str[:7]
ms=plan.groupby("month").exc20.sum().sort_values(ascending=False); pos=ms[ms>0].sum()
print(f"CONC exc20_sum={plan.exc20.sum():.4f} top3months={list(ms.index[:3])} top3_share_of_pos={ms.iloc[:3].sum()/pos:.4f} mean_ex_top3months={plan[~plan.month.isin(ms.index[:3])].exc20.mean():.6f} mean_all={plan.exc20.mean():.6f}")
# 参数邻域: 入场顺延1日(t0+1开盘)敏感性
# (需原始面板重算,此处用gap近似不可得,故只报持有20 vs 60与成本档为邻域)
print("TRIALS core_bins=2(amount_mktcap,cap_premium) both n=0 unverified; executed groups: plan_ALL+3stage+5pre20+5amt5+2repeat+2seg+6year=24 groups x holds2 =48 cells; costs3; basket_seeds30; placebo1_per_event; quintiles full-sample descriptive")
plan.drop(columns=["t0"]).to_csv(f"{OUT}/events_plan.csv",index=False)
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv",index=False)
print("DONE")
