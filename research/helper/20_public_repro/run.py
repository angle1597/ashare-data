#!/usr/bin/env python3
"""HELPER_TODO #20 复测3个公开回测(规则跑前按原文固定,不调参选优):
S1 东吴证券《求索动量因子(五)》2026-11-18 聪明动量(原文分钟级年化21.44%/IR2.35,
   PDF未获,经agents-quant 2026-11-19降级复现文转述)日线降级版:smart=20日隔夜累计-20日内累计,
   月末信号,Top100等权,T+1开盘成交(降级文年化16.01%,2025-01~2026-10,单边0.15%)。
S2 源达信息证券规模因子(经Tiger Brokers转载,原文日期未核实):剔ST/退市,TTM净利润>=1亿,
   PB<=3(本地无PB字段,主格缺此过滤=偏差;变体用PB代理),4/30与10/30调仓,总市值最小5只等权;
   原文2014-04-30~2026-08-25总收益708.50%/年化18.38%,不计交易成本。
S3 Ceta Research Small-Cap Value China(2026-03更新):市值1-40亿,PB 0-1.5,ROE>5%,D/E<2.5
   (本地无D/E,主格缺=偏差;PB用代理),每年7月调仓,PB最低30只等权,next-day close;
   原文2000-2025 CAGR12.62%,最大回撤-57.63%,Sharpe0.238。
口径:v2主板含退市,PIT真实ST剔除,信号日收盘>=3,入场开盘涨幅>=9.5%买不进(权重留现金),
T+1开盘买/下期调仓开盘卖,成本0.25/0.5/1%按换手权重扣(全换=一往返),等权组合净值。
PB代理=PE*年化ROE=(price/epsTTM)*(roeAvg*12/stat月数),近似未核实。
fin_bs列错位修正:gpMargin>10(非比率)时字段左移一位(银行等无毛利率行)。
复跑:PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
"""
import json, os
import numpy as np, pandas as pd
CACHE=os.environ.get("CACHE","/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS=os.environ.get("BS","/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
FIN=os.environ.get("FIN","/home/hatch/workspace/18w-work/data/fin_bs.parquet")
OUT=os.path.dirname(os.path.abspath(__file__)); COSTS=[0.0025,0.005,0.01]
d=np.load(CACHE); O,C=(d[k].astype(float) for k in "OC")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
b=np.load(BS); isST=b["isST"].astype(bool); amt=b["amt"].astype(float)
assert list(b["days"])==days and list(b["syms"])==syms
T,N=C.shape; di={x:i for i,x in enumerate(days)}; ci={s[-6:]:i for i,s in enumerate(syms)}
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
prev=np.vstack([np.full((1,N),np.nan),C[:-1]]); gap=O/prev-1
elig=np.isfinite(C)&(C>=3)&(~isST)  # 信号日合格
# ---- fin PIT 矩阵 ----
fin=pd.read_parquet(FIN)
for c in ["roeAvg","gpMargin","netProfit","epsTTM","MBRevenue","totalShare","liqaShare"]:
    fin[c]=pd.to_numeric(fin[c],errors="coerce")
raw=fin.copy(); sh=raw.gpMargin>10
print("FIN_SHIFT_ROWS",int(sh.sum()),"of",len(fin))
fin.loc[sh,"netProfit"]=raw.loc[sh,"gpMargin"]; fin.loc[sh,"epsTTM"]=raw.loc[sh,"netProfit"]
fin.loc[sh,"MBRevenue"]=raw.loc[sh,"epsTTM"]; fin.loc[sh,"totalShare"]=raw.loc[sh,"MBRevenue"]
fin.loc[sh,"liqaShare"]=raw.loc[sh,"totalShare"]
fin["code6"]=fin.code.astype(str).str[-6:]
# TTM净利润: YTD+上年年报-上年同期
npmap={(r.code6,str(r.statDate)[:10]):r.netProfit for r in fin.itertuples()}
def npttm(r):
    sd=str(r.statDate)[:10]; y,m=int(sd[:4]),sd[5:7]
    if m=="12": return r.netProfit
    ann=npmap.get((r.code6,f"{y-1}-12-31")); same=npmap.get((r.code6,f"{y-1}-{m}-{sd[8:10]}"))
    if ann is not None and same is not None and np.isfinite(ann) and np.isfinite(same):
        return r.netProfit+ann-same
    return r.netProfit*12/int(m)  # 近似
fin["npTTM"]=[npttm(r) for r in fin.itertuples()]
fin["roeAnn"]=fin.roeAvg*12/fin.statDate.astype(str).str[5:7].astype(int)
mats={k:np.full((T,N),np.nan) for k in ["npTTM","epsTTM","roeAnn","totalShare","liqaShare"]}
for code,g in fin.sort_values("pubDate").groupby("code6"):
    i=ci.get(code)
    if i is None: continue
    idx=np.searchsorted(days,g.pubDate.astype(str).str[:10].tolist(),side="left")
    for k in mats:
        v=np.full(T,np.nan); ok=idx<T
        v[idx[ok]]=g[k].to_numpy(float)[ok]
        last=np.nan
        for t in range(T):
            if np.isfinite(v[t]): last=v[t]
            v[t]=last
        mats[k][:,i]=v
mcap=Cf*mats["totalShare"]; pe=np.where(mats["epsTTM"]>0,Cf/mats["epsTTM"],np.nan)
pb=np.where((pe>0)&(mats["roeAnn"]>0),pe*mats["roeAnn"],np.nan)
print("FUNNEL panel",T,N,"fin_codes",int(np.isfinite(mats['totalShare']).any(0).sum()),
      "pb_valid_cells",int(np.isfinite(pb).sum()))
# ---- 组合模拟: periods=[(entry_idx, [stock_idx], signal_idx)] ----
def simulate(periods,cost):
    nav=np.ones(T); cur=1.0; trades=[]; prevset=set(); start=periods[0][0]
    nav[:start]=1.0
    for pi,(e,idx,s) in enumerate(periods):
        ex=periods[pi+1][0] if pi+1<len(periods) else min(di["2026-11-30"],T-1)
        kept=[i for i in idx if np.isfinite(O[e,i]) and O[e,i]>0 and gap[e,i]<0.095 and gap[e,i]>-0.095]
        w=1.0/max(len(idx),1)
        turn=1.0 if pi==0 else len(set(kept)-prevset)/max(len(idx),1)
        cur*= (1-cost*turn)
        entry_nav=cur
        for t in range(e,ex):
            r=np.mean([Cf[t,i]/O[e,i]-1 for i in kept])* (len(kept)*w) if kept else 0.0
            nav[t]=entry_nav*(1+r)
        rets=[(O[ex,i] if np.isfinite(O[ex,i]) and O[ex,i]>0 and gap[ex,i]>-0.095 else Cf[ex,i])/O[e,i]-1 for i in kept]
        pret=float(np.mean(rets)*(len(kept)*w)) if kept else 0.0
        cur=entry_nav*(1+pret); nav[ex]=cur
        trades.append(dict(signal=days[s],entry=days[e],exit=days[ex],k=len(idx),kept=len(kept),
                           codes=[syms[i][-6:] for i in kept],pret=round(pret,4),turn=round(turn,3),
                           entry_amt_med=float(np.median(amt[e,kept])) if kept else None))
        prevset=set(kept)
    nav[periods[-1][0]:]=np.maximum.accumulate(nav[periods[-1][0]:])*0+nav[periods[-1][0]:]
    return nav,trades
def bench_nav():
    r=np.zeros(T)
    for t in range(1,T):
        m=elig[t-1]&np.isfinite(C[t])&np.isfinite(C[t-1])&(C[t-1]>0)
        r[t]=np.mean(C[t,m]/C[t-1,m]-1) if m.sum()>50 else 0
    return np.cumprod(1+r),r
bnav,br=bench_nav()
def summarize(name,periods):
    out={}
    for cost in COSTS:
        nav,tr=simulate(periods,cost); e0=periods[0][0]; e1=di["2026-11-30"]
        seg=lambda a,b_: float(nav[di[b_]]/nav[di[a]])
        yrs={}
        for y in range(2021,2027):
            a=max(di.get(f"{y}-01-01",e0),e0); bb=min(di.get(f"{y}-12-31",e1),e1)
            # 用年内首末交易日
            idx=[t for t in range(e0,e1+1) if days[t].startswith(str(y))]
            if idx: yrs[y]=round(float(nav[idx[-1]]/nav[max(idx[0]-1,e0)]-1),4)
        # 按周超额t(周五对周五净值收益差)
        wk=[t for t in range(e0+5,e1+1) if pd.Timestamp(days[t]).weekday()==4]
        sr=np.array([nav[t]/nav[t-5]-1 for t in wk]); brr=np.array([bnav[t]/bnav[t-5]-1 for t in wk])
        ex=sr-brr; tstat=float(ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))) if len(ex)>2 else np.nan
        dd=float(np.min(nav[e0:e1+1]/np.maximum.accumulate(nav[e0:e1+1])-1))
        out[str(cost)]=dict(terminal=round(float(nav[e1]),4),ann=round(float(nav[e1]**(252/(e1-e0))-1),4),
            maxdd=round(dd,4),seg21_23=round(seg("2021-01-04","2023-12-29"),4),
            seg24_26=round(float(nav[e1]/nav[di["2023-12-29"]]),4),yearly=yrs,
            weekly_excess_mean=round(float(ex.mean()),5),weekly_t=round(tstat,3),weeks=len(wk),
            bench_terminal_same_window=round(float(bnav[e1]/bnav[e0]),4))
        if cost==0.005: out["trades"]=tr; out["nav05"]=[round(float(x),4) for x in nav]
    print(name,json.dumps({k:v for k,v in out.items() if k not in("trades","nav05")},ensure_ascii=False))
    return out
