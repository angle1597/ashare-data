#!/usr/bin/env python3
"""HELPER_TODO #58 复测5个新公开A股策略(与#20三策略不重叠,参数跑前按原文/降级口径固定):
S1 方正证券金工2026-11-24《泛红利SmartBeta》稳定高股息+动量剔除(前70%/50只,股息率加权
   2019-01~2026-07累160.77%/年化13.47%):本地无股息字段,降级=盈利收益率1/PE代理股息率,
   年末信号,PE>0&净利TTM>0,剔过去1年收益后30%,EY最高50只等权,价格收益不含股息(偏差明示)。
S2 Blitz/Hanauer/van Vliet 2021-01《The Volatility Effect in China》(CXO 2021-02-04转述:
   2000-11~2018-12最低波动十分位beta调整后跑赢最高十分位毛年化16.1%,VOL因子毛9.1%):
   月末120日波动最低10%等权月频(原文36月/value-weighted/MSCI池,降级明示)。
S3 Mikeya98/quant-learning GitHub(2026-12-09更新):reversal_5,25只2019-2024,5日调仓,
   band=1.5净年化+8.98%(无缓冲+0.06%):降级主板全池Top50,持仓排名<=75保留补齐,5日调仓。
S4 Nayuta Quant failed-squeeze(2026-07-20 memo,2016-2026年化20.2%/回撤-37.4%/293笔):
   日高>=昨收+7%,收盘自高回落>=3.5%,振幅市场前25%,市值最小35%,价>=3(原文>=2),
   T+1限价<=0.995*T收盘买(开盘<=限价才成交,成交价=开盘),T+2收盘卖,每日最多2只各50%,
   按回落幅度降序取;原文market-state gate与打分未公开=缺失偏差。
S5 BigQuant低PE高ROE价值精选(2026-12-10更新,累126.55%/年化18.8%/回撤28.18%,区间未核实):
   规则细节未公开,降级=月末PE>0&ROE>0,PE升序+ROE降序名次和最小30只等权月频。
口径:v2主板含退市,PIT真实ST剔除,信号收盘>=3,T+1开盘买/调仓开盘卖,开盘涨>=9.5%买不进留现金,
成本0.25/0.5/1%按换手权重扣(全换=一往返)。对照=主板等权+同期同K随机20种子。
复跑:python3 research/helper/58_public_retest/run.py
"""
import json, os
import numpy as np, pandas as pd
CACHE=os.environ.get("CACHE","/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS=os.environ.get("BS","/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
FIN=os.environ.get("FIN","/home/hatch/workspace/18w-work/data/fin_bs.parquet")
OUT=os.path.dirname(os.path.abspath(__file__)); COSTS=[0.0025,0.005,0.01]; rng=np.random.default_rng(58)
d=np.load(CACHE); O,C,H,L=(d[k].astype(float) for k in "OCHL")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
b=np.load(BS); isST=b["isST"].astype(bool); amt=b["amt"].astype(float)
assert list(b["days"])==days and list(b["syms"])==syms
T,N=C.shape; di={x:i for i,x in enumerate(days)}; ci={s[-6:]:i for i,s in enumerate(syms)}
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
prev=np.vstack([np.full((1,N),np.nan),C[:-1]]); gap=O/prev-1
elig=np.isfinite(C)&(C>=3)&(~isST)
# fin PIT (同#20口径,含列错位修正)
fin=pd.read_parquet(FIN)
for c in ["roeAvg","gpMargin","netProfit","epsTTM","MBRevenue","totalShare","liqaShare"]:
    fin[c]=pd.to_numeric(fin[c],errors="coerce")
raw=fin.copy(); sh=raw.gpMargin>10
print("FIN_SHIFT_ROWS",int(sh.sum()),"of",len(fin))
fin.loc[sh,"netProfit"]=raw.loc[sh,"gpMargin"]; fin.loc[sh,"epsTTM"]=raw.loc[sh,"netProfit"]
fin.loc[sh,"MBRevenue"]=raw.loc[sh,"epsTTM"]; fin.loc[sh,"totalShare"]=raw.loc[sh,"MBRevenue"]
fin.loc[sh,"liqaShare"]=raw.loc[sh,"totalShare"]
fin["code6"]=fin.code.astype(str).str[-6:]
npmap={(r.code6,str(r.statDate)[:10]):r.netProfit for r in fin.itertuples()}
def npttm(r):
    sd=str(r.statDate)[:10]; y,m=int(sd[:4]),sd[5:7]
    if m=="12": return r.netProfit
    ann=npmap.get((r.code6,f"{y-1}-12-31")); same=npmap.get((r.code6,f"{y-1}-{m}-{sd[8:10]}"))
    if ann is not None and same is not None and np.isfinite(ann) and np.isfinite(same):
        return r.netProfit+ann-same
    return r.netProfit*12/int(m)
fin["npTTM"]=[npttm(r) for r in fin.itertuples()]
fin["roeAnn"]=fin.roeAvg*12/fin.statDate.astype(str).str[5:7].astype(int)
mats={k:np.full((T,N),np.nan) for k in ["npTTM","epsTTM","roeAnn","totalShare"]}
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
print("FUNNEL panel",T,N,"days",days[0],days[-1],"elig_last",int(elig[-1].sum()))

def simulate(periods,cost):
    nav=np.ones(T); cur=1.0; trades=[]; prevset=set(); start=periods[0][0]
    for pi,(e,idx,s) in enumerate(periods):
        ex=periods[pi+1][0] if pi+1<len(periods) else min(di["2026-11-30"],T-1)
        kept=[i for i in idx if np.isfinite(O[e,i]) and O[e,i]>0 and -0.095<gap[e,i]<0.095]
        w=1.0/max(len(idx),1)
        turn=1.0 if pi==0 else len(set(kept)-prevset)/max(len(idx),1)
        cur*=(1-cost*turn); entry_nav=cur
        for t in range(e,ex):
            r=np.mean([Cf[t,i]/O[e,i]-1 for i in kept])*(len(kept)*w) if kept else 0.0
            nav[t]=entry_nav*(1+r)
        rets=[(O[ex,i] if np.isfinite(O[ex,i]) and O[ex,i]>0 and gap[ex,i]>-0.095 else Cf[ex,i])/O[e,i]-1 for i in kept]
        pret=float(np.mean(rets)*(len(kept)*w)) if kept else 0.0
        cur=entry_nav*(1+pret); nav[ex]=cur
        trades.append(dict(signal=days[s],entry=days[e],exit=days[ex],k=len(idx),kept=len(kept),
            codes=[syms[i][-6:] for i in kept],pret=round(pret,4),turn=round(turn,3),
            entry_amt_med=float(np.median(amt[e,kept])) if kept else None))
        prevset=set(kept)
    nav[:start]=1.0
    return nav,trades

def bench_nav():
    r=np.zeros(T)
    for t in range(1,T):
        m=elig[t-1]&np.isfinite(C[t])&np.isfinite(C[t-1])&(C[t-1]>0)
        r[t]=np.mean(C[t,m]/C[t-1,m]-1) if m.sum()>50 else 0
    return np.cumprod(1+r)
bnav=bench_nav()

def summarize_nav(name,nav,e0,nperiods):
    e1=di["2026-11-30"]
    yrs={}
    for y in range(2021,2027):
        idx=[t for t in range(e0,e1+1) if days[t].startswith(str(y))]
        if idx: yrs[y]=round(float(nav[idx[-1]]/nav[max(idx[0]-1,e0)]-1),4)
    wk=[t for t in range(e0+5,e1+1) if pd.Timestamp(days[t]).weekday()==4]
    sr=np.array([nav[t]/nav[t-5]-1 for t in wk]); brr=np.array([bnav[t]/bnav[t-5]-1 for t in wk])
    ex=sr-brr; tstat=float(ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))) if len(ex)>2 and ex.std()>0 else float("nan")
    dd=float(np.min(nav[e0:e1+1]/np.maximum.accumulate(nav[e0:e1+1])-1))
    seg=lambda a,b_:round(float(nav[di[b_]]/nav[di[a]]),4)
    return dict(terminal=round(float(nav[e1]),4),ann=round(float(nav[e1]**(252/max(e1-e0,1))-1),4),
        maxdd=round(dd,4),seg21_23=seg("2021-01-04","2023-12-29"),seg24_26=round(float(nav[e1]/nav[di["2023-12-29"]]),4),
        yearly=yrs,weekly_excess_mean=round(float(ex.mean()),5),weekly_t=round(tstat,3),weeks=len(wk),
        bench_terminal_same_window=round(float(bnav[e1]/bnav[e0]),4),periods=nperiods,
        entry_start=days[e0])

