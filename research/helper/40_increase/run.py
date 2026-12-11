#!/usr/bin/env python3
"""HELPER_TODO #40 增持专项: 大股东 vs 高管(标题口径)、金额分档(字段审计)、增持后未涨.
主体口径(仅标题,互斥): major=控股股东/实际控制人/大股东/持股5%以上股东/一致行动人;
 exec=董事/监事/高级管理人员/高管/董事长/总经理/董监高; both=两者皆有; other=标题未明示
 (多为泛称股东). 标题未明示者不推断真实主体.
金额: 04公告表无金额/股数/市值字段,标题亦无万元/亿元 -> 金额分档 n=0 未核实,不编.
主样本 stage=plan, t0=signal_date(披露后首个可交易日,T+1可执行)开盘买
 (开盘涨>=9.5%买不进), t0+20/t0+60收盘卖, 成本0.25/0.5/1%往返.
未涨(无前视序贯): plan事件观察 t0开盘->t0+5收盘收益<=0 为未涨, t0+6开盘买
 (涨>=9.5%买不进), 持20日(t0+26收盘)/60日(t0+66); 对照>0组;
 邻域: 观察20日<=0后t0+21买持20、观察5日<=-3%后买持20.
对照: 主板等权同期 + 同日(入场日)随机安慰剂; 逐周t; 单票非重叠篮子30种子.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 research/helper/40_increase/run.py
 (需本地04公告分片与v2面板, ANN_DIR/CACHE/BS可覆盖)
"""
import glob, json, os, re
import numpy as np, pandas as pd
ANN=os.environ.get("ANN_DIR","/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE=os.environ.get("CACHE","/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS=os.environ.get("BS","/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
OUT=os.path.dirname(os.path.abspath(__file__)); HOLDS=[20,60]; COSTS=[0.0025,0.005,0.01]
MAJOR=["控股股东","实际控制人","大股东","持股5%以上股东","一致行动人"]
EXEC=["董事","监事","高级管理人员","高管","董事长","总经理","董监高"]
def subject(title):
    t=str(title); m=any(k in t for k in MAJOR); x=any(k in t for k in EXEC)
    return "both" if m and x else "major_only" if m else "exec_only" if x else "other_unknown"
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
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} bench_ew_gross_20210104_20261130={bench_cum:.4f}")
cl=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],ignore_index=True)
print(f"ANN rows={len(cl)} cols={list(cl.columns)}")
bb=cl[cl.category=="increase"].copy(); bb["code6"]=bb.code.astype(str).str.zfill(6); bb["subject"]=bb.title.map(subject)
print(f"FUNNEL increase_rows={len(bb)} stage={bb.stage.value_counts().to_dict()} bucket={bb.bucket.value_counts().to_dict()} subject_title={bb.subject.value_counts().to_dict()}")
print(f"SUBJECT_PLAN {bb[bb.stage=='plan'].subject.value_counts().to_dict()}")
for kw in MAJOR+EXEC+["自愿","法律意见","问询"]:
    print(f"TITLE_KW {kw}={int(bb.title.str.contains(kw,na=False).sum())}")
