#!/usr/bin/env python3
"""HELPER_TODO #38 业绩预告超预期: 预告归母净利增速中值(INCREASE_JZ,东财结构化yjyg)
vs 上一季累计净利同比增速(fin_bs, pubDate<公告日且statDate<预告期,最新一期)差值分5档(五分位)。
入场: 公告日后首个交易日开盘(公告只有日期无时点,保守T+1可执行); 开盘涨幅>=9.5%买不进分开报;
持5/10/20日收盘卖(跌停/停牌顺延); PIT isST剔除,前收>=3; 成本0.25/0.5/1%往返。
口径未核实: fin_bs netProfit是否归母未核实; INCREASE_JZ为区间中值; 上一季为累计口径非单季。
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
(首次运行联网拉东财并缓存 forecast_cache.csv; 环境变量 CACHE/BS/FIN 可覆盖本地面板路径)
"""
import json, os, time, urllib.parse, urllib.request
import numpy as np, pandas as pd

OUT=os.path.dirname(os.path.abspath(__file__))
CACHE=os.environ.get("CACHE","/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS=os.environ.get("BS","/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
FIN=os.environ.get("FIN","/home/hatch/workspace/18w-work/data/fin_bs.parquet")
HOLDS=[5,10,20]; COSTS=[0.0025,0.005,0.01]; MAIN=("600","601","603","605","000","001","002","003")

# ---------- 拉取/缓存预告 ----------
fc=os.path.join(OUT,"forecast_cache.csv")
if os.path.exists(fc):
    fc_df=pd.read_csv(fc,dtype={"SECURITY_CODE":str}); print("FORECAST_CACHE",len(fc_df))
else:
    rows=[]; page=1
    while True:
        p=dict(sortColumns="NOTICE_DATE,SECURITY_CODE",sortTypes="1,1",pageSize=500,pageNumber=page,
          reportName="RPT_PUBLIC_OP_NEWPREDICT",
          columns="SECURITY_CODE,SECURITY_NAME_ABBR,NOTICE_DATE,REPORT_DATE,PREDICT_TYPE,ADD_AMP_LOWER,ADD_AMP_UPPER,INCREASE_JZ,PREYEAR_SAME_PERIOD,PREDICT_AMT_LOWER,PREDICT_AMT_UPPER,IS_LATEST",
          source="WEB",client="WEB",
          filter='(PREDICT_FINANCE_CODE="004")(NOTICE_DATE>=\'2021-01-01\')(NOTICE_DATE<=\'2026-11-30\')')
        u="https://datacenter-web.eastmoney.com/api/data/v1/get?"+urllib.parse.urlencode(p)
        req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=30) as r: d=json.load(r)
        if not d.get("success"): raise SystemExit(f"API_FAIL page={page} {d.get('message')}")
        rows+=d["result"]["data"]; pages=d["result"]["pages"]
        print("FETCH page",page,"/",pages,"rows",len(rows),flush=True)
        if page>=pages: break
        page+=1; time.sleep(0.3)
    fc_df=pd.DataFrame(rows); fc_df.to_csv(fc,index=False)
funnel={"api_rows_all_boards":int(len(fc_df))}
fc_df["code"]=fc_df.SECURITY_CODE.astype(str).str.zfill(6)
fc_df["notice"]=fc_df.NOTICE_DATE.str[:10]; fc_df["report"]=fc_df.REPORT_DATE.str[:10]
e=fc_df[fc_df.code.str[:3].isin(MAIN)].copy(); funnel["main_board"]=int(len(e))
e=e.drop_duplicates(["code","notice","report"],keep="first"); funnel["dedup_code_notice_report"]=int(len(e))
funnel["predict_type"]=e.PREDICT_TYPE.value_counts().to_dict()
e=e[pd.notna(e.INCREASE_JZ)]; funnel["has_increase_jz"]=int(len(e))
e=e[pd.to_numeric(e.PREYEAR_SAME_PERIOD,errors="coerce")>0]; funnel["preyear_base_pos"]=int(len(e))

# ---------- 上一季增速(fin_bs累计净利同比) ----------
fin=pd.read_parquet(FIN)
fin["code"]=fin.code.str[-6:]; fin["np"]=pd.to_numeric(fin.netProfit,errors="coerce")
fin=fin.dropna(subset=["np"]).drop_duplicates(["code","statDate"],keep="last")
npmap={(r.code,r.statDate):r.np for r in fin.itertuples()}
fin_by={}
for r in fin.sort_values("statDate").itertuples(): fin_by.setdefault(r.code,[]).append((r.statDate,r.pubDate))
def prior_growth(code,notice,report):
    cand=[s for s,p in fin_by.get(code,[]) if p<notice and s<report]
    if not cand: return None,None
    s=max(cand); base=npmap.get((code,f"{int(s[:4])-1}{s[4:]}")); cur=npmap.get((code,s))
    if base is None or base<=0 or cur is None: return None,s
    return (cur/base-1)*100,s