def summarize(name,periods):
    out={}
    for cost in COSTS:
        nav,tr=simulate(periods,cost)
        out[str(cost)]=summarize_nav(name,nav,periods[0][0],len(periods))
        if cost==0.005: out["trades"]=tr
    # 同期同K随机20种子(0.5%成本)
    terms=[]
    for sd in range(20):
        r=np.random.default_rng(1000+sd); rp=[]
        for e,idx,s in periods:
            pool=np.where(elig[s])[0]
            rp.append((e,r.choice(pool,size=min(len(idx),len(pool)),replace=False).tolist(),s))
        nav,_=simulate(rp,0.005); terms.append(float(nav[di["2026-11-30"]]))
    out["random05"]=dict(median=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
        p90=round(float(np.percentile(terms,90)),4),seeds=20)
    print(name,json.dumps({k:v for k,v in out.items() if k!="trades"},ensure_ascii=False))
    return out

def rank_desc(score,s,mask=None):
    m=elig[s]&np.isfinite(score[s])
    if mask is not None: m&=mask[s]
    idx=np.where(m)[0]
    return idx[np.argsort(-score[s,idx])].tolist()
def topk(score,s,k,mask=None): return rank_desc(score,s,mask)[:k]
def botk(score,s,k,mask=None): return topk(-score,s,k,mask)