def topk(score,s,k,mask=None):
    m=elig[s]&np.isfinite(score[s])
    if mask is not None: m&=mask[s]
    idx=np.where(m)[0]
    if len(idx)==0: return []
    return idx[np.argsort(-score[s,idx])[:k]].tolist()
def botk(score,s,k,mask=None):
    return topk(-score,s,k,mask)
# S1 smart
night=np.full((T,N),np.nan); intra=np.full((T,N),np.nan)
night[1:]=O[1:]/C[:-1]-1; intra=C/O-1
for a in (night,intra): a[np.abs(a)>0.25]=np.nan
def roll20(a):
    x=np.nan_to_num(a); cnt=np.isfinite(a).astype(float)
    cs=np.vstack([np.zeros((1,N)),np.cumsum(x,0)]); cc=np.vstack([np.zeros((1,N)),np.cumsum(cnt,0)])
    s=cs[20:]-cs[:-20]; c=cc[20:]-cc[:-20]
    out=np.full((T,N),np.nan); out[19:]=np.where(c>=15,s,np.nan); return out
smart=roll20(night)-roll20(intra); mom20=np.full((T,N),np.nan); mom20[20:]=Cf[20:]/Cf[:-20]-1
month_ends=[t for t in range(T-1) if days[t][:7]!=days[t+1][:7] and "2020-12"<=days[t][:7]<="2026-10"]
s1=[(s+1,topk(smart,s,100),s) for s in month_ends if days[s+1]>="2021-01-04"]
# S2
def after(datestr):
    return next(t for t in range(T) if days[t]>datestr)
