#!/usr/bin/env python3
"""543 R2公告窄口近况复核: 零新参重跑103主格(ctrl_change+earn_up, 公告后第一个可买开盘,
一字涨停/停牌顺延<=10日, 持5/10/20, 三档成本/两段/逐年/周t/对照/回撤/滚动OOS)
+ 公告日期字段来源与未来函数逐项检查. 无新公告(止2026-11-30)/面板止2026-12-08则为同窗复核.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
"""
import glob, hashlib, json, os
import numpy as np, pandas as pd

ANN="/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CACHE="/home/hatch/workspace/18w-work/data/cache_full5_v2.npz"
BS="/home/hatch/workspace/18w-work/bs_aligned_v2.npz"
HOLDS=[5,10,20]; COSTS=[0.0025,0.005,0.01]
for p in (CACHE,BS):
    print("MANIFEST",p,"sha256",hashlib.sha256(open(p,'rb').read()).hexdigest(),"bytes",os.path.getsize(p))
d=np.load(CACHE); O,C,H,L=[d[k].astype(float) for k in "OCHL"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
b=np.load(BS); isST=b["isST"].astype(bool); amt=b["amt"].astype(float)
assert list(b["days"])==days and list(b["syms"])==syms
T,N=C.shape; di={x:i for i,x in enumerate(days)}; ci={s[-6:]:i for i,s in enumerate(syms)}
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
Rday=np.zeros((T,N)); Rday[1:]=Cf[1:]/Cf[:-1]-1; Rday[~np.isfinite(Rday)]=0

def exit_idx(en,i,h):
    ex=en+h
    for _ in range(60):
        if ex>=T: return None
        if np.isfinite(C[ex,i]) and Rday[ex,i]>-0.095: return ex
        ex+=1
    return None
def stats(s):
    s=pd.Series(s).dropna()
    if len(s)==0: return dict(n=0)
    return dict(n=int(len(s)),mean=round(float(s.mean()),4),median=round(float(s.median()),4),
                win=round(float((s>0).mean()),4),p10=round(float(s.quantile(.1)),4),p90=round(float(s.quantile(.9)),4))
def weekly_t(df,col):
    w=df.groupby("week")[col].mean()
    t=float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))) if len(w)>2 and w.std(ddof=1)>0 else np.nan
    return dict(weeks=int(len(w)),weekly_mean=round(float(w.mean()),4),t=round(t,3))

files=sorted(glob.glob(f"{ANN}/ann_classified_20??.parquet"))
cl=pd.concat([pd.read_parquet(f) for f in files],ignore_index=True)
print("ANN_FILES",[os.path.basename(f) for f in files])
print("ANN_ALL rows",len(cl),"announce",cl.announce_date.min(),cl.announce_date.max(),
      "disclose",cl.disclose_ts.min(),cl.disclose_ts.max(),"signal",cl.signal_date.min(),cl.signal_date.max())
sub=cl[cl.category.isin(["ctrl_change","earn_up"])].copy()
print("R2_ROWS",len(sub),sub.category.value_counts().to_dict(),
      "announce_max",sub.announce_date.max(),"disclose_max",sub.disclose_ts.max(),"signal_max",sub.signal_date.max())
print("DATA_GAP no ann rows after 2026-11-30 / panel after 2026-12-08 in local data; Dec2026 ann unverified, not fabricated")