pg=[prior_growth(r.code,r.notice,r.report) for r in e.itertuples()]
e["prior_growth"]=[x[0] for x in pg]; e["prior_stat"]=[x[1] for x in pg]
e=e[pd.notna(e.prior_growth)].copy(); funnel["has_prior_growth"]=int(len(e))
e["surprise"]=e.INCREASE_JZ-e.prior_growth
# winsor仅用于分档边界报告? 不: 原始五分位
e["quintile"]=pd.qcut(e.surprise,5,labels=[1,2,3,4,5]).astype(int)
funnel["quintile_bounds"]=[round(float(x),2) for x in np.quantile(e.surprise,[0,.2,.4,.6,.8,1])]
funnel["quintile_n"]=e.quintile.value_counts().sort_index().to_dict()
print("FUNNEL",json.dumps(funnel,ensure_ascii=False))

# ---------- 面板与交易 ----------
d=np.load(CACHE); O,C,H,L=[d[k].astype(float) for k in "OCHL"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
b=np.load(BS); isST=b["isST"].astype(bool); amt=b["amt"].astype(float)
assert list(b["days"])==days and list(b["syms"])==syms
T,N=C.shape; di={x:i for i,x in enumerate(days)}; ci={s[-6:]:i for i,s in enumerate(syms)}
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
import bisect
trades=[]; skips={}
for r in e.itertuples():
    j=bisect.bisect_right(days,r.notice)  # 公告后首个交易日
    if j>=T or r.code not in ci: skips["no_entry_or_universe"]=skips.get("no_entry_or_universe",0)+1; continue
    t,i=j,ci[r.code]; prev,o=C[t-1,i],O[t,i]
    if not np.isfinite(prev) or prev<3: skips["prev_lt3_or_missing"]=skips.get("prev_lt3_or_missing",0)+1; continue
    if isST[t,i]: skips["st_pit"]=skips.get("st_pit",0)+1; continue
    if not np.isfinite(o) or o<=0: skips["no_open"]=skips.get("no_open",0)+1; continue
    gap=o/prev-1
    grp="unbuyable_limup_open" if gap>=0.095 else ("unbuyable_limdown_open" if gap<=-0.095 else "buyable")
    rec=dict(code=r.code,name=r.SECURITY_NAME_ABBR,notice=r.notice,report=r.report,predict_type=r.PREDICT_TYPE,
      forecast_growth=float(r.INCREASE_JZ),prior_growth=float(r.prior_growth),prior_stat=r.prior_stat,
      surprise=float(r.surprise),quintile=int(r.quintile),entry_date=days[t],entry_idx=t,stock_idx=i,
      gap=float(gap),group=grp,entry_amt=float(amt[t,i]) if np.isfinite(amt[t,i]) else np.nan)
    for h in HOLDS:
        ex=exit_idx(t,i,h); rec[f"exit{h}_idx"]=ex; rec[f"ret{h}"]=float(C[ex,i]/o-1) if ex is not None else np.nan
    trades.append(rec)
tr=pd.DataFrame(trades)
funnel["skips"]=skips; funnel["groups"]=tr.group.value_counts().to_dict()
funnel["buyable_by_quintile"]=tr[tr.group=="buyable"].quintile.value_counts().sort_index().to_dict()
print("FUNNEL2",json.dumps(funnel,ensure_ascii=False))
buy=tr[tr.group=="buyable"].copy()
buy["year"]=buy.entry_date.str[:4].astype(int); buy["week"]=pd.to_datetime(buy.entry_date).dt.strftime("%G-W%V"); buy["month"]=buy.entry_date.str[:7]
q5=buy[buy.quintile==5].copy()

def stats(s):
    s=pd.Series(s).dropna()
    if len(s)==0: return dict(n=0)
    return dict(n=int(len(s)),mean=round(float(s.mean()),4),median=round(float(s.median()),4),
      win=round(float((s>0).mean()),4),p10=round(float(s.quantile(.1)),4),p90=round(float(s.quantile(.9)),4))
def weekly_t(df,col):
    w=df.groupby("week")[col].mean()
    t=float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))) if len(w)>2 and w.std(ddof=1)>0 else np.nan
    return dict(weeks=int(len(w)),weekly_mean=round(float(w.mean()),4),t=round(t,3))