month_ends=[t for t in range(T-1) if days[t][:7]!=days[t+1][:7] and "2020-12"<=days[t][:7]<="2026-10"]
# S1 方正降级:年末,EY=eps/price,剔1年收益后30%
ey=np.where(mats["epsTTM"]>0,mats["epsTTM"]/Cf,np.nan)
ret250=np.full((T,N),np.nan); ret250[250:]=Cf[250:]/Cf[:-250]-1
def s1_periods(k):
    out=[]
    for s in month_ends:
        if not days[s].endswith("-12-31") and days[s][5:7]!="12": continue
        if days[s][5:7]!="12": continue
        # 仅12月月末
        if s+1<T and days[s+1][:4]==days[s][:4]: continue
        pool=np.where(elig[s]&np.isfinite(ey[s])&(mats["npTTM"][s]>0)&np.isfinite(ret250[s]))[0]
        if len(pool)<100: continue  # 面板始于2020-09-28,2020年末无250日收益
        thr=np.percentile(ret250[s,pool],70)
        mask=np.zeros((T,N),bool); mask[s]=(mats["npTTM"][s]>0)&(ret250[s]<=thr)
        out.append((s+1,topk(ey,s,k,mask),s))
    return [p for p in out if days[p[0]]>="2021-01-04"]