# ---- 未来函数检查(字段层, R2子集) ----
sub["dd"]=(pd.to_datetime(sub.announce_date)-pd.to_datetime(sub.disclose_ts.str[:10])).dt.days
tm=sub.disclose_ts.str[11:19]
audit=dict(
 source=sub.source.value_counts().to_dict(),
 time_quality=sub.time_quality.value_counts().to_dict(),  # ei_time=EM披露时刻; 无date_only回退
 bucket={f"{k[0]}/{k[1]}":int(v) for k,v in sub.groupby(["category","bucket"]).size().items()},
 announce_minus_disclose_days={str(k):int(v) for k,v in sub.dd.value_counts().sort_index().items()},
 announce_gt_signal=int((sub.announce_date>sub.signal_date).sum()),
 announce_eq_signal=int((sub.announce_date==sub.signal_date).sum()),
 disclose_0915_0930=int(((tm>="09:15:00")&(tm<"09:30:00")).sum()),  # classify.py落入post(次日),保守
 pre_max_time=str(sub[sub.bucket=="pre"].disclose_ts.str[11:19].max()) if (sub.bucket=="pre").any() else None,
 pre_signal_eq_disclose_date=int(((sub.bucket=="pre")&(sub.signal_date==sub.disclose_ts.str[:10])).sum()),
 nonpre_signal_gt_disclose_date=int(((sub.bucket!="pre")&(sub.signal_date>sub.disclose_ts.str[:10])).sum()),
 nonpre_n=int((sub.bucket!="pre").sum()),
 signal_is_trading_day=int(sub.signal_date.isin(set(days)).sum()), sub_n=int(len(sub)),
)
print("LOOKAHEAD_AUDIT",json.dumps({str(k):v for k,v in audit.items()},ensure_ascii=False,default=str))

# ---- 103主格重建(零新参) ----
def build(cat):
    e0=cl[cl.category==cat].copy(); funnel={"rows":int(len(e0))}
    e=e0.copy(); e["code6"]=e.code.astype(str).str.zfill(6)
    e=e.sort_values("disclose_ts").drop_duplicates(["code6","signal_date"],keep="first")
    funnel["dedup_code_signaldate"]=int(len(e)); rows=[]; skips={}
    for _,r in e.iterrows():
        sd=str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci:
            skips["not_in_calendar_or_universe"]=skips.get("not_in_calendar_or_universe",0)+1; continue
        t0,i=di[sd],ci[r.code6]; reasons=[]; entry=None
        for k in range(11):
            t=t0+k
            if t>=T: reasons.append("beyond_data"); break
            prev,o=Cf[t-1,i],O[t,i]
            if not np.isfinite(o) or o<=0: reasons.append("no_open"); continue
            if not np.isfinite(prev) or prev<3:
                skips["prev_lt3"]=skips.get("prev_lt3",0)+1; entry="drop"; break
            if isST[t,i]:
                skips["st_pit"]=skips.get("st_pit",0)+1; entry="drop"; break
            gap=o/prev-1; ow=bool(np.isfinite(H[t,i]) and H[t,i]==L[t,i])
            if gap>=0.095 and ow: reasons.append("one_word_limup"); continue
            entry=(t,o,prev,gap,ow); break
        if entry is None:
            skips["no_buyable_10d"]=skips.get("no_buyable_10d",0)+1; continue
        if entry=="drop": continue
        t,o,prev,gap,ow=entry
        rec=dict(category=cat,code=r.code6,bucket=r.bucket,disclose_ts=str(r.disclose_ts),
                 announce_date=str(r.announce_date)[:10],signal_date=sd,entry_date=days[t],
                 entry_idx=t,stock_idx=i,defer_days=t-t0,defer_reasons="|".join(reasons),
                 gap=float(gap),one_word=ow,entry_amt=float(amt[t,i]) if np.isfinite(amt[t,i]) else np.nan)
        for h in HOLDS:
            ex=exit_idx(t,i,h); rec[f"exit{h}_idx"]=ex
            rec[f"ret{h}"]=float(C[ex,i]/o-1) if ex is not None else np.nan
        rows.append(rec)
    tr=pd.DataFrame(rows); before=len(tr)
    tr=tr.sort_values(["signal_date","disclose_ts"]).drop_duplicates(["code","entry_date"],keep="first").reset_index(drop=True)
    funnel.update(skips=skips,dedup_same_code_entrydate=int(before-len(tr)),entered=int(len(tr)),
                  defer_gt0=int((tr.defer_days>0).sum()))
    print("FUNNEL",cat,json.dumps(funnel,ensure_ascii=False))
    return tr
