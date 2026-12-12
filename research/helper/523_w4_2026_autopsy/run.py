"""523 W4观察名单降级复核:2026折0.9913原因拆解.

中心格全继承514/513/510/57/116,零新参数搜索:前日首板涨停且前2日未涨停,
rp60<=0.5,次日开盘落前收96-97%买,次日收盘卖(跌停/停牌顺延至首个可卖日),
单票1万整手占比f,30种子单票非重叠篮子.基线须复现0.5%终值中位3.7996,
滚动OOS(前3年9格选参测下1年)2026折须复现0.9913.
拆解(口径跑前固定):
 漏斗:开盘前候选(首板+rp60等)->开盘缺失/带下(<0.96)/带内/带上(>0.97)
       ->带内无可卖日剔除->事件;事件->篮子成交/同日多信号未抽中/持仓重叠挡住
       (后两类为30种子中位计数).
 跌停顺延:事件卖出日-(入场日+1)>0;逐顺延日分封跌停(R<=-9.5%)/停牌缺失;
       损失=实际收益-假设入场次日收盘卖收益(封板价不可执行,仅诊断),
       及篮子层强制次日收盘卖反事实终值(同为诊断).
 逐月/行情:2026逐月事件数/事件净均值(扣0.5%,未乘f)/篮子月终值中位
       (按入场月归组逐种子连乘)/主板等权月收益;状态切分=等权月收益正负、
       入场日前20日等权累计正负(事件层).
 对比:2024/2025/2026三折同口径并排.
判据对齐442满50笔标准(纸面满50笔净均值>=+0.40%且周t>=1.00维持,<=0退役),
不改规则;2026折为历史折非纸面样本,不直接触发退役线.
需本地v2面板 ~/workspace/18w-work.纸面研究,不下单.
"""
import os, hashlib, datetime as dt, time
from collections import Counter, defaultdict
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; di={x:i for i,x in enumerate(days)}
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
valid0=np.isfinite(C)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-L60)/np.maximum(H60-L60,1e-12)
S,E=di["2021-01-04"],di["2026-11-30"]; ND=E-S+1
print(f"WINDOW {days[S]}..{days[E]} ndays={ND}")
COSTS=np.array([0.0025,0.005,0.01]); NSEED=30
BANDS=[(0.955,0.965),(0.96,0.97),(0.965,0.975)]; RPS=[0.4,0.5,0.6]
CONFIGS=[(b,r) for b in BANDS for r in RPS]; CENTRE=((0.96,0.97),0.5)