s2sig=[]
for y in range(2021,2027):
    for md in ["04-30","10-30"]:
        e=after(f"{y}-{md}")
        if days[e]<="2026-11-30": s2sig.append((e,e-1))
mask_np=mats["npTTM"]>=1e8
s2=[(e,botk(mcap,s,5,mask_np),s) for e,s in s2sig]
# S3
s3=[]
for y in range(2021,2027):
    e=after(f"{y}-06-30"); s=e-1
    if days[e]>"2026-11-30": break
    m=(mcap>=1e8)&(mcap<=4e9)&(mats["roeAnn"]>0.05)&(pb>0)&(pb<=1.5)
    s3.append((e,botk(pb,s,30,m),s))
res={}
res["S1_dongwu_smart_top100"]=summarize("S1",s1)
res["S2_yuanda_size_top5"]=summarize("S2",s2)
res["S3_ceta_smallvalue_top30"]=summarize("S3",s3)
# 变体(计入trials,不选优)
var={}
var["S1_top80"]=summarize("V_S1_top80",[(s+1,topk(smart,s,80),s) for s in month_ends if days[s+1]>="2021-01-04"])
var["S1_top120"]=summarize("V_S1_top120",[(s+1,topk(smart,s,120),s) for s in month_ends if days[s+1]>="2021-01-04"])
var["S1_night_only"]=summarize("V_S1_night",[(s+1,topk(roll20(night),s,100),s) for s in month_ends if days[s+1]>="2021-01-04"])
var["S1_mom20"]=summarize("V_S1_mom20",[(s+1,topk(mom20,s,100),s) for s in month_ends if days[s+1]>="2021-01-04"])
var["S2_top10"]=summarize("V_S2_top10",[(e,botk(mcap,s,10,mask_np),s) for e,s in s2sig])
var["S2_noNP"]=summarize("V_S2_noNP",[(e,botk(mcap,s,5),s) for e,s in s2sig])
var["S2_pbproxy_le3"]=summarize("V_S2_pb",[(e,botk(mcap,s,5,mask_np&(pb<=3)),s) for e,s in s2sig])
var["S3_top20"]=summarize("V_S3_top20",[(e,botk(pb,s,20,(mcap>=1e8)&(mcap<=4e9)&(mats["roeAnn"]>0.05)&(pb>0)&(pb<=1.5)),s) for e,_,s in s3])
var["S3_noROE"]=summarize("V_S3_noROE",[(e,botk(pb,s,30,(mcap>=1e8)&(mcap<=4e9)&(pb>0)&(pb<=1.5)),s) for e,_,s in s3])
for k in var: var[k]={c:var[k][c] for c in var[k] if c not in("trades","nav05")}
print("VARIANTS_05",json.dumps({k:v["0.005"] for k,v in var.items()},ensure_ascii=False))
print("TRIALS main=3 variants=9 costs=3x12 total_cells=36; 原文参数固定未调参")
print("BENCH mainboard_ew_terminal_2021-01-04_to_2026-11-30",round(float(bnav[di['2026-11-30']]/bnav[di['2021-01-04']]),4))
json.dump({"main":res,"variants":var},open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1)
rows=[]
for name in res:
    for tr in res[name]["trades"]: rows.append({"strategy":name,**{k:v for k,v in tr.items() if k!="codes"},"codes":" ".join(tr["codes"])})
pd.DataFrame(rows).to_csv(f"{OUT}/periods.csv",index=False)
print("DONE periods",{k:len(v["trades"]) for k,v in res.items()})