res={"funnel":funnel,"quintile_event":{},"q5":{},"yearly_q5":{},"segments_q5":{}}
for q in range(1,6):
    g=buy[buy.quintile==q]; res["quintile_event"][f"Q{q}"]={}
    for h in HOLDS:
        res["quintile_event"][f"Q{q}"][f"hold{h}"]=dict(net05=stats(g[f"ret{h}"]-0.005),weekly=weekly_t(g.assign(x=g[f"ret{h}"]-0.005),"x"),
          surprise_median=round(float(g.surprise.median()),2),forecast_median=round(float(g.forecast_growth.median()),2),prior_median=round(float(g.prior_growth.median()),2))
    print(f"QUINTILE Q{q}",json.dumps(res["quintile_event"][f"Q{q}"],ensure_ascii=False))
for h in HOLDS:
    col=f"ret{h}"
    res["q5"][f"hold{h}"]=dict(**{f"cost{c}":stats(q5[col]-c) for c in COSTS},gross=stats(q5[col]),
      breakeven_cost=round(float(q5[col].mean()),4),weekly_net05=weekly_t(q5.assign(x=q5[col]-0.005),"x"),
      unbuyable_q5_hypothetical_net05=stats(tr[(tr.group=="unbuyable_limup_open")&(tr.quintile==5)][col]-0.005))
    res["yearly_q5"][f"hold{h}"]={str(y):stats(g[col]-0.005) for y,g in q5.groupby("year")}
    res["segments_q5"][f"hold{h}"]={"2021-23":stats(q5[q5.year<=2023][col]-0.005),"2024-26":stats(q5[q5.year>=2024][col]-0.005)}
    print(f"Q5_HOLD{h}",json.dumps(res["q5"][f"hold{h}"],ensure_ascii=False))
    print(f"Q5_YEARLY{h}",json.dumps(res["yearly_q5"][f"hold{h}"],ensure_ascii=False))
    print(f"Q5_SEG{h}",json.dumps(res["segments_q5"][f"hold{h}"],ensure_ascii=False))
# Q5-Q1差逐周t(hold10)
for h in HOLDS:
    a=buy[buy.quintile==5].groupby("week")[f"ret{h}"].mean(); c=buy[buy.quintile==1].groupby("week")[f"ret{h}"].mean()
    diff=(a-c).dropna(); t=float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))) if len(diff)>2 else np.nan
    res.setdefault("q5_minus_q1_weekly",{})[f"hold{h}"]=dict(weeks=int(len(diff)),mean_diff=round(float(diff.mean()),4),t=round(t,3))
print("Q5_MINUS_Q1",json.dumps(res["q5_minus_q1_weekly"],ensure_ascii=False))

# ---------- 组合层 Q5 单票非重叠篮子 + 同日随机 ----------
def eligible(t):
    prev,o=C[t-1],O[t]; gap=o/prev-1
    return np.where(np.isfinite(prev)&(prev>=3)&(~isST[t])&np.isfinite(o)&(o>0)&(gap>-0.095)&(gap<0.095))[0]
