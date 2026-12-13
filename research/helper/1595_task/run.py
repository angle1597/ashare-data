"""1595 W4全样本2026年失效归因:2026折0.9913亏损笔逐笔归因,只诊断不改规则.
冻结规则核对:P1_frozen_rules/report.md(2026-12-12) W4=前日涨停>=9.5%,前2日未涨停,
非ST,价>=3,rp60<=0.5;次日开盘落前收[0.96,0.97]买,次日(买入后下一交易日)收盘卖
(跌停/停牌顺延),单槽1万整手占比f,同日多信号随机抽1,30种子.2026折0.9913出处:
514_w4_gate/523_w4_2026_autopsy(滚动OOS train2023-2025 test2026,至2026-11-30非完整年,
85事件->45笔中位,0.5%成本).本项零新参数,引擎同523逐数复现校验.
数据:任务指定daily_bs.parquet本地无pyarrow/fastparquet无法直读(未核实其字段);
改用其同源v2面板cache_full5_v2.npz+bs_aligned_v2.npz(1500x3446,主板含退市,PIT isST),
与514/523同面板,差异仅此,标注未核实.
归因口径(跑前固定,事件层85笔全列+篮子30种子被抽频次加权):
 分解:净收益 = 主板等权持有期收益(en..ex日收益连乘,近似) + 超额(gross-EW) - 0.5%成本.
 亏损笔(net<0)互斥分类优先级:1成交限制(defer>0封跌停/停牌顺延)
  2成本杀死(gross>0>=net,毛赚被0.5%成本/滑点吃掉)
  3行情主导(EW_hold<0且|EW_hold|>=|超额|)
  4带内高位/滑点代理(op>=0.9667,即带[0.96,0.97]上三分之一,折价最浅)
  5个股特异/选股(其余:超额为负且非上述).
 贡献:每类计数/净收益合计(pp,事件层等权)/篮子加权贡献(被抽频次/30*f*net均值合计).
 滑点敏感:2026折额外滑点0.1/0.3%篮子终值中位(诊断).
对照2024/2025同分类.纸面研究,不下单,不改规则.
"""
import os,hashlib,time,datetime as dt
from collections import Counter,defaultdict
import numpy as np,pandas as pd
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/data/daily_bs.parquet"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
try:
    import pyarrow; print("PARQUET_ENGINE pyarrow available")
except Exception as e:
    print(f"PARQUET_ENGINE unavailable ({type(e).__name__}); daily_bs.parquet fields unverified, using v2 npz panel same source as 514/523")
