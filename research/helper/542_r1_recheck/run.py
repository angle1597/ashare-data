"""542 R1池内分流近况复核: 零新参重跑至面板最新日.
原规则 (预注册43 / 第9=104项 / 09主格S9A, 本地 ~/workspace/18w-work/43_pool_split_tradable_prereg.md 已核):
周五定池 S9: 前40日涨停>=6 (ST阈0.048/非ST 0.095) 且 ret20>=0, 主板/PIT isST剔除/价>=3/周五R<0.095/
C[t]与C[t+10]有限; t+1涨停组 -> t+2开盘买 (开盘相对t+1收盘在(-9.5%,+9.5%), 100股整手, 1万单只)
-> en+5收盘卖 (跌停/缺失顺延<=60日); 篮子单只轮换种子0..29, free=ex+1.
框架复用536 (manifest/472等权基准/周t). 两窗:
 REPRO  = 原 entries (周五 t>=250 且 t+20<T, 243周至2026-11-06) 应复现0.5%中位0.0037;
 LATEST = 同规则 entries 延至 en+5<=面板末日 的最后周五 (C[t+10]有限要求仅在 t+10 超面板时豁免, 明示);
          再下一周五信号只记录 (入场已到/离场未到, 未决不计终值).
对照: 同池无t+1过滤随机篮子(种子1000+) + 472主板等权基准. 纸面only."""
import os, hashlib, datetime as dt, time
import numpy as np
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work"); CAP=10000.0
FILES=(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
LAST=T-1; di={x:i for i,x in enumerate(days)}
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} panel_latest={days[LAST]}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
LU=R>=np.where(ISST,0.048,0.095)
cs=np.vstack([np.zeros((1,N)),np.cumsum(LU,0)])
def lu40(f): return cs[f]-cs[f-40]          # R[f-40:f] 涨停数, 与43一致
def pool_mask(f,require_c10=True):
    ok=np.isfinite(C[f])&(C[f]>=3)&(~ISST[f])&(R[f]<0.095)
    if require_c10: ok&=np.isfinite(C[f+10])
    return main&ok&(lu40(f)>=6)&np.isfinite(Cf[f]/Cf[f-20]-1)&((Cf[f]/Cf[f-20]-1)>=0)
fri=[t for t,x in enumerate(days) if dt.date.fromisoformat(x).weekday()==4]
ENT_REPRO=[t for t in fri if t>=250 and t+20<T]
ENT_LATEST=[t for t in fri if t>=250 and t+7<=LAST]   # en=t+2, exit=en+5=t+7 可观测
PEND=[t for t in fri if t>=250 and t+2<=LAST<t+7]
print(f"ENTRIES repro={len(ENT_REPRO)} {days[ENT_REPRO[0]]}..{days[ENT_REPRO[-1]]} "
      f"latest={len(ENT_LATEST)} {days[ENT_LATEST[0]]}..{days[ENT_LATEST[-1]]} "
      f"added={[days[t] for t in ENT_LATEST[len(ENT_REPRO):]]} pending_fridays={[days[t] for t in PEND]}")

def defer_close(ex):
    ex=ex.copy()
    for _ in range(60):
        bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
        if not bad.any(): break
        ex=np.where(bad,np.minimum(ex+1,LAST),ex)
    return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))