def basket(by_day,cost,seed):
    rng=np.random.default_rng(seed); cap,free,eq,taken=1.0,-1,[1.0],[]
    for en in sorted(by_day):
        if en<=free: continue
        ex,r=by_day[en][int(rng.integers(0,len(by_day[en])))]
        cap*=1+r-cost; eq.append(cap); free=ex; taken.append((en,ex,r))
    eq=np.array(eq); dd=float((eq/np.maximum.accumulate(eq)-1).min())
    seg={nm:float(np.prod([1+r-cost for en,ex,r in taken if m(int(days[en][:4]))])) if taken else np.nan
         for nm,m in (("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024))}
    return cap,dd,len(taken),seg
port={}
for h in HOLDS:
    by_day={}
    for r in q5.dropna(subset=[f"ret{h}"]).itertuples(): by_day.setdefault(int(r.entry_idx),[]).append((int(getattr(r,f"exit{h}_idx")),float(getattr(r,f"ret{h}"))))
    ctrl_day={}
    for en in by_day:
        lst=[(exit_idx(en,int(i),h),float(C[exit_idx(en,int(i),h),i]/O[en,i]-1)) for i in eligible(en) if exit_idx(en,int(i),h) is not None]
        if lst: ctrl_day[en]=lst
    port[f"hold{h}"]={}
    for c in COSTS:
        runs=[basket(by_day,c,s) for s in range(30)]; terms=np.array([r[0] for r in runs])
        port[f"hold{h}"][f"cost{c}"]=dict(terminal_median=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
          p90=round(float(np.percentile(terms,90)),4),maxdd_median=round(float(np.median([r[1] for r in runs])),4),
          n_trades_median=int(np.median([r[2] for r in runs])),seg_median={k:round(float(np.median([r[3][k] for r in runs])),4) for k in ("2021-23","2024-26")})
    cruns=[basket(ctrl_day,0.005,1000+s) for s in range(30)]
    port[f"hold{h}"]["random_control_cost0.005"]=dict(terminal_median=round(float(np.median([r[0] for r in cruns])),4),
      p10=round(float(np.percentile([r[0] for r in cruns],10)),4),p90=round(float(np.percentile([r[0] for r in cruns],90)),4))
    print(f"PORT_Q5_HOLD{h}",json.dumps(port[f"hold{h}"],ensure_ascii=False))
res["portfolio_q5"]=port
ew=[]
for t in range(1,T):
    if not ("2021-01-04"<=days[t]<="2026-11-30"): continue
    ok=(~isST[t])&np.isfinite(C[t-1])&(C[t-1]>=3)&np.isfinite(C[t]); ew.append(float(np.mean(C[t,ok]/C[t-1,ok]-1)))
res["mainboard_ew_terminal_gross"]=round(float(np.prod(1+np.array(ew))),4)
print("EW_TERMINAL",res["mainboard_ew_terminal_gross"],"days",len(ew))
# Q5 vs 同日随机逐周差
rng=np.random.default_rng(20261211); elig_cache={}
ctrl={h:np.full((20,len(q5)),np.nan) for h in HOLDS}
for j,r in enumerate(q5.itertuples()):
    en=int(r.entry_idx)
    if en not in elig_cache: elig_cache[en]=eligible(en)
    pool=elig_cache[en]
    for rep in range(20):
        i=int(pool[rng.integers(0,len(pool))])
        for h in HOLDS:
            ex=exit_idx(en,i,h)
            if ex is not None: ctrl[h][rep,j]=C[ex,i]/O[en,i]-1
res["q5_vs_random_weekly"]={}
for h in HOLDS:
    diff=pd.Series(q5[f"ret{h}"].values-np.nanmean(ctrl[h],axis=0),index=q5.week.values).groupby(level=0).mean().dropna()
    t=float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))) if len(diff)>2 else np.nan
    res["q5_vs_random_weekly"][f"hold{h}"]=dict(weeks=int(len(diff)),mean_diff=round(float(diff.mean()),4),t=round(t,3))
print("Q5_VS_RANDOM",json.dumps(res["q5_vs_random_weekly"],ensure_ascii=False))
# 滚动样本外: 前3年定Q5阈值(80分位), 测下一年
roll={}
for y in (2024,2025,2026):
    train=buy[buy.year<y]; thr=float(np.quantile(train.surprise,0.8)); test=buy[(buy.year==y)&(buy.surprise>=thr)]
    roll[str(y)]=dict(threshold_pp=round(thr,2),hold10_net05=stats(test.ret10-0.005),hold5_net05=stats(test.ret5-0.005))
res["rolling_oos"]=roll; print("ROLLING_OOS",json.dumps(roll,ensure_ascii=False))
# 集中度 Q5 hold10
m=q5.groupby("month").apply(lambda g:(g.ret10-0.005).sum()).sort_values(ascending=False)
pos=m[m>0].sum(); res["concentration_q5_hold10"]=dict(top3_months=m.head(3).index.tolist(),
  top3_share_of_positive=round(float(m.head(3).sum()/pos),4) if pos>0 else None,
  mean_ex_top3_months=round(float((q5[~q5.month.isin(m.head(3).index)].ret10-0.005).mean()),4),
  entry_amt_median=float(q5.entry_amt.median()))
print("CONCENTRATION",json.dumps(res["concentration_q5_hold10"],ensure_ascii=False))
res["trials"]="5档x3持有事件格 + Q5 3持有x3成本组合 + Q5-Q1 3 + 随机对照3 + 滚动3年 = 33组(五分位阈值全样本定,滚动版另报)"
print("TRIALS",res["trials"])
tr.to_csv(os.path.join(OUT,"trades.csv"),index=False)
json.dump(res,open(os.path.join(OUT,"results.json"),"w"),ensure_ascii=False,indent=1)
print("DONE trades",len(tr),"buyable",len(buy),"q5",len(q5))