frames={}; 
for cat,tag in (("ctrl_change","ctrl"),("earn_up","earn")): frames[tag]=build(cat)
both=pd.concat([frames["ctrl"],frames["earn"]],ignore_index=True); frames["both"]=both
print("COMBINED",len(both),"entry",both.entry_date.min(),both.entry_date.max(),
      "entry_after_2026-11-30",int((both.entry_date>"2026-11-30").sum()))
# 入场时点 vs 披露时刻逐笔检查
viol_pre=int(((both.bucket=="pre")&(both.entry_date!=both.disclose_ts.str[:10])).sum())
viol_nonpre=int(((both.bucket!="pre")&(both.entry_date<=both.disclose_ts.str[:10])).sum())
print(f"ENTRY_VS_DISCLOSE pre_entry_ne_disclose_date={viol_pre} nonpre_entry_le_disclose_date={viol_nonpre} "
      f"entry_lt_signal={int((both.entry_date<both.signal_date).sum())} entry_lt_announce={int((both.entry_date<both.announce_date).sum())}")
# 一字判定用全日H/L: 开盘可观测替代口径(gap>=9.5%即顺延/剔除)敏感性计数
print("ONEWORD_ENTRY gap>=9.5%&H>L(计可买,全日信息才知非一字)",int(((both.gap>=0.095)&(~both.one_word)).sum()),
      "deferred_oneword_events",int(both.defer_reasons.str.contains("one_word_limup").sum()))

# 主板等权基准
ew_day=np.full(T,np.nan)
for t in range(1,T):
    ok=(~isST[t])&np.isfinite(C[t-1])&(C[t-1]>=3)&np.isfinite(C[t])
    ew_day[t]=float(np.mean(C[t,ok]/C[t-1,ok]-1))
ew=[ew_day[t] for t in range(1,T) if "2021-01-04"<=days[t]<="2026-11-30"]
print("EW_TERMINAL_GROSS",round(float(np.prod(1+np.array(ew))),4),"days",len(ew),"(103报1.3427)")

def eligible(t):
    prev,o=C[t-1],O[t]; gap=o/prev-1
    ow=np.isfinite(H[t])&(H[t]==L[t])&(gap>=0.095)
    return np.where(np.isfinite(prev)&(prev>=3)&(~isST[t])&np.isfinite(o)&(o>0)&(~ow))[0]