def build(entries):
    """返回 trades_by_day(信号组可买事件), ctrl_by_day(同池无t+1过滤候选), funnel list."""
    trades,ctrl,funnel={},{},[]
    for f in entries:
        pool=pool_mask(f,require_c10=(f+10<=LAST))
        sig=np.where(pool&(R[f+1]>=np.where(ISST[f+1],0.048,0.095))&np.isfinite(C[f+1]))[0]
        en=f+2; o=O[en]; rel=o/C[f+1]-1
        entry_ok=np.isfinite(o)&(rel>-0.095)&(rel<0.095)
        ex,ok=defer_close(np.full(N,en+5,dtype=np.int32)); ok&=entry_ok
        def mk(i):
            ep=o[i]; sh=int(CAP//(ep*100))*100
            if sh<=0: return None
            return dict(en=en,ex=int(ex[i]),i=int(i),f=float(sh*ep/CAP),
                        r=float(C[ex[i],i]/ep-1),r_anchor=float(C[ex[i],i]/C[f+1,i]-1),
                        yr=int(yrs[f]),date=days[f])
        day=[x for x in (mk(i) for i in sig if ok[i]) if x]
        trades[f]=day
        ctrl[f]=[x for x in (mk(i) for i in np.where(pool)[0] if ok[i]) if x]
        funnel.append((days[f],int(pool.sum()),int(len(sig)),len(day),len(ctrl[f])))
    return trades,ctrl,funnel

def basket(cand,entries,seed,cost):
    rng=np.random.default_rng(seed); taken=[]; free=entries[0]
    for f in entries:
        if f+2<free or not cand.get(f): continue
        tr=dict(cand[f][int(rng.integers(len(cand[f])))]); taken.append(tr); free=tr["ex"]+1
    s=di["2021-01-04"]; eq=np.ones(LAST-s+1); cap=1.0; ti=0; cur=None
    for tt in range(s,LAST+1):
        while ti<len(taken) and taken[ti]["en"]==tt: cur=(taken[ti],cap); ti+=1
        if cur is not None:
            z,base=cur
            if tt<=z["ex"]:
                eq[tt-s]=base*(1-z["f"]+z["f"]*Cf[tt,z["i"]]/O[z["en"],z["i"]])
                if tt==z["ex"]: cap=base*(1+z["f"]*(z["r"]-cost)); eq[tt-s]=cap; cur=None
            else: cur=None; eq[tt-s]=cap
        else: eq[tt-s]=cap
    return eq,taken

def compound(taken,cost,yr_lo,yr_hi):
    fac=[1+t["f"]*(t["r"]-cost) for t in taken if yr_lo<=t["yr"]<=yr_hi]
    return float(np.prod(fac)) if fac else np.nan

# 472等权基准 (536口径) 至面板末日 + 至2026-11-30对照
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
S=di["2021-01-04"]
def turnover(end):
    months={}
    for t in range(S,end):
        idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
        w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
        tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
        months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
    return months
def base_curve(rate,end):
    months=turnover(end)
    eq=np.ones(end-S+1); v=1.0
    for i,t in enumerate(range(S,end+1)):
        v*=(1+r_b[t])
        if t==end or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
for end,lab in ((di["2026-11-30"],"to2026-11-30"),(LAST,f"to{days[LAST]}")):
    for rate in (0.0,0.0025,0.005,0.01):
        eq=base_curve(rate,end); pk=np.maximum.accumulate(eq)
        s1=eq[di["2023-12-29"]-S] if end>di["2023-12-29"] else np.nan
        print(f"BASE472 {lab} cost={rate:.2%} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-end={eq[-1]/s1:.4f}")
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0.0)+v
    return out