# S2 低波
rets=np.full((T,N),np.nan); rets[1:]=Cf[1:]/Cf[:-1]-1; rets[np.abs(rets)>0.25]=np.nan
def roll_std(a,w):
    x=np.nan_to_num(a); cnt=np.isfinite(a).astype(float)
    cs=np.vstack([np.zeros((1,N)),np.cumsum(x,0)]); cs2=np.vstack([np.zeros((1,N)),np.cumsum(x*x,0)])
    cc=np.vstack([np.zeros((1,N)),np.cumsum(cnt,0)])
    s=cs[w:]-cs[:-w]; s2=cs2[w:]-cs2[:-w]; c=cc[w:]-cc[:-w]
    var=np.where(c>=w*0.7,s2/np.maximum(c,1)-(s/np.maximum(c,1))**2,np.nan)
    out=np.full((T,N),np.nan); out[w-1:]=np.sqrt(np.maximum(var,0)); return out
vol120=roll_std(rets,120); vol60=roll_std(rets,60)
def s2_periods(vol):
    out=[]
    for s in month_ends:
        if days[s+1]<"2021-07-01": continue  # 120日预热后首个完整月末起(面板始于2021-01)
        cnt=int((elig[s]&np.isfinite(vol[s])).sum()); k=max(cnt//10,1)
        out.append((s+1,botk(vol,s,k),s))
    return out
# S3 reversal5 band
ret5=np.full((T,N),np.nan); ret5[5:]=Cf[5:]/Cf[:-5]-1
def s3_periods(band,k=50):
    out=[]; held=[]
    starts=[t for t in range(5,T-1,5) if "2021-01-04"<=days[t+1]<="2026-11-30"]
    for s in starts:
        ranking=rank_desc(-ret5,s)
        rank={v:i for i,v in enumerate(ranking)}
        keep=[i for i in held if rank.get(i,10**9)<k*band]
        for i in ranking:
            if len(keep)>=k: break
            if i not in keep: keep.append(i)
        held=keep[:k]; out.append((s+1,held,s))
    return out
# S5 低PE高ROE名次和
def s5_periods(k):
    out=[]
    for s in month_ends:
        if days[s+1]<"2021-01-04": continue
        pool=np.where(elig[s]&np.isfinite(pe[s])&(pe[s]>0)&(mats["roeAnn"][s]>0))[0]
        pe_rank=pd.Series(pe[s,pool]).rank().to_numpy()
        roe_rank=pd.Series(-mats["roeAnn"][s,pool]).rank().to_numpy()
        score=-(pe_rank+roe_rank)
        idx=pool[np.argsort(-score)[:k]].tolist()
        out.append((s+1,idx,s))
    return out
# S4 failed squeeze 事件组合(现金+持仓逐日记账)
def s4_nav(cost,use_limit=True,random_pick=False,seed=0):
    r=np.random.default_rng(seed)
    cash=1.0; pos=[]  # (exit_idx, idx, entry_price, capital_at_entry)
    nav=np.ones(T); ntr=0; sig_days=0; fills=[]
    # 预计算信号
    rng_day=(H-L)/prev
    for t in range(1,T-1):
        # 先卖到期(T+2收盘):在t日收盘结算,nav[t]含卖出
        still=[]
        for ex,i,ep,cap in pos:
            if ex==t:
                px=Cf[t,i]; cash+=cap*(px/ep)*(1-cost/2); fills.append((days[t],syms[i][-6:],round(float(px/ep-1),4)))
            else: still.append((ex,i,ep,cap))
        pos=still
        # 信号在t-1,入场t开盘
        s=t-1
        if "2021-01-04"<=days[t]<="2026-11-27":
            pool=np.where(elig[s]&np.isfinite(mcap[s]))[0]
            if len(pool)>100:
                mthr=np.percentile(mcap[s,pool],35)
                rpool=pool[np.isfinite(rng_day[s,pool])]
                rthr=np.percentile(rng_day[s,rpool],75) if len(rpool) else np.inf
                cand=[i for i in pool if mcap[s,i]<=mthr and np.isfinite(H[s,i]) and prev[s,i]>0
                      and H[s,i]/prev[s,i]-1>=0.07 and (H[s,i]-C[s,i])/H[s,i]>=0.035
                      and rng_day[s,i]>=rthr]
                if cand:
                    sig_days+=1
                    if random_pick:
                        cand=r.choice(pool,size=min(2,len(pool)),replace=False).tolist()
                    else:
                        cand=sorted(cand,key=lambda i:-(H[s,i]-C[s,i])/H[s,i])[:2]
                    for i in cand:
                        if cash<0.01: break
                        if not (np.isfinite(O[t,i]) and O[t,i]>0 and gap[t,i]<0.095): continue
                        if use_limit and O[t,i]>0.995*C[s,i]: continue
                        cap=min(0.5* (cash+sum(c*(Cf[t-1,j]/ep) for _,j,ep,c in pos)),cash)
                        if cap<=0.01: continue
                        cash-=cap; pos.append((t+1,i,O[t,i],cap*(1-cost/2))); ntr+=1
        val=cash+sum(cap*(Cf[t,i]/ep) for _,i,ep,cap in pos)
        nav[t]=val
    nav[-1]=nav[-2]
    return nav,ntr,sig_days,fills
def summarize_s4(name,use_limit=True):
    out={}
    for cost in COSTS:
        nav,ntr,sd,fills=s4_nav(cost,use_limit)
        e0=di["2021-01-04"]
        out[str(cost)]=summarize_nav(name,nav,e0,ntr); out[str(cost)]["signal_days"]=sd
        if cost==0.005: out["fills"]=fills
    terms=[]
    for sd in range(20):
        nav,_,_,_=s4_nav(0.005,use_limit,random_pick=True,seed=2000+sd)
        terms.append(float(nav[di["2026-11-30"]]))
    out["random05"]=dict(median=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
        p90=round(float(np.percentile(terms,90)),4),seeds=20)
    print(name,json.dumps({k:v for k,v in out.items() if k!="fills"},ensure_ascii=False))
    return out

res={}
res["S1_fangzheng_divproxy_top50"]=summarize("S1",s1_periods(50))
res["S2_blitz_lowvol_decile"]=summarize("S2",s2_periods(vol120))
res["S3_mikeya_reversal5_band15"]=summarize("S3",s3_periods(1.5))
res["S4_nayuta_failed_squeeze"]=summarize_s4("S4",True)
res["S5_bigquant_lowpe_highroe_top30"]=summarize("S5",s5_periods(30))
var={}
var["S1_top30"]=summarize("V_S1_top30",s1_periods(30))
var["S2_vol60"]=summarize("V_S2_vol60",s2_periods(vol60))
var["S3_band10"]=summarize("V_S3_band10",s3_periods(1.0))
var["S4_nolimit"]=summarize_s4("V_S4_nolimit",False)
var["S5_top50"]=summarize("V_S5_top50",s5_periods(50))
print("VARIANTS_05",json.dumps({k:v["0.005"] for k,v in var.items()},ensure_ascii=False))
print("TRIALS main=5 variants=5 costs=3x10 total_cells=30 random_seeds=20x10; 原文/降级参数固定未调参选优")
print("BENCH mainboard_ew_terminal_2021-01-04_to_2026-11-30",round(float(bnav[di['2026-11-30']]/bnav[di['2021-01-04']]),4))
for k in var: var[k]={c:var[k][c] for c in var[k] if c not in("trades","fills")}
json.dump({"main":{k:{c:v[c] for c in v if c not in("trades","fills")} for k,v in res.items()},"variants":var},
          open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1)
rows=[]
for name in res:
    if "trades" in res[name]:
        for tr in res[name]["trades"]:
            rows.append({"strategy":name,**{k:v for k,v in tr.items() if k!="codes"},"codes":" ".join(tr["codes"])})
pd.DataFrame(rows).to_csv(f"{OUT}/periods.csv",index=False)
pd.DataFrame(res["S4_nayuta_failed_squeeze"].get("fills",[]),columns=["exit","code","ret"]).to_csv(f"{OUT}/s4_trades.csv",index=False)
print("DONE periods",{k:(len(v["trades"]) if "trades" in v else v["0.005"]["periods"]) for k,v in res.items()})