d=np.load(f"{W}/data/cache_full5_v2.npz");O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]];T,N=C.shape;di={x:i for i,x in enumerate(days)}
bs=np.load(f"{W}/bs_aligned_v2.npz");assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} isST_cells={int(ISST.sum())}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25);LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values;L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-L60)/np.maximum(H60-L60,1e-12)
S,E=di["2021-01-04"],di["2026-11-30"];ND=E-S+1
print(f"WINDOW {days[S]}..{days[E]} ndays={ND}")
COSTS=np.array([0.0025,0.005,0.01]);NSEED=30
# events centre only
centre=[]
for en in range(S,E):
    cnd=np.where(LU[en-1]&~LU[en-2]&main&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3)&np.isfinite(rp60[en-1])&(rp60[en-1]<=0.5))[0]
    for i in cnd:
        if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
        op=O[en,i]/Cf[en-1,i]
        if not (0.96<=op<=0.97): continue
        x=en+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]): continue
        p=O[en,i];sh=int(10000//(p*100))*100;f=sh*p/10000 if sh>0 else 0.0
        centre.append(dict(en=en,ex=x,ret=float(C[x,i]/p-1),f=float(f),i=int(i),op=float(op)))
print(f"EVENTS centre={len(centre)} entry_days={len({c['en'] for c in centre})}")
def basket(ev,s,e,costs=COSTS,curve=False,detail=False):
    by={}
    for c in ev:
        if s<=c["en"]<=e: by.setdefault(c["en"],[]).append(c)
    fin=np.zeros((NSEED,len(costs)));ntr=np.zeros(NSEED)
    curves=np.ones((NSEED,ND,len(costs))) if curve else None
    taken_all=[]
    for sd in range(NSEED):
        rng=np.random.default_rng(sd);free=-1;taken=[]
        for en in sorted(by):
            if en<=free: continue
            lst=by[en];c=lst[int(rng.choice(len(lst)))];taken.append(c);free=c["ex"]
        taken_all.append(taken);ntr[sd]=len(taken);cap=np.ones(len(costs))
        if not curve:
            for c in taken: cap=cap*(1+c["f"]*(c["ret"]-costs))
            fin[sd]=cap;continue
        cur=None;ti=0
        for t in range(S,E+1):
            while ti<len(taken) and taken[ti]["en"]<=t and cur is None: cur=taken[ti];ti+=1
            if cur is not None and t>=cur["en"]:
                if t>=cur["ex"]:
                    cap=cap*(1+cur["f"]*(cur["ret"]-costs));curves[sd,t-S]=cap;cur=None
                else:
                    fac=(1+cur["ret"])*Cf[t,cur["i"]]/Cf[cur["ex"],cur["i"]]
                    curves[sd,t-S]=cap*(1+cur["f"]*(fac-1))
            else: curves[sd,t-S]=cap
        fin[sd]=cap
    out=[fin,ntr]
    if curve: out.append(curves)
    if detail: out.append(taken_all)
    return tuple(out)
def med(a): return float(np.median(a))
def q(a,p): return float(np.percentile(a,p))
def mdd(eq): return float((eq/np.maximum.accumulate(eq)-1).min())
def tstat(x):
    x=np.asarray(x,float);return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float('nan')
fin_c,ntr_c,cur_c=basket(centre,S,E,curve=True)
print(f"CENTRE ntr_med={int(np.median(ntr_c))} events={len(centre)}")
for ci,lab in enumerate(["0.25%","0.5%","1%"]):
    print(f"CENTRE@{lab} term_med={med(fin_c[:,ci]):.4f} p10={q(fin_c[:,ci],10):.4f} p90={q(fin_c[:,ci],90):.4f}")
print(f"BASELINE_CHECK centre_0.5={med(fin_c[:,1]):.4f} expected=3.7996")
wk_key=[dt.date.fromisoformat(x).isocalendar()[:2] for x in days[S:E+1]];last={}
for i,k in enumerate(wk_key): last[k]=i
wpos=np.array([last[k] for k in sorted(last)]);wyear=np.array([int(days[S+i][:4]) for i in wpos])
def weekly_ret(c1):
    lv=c1[wpos];return lv/np.concatenate([[1.0],lv[:-1]])-1
WK=np.array([[weekly_ret(cur_c[sd,:,ci]) for ci in range(3)] for sd in range(NSEED)])
def seg_years(w):
    eq=np.concatenate([[1.0],np.cumprod(1+w)]);yrs={}
    for y in range(2021,2027):
        idx=np.where(wyear==y)[0];yrs[y]=float(eq[idx[-1]+1]/eq[idx[0]])
    return yrs[2021]*yrs[2022]*yrs[2023],yrs[2024]*yrs[2025]*yrs[2026],yrs
seg=np.array([seg_years(WK[sd,1])[:2] for sd in range(NSEED)])
yrs=np.array([[seg_years(WK[sd,1])[2][y] for y in range(2021,2027)] for sd in range(NSEED)])
mdd_w=np.array([mdd(np.concatenate([[1.0],np.cumprod(1+WK[sd,1])])) for sd in range(NSEED)])
print(f"WEEKS n={len(wpos)} CENTRE_WK@0.5% mdd_med={med(mdd_w):.4f} seg21-23={med(seg[:,0]):.4f} seg24-26={med(seg[:,1]):.4f} years={'/'.join(f'{med(yrs[:,j]):.4f}' for j in range(6))} wk_t_med={med(np.array([tstat(WK[sd,1]) for sd in range(NSEED)])):.2f}")
# EW benchmark + random
elig=np.zeros_like(valid);elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(1);r_b=np.where(cnt>0,np.where(elig,R,0).sum(1)/np.maximum(cnt,1),0.0)
turn={}
for t in range(S,E):
    idx=np.where(elig[t])[0];nxt=np.where(elig[t+1])[0]
    w=np.zeros(N);w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t]);tgt=np.zeros(N);tgt[nxt]=1.0/len(nxt)
    turn[days[t][:7]]=turn.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq=np.ones(ND);v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=(1+r_b[t])
        if t==E or days[t+1][:7]!=days[t][:7]: v*=(1-rate*turn.get(days[t][:7],0.0))
        eq[i]=v
    return eq