def tline(lab,ex):
    ex=np.asarray(ex,float); tt,pp=stats.ttest_1samp(ex,0)
    print(f"{lab}: n={len(ex)} mean={ex.mean()*100:.4f}% std={ex.std(ddof=1)*100:.4f}% t={tt:.3f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
    return tt

OLD=dict(med={0.0025:0.0049,0.005:0.0037,0.01:0.0022},p10=0.0016,p90=0.0141,mdd=-0.9968,
         seg=(0.0396,0.0954),wkt=-2.944,rand=0.1394,sig=717,buy=647,wks=198)
for lab,entries in (("REPRO",ENT_REPRO),("LATEST",ENT_LATEST)):
    trades,ctrl,funnel=build(entries)
    ev=[t for v in trades.values() for t in v]
    sig_tot=sum(x[2] for x in funnel); wks=sum(1 for x in funnel if x[3]>0)
    print(f"\n== {lab} entries={len(entries)} {days[entries[0]]}..{days[entries[-1]]} pool_stockweeks={sum(x[1] for x in funnel)} "
          f"signals={sig_tot} buyable={len(ev)} buyable_weeks={wks} ctrl_cand={sum(x[4] for x in funnel)}")
    if lab=="LATEST":
        for x in funnel[len(ENT_REPRO):]:
            day_ev=trades[di[x[0]]]
            print(f"ADDED_FRIDAY {x[0]} pool={x[1]} signals={x[2]} buyable={x[3]} ctrl={x[4]} "
                  f"event_r_entry_mean={np.mean([t['r'] for t in day_ev]):.4f}" if day_ev else
                  f"ADDED_FRIDAY {x[0]} pool={x[1]} signals={x[2]} buyable={x[3]} ctrl={x[4]}")
    for cost in (0.0025,0.005,0.01):
        runs=[basket(trades,entries,sd,cost) for sd in range(30)]
        fin=np.array([eq[-1] for eq,_ in runs])
        mdd=np.median([ (eq/np.maximum.accumulate(eq)-1).min() for eq,_ in runs])
        seg=[np.median([compound(tk,cost,a,b) for _,tk in runs]) for a,b in ((2021,2023),(2024,2026))]
        print(f"FULL {lab} cost={cost:.2%} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
              f"mdd_med={mdd:.4f} ntr_med={int(np.median([len(tk) for _,tk in runs]))} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f}"
              + (f" OLDmed={OLD['med'][cost]} diff={np.median(fin)-OLD['med'][cost]:+.4f}" if lab=="REPRO" else ""))
        if cost==0.005:
            yrs_med={y:float(np.median([compound(tk,cost,y,y) for _,tk in runs])) for y in range(2021,2027)}
            print(f"YEAR {lab} 0.5% trade-compound med: "+" ".join(f"{y}={v:.4f}" for y,v in yrs_med.items()))
            roll={f"{a}-{a+2}":float(np.median([compound(tk,cost,a,a+2) for _,tk in runs])) for a in range(2021,2025)}
            print(f"ROLL3Y {lab} 0.5% pseudo-OOS med: "+" ".join(f"{k}={v:.4f}" for k,v in roll.items()))
            curves=np.array([eq for eq,_ in runs])
    # 事件层 + 周t
    r=np.array([t["r"] for t in ev]); ra=np.array([t["r_anchor"] for t in ev])
    print(f"EVENT {lab} n={len(ev)} r_entry gross mean={r.mean():.4f} med={np.median(r):.4f} net0.5 mean={r.mean()-0.005:.4f} "
          f"hit_net={np.mean(r>0.005):.4f} r_anchor net0.5 mean={ra.mean()-0.005:.4f} med={np.median(ra)-0.005:.4f}")
    wk_ev=[np.mean([t["r"]-0.005 for t in trades[f]]) for f in entries if trades[f]]
    tline(f"WEEKLY_EVENT {lab} net0.5 vs 0",wk_ev)
    wk_pool=[np.mean([t["r"]-0.005 for t in ctrl[f]]) for f in entries if trades[f] and ctrl[f]]
    tline(f"WEEKLY_EVENT {lab} signal-minus-poolall paired",np.array(wk_ev[:len(wk_pool)])-np.array(wk_pool))
    # 随机对照篮子
    for cost in (0.0025,0.005,0.01):
        runs=[basket(ctrl,entries,1000+sd,cost) for sd in range(30)]
        fin=np.array([eq[-1] for eq,_ in runs])
        seg=[np.median([compound(tk,cost,a,b) for _,tk in runs]) for a,b in ((2021,2023),(2024,2026))]
        print(f"RANDOM_POOL {lab} cost={cost:.2%} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
              f"ntr_med={int(np.median([len(tk) for _,tk in runs]))} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f}"
              + (f" OLDmed={OLD['rand']} diff={np.median(fin)-OLD['rand']:+.4f}" if lab=="REPRO" and cost==0.005 else ""))
        if cost==0.005: rand_curves=np.array([eq for eq,_ in runs])
    # 篮子曲线周超额 vs 等权毛 / vs 随机 (536口径, 种子均值周log)
    dd=days[S+1:LAST+1]
    def wk_seedmean(cur):
        lr=np.diff(np.log(np.maximum(cur,1e-12)),axis=1)
        return np.array([list(weekly(dd,lr[i]).values()) for i in range(lr.shape[0])]).mean(0)
    wk=wk_seedmean(curves); wkr=wk_seedmean(rand_curves)
    wb=np.array(list(weekly(dd,np.diff(np.log(base_curve(0.0,LAST)))).values()))
    tline(f"WEEKLY_BASKET {lab}@0.5% vs BASE472_gross",wk-wb)
    tline(f"WEEKLY_BASKET {lab}@0.5% vs RANDOM_POOL@0.5%",wk-wkr)
# 未决周五信号记录 (不计终值)
for f in PEND:
    pool=pool_mask(f,require_c10=False)
    sig=np.where(pool&(R[f+1]>=np.where(ISST[f+1],0.048,0.095))&np.isfinite(C[f+1]))[0]
    en=f+2; rel=O[en]/C[f+1]-1
    buy=[int(i) for i in sig if np.isfinite(O[en,i]) and -0.095<rel[i]<0.095]
    print(f"PENDING friday={days[f]} pool={int(pool.sum())} t1lu_signals={len(sig)} entry_day={days[en]} entry_buyable={len(buy)} "
          f"exit_target_idx={en+5}>LAST={LAST} unresolved_not_in_terminal syms={[syms[i] for i in buy]}")
print(f"OLD_REF med05={OLD['med'][0.005]} p10={OLD['p10']} p90={OLD['p90']} mdd={OLD['mdd']} seg={OLD['seg']} wkt={OLD['wkt']} rand={OLD['rand']} sig={OLD['sig']} buy={OLD['buy']}/{OLD['wks']}wk (09/439/473)")
print("TRIALS 1 rule x2 windows(REPRO复现+LATEST延窗) x3 costs + 1 random control x2 windows x3 costs; zero new params, no threshold scan; rule family history ~43号16格+473邻域42格在先")
print("NOTE LATEST仅多3个周五(至2026-11-27, en+5可观测), 面板末日2026-12-08与旧跑相同、无2026-12-09后新面板(未核实外部); C[t+10]有限要求仅2026-11-27一周因超面板豁免; 滚动3年为参数冻结伪OOS, 池定义来自同样本诊断, 严格样本外未核实; 分钟开盘可成交性/滑点超成本部分/分红未核实. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