keys=["amount","money","price","share","mkt","value","金额","股数","市值"]
found=[c for c in cl.columns if any(k in c.lower() for k in keys)]
amt_title={k:int(bb.title.str.contains(k,na=False).sum()) for k in ["万元","亿元","万股","不低于","不超过"]}
print(f"FIELD_AUDIT amount_columns={found} title_amount_kw={amt_title} title_with_yuan={int(bb.title.str.contains('元',na=False).sum())}")
print("CORE_BINS amount_bins n=0 UNVERIFIED (no amount/share/mktcap field, title has no 万元/亿元)")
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
e=bb.sort_values(["signal_date","code6"]).drop_duplicates(["code6","signal_date","stage"],keep="first")
print(f"FUNNEL dedup_code_date_stage={len(e)} subject={e.subject.value_counts().to_dict()}")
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
    rec=dict(code=r.code6,signal_date=sd,year=int(sd[:4]),stage=str(r.stage),subject=str(r.subject),bucket=str(r.bucket),
             t0=t,gap=gap,buyable=buyable,pre20=Cf[t-1,i]/Cf[t-21,i]-1,
             amt5=float(np.nanmean(amt[t-5:t,i])) if np.isfinite(amt[t-5:t,i]).any() else np.nan,title=str(r.title))
    for h in HOLDS:
        rec[f"ret{h}"]=C[t+h,i]/O[t,i]-1 if buyable and np.isfinite(C[t+h,i]) else np.nan
        rec[f"bench{h}"]=float(np.prod(1+mkt[t:t+h+1])-1)
        rec[f"exc{h}"]=rec[f"ret{h}"]-rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        pool=np.where(elig[t-1]&np.isfinite(O[t])&np.isfinite(C[t+h]))[0]
        j=pool[rng0.integers(len(pool))] if len(pool) else -1
        rec[f"plac{h}"]=C[t+h,j]/O[t,j]-1 if j>=0 else np.nan
    # 序贯未涨: 观察窗收益(不要求t0可买,仅观察价格), 入场日另查可买/ST/价
    rec["obs5"]=C[t+5,i]/O[t,i]-1 if np.isfinite(O[t,i]) and np.isfinite(C[t+5,i]) else np.nan
    rec["obs20"]=C[t+20,i]/O[t,i]-1 if np.isfinite(O[t,i]) and np.isfinite(C[t+20,i]) else np.nan
    for tag,en,ex in [("seq5_20",t+6,t+26),("seq5_60",t+6,t+66),("seq20_20",t+21,t+41)]:
        ok=(ex<T and np.isfinite(O[en,i]) and np.isfinite(C[ex,i]) and np.isfinite(C[en-1,i])
            and C[en-1,i]>=3 and not isST[en-1,i] and -0.095<O[en,i]/C[en-1,i]-1<0.095)
        rec[f"{tag}_ret"]=C[ex,i]/O[en,i]-1 if ok else np.nan
        rec[f"{tag}_bench"]=float(np.prod(1+mkt[en:ex+1])-1) if ex<T else np.nan
        rec[f"{tag}_exc"]=rec[f"{tag}_ret"]-rec[f"{tag}_bench"] if np.isfinite(rec[f"{tag}_ret"]) else np.nan
        if ex<T:
            pool=np.where(elig[en-1]&np.isfinite(O[en])&np.isfinite(C[ex]))[0]
            j=pool[rng0.integers(len(pool))] if len(pool) else -1
            rec[f"{tag}_plac"]=C[ex,j]/O[en,j]-1 if j>=0 else np.nan
        else: rec[f"{tag}_plac"]=np.nan
        rec[f"{tag}_entry"]=en
    recs.append(rec)
ev=pd.DataFrame(recs)
print(f"FUNNEL skips={json.dumps(skips)} events={len(ev)} by_stage={ev.stage.value_counts().to_dict()} by_subject={ev.subject.value_counts().to_dict()}")
ev["week"]=pd.to_datetime(ev.signal_date).dt.strftime("%G-W%V")
plan=ev[ev.stage=="plan"].copy()
print(f"PLAN n={len(plan)} weeks={plan.week.nunique()} buyable_share={plan.buyable.mean():.4f} gap_mean={plan.gap.mean():.6f} gap_median={plan.gap.median():.6f} subject={plan.subject.value_counts().to_dict()}")
print(f"PLAN pre20_mean={plan.pre20.mean():.6f} amt5_median={plan.amt5.median():.0f}")
for cap in [100000,500000,2000000]:
    print(f"CAPACITY cap_yuan={cap} share_amt5_le_1pct={float((cap<=0.01*plan.amt5).mean()):.4f}")
rows=[]
def summ(name,sub,ret="ret20",exc="exc20",plac="plac20",hold=20):
    v=sub[ret].dropna(); ex=sub[exc].dropna()
    nw,tt=wk_t(ex.to_numpy(),sub.loc[ex.index,"week"].to_numpy())
    _,tp=wk_t((sub[ret]-sub[plac]).to_numpy(),sub.week.to_numpy())
    row=dict(group=name,hold=hold,n=int(len(v)),weeks=int(nw),
        mean=round(float(v.mean()),6) if len(v) else None,median=round(float(v.median()),6) if len(v) else None,
        win=round(float((v>0).mean()),4) if len(v) else None,
        exc_mean=round(float(ex.mean()),6) if len(ex) else None,t_week_exc=round(tt,3),t_week_vs_placebo=round(tp,3),
        placebo_mean=round(float(sub[plac].mean()),6),breakeven=round(float(v.mean()),6) if len(v) else None)
    for c in COSTS: row[f"net{int(c*10000)}bp"]=round(float(v.mean()-c),6) if len(v) else None
    rows.append(row); print("SUMM",json.dumps(row,ensure_ascii=False)); return row