base_g,base_c=base_curve(0.0),base_curve(0.005);wk_base=weekly_ret(base_g)
print(f"BASE_EW gross={base_g[-1]:.4f} mdd={mdd(base_g):.4f} cost0.5={base_c[-1]:.4f} diff_t_med={med(np.array([tstat(WK[sd,1]-wk_base) for sd in range(NSEED)])):.2f}")
rand_pool={en:np.where(main&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0] for en in sorted({c['en'] for c in centre})}
def rand_events(seed):
    rng=np.random.default_rng(10000+seed);ev=[]
    for en,idx in rand_pool.items():
        i=int(idx[rng.integers(len(idx))]);x=en+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]): continue
        p=O[en,i];sh=int(10000//(p*100))*100;f=sh*p/10000 if sh>0 else 0.0
        ev.append(dict(en=en,ex=x,ret=float(C[x,i]/p-1),f=float(f),i=i,op=float(p/Cf[en-1,i])))
    return ev
rf=[];rw=[]
for sd in range(NSEED):
    f1,_,cv=basket(rand_events(sd),S,E,curve=True);rf.append(f1[sd]);rw.append(weekly_ret(cv[sd,:,1]))
rf=np.array(rf);rw=np.array(rw)
print(f"RANDOM_SYNC@0.5% term_med={med(rf[:,1]):.4f} p10={q(rf[:,1],10):.4f} p90={q(rf[:,1],90):.4f} diff_t_med={med(np.array([tstat(WK[sd,1]-rw[sd]) for sd in range(NSEED)])):.2f}")
def yrange(y):
    s=di[[x for x in days if x[:4]==str(y)][0]];e=di[[x for x in days if x[:4]==str(y)][-1]]
    return max(s,S),min(e,E)
# rolling folds centre-fixed (514: 3 folds all chose centre; here centre only, labelled)
sel=np.ones(NSEED);fold_med=[]
for y in (2024,2025,2026):
    xs,xe=yrange(y);f1,n1=basket(centre,xs,xe,costs=np.array([0.0,0.0025,0.005,0.01]))
    sel*=basket(centre,xs,xe,costs=np.array([0.005]))[0][:,0];fold_med.append(med(f1[:,2]))
    print(f"FOLD{ y} centre term_med cost0/0.25/0.5/1%={med(f1[:,0]):.4f}/{med(f1[:,1]):.4f}/{med(f1[:,2]):.4f}/{med(f1[:,3]):.4f} p10={q(f1[:,2],10):.4f} p90={q(f1[:,2],90):.4f} ntr_med={int(np.median(n1))} share_ge1={np.mean(f1[:,2]>=1):.4f}")
print(f"ROLLING spliced2024-26 centre term_med={med(sel):.4f} p10={q(sel,10):.4f} p90={q(sel,90):.4f} folds={'/'.join(f'{x:.4f}' for x in fold_med)} (514 9-grid selection chose centre all folds, not rerun here)")
print(f"FOLD2026_CHECK med={fold_med[2]:.4f} expected=0.9913")
# ---- attribution ----
def enrich(c):
    en,ex,i=c["en"],c["ex"],c["i"]
    ew=float(np.prod(1+r_b[en:ex+1])-1);gross=c["ret"];net=gross-0.005;exc=gross-ew
    defer=ex-(en+1)
    reasons=[]
    for x in range(en+1,ex):
        reasons.append("susp" if not np.isfinite(C[x,i]) else ("limitdown" if valid[x,i] and R[x,i]<=-0.095 else "other"))
    if net>=0: cat="win"
    elif defer>0: cat="1_execution_limit"
    elif gross>0: cat="2_cost_killed"
    elif ew<0 and abs(ew)>=abs(exc): cat="3_market_dominant"
    elif c["op"]>=0.9667: cat="4_band_top_slippage_proxy"
    else: cat="5_stock_specific"
    return dict(c,ew=ew,gross=gross,net=net,exc=exc,defer=defer,reasons=",".join(reasons),cat=cat)
for yr in (2024,2025,2026):
    xs,xe=yrange(yr);ev=[enrich(c) for c in centre if xs<=c["en"]<=xe]
    _,_,taken=basket(centre,xs,xe,costs=np.array([0.005]),detail=True)
    freq=Counter()
    for tk in taken:
        for c in tk: freq[(c["en"],c["i"])]+=1
    for c in ev: c["taken_freq"]=freq.get((c["en"],c["i"]),0)
    losers=[c for c in ev if c["net"]<0];wins=[c for c in ev if c["net"]>=0]
    print(f"ATTR_{yr} events={len(ev)} losers={len(losers)} wins={len(wins)} win_rate={len(wins)/len(ev):.4f} "
          f"gross_mean={np.mean([c['gross'] for c in ev])*100:.4f}% net_mean={np.mean([c['net'] for c in ev])*100:.4f}% "
          f"ew_hold_mean={np.mean([c['ew'] for c in ev])*100:.4f}% excess_mean={np.mean([c['exc'] for c in ev])*100:.4f}% cost=-0.5000% "
          f"loser_net_sum={sum(c['net'] for c in losers)*100:.4f}pp winner_net_sum={sum(c['net'] for c in wins)*100:.4f}pp")
    for cat in sorted({c['cat'] for c in losers}):
        selc=[c for c in losers if c['cat']==cat]
        bw=sum(c["taken_freq"]/NSEED*c["f"]*c["net"] for c in selc)*100
        print(f"ATTR_{yr}_CAT {cat} n={len(selc)} share_losers={len(selc)/len(losers):.4f} net_sum={sum(c['net'] for c in selc)*100:.4f}pp "
              f"net_mean={np.mean([c['net'] for c in selc])*100:.4f}% ew_mean={np.mean([c['ew'] for c in selc])*100:.4f}% "
              f"excess_mean={np.mean([c['exc'] for c in selc])*100:.4f}% op_mean={np.mean([c['op'] for c in selc]):.4f} basket_weighted_contrib={bw:.4f}pp")
    # band position split all events
    for lab,lo,hi in [("op_0.9600_0.9633",0.96,0.9633),("op_0.9633_0.9667",0.9633,0.9667),("op_0.9667_0.9700",0.9667,0.9701)]:
        selc=[c for c in ev if lo<=c["op"]<hi]
        if selc: print(f"ATTR_{yr}_BAND {lab} n={len(selc)} net_mean={np.mean([c['net'] for c in selc])*100:.4f}% win={np.mean([c['net']>0 for c in selc]):.4f}")
    if yr==2026:
        print("LOSERS_2026_BEGIN entry sym op gross% net% ew_hold% excess% f defer reasons taken_freq/30 cat exit")
        for c in sorted(losers,key=lambda z:z["net"]):
            print(f"LOSER2026 {days[c['en']]} {syms[c['i']]} op={c['op']:.4f} gross={c['gross']*100:.4f}% net={c['net']*100:.4f}% "
                  f"ew={c['ew']*100:.4f}% excess={c['exc']*100:.4f}% f={c['f']:.4f} defer={c['defer']} {c['reasons'] or '-'} taken={c['taken_freq']}/30 {c['cat']} exit={days[c['ex']]}")
        print("LOSERS_2026_END")
        print("WINNERS_2026_TOP10_BEGIN")
        for c in sorted(wins,key=lambda z:-z["net"])[:10]:
            print(f"WIN2026 {days[c['en']]} {syms[c['i']]} op={c['op']:.4f} gross={c['gross']*100:.4f}% net={c['net']*100:.4f}% ew={c['ew']*100:.4f}% excess={c['exc']*100:.4f}% taken={c['taken_freq']}/30 exit={days[c['ex']]}")
        # slippage sensitivity + never-taken vs taken
        for extra in (0.001,0.003):
            f1,_=basket(centre,xs,xe,costs=np.array([0.005+extra]))
            print(f"SLIP2026 extra={extra*100:.1f}% total_cost={(0.005+extra)*100:.2f}% term_med={med(f1[:,0]):.4f}")
        tk=[c for c in ev if c["taken_freq"]>0];nt=[c for c in ev if c["taken_freq"]==0]
        print(f"TAKEN2026 ever_taken={len(tk)} never={len(nt)} taken_net_mean={np.mean([c['net'] for c in tk])*100:.4f}% never_net_mean={np.mean([c['net'] for c in nt])*100:.4f}%")
print("TRIALS zero new parameter search; attribution categories fixed in docstring before run; historical ~15000 sets not erased")
print("NOTE 2026 fold to 2026-11-30 not full year; EW hold approx close-to-close en..ex vs open-to-close trade; "
      "band-top is slippage proxy not measured slippage (unverified); dividend/split Cf unverified; earnings filter no field unverified; "
      "daily_bs.parquet unread (no parquet engine) fields unverified, v2 npz panel used. Paper only, diagnosis only, no rule change, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s");print("DONE")