# ---- 事件生成(514口径) + 漏斗分类 ----
base_by_day={}; funnel=defaultdict(Counter)   # funnel[year][stage]
for en in range(S,E):
    yr=int(days[en][:4])
    cnd=np.where(LU[en-1]&~LU[en-2]&main&valid[en-1]&~ISST[en-1]
                 &(Cf[en-1]>=3)&np.isfinite(rp60[en-1]))[0]
    lst=[]
    for i in cnd:
        if rp60[en-1,i]>0.5:
            funnel[yr]["cand_rp60_gt_0.5"]+=1; continue
        funnel[yr]["preopen_cand_rp60_le_0.5"]+=1
        if not np.isfinite(O[en,i]) or O[en,i]<=0:
            funnel[yr]["open_missing"]+=1; continue
        op=O[en,i]/Cf[en-1,i]
        if op<0.96: funnel[yr]["open_below_band"]+=1
        elif op>0.97: funnel[yr]["open_above_band"]+=1
        else: funnel[yr]["open_in_band"]+=1
        x=en+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]):
            if 0.96<=op<=0.97: funnel[yr]["in_band_no_sellable_day"]+=1
            continue
        p=O[en,i]; sh=int(10000//(p*100))*100; f=sh*p/10000 if sh>0 else 0.0
        lst.append((int(i),float(op),float(rp60[en-1,i]),x,float(C[x,i]/p-1),float(f)))
    if lst: base_by_day[en]=lst
def events(cfg):
    (lo,hi),rp=cfg; ev=[]
    for en,lst in base_by_day.items():
        for i,op,r,x,ret,f in lst:
            if lo<=op<=hi and r<=rp:
                ev.append(dict(en=en,ex=x,ret=ret,f=f,i=i,op=op))
    return ev
EV={cfg:events(cfg) for cfg in CONFIGS}
centre=EV[CENTRE]
print(f"FUNNEL centre_events={len(centre)} entry_days={len({c['en'] for c in centre})}")
for yr in range(2021,2027):
    fc=funnel[yr]; ev_y=[c for c in centre if int(days[c['en']][:4])==yr]
    print(f"FUNNEL_{yr} preopen_cand={fc['preopen_cand_rp60_le_0.5']} open_missing={fc['open_missing']} "
          f"below_band={fc['open_below_band']} in_band={fc['open_in_band']} above_band={fc['open_above_band']} "
          f"in_band_no_sellable={fc['in_band_no_sellable_day']} events={len(ev_y)} "
          f"entry_days={len({c['en'] for c in ev_y})} f_zero={sum(1 for c in ev_y if c['f']==0)} "
          f"band_fill_rate={len(ev_y)/max(fc['preopen_cand_rp60_le_0.5'],1):.4f}")

def basket(ev,s,e,costs=COSTS,curve=False,detail=False):
    by={}
    for c in ev:
        if s<=c["en"]<=e: by.setdefault(c["en"],[]).append(c)
    fin=np.zeros((NSEED,len(costs))); ntr=np.zeros(NSEED)
    curves=np.ones((NSEED,ND,len(costs))) if curve else None
    taken_all=[]; blocked_all=[]
    for sd in range(NSEED):
        rng=np.random.default_rng(sd); free=-1; taken=[]; blocked=Counter()
        for en in sorted(by):
            if en<=free:
                blocked["overlap_blocked"]+=len(by[en]); continue
            lst=by[en]; c=lst[int(rng.choice(len(lst)))]
            blocked["same_day_not_chosen"]+=len(lst)-1
            taken.append(c); free=c["ex"]
        taken_all.append(taken); blocked_all.append(blocked)
        ntr[sd]=len(taken); cap=np.ones(len(costs))
        if not curve:
            for c in taken: cap=cap*(1+c["f"]*(c["ret"]-costs))
            fin[sd]=cap; continue
        cur=None; ti=0
        for t in range(S,E+1):
            while ti<len(taken) and taken[ti]["en"]<=t and cur is None:
                cur=taken[ti]; ti+=1
            if cur is not None and t>=cur["en"]:
                if t>=cur["ex"]:
                    cap=cap*(1+cur["f"]*(cur["ret"]-costs)); curves[sd,t-S]=cap; cur=None
                else:
                    fac=(1+cur["ret"])*Cf[t,cur["i"]]/Cf[cur["ex"],cur["i"]]
                    curves[sd,t-S]=cap*(1+cur["f"]*(fac-1))
            else:
                curves[sd,t-S]=cap
        fin[sd]=cap
    out=[fin,ntr]
    if curve: out.append(curves)
    if detail: out += [taken_all,blocked_all]
    return tuple(out)

def med(a): return float(np.median(a))
def q(a,p): return float(np.percentile(a,p))
def mdd(eq): return float((eq/np.maximum.accumulate(eq)-1).min())
def tstat(x):
    x=np.asarray(x,float); return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float('nan')

# ---- 中心格全期 + 周曲线(P2) ----
fin_c,ntr_c,cur_c=basket(centre,S,E,curve=True)
print(f"CENTRE ntr_med={int(np.median(ntr_c))} events={len(centre)}")
for ci,lab in enumerate(["0.25%","0.5%","1%"]):
    print(f"CENTRE@{lab} term_med={med(fin_c[:,ci]):.4f} p10={q(fin_c[:,ci],10):.4f} p90={q(fin_c[:,ci],90):.4f}")
print(f"BASELINE_CHECK centre_0.5={med(fin_c[:,1]):.4f} expected=3.7996")
wk_key=[dt.date.fromisoformat(x).isocalendar()[:2] for x in days[S:E+1]]
last_idx={}
for i,k in enumerate(wk_key): last_idx[k]=i
wkeys=sorted(last_idx); wpos=np.array([last_idx[k] for k in wkeys])
wyear=np.array([int(days[S+i][:4]) for i in wpos])
def weekly_ret(c1):
    lv=c1[wpos]; prev=np.concatenate([[1.0],lv[:-1]]); return lv/prev-1
WK=np.array([[weekly_ret(cur_c[sd,:,ci]) for ci in range(3)] for sd in range(NSEED)])
def seg_years(wkret):
    eq=np.concatenate([[1.0],np.cumprod(1+wkret)]); yrs={}
    for y in range(2021,2027):
        idx=np.where(wyear==y)[0]
        yrs[y]=float(eq[idx[-1]+1]/eq[idx[0]]) if len(idx) else float('nan')
    return yrs[2021]*yrs[2022]*yrs[2023], yrs[2024]*yrs[2025]*yrs[2026], yrs
seg=np.array([seg_years(WK[sd,1])[:2] for sd in range(NSEED)])
yrs=np.array([[seg_years(WK[sd,1])[2][y] for y in range(2021,2027)] for sd in range(NSEED)])
mdd_w=np.array([mdd(np.concatenate([[1.0],np.cumprod(1+WK[sd,1])])) for sd in range(NSEED)])
wk_t=np.array([tstat(WK[sd,1]) for sd in range(NSEED)])
print(f"WEEKS n={len(wkeys)}")
print(f"CENTRE_WK@0.5% mdd_med={med(mdd_w):.4f} seg21-23_med={med(seg[:,0]):.4f} seg24-26_med={med(seg[:,1]):.4f} "
      f"years_med={'/'.join(f'{med(yrs[:,j]):.4f}' for j in range(6))} wk_t_med={med(wk_t):.2f}")

# ---- 对照:主板等权 + 同期随机(514口径) ----
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
months_turn={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
    tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
    months_turn[days[t][:7]]=months_turn.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq=np.ones(ND); v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=(1+r_b[t])
        if t==E or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months_turn.get(days[t][:7],0.0))
        eq[i]=v
    return eq
base_g,base_c=base_curve(0.0),base_curve(0.005)
wk_base=weekly_ret(base_g)
print(f"BASE_EW gross_term={base_g[-1]:.4f} mdd={mdd(base_g):.4f} cost0.5_term={base_c[-1]:.4f}")
print(f"DIFF centre_minus_EWgross weekly t_med={med(np.array([tstat(WK[sd,1]-wk_base) for sd in range(NSEED)])):.2f}")
rand_pool={}
for en in sorted({c['en'] for c in centre}):
    rand_pool[en]=np.where(main&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
def rand_events(seed):
    rng=np.random.default_rng(10000+seed); ev=[]
    for en,idx in rand_pool.items():
        i=int(idx[rng.integers(len(idx))]); x=en+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]): continue
        p=O[en,i]; sh=int(10000//(p*100))*100; f=sh*p/10000 if sh>0 else 0.0
        ev.append(dict(en=en,ex=x,ret=float(C[x,i]/p-1),f=float(f),i=i))
    return ev
rand_fin=[]; rand_wk=[]
for sd in range(NSEED):
    f1,_,cv=basket(rand_events(sd),S,E,curve=True)
    rand_fin.append(f1[sd]); rand_wk.append(weekly_ret(cv[sd,:,1]))
rand_fin=np.array(rand_fin); rand_wk=np.array(rand_wk)
print(f"RANDOM_SYNC@0.5% term_med={med(rand_fin[:,1]):.4f} p10={q(rand_fin[:,1],10):.4f} p90={q(rand_fin[:,1],90):.4f}")
print(f"DIFF centre_minus_RANDOM weekly t_med={med(np.array([tstat(WK[sd,1]-rand_wk[sd]) for sd in range(NSEED)])):.2f}")

# ---- 滚动OOS(514口径,复现2026折) ----
def yrange(y0,y1):
    s=di[[x for x in days if x[:4]==str(y0)][0]]; e=di[[x for x in days if x[:4]==str(y1)][-1]]
    return max(s,S),min(e,E)
folds=[((2021,2023),2024),((2022,2024),2025),((2023,2025),2026)]
sel_test=np.ones(NSEED); fold_med=[]
for (ty0,ty1),test_y in folds:
    ts,te=yrange(ty0,ty1); xs,xe=yrange(test_y,test_y)
    train_med={cfg:med(basket(EV[cfg],ts,te,costs=np.array([0.005]))[0][:,0]) for cfg in CONFIGS}
    chosen=max(CONFIGS,key=lambda c:train_med[c])
    fsel,nsel=basket(EV[chosen],xs,xe,costs=np.array([0.005]))
    sel_test*=fsel[:,0]; fold_med.append(med(fsel[:,0]))
    print(f"FOLD train{ty0}-{ty1} test{test_y} chosen_band={chosen[0]} chosen_rp60<={chosen[1]} "
          f"test_med={med(fsel[:,0]):.4f} test_p10={q(fsel[:,0],10):.4f} test_p90={q(fsel[:,0],90):.4f} ntr_med={int(np.median(nsel))}")
print(f"ROLLING_OOS spliced2024-26 term_med={med(sel_test):.4f} p10={q(sel_test,10):.4f} p90={q(sel_test,90):.4f} "
      f"fold_meds={'/'.join(f'{x:.4f}' for x in fold_med)}")
print(f"FOLD2026_CHECK med={fold_med[2]:.4f} expected=0.9913")

# ---- 拆解:2024/2025/2026三折同口径 ----
def defer_info(c):
    """顺延天数与逐日原因;假设次日收盘卖收益(诊断)."""
    en,ex,i=c["en"],c["ex"],c["i"]; dd=ex-(en+1)
    reasons=Counter()
    for x in range(en+1,ex):
        if not np.isfinite(C[x,i]): reasons["suspended_missing"]+=1
        elif valid[x,i] and R[x,i]<=-0.095: reasons["sealed_limit_down"]+=1
        else: reasons["other"]+=1
    hypo=float(C[en+1,i]/O[en,i]-1) if np.isfinite(C[en+1,i]) else float('nan')
    return dd,reasons,hypo

for yr in (2024,2025,2026):
    xs,xe=yrange(yr,yr)
    ev_y=[c for c in centre if xs<=c["en"]<=xe]
    fin_y,ntr_y,taken_all,blocked_all=basket(centre,xs,xe,
        costs=np.array([0.0,0.0025,0.005,0.01]),detail=True)
    net=np.array([c["ret"]-0.005 for c in ev_y]); gross=np.array([c["ret"] for c in ev_y])
    dd=np.array([defer_info(c)[0] for c in ev_y])
    reasons=Counter()
    for c in ev_y: reasons.update(defer_info(c)[1])
    def_ev=[c for c in ev_y if defer_info(c)[0]>0]
    deltas=np.array([c["ret"]-defer_info(c)[2] for c in def_ev if np.isfinite(defer_info(c)[2])])
    # 篮子反事实:强制入场次日收盘卖(封板不可执行,诊断);缺失者保持实际
    ev_hypo=[]
    for c in ev_y:
        h=defer_info(c)[2]
        ev_hypo.append(dict(c,ex=c["en"]+1,ret=h) if np.isfinite(h) else c)
    fin_hypo,_=basket(ev_hypo,xs,xe,costs=np.array([0.005]))
    taken_net_med=med(np.array([np.mean([c["ret"]-0.005 for c in tk]) if tk else np.nan for tk in taken_all]))
    taken_def_med=med(np.array([sum(1 for c in tk if defer_info(c)[0]>0) for tk in taken_all],dtype=float))
    print(f"AUTOPSY_{yr} events={len(ev_y)} entry_days={len({c['en'] for c in ev_y})} "
          f"ntr_med={int(np.median(ntr_y))} ntr_min={int(ntr_y.min())} ntr_max={int(ntr_y.max())} "
          f"same_day_not_chosen_med={med(np.array([b['same_day_not_chosen'] for b in blocked_all],dtype=float)):.1f} "
          f"overlap_blocked_med={med(np.array([b['overlap_blocked'] for b in blocked_all],dtype=float)):.1f}")
    print(f"AUTOPSY_{yr}_RET event_gross_mean={gross.mean()*100:.4f}% event_net_mean={net.mean()*100:.4f}% "
          f"event_net_median={np.median(net)*100:.4f}% event_win_net={np.mean(net>0):.4f} "
          f"taken_net_mean_med={taken_net_med*100:.4f}% "
          f"basket_term_med cost0/0.25/0.5/1%={med(fin_y[:,0]):.4f}/{med(fin_y[:,1]):.4f}/{med(fin_y[:,2]):.4f}/{med(fin_y[:,3]):.4f} "
          f"p10_0.5={q(fin_y[:,2],10):.4f} p90_0.5={q(fin_y[:,2],90):.4f} share_seeds_ge1={np.mean(fin_y[:,2]>=1):.4f}")
    print(f"AUTOPSY_{yr}_DEFER deferred_events={len(def_ev)}/{len(ev_y)} defer_days_total={int(dd.sum())} "
          f"defer_days_max={int(dd.max()) if len(dd) else 0} reasons={dict(reasons)} "
          f"taken_deferred_med={taken_def_med:.1f} "
          f"defer_delta_mean={(deltas.mean()*100 if len(deltas) else float('nan')):.4f}% "
          f"defer_delta_sum={(deltas.sum()*100 if len(deltas) else float('nan')):.4f}% "
          f"basket_forced_nextclose_term_med={med(fin_hypo[:,0]):.4f} (diagnostic, sealed price not executable)")

# ---- 2026逐月 + 行情状态 ----
xs,xe=yrange(2026,2026)
ev26=[c for c in centre if xs<=c["en"]<=xe]
_,_,taken26,_=basket(centre,xs,xe,costs=np.array([0.005]),detail=True)
ew_month={}
for t in range(S,E+1):
    ew_month[days[t][:7]]=ew_month.get(days[t][:7],1.0)*(1+r_b[t])
for mo in sorted({days[c['en']][:7] for c in ev26}):
    ev_m=[c for c in ev26 if days[c['en']][:7]==mo]
    net_m=np.array([c["ret"]-0.005 for c in ev_m])
    basket_m=[]
    for tk in taken26:
        v=1.0
        for c in tk:
            if days[c['en']][:7]==mo: v*=1+c["f"]*(c["ret"]-0.005)
        basket_m.append(v)
    print(f"MONTH_{mo} events={len(ev_m)} entry_days={len({c['en'] for c in ev_m})} "
          f"event_net_mean={net_m.mean()*100:.4f}% event_win={np.mean(net_m>0):.4f} "
          f"basket_month_term_med={med(np.array(basket_m)):.4f} ew_month_ret={(ew_month[mo]-1)*100:.4f}% "
          f"deferred={sum(1 for c in ev_m if defer_info(c)[0]>0)}")
# 无信号月份亦报等权
for mo in sorted(m for m in ew_month if m.startswith("2026")):
    if mo not in {days[c['en']][:7] for c in ev26}:
        print(f"MONTH_{mo} events=0 ew_month_ret={(ew_month[mo]-1)*100:.4f}%")
def regime_split(label,keyfn):
    groups=defaultdict(list)
    for c in ev26: groups[keyfn(c)].append(c["ret"]-0.005)
    for k in sorted(groups):
        a=np.array(groups[k])
        print(f"REGIME2026 {label}={k} events={len(a)} net_mean={a.mean()*100:.4f}% win={np.mean(a>0):.4f}")
regime_split("ew_month_sign",lambda c:"pos" if ew_month[days[c['en']][:7]]>=1 else "neg")
def prior20(c):
    en=c["en"]; return float(np.prod(1+r_b[max(S,en-20):en])-1)
regime_split("ew_prior20_sign",lambda c:"pos" if prior20(c)>=0 else "neg")
# 跌停广度(入场日主板封跌停家数)分档:0-9/10-29/>=30(跑前固定)
ld_count=np.array([int(np.sum(main&valid[t]&(R[t]<=-0.095))) for t in range(T)])
def ld_bucket(c):
    v=ld_count[c["en"]]; return "ld_0_9" if v<10 else ("ld_10_29" if v<30 else "ld_ge30")
regime_split("entry_day_limitdown_breadth",ld_bucket)
print(f"REGIME2026 ld_breadth_entry_days med={med(np.array([ld_count[c['en']] for c in ev26],dtype=float)):.1f} "
      f"max={max(ld_count[c['en']] for c in ev26)}")
# 2024/2025同状态对照(仅等权月正负)
for yr in (2024,2025):
    a,b=yrange(yr,yr); ev_y=[c for c in centre if a<=c["en"]<=b]
    for sgn in ("pos","neg"):
        sel=[c["ret"]-0.005 for c in ev_y if (ew_month[days[c['en']][:7]]>=1)==(sgn=="pos")]
        if sel:
            arr=np.array(sel)
            print(f"REGIME{yr} ew_month_sign={sgn} events={len(arr)} net_mean={arr.mean()*100:.4f}% win={np.mean(arr>0):.4f}")

# ---- 2026最差/最好事件(事件层) ----
ev26_sorted=sorted(ev26,key=lambda c:c["ret"])
for tag,sel in (("WORST10",ev26_sorted[:10]),("BEST10",ev26_sorted[-10:][::-1])):
    for c in sel:
        dd,rs,_=defer_info(c)
        print(f"{tag}_2026 {days[c['en']]} {syms[c['i']]} op={c['op']:.4f} gross_ret={c['ret']*100:.4f}% "
              f"net={100*(c['ret']-0.005):.4f}% f={c['f']:.4f} defer_days={dd} exit={days[c['ex']]}")
# 集中度:去掉最好5%事件后2026事件净均值;最高3月贡献(篮子月log)
net26=np.sort(np.array([c["ret"]-0.005 for c in ev26]))
k=max(1,int(np.ceil(0.05*len(net26))))
print(f"CONC_2026 drop_best5pct_events k={k} net_mean_rest={net26[:-k].mean()*100:.4f}% "
      f"drop_worst5pct net_mean_rest={net26[k:].mean()*100:.4f}%")
print("TRIALS zero new param search; centre/folds inherited 514/513, autopsy splits fixed in docstring; "
      "historical cumulative ~15000 param sets (LESSONS) not erased")
print("NOTE 2026 fold ends 2026-11-30 not full year; forced-next-close is diagnostic only (sealed limit-down "
      "price not executable); Cf split-adjusted only, dividend unverified; slippage beyond cost unverified; "
      "earnings-loss filter no field unverified; EW is main-board equal-weight proxy not index. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