for h in HOLDS:
    summ("plan_ALL",plan,f"ret{h}",f"exc{h}",f"plac{h}",h)
    for s in ["major_only","exec_only","both","other_unknown"]:
        summ(f"plan_{s}",plan[plan.subject==s],f"ret{h}",f"exc{h}",f"plac{h}",h)
    for st in ["progress","done"]:
        summ(f"stage_{st}",ev[ev.stage==st],f"ret{h}",f"exc{h}",f"plac{h}",h)
for seg,m in [("2021-23",plan.year<=2023),("2024-26",plan.year>=2024)]:
    summ(f"plan_{seg}",plan[m]); summ(f"plan_major_{seg}",plan[m&(plan.subject=="major_only")]); summ(f"plan_exec_{seg}",plan[m&(plan.subject=="exec_only")])
for y in range(2021,2027): summ(f"plan_{y}",plan[plan.year==y])
# 未涨序贯组
seq_groups=[("notup5_le0",plan[plan.obs5<=0],"seq5_20",20),("up5_gt0",plan[plan.obs5>0],"seq5_20",20),
 ("notup5_le-3pct",plan[plan.obs5<=-0.03],"seq5_20",20),("notup5_le0_hold60",plan[plan.obs5<=0],"seq5_60",60),
 ("up5_gt0_hold60",plan[plan.obs5>0],"seq5_60",60),("notup20_le0",plan[plan.obs20<=0],"seq20_20",20),("up20_gt0",plan[plan.obs20>0],"seq20_20",20)]
for name,sub,tag,h in seq_groups: summ(name,sub,f"{tag}_ret",f"{tag}_exc",f"{tag}_plac",h)
for seg,m in [("2021-23",plan.year<=2023),("2024-26",plan.year>=2024)]:
    summ(f"notup5_{seg}",plan[m&(plan.obs5<=0)],"seq5_20_ret","seq5_20_exc","seq5_20_plac",20)
for y in [2024,2025,2026]:
    for nm,sub,exc in [("plan",plan,"exc20"),("major",plan[plan.subject=="major_only"],"exc20"),("exec",plan[plan.subject=="exec_only"],"exc20"),("notup5",plan[plan.obs5<=0],"seq5_20_exc")]:
        prior=sub[sub.year.between(y-3,y-1)]; cur=sub[sub.year==y]
        print(f"ROLLING {nm} test={y} prior3y_exc={prior[exc].mean():.6f} test_exc={cur[exc].mean():.6f} test_n={int(cur[exc].notna().sum())}")
def run_basket(name,sub,entry_col,ret_col,hold):
    by_day={}
    for _,r in sub[sub[ret_col].notna()].iterrows():
        en=int(r[entry_col]); by_day.setdefault(en,[]).append((en+hold,float(r[ret_col])))
    for c in COSTS:
        caps,dds,tks=zip(*[basket(by_day,c,s) for s in range(30)])
        print(f"BASKET {name} hold{hold} cost={c} term_p10={np.quantile(caps,.1):.4f} term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
run_basket("plan",plan,"t0","ret20",20); run_basket("plan",plan,"t0","ret60",60)
run_basket("plan_major",plan[plan.subject=="major_only"],"t0","ret20",20)
run_basket("plan_exec",plan[plan.subject=="exec_only"],"t0","ret20",20)
run_basket("notup5",plan[plan.obs5<=0],"seq5_20_entry","seq5_20_ret",20)
for nm,sub,exc in [("plan",plan,"exc20"),("major",plan[plan.subject=="major_only"],"exc20"),("exec",plan[plan.subject=="exec_only"],"exc20"),("notup5",plan[plan.obs5<=0],"seq5_20_exc")]:
    s=sub.copy(); s["month"]=s.signal_date.str[:7]
    ms=s.groupby("month")[exc].sum().sort_values(ascending=False); pos=ms[ms>0].sum()
    print(f"CONC {nm} exc_sum={s[exc].sum():.4f} top3months={list(ms.index[:3])} top3_share_of_pos={ms.iloc[:3].sum()/pos:.4f} mean_ex_top3months={s[~s.month.isin(ms.index[:3])][exc].mean():.6f} mean_all={s[exc].mean():.6f}")
print(f"TRIALS amount_bins=1 n=0 unverified; executed summary_cells={len(rows)} (plan/subject4/stage2 x holds2 + segments9 + years6 + seq7 + seq_segments2); costs3; basket_groups5x30seeds; placebo1_per_event; subject_title_rule_fixed_no_search")
plan.drop(columns=["t0"]).to_csv(f"{OUT}/events_plan.csv",index=False)
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv",index=False)
print("DONE")
