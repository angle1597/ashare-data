#!/usr/bin/env python3
"""2418 冷门退出顺延审计: 持10日退出遇跌停封死/停牌顺延频率/天数/顺延段收益。

冻结口径: 复用2410冷门62八槽canonical (2394/2404-2408), 不改规则/不扫阈值/不换分半。
 主板前缀600/601/603/605/000/001/002/003含退市,逐日真实isST剔除;
 elig限(半)宇宙 traded/nhist>=120/bad60==0/r20,off60有限/raw>=3/amt_raw>0;
 候选 r20分位>0.6 且 amt_raw分位<=0.2 且 off60分位<=0.2 (elig<300跳过);
 大盘门above[s]=全主板等权>20日均线, s信号->t=s+1开盘入场(开盘涨幅<9.5%可成交,
 候选先过滤可成交再rng((seed,t))抽); 8槽各1/8不重复持有, 每日先入场后退出,
 持10日 t+10收盘卖(跌停封死dnS/未交易顺延, 期末e0强制), 截尾累乘价P,
 成本往返卖出cap*=(1+r-cost), T+1可执行, seeds0..29, 成本0.25/0.5/1%三档(主判0.5%)。
 奇偶=代码末位(奇1761/偶1685全面板;主板奇/偶见FUNNEL),分位/随机池/等权限同(半)宇宙。
验收 assert 终值中位 全3.5119/2.8759/1.9273 奇2.1297/1.8033/1.2971 偶2.5594/2.2007/1.6375
 及随机@0.5% 全1.0585/奇0.8757/偶0.9612 (2410/2394)。

顺延定义(事前写定):
 planned=entry+10; actual=引擎实际退出日; defer=actual-planned(>=0,已平仓笔)。
 defer>0为顺延笔。阻断条件=引擎原样: t>=planned且非(traded且非dnS)且t<e0则不卖;
  dnS=traded且R<=-9.5%且Cf<=Lf*1.001(跌停封死代理); 非traded=停牌/无量代理。
  两因互斥(dnS要求traded)。计划日成因 + 顺延阻断日(planned..actual-1)逐日成因计数。
  期末强制: actual==e0且当日仍阻断者单列。planned>e0未平仓(open,盯市)不入已平仓分母,单列。
顺延段收益 seg=P[actual]/P[planned]-1 (P截尾累乘价,同引擎;停牌日Cf前填R=0,
  故计划日停牌时P[planned]为最后成交价水平,seg只含复牌后变动)。非顺延seg=0。
  报顺延笔seg分布(逐种子中位/p10/p90 + 池化30种子重复计附带)与log贡献。
反事实CF(会计口径,非可执行策略): 顺延笔改按计划日价强制卖 r_cf=P[planned]/ent_adj-1
  (跌停日即跌停价水平;停牌日为陈旧价,现实不可成交,故CF是上界式对照),
  因子(1+r_cf-cost)替换实际因子,其余笔/槽位/入场日不变(不重选股、不释放槽位提前入场),
  终值=8槽均值(期末盯市原样)。报CF终值中位/p10/p90、CF/实际比、差。
对照: 随机mask=同(半)宇宙elig同门同可成交同八槽持10日,同算顺延率/天数/seg/CF比;
 等权=同(半)宇宙main&traded&~bad日均Rc复利未扣成本,只作锚。滚动OOS本项未做。
判据(事前): 主判0.5%奇/偶分别看: CF/实际终值中位比>=0.90且顺延率<10% => 终值对顺延
 口径依赖低; 比0.75-0.90或顺延率10-20% => 中等依赖; 比<0.75或CF终值<=1<实际
 => 高依赖(终值靠顺延段撑)。seg均值/中位符号只作方向说明,不单独定级。
试验数: 3宇宙x2maskx30种子x3成本并行; 参数搜索=0 阈值扫描=0 分半=1。纸面,不动真钱。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw
HERE=os.path.dirname(os.path.abspath(__file__)); W=os.path.expanduser("~/workspace/18w-work")
F1=f"{W}/data/cache_full5_v2.npz"; F2=f"{W}/bs_aligned_v2.npz"; LINES=[]
def log(*a):
    s=" ".join(str(x) for x in a); LINES.append(s); print(s,flush=True)
for f,exp in ((F1,"d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
              (F2,"9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h=hashlib.sha256()
    with open(f,"rb") as fh:
        for chunk in iter(lambda:fh.read(1<<20),b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}"); assert h.hexdigest()==exp
d=np.load(F1,allow_pickle=True); O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(F2,allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); RAW=bs["close_bs"].astype(float); AMTBS=bs["amt"].astype(float)
T,N=C.shape; yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity=np.array([int(s[-1])%2 for s in syms]); traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
s0=days.index("2021-01-04"); e0=days.index("2026-11-30")
COSTS=(0.0025,0.005,0.01); UNIV=[("full",None),("odd",1),("even",0)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())} main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())}")
log("TRIALS 3univx2maskx30seedsx3costs_parallel param_search=0 threshold_scan=0 split=code_last_digit_only")
log("DEF defer=actual-(entry+10) dnS=traded&R<=-9.5%&Cf<=Lf*1.001 nottraded=suspension_proxy seg=P[actual]/P[planned]-1 CF=force_sell_at_P[planned]_accounting_only")
def pmask(par): return np.ones(N,bool) if par is None else (parity==par)
def eqw_curve(par):
    m=main&pmask(par)[None,:]&traded&~bad
    mr=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr,np.cumprod(1+mr[s0:e0+1])
m_gate=main&traded&~bad&(np.arange(T)[:,None]>0)
mret_g=np.array([Rc[t,m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret_g); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
EQW={}
for uname,par in UNIV:
    mr,ec=eqw_curve(par); ext=np.concatenate([[1.0],ec]); ey={}
    for y in range(2021,2027):
        idx=[i for i in range(s0,e0+1) if yrs[i]==y]; ey[y]=float(np.prod(1+mr[idx[0]:idx[-1]+1]))
    EQW[uname]=dict(curve=ec,terminal=float(ec[-1]),mdd=float((ext/np.maximum.accumulate(ext)-1).min()),years=ey)
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f} years="+" ".join(f"{y}={ey[y]:.4f}" for y in ey))
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig_base=(traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)
           &main&(~ISST)&np.isfinite(RAW)&(RAW>=3)&(amt_raw>0))
def pct_within(x,elig_):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig_[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
P=np.cumprod(1+Rc,axis=0)
with np.errstate(invalid="ignore",divide="ignore"):
    open_gap=np.full_like(C,np.nan); open_gap[1:]=O[1:]/Cf[:-1]-1
tradable_entry=traded&np.isfinite(O)&(O>0)&np.isfinite(open_gap)&(open_gap<0.095)
def cands_by_entry(mask_):
    cands=[None]*T
    for t in range(s0,e0):
        s=t-1
        if not above[s]: continue
        idx=np.where(mask_[s]&tradable_entry[t])[0]
        if len(idx): cands[t]=idx
    return cands
def run_cold(cands_,K=8,Hd=10,nsim=30):
    nc=len(COSTS); curves=[]; stats_l=[]
    for k in range(nsim):
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent_adj=[0.0]*K; exd=[0]*K; ent_t=[0]*K
        eq=np.zeros((e0-s0+1,nc)); trades=[]
        for t in range(s0,e0+1):
            if t<e0 and cands_[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cands_[t] if int(i) not in held]
                    rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                    for j,i in zip(free,cl):
                        hold[j]=i; exd[j]=t+Hd; ent_t[j]=t; ent_adj[j]=P[t-1,i]*O[t,i]/Cf[t-1,i]
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e0):
                    r=P[t,i]/ent_adj[j]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1
                    trades.append(dict(slot=j,entry=int(ent_t[j]),planned=int(exd[j]),exit=int(t),
                                       i=int(i),r=float(r),ent_adj=float(ent_adj[j])))
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/ent_adj[j]
            eq[t-s0]=v.sum(0)
        open_mark=[float(P[e0,hold[j]]/ent_adj[j]) if hold[j]>=0 else 1.0 for j in range(K)]
        open_trades=[dict(slot=j,entry=int(ent_t[j]),planned=int(exd[j]),i=int(hold[j])) for j in range(K) if hold[j]>=0]
        curves.append(eq)
        stats_l.append(dict(ntr=len(trades),trades=trades,open_mark=open_mark,
                            n_open=len(open_trades),open_trades=open_trades,
                            hold_days=int(sum(x["exit"]-x["entry"] for x in trades))))
    return np.array(curves),stats_l

# ---- 顺延统计 ----
def enrich(tr):
    """逐笔补 defer/成因/seg/r_cf。"""
    out=[]
    for x in tr:
        i,pl,ac=x["i"],x["planned"],x["exit"]; defer=ac-pl
        assert defer>=0 and pl<=e0
        seg=float(P[ac,i]/P[pl,i]-1) if defer>0 else 0.0
        r_cf=float(P[pl,i]/x["ent_adj"]-1)
        cause_pl="none"
        if defer>0: cause_pl="dnS" if dnS[pl,i] else ("nottraded" if not traded[pl,i] else "OTHER")
        blk_dn=int(sum(1 for t in range(pl,ac) if dnS[t,i]))
        blk_nt=int(sum(1 for t in range(pl,ac) if not traded[t,i]))
        blk_other=defer-blk_dn-blk_nt
        forced_end=bool(ac==e0 and defer>0 and not (traded[ac,i] and not dnS[ac,i]))
        out.append(dict(**x,defer=int(defer),seg=seg,r_cf=r_cf,cause_pl=cause_pl,
                        blk_dn=blk_dn,blk_nt=blk_nt,blk_other=int(blk_other),
                        forced_end=forced_end,planned_year=int(yrs[pl])))
    return out
def defer_stats(stats_l,cost):
    per=[]
    for st in stats_l:
        tr=enrich(st["trades"]); n=len(tr)
        df=np.array([x["defer"] for x in tr]); dmask=df>0
        seg=np.array([x["seg"] for x in tr]); segd=seg[dmask]
        # CF终值: 槽内log和替换
        lg=np.log1p(np.array([x["r"] for x in tr])-cost)
        lg_cf=np.log1p(np.array([x["r_cf"] for x in tr])-cost)
        slot=np.array([x["slot"] for x in tr])
        term=float(np.mean([np.exp(lg[slot==j].sum())*st["open_mark"][j] for j in range(8)]))
        term_cf=float(np.mean([np.exp(lg_cf[slot==j].sum())*st["open_mark"][j] for j in range(8)]))
        dlog=float((lg-lg_cf).sum())  # 顺延段对总log和的贡献(非顺延为0)
        per.append(dict(n=n,n_defer=int(dmask.sum()),defer_share=float(dmask.mean()),
            defer_mean_all=float(df.mean()),defer_mean_cond=float(df[dmask].mean()) if dmask.any() else 0.0,
            defer_max=int(df.max()),defer_p90_all=float(np.percentile(df,90)),
            share_ge2=float((df>=2).mean()),share_ge3=float((df>=3).mean()),share_ge5=float((df>=5).mean()),
            cause_dn_share=float(np.mean([x["cause_pl"]=="dnS" for x in tr if x["defer"]>0])) if dmask.any() else 0.0,
            cause_nt_share=float(np.mean([x["cause_pl"]=="nottraded" for x in tr if x["defer"]>0])) if dmask.any() else 0.0,
            blk_dn_days=int(sum(x["blk_dn"] for x in tr)),blk_nt_days=int(sum(x["blk_nt"] for x in tr)),
            blk_other_days=int(sum(x["blk_other"] for x in tr)),
            forced_end_n=int(sum(x["forced_end"] for x in tr)),
            seg_mean_cond=float(segd.mean()) if len(segd) else 0.0,
            seg_med_cond=float(np.median(segd)) if len(segd) else 0.0,
            seg_p10_cond=float(np.percentile(segd,10)) if len(segd) else 0.0,
            seg_p90_cond=float(np.percentile(segd,90)) if len(segd) else 0.0,
            seg_pos_share=float((segd>0).mean()) if len(segd) else 0.0,
            seg_min_cond=float(segd.min()) if len(segd) else 0.0,
            seg_max_cond=float(segd.max()) if len(segd) else 0.0,
            seg_log_sum=float(np.log1p(segd).sum()) if len(segd) else 0.0,
            dlog_total=dlog,term=term,term_cf=term_cf,
            cf_ratio=float(term_cf/term),cf_diff=float(term_cf-term)))
    agg={}
    for k in per[0]:
        vals=np.array([p[k] for p in per],float)
        agg[k]=dict(med=float(np.median(vals)),p10=float(np.percentile(vals,10)),p90=float(np.percentile(vals,90)))
    return agg,per
def pooled_defer(stats_l):
    tr=[]
    for st in stats_l: tr+=enrich(st["trades"])
    df=np.array([x["defer"] for x in tr]); seg=np.array([x["seg"] for x in tr]); dm=df>0
    dist={str(k):int((df==k).sum()) for k in range(0,11)}; dist["11+"]=int((df>=11).sum())
    by_year={}
    for y in range(2021,2027):
        sel=[x for x in tr if x["planned_year"]==y]
        if sel: by_year[str(y)]=dict(n=len(sel),defer_share=float(np.mean([x["defer"]>0 for x in sel])),
            seg_mean_cond=float(np.mean([x["seg"] for x in sel if x["defer"]>0])) if any(x["defer"]>0 for x in sel) else 0.0)
    return dict(n_pooled=len(tr),n_defer_pooled=int(dm.sum()),defer_share_pooled=float(dm.mean()),
        defer_dist=dist,defer_max=int(df.max()),
        cause_pl_counts={c:int(sum(1 for x in tr if x["cause_pl"]==c)) for c in ("dnS","nottraded","OTHER")},
        blk_days=dict(dnS=int(sum(x["blk_dn"] for x in tr)),nottraded=int(sum(x["blk_nt"] for x in tr)),
                      other=int(sum(x["blk_other"] for x in tr))),
        forced_end_pooled=int(sum(x["forced_end"] for x in tr)),
        seg_cond=dict(mean=float(seg[dm].mean()),med=float(np.median(seg[dm])),
            p1=float(np.percentile(seg[dm],1)),p5=float(np.percentile(seg[dm],5)),
            p10=float(np.percentile(seg[dm],10)),p25=float(np.percentile(seg[dm],25)),
            p75=float(np.percentile(seg[dm],75)),p90=float(np.percentile(seg[dm],90)),
            p95=float(np.percentile(seg[dm],95)),p99=float(np.percentile(seg[dm],99)),
            min=float(seg[dm].min()),max=float(seg[dm].max()),
            pos_share=float((seg[dm]>0).mean()),lt_10=float((seg[dm]<-0.10).mean()),
            gt10=float((seg[dm]>0.10).mean())),
        by_planned_year=by_year)

# ---- P2汇总(2410原样) ----
dts=days[s0:e0+1]
wk=pd.Series(dts).str[:4]+"-"+pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS=list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext=np.hstack([np.ones((len(curves),1)),curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def seg_year_curve(cur):
    segs,yrs_out=[],[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur)); segs.append(float(np.median(cur[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur)); yrs_out.append(float(np.median(cur[:,idx[-1]]/base)))
    return segs,yrs_out
def summarize(uname,by,rby):
    out={"costs":{}}; w_eqw=weekly(EQW[uname]["curve"][None,:])[0]
    for cost in COSTS:
        cur=by[cost]; fin=cur[:,-1]; ext=np.hstack([np.ones((len(cur),1)),cur])
        mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1); w=weekly(cur); wr=weekly(rby[cost]); rfin=rby[cost][:,-1]
        segs,yrs_out=seg_year_curve(cur)
        rec=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),
            mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yrs_out,
            wk_t_vs0_med=float(np.median([stats.ttest_1samp(w[k],0).statistic for k in range(len(cur))])),
            wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w[k],w_eqw).statistic for k in range(len(cur))])),
            eqw_terminal=EQW[uname]["terminal"],diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
            rand_med=float(np.median(rfin)),rand_p10=float(np.percentile(rfin,10)),rand_p90=float(np.percentile(rfin,90)),
            rand_inc=float(np.median(fin)-np.median(rfin)),
            wk_t_vsRAND_med=float(np.median([stats.ttest_rel(w[k],wr[k]).statistic for k in range(len(cur))])))
        out["costs"][str(cost)]=rec
        log(f"COLD62 {uname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs="+",".join(f"{2021+i}:{y:.4f}" for i,y in enumerate(yrs_out))+
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} rand_med={rec['rand_med']:.4f} "
            f"rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} rand_inc={rec['rand_inc']:+.4f} "
            f"wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
    return out
EXPECT={"full":[3.5119,2.8759,1.9273],"odd":[2.1297,1.8033,1.2971],"even":[2.5594,2.2007,1.6375]}
EXPECT_RAND05={"full":1.0585,"odd":0.8757,"even":0.9612}
results=dict(task="2418 冷门退出顺延审计",panel=dict(T=T,N=N,first=days[0],last=days[-1],
    main=int(main.sum()),nav_start=days[s0],nav_end=days[e0]),costs=list(COSTS),nweeks=len(GROUPS),
    eqw={u:dict(terminal=EQW[u]["terminal"],mdd=EQW[u]["mdd"],
        years={str(y):EQW[u]["years"][y] for y in EQW[u]["years"]}) for u,_ in UNIV},
    rolling_oos="未核实（本项未做; 2404奇/偶滚动拼接为既有记录）",univ={})
sig_days=list(range(s0-1,e0-1)); gate_open=int(sum(1 for s in sig_days if above[s]))
for uname,par in UNIV:
    pm=pmask(par); elig=elig_base&pm[None,:]
    mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
    log(f"FUNNEL COLD62 {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    curves,st=run_cold(cands_by_entry(mask)); rcurves,rst=run_cold(cands_by_entry(elig))
    by={c:curves[:,:,i] for i,c in enumerate(COSTS)}; rby={c:rcurves[:,:,i] for i,c in enumerate(COSTS)}
    log(f"SELECTED COLD62 {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} open_slots_med={np.median([x['n_open'] for x in st]):.0f} "
        f"hold_days_med={np.median([x['hold_days'] for x in st]):.0f} "
        f"slot_day_occupancy_med={np.median([x['hold_days'] for x in st])/(8*(e0-s0+1)):.4f}")
    summ=summarize(uname,by,rby)
    for i,c in enumerate(COSTS):
        assert round(summ["costs"][str(c)]["med"],4)==EXPECT[uname][i],f"acceptance {uname} {c}"
    assert round(summ["costs"]["0.005"]["rand_med"],4)==EXPECT_RAND05[uname]
    log(f"ACCEPTANCE {uname} terminals+rand05 reproduced 2410 OK")
    entry=dict(summary=summ,defer={},rand_defer={},pooled={},rand_pooled={})
    for label,stats_l,cur_by,key in (("cold",st,by,"defer"),("rand",rst,rby,"rand_defer")):
        for c in COSTS:
            agg,per=defer_stats(stats_l,c)
            err=max(abs(per[k]["term"]-cur_by[c][k,-1]) for k in range(30)); assert err<1e-9,err
            entry[key][str(c)]=agg; m=lambda kk:agg[kk]["med"]
            log(f"DEFER {uname} {label} cost={c} n_med={m('n'):.0f} n_defer_med={m('n_defer'):.1f} "
                f"defer_share_med={m('defer_share'):.4f} defer_share_p10={agg['defer_share']['p10']:.4f} defer_share_p90={agg['defer_share']['p90']:.4f} "
                f"defer_mean_all_med={m('defer_mean_all'):.4f} defer_mean_cond_med={m('defer_mean_cond'):.4f} "
                f"defer_max_med={m('defer_max'):.0f} share_ge2_med={m('share_ge2'):.4f} share_ge3_med={m('share_ge3'):.4f} share_ge5_med={m('share_ge5'):.4f}")
            log(f"CAUSE {uname} {label} cost={c} cause_dn_share_of_defer_med={m('cause_dn_share'):.4f} "
                f"cause_nt_share_of_defer_med={m('cause_nt_share'):.4f} blk_dn_days_med={m('blk_dn_days'):.0f} "
                f"blk_nt_days_med={m('blk_nt_days'):.0f} blk_other_days_med={m('blk_other_days'):.0f} forced_end_n_med={m('forced_end_n'):.1f}")
            log(f"SEG {uname} {label} cost={c} seg_mean_cond_med={m('seg_mean_cond'):+.4f} seg_med_cond_med={m('seg_med_cond'):+.4f} "
                f"seg_p10_cond_med={m('seg_p10_cond'):+.4f} seg_p90_cond_med={m('seg_p90_cond'):+.4f} "
                f"seg_pos_share_med={m('seg_pos_share'):.4f} seg_min_cond_med={m('seg_min_cond'):+.4f} seg_max_cond_med={m('seg_max_cond'):+.4f} "
                f"seg_log_sum_med={m('seg_log_sum'):+.4f} dlog_total_med={m('dlog_total'):+.4f}")
            log(f"CF {uname} {label} cost={c} term_med={m('term'):.4f} term_cf_med={m('term_cf'):.4f} "
                f"term_cf_p10={agg['term_cf']['p10']:.4f} term_cf_p90={agg['term_cf']['p90']:.4f} "
                f"cf_ratio_med={m('cf_ratio'):.4f} cf_ratio_p10={agg['cf_ratio']['p10']:.4f} cf_ratio_p90={agg['cf_ratio']['p90']:.4f} "
                f"cf_diff_med={m('cf_diff'):+.4f} recon_err_max={err:.2e}")
    for label,stats_l,key in (("cold",st,"pooled"),("rand",rst,"rand_pooled")):
        ps=pooled_defer(stats_l); entry[key]=ps; sc=ps["seg_cond"]
        log(f"POOLED {uname} {label} n={ps['n_pooled']} n_defer={ps['n_defer_pooled']} defer_share={ps['defer_share_pooled']:.4f} "
            f"defer_max={ps['defer_max']} dist="+" ".join(f"{k}:{v}" for k,v in ps["defer_dist"].items())+
            f" cause_pl dnS={ps['cause_pl_counts']['dnS']} nottraded={ps['cause_pl_counts']['nottraded']} OTHER={ps['cause_pl_counts']['OTHER']} "
            f"blk_days dnS={ps['blk_days']['dnS']} nottraded={ps['blk_days']['nottraded']} other={ps['blk_days']['other']} "
            f"forced_end={ps['forced_end_pooled']}")
        log(f"POOLEDSEG {uname} {label} seg_cond mean={sc['mean']:+.4f} med={sc['med']:+.4f} p1={sc['p1']:+.4f} p5={sc['p5']:+.4f} "
            f"p10={sc['p10']:+.4f} p25={sc['p25']:+.4f} p75={sc['p75']:+.4f} p90={sc['p90']:+.4f} p95={sc['p95']:+.4f} p99={sc['p99']:+.4f} "
            f"min={sc['min']:+.4f} max={sc['max']:+.4f} pos_share={sc['pos_share']:.4f} lt-10={sc['lt_10']:.4f} gt10={sc['gt10']:.4f}")
        log(f"POOLEDYEAR {uname} {label} "+" ".join(
            f"{y}:n={v['n']},share={v['defer_share']:.4f},segmean={v['seg_mean_cond']:+.4f}"
            for y,v in ps["by_planned_year"].items()))
    # open单列
    opens=[x for st_ in st for x in st_["open_trades"]]
    log(f"OPEN {uname} cold open_pooled={len(opens)} planned_gt_e0={sum(1 for x in opens if x['planned']>e0)} "
        f"planned_le_e0={sum(1 for x in opens if x['planned']<=e0)}")
    entry["open_pooled"]=len(opens)
    results["univ"][uname]=entry
log("ROLLING_OOS 未核实（本项未做; 2404奇拼接1.3238/偶1.9874为既有记录）")
log("DONE")
with open(f"{HERE}/results.json","w") as fh: json.dump(results,fh,ensure_ascii=False,indent=2,default=float)
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