def basket(by_day,cost,seed):
    rng=np.random.default_rng(seed); cap,free,eq,taken=1.0,-1,[1.0],[]
    for en in sorted(by_day):
        if en<=free: continue
        ex,r=by_day[en][int(rng.integers(0,len(by_day[en])))]
        cap*=1+r-cost; eq.append(cap); free=ex; taken.append((en,r))
    eq=np.array(eq); dd=float((eq/np.maximum.accumulate(eq)-1).min())
    seg={nm:float(np.prod([1+r-cost for en,r in taken if m(int(days[en][:4]))])) if taken else np.nan
         for nm,m in (("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024))}
    return cap,dd,len(taken),seg
def basket_summary(buy,h):
    by_day={}
    for _,r in buy.dropna(subset=[f"ret{h}"]).iterrows():
        by_day.setdefault(int(r.entry_idx),[]).append((int(r[f"exit{h}_idx"]),float(r[f"ret{h}"])))
    ctrl_day={}
    for en in by_day:
        lst=[(exit_idx(en,int(i),h),float(C[exit_idx(en,int(i),h),i]/O[en,i]-1))
             for i in eligible(en) if exit_idx(en,int(i),h) is not None]
        if lst: ctrl_day[en]=lst
    out={}
    for c in COSTS:
        runs=[basket(by_day,c,s) for s in range(30)]; terms=np.array([r[0] for r in runs])
        out[f"cost{c}"]=dict(term_med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
            p90=round(float(np.percentile(terms,90)),4),mdd_med=round(float(np.median([r[1] for r in runs])),4),
            ntr_med=int(np.median([r[2] for r in runs])),
            seg_med={k:round(float(np.median([r[3][k] for r in runs])),4) for k in ("2021-23","2024-26")})
    cr=[basket(ctrl_day,0.005,1000+s) for s in range(30)]
    out["random_basket_05"]=dict(term_med=round(float(np.median([r[0] for r in cr])),4),
        p10=round(float(np.percentile([r[0] for r in cr],10)),4),p90=round(float(np.percentile([r[0] for r in cr],90)),4))
    return out
def ctrl_weekly(buy):
    rng=np.random.default_rng(20261211); cache={}
    cr={h:np.full((20,len(buy)),np.nan) for h in HOLDS}
    for j,r in enumerate(buy.itertuples()):
        en=int(r.entry_idx)
        if en not in cache: cache[en]=eligible(en)
        pool=cache[en]
        for rep in range(20):
            i=int(pool[rng.integers(0,len(pool))])
            for h in HOLDS:
                ex=exit_idx(en,i,h)
                if ex is not None: cr[h][rep,j]=C[ex,i]/O[en,i]-1
    return {f"hold{h}":dict(diff_mean=round(float(np.nanmean(buy[f"ret{h}"].values-np.nanmean(cr[h],axis=0))),4),
            **weekly_t(buy.assign(diff=buy[f"ret{h}"].values-np.nanmean(cr[h],axis=0)),"diff")) for h in HOLDS}

OLD={"both":dict(n=5227,hold5_net05=-0.0116,weekly_t=-5.42,basket05=0.0103),
     "ctrl":dict(n=2595,hold5_net05=-0.0135,weekly_t=-5.79,basket05=0.0157),
     "earn":dict(n=2632,hold5_net05=-0.0097,weekly_t=-2.312,basket05=0.4855)}
for tag in ("ctrl","earn","both"):
    buy=frames[tag].copy()
    buy["year"]=buy.entry_date.str[:4].astype(int)
    buy["week"]=pd.to_datetime(buy.entry_date).dt.strftime("%G-W%V"); frames[tag]=buy
    print(f"== {tag} n={len(buy)} entry {buy.entry_date.min()}..{buy.entry_date.max()} weeks={buy.week.nunique()}")
    for h in HOLDS:
        print(f"EVENT {tag} hold{h}",json.dumps({f"cost{c}":stats(buy[f'ret{h}']-c) for c in COSTS},ensure_ascii=False),
              "weekly05",json.dumps(weekly_t(buy.assign(x=buy[f'ret{h}']-0.005),"x")))
        print(f"SEG {tag} hold{h} 21-23",json.dumps(stats(buy[buy.year<=2023][f'ret{h}']-0.005)),
              "24-26",json.dumps(stats(buy[buy.year>=2024][f'ret{h}']-0.005)))
        print(f"YEARLY {tag} hold{h}",json.dumps({str(y):stats(g[f'ret{h}']-0.005) for y,g in buy.groupby('year')}))
    for h in HOLDS:
        print(f"PORT {tag} hold{h}",json.dumps(basket_summary(buy,h)))
    print(f"CTRL {tag}",json.dumps(ctrl_weekly(buy)))
    oos={}
    for y in (2024,2025,2026):
        tr_=buy[(buy.year>=y-3)&(buy.year<y)]; te=buy[buy.year==y]
        means={h:float((tr_[f"ret{h}"]-0.005).mean()) for h in HOLDS}; best=max(means,key=means.get)
        oos[y]=dict(chosen=best,test=stats(te[f"ret{best}"]-0.005))
    print(f"ROLLING_OOS {tag}",json.dumps(oos))
    m5=round(float((buy.ret5-0.005).mean()),4); wt=weekly_t(buy.assign(x=buy.ret5-0.005),"x")["t"]
    print(f"VS103 {tag} n {len(buy)} vs {OLD[tag]['n']} hold5net05 {m5} vs {OLD[tag]['hold5_net05']} weekly_t {wt} vs {OLD[tag]['weekly_t']}")
print("TRIALS zero new params: 2cat+combined x3holds x3costs=27 cells, same as 103; no threshold scan")
print("NOTE ann止2026-11-30/面板止2026-12-08,12月公告本地缺失未核实;同窗复核非新样本外;预增标题子集/幅度未核实;非一字涨停开盘成交假设未核实")
