#!/usr/bin/env python3
"""5199 62池换手与交易次数: 冻结3071/5017爆发日版逐笔口径(5193/5194同源).
主板/含退市/PIT isST/上市>=120日/价>=3/近60日无|单日|>25%; 候选=20日涨幅分位>0.6
+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2; T信号/T+1收盘买(复核资格/有成交/
非封涨停)/8槽等权/持10日收盘卖/封跌停停牌顺延/信号日候选>20爆发日不进槽/无大盘门/30种子0-29.
原62_cold_final D+门2.535x已作废不用; 基线对账3071/5017终值中位2.7307@0.5%.
本项只审计换手/持有/涨跌停未成交, 不扫参数, formal_pass=0.
换手定义: 单边买入换手=sum(入场槽现金/入场日入场前NAV); 卖出换手=sum(离场市值/离场日离场前NAV);
NAV按0.5%成本列槽位市值计; 年化=全期累计/(交易日数/252). 两边换手=买+卖.
未成交定义: 入场侧=信号候选在T+1因封涨停(luS)/无成交/失格被剔的候选-股-日占比(引擎只从可执行池抽,
无真实挂单, 故为候选漏斗口径, 非订单未成交率); 离场侧=到期日因封跌停/停牌顺延的尝试日与笔数占比.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz.
"""
import os, datetime as dt
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
COSTS=[0.0025,0.005,0.01]; CI=1  # 0.5%列计NAV/换手

def run(start="2021-01-04",end="2026-11-30",nsim=30,curve=False,detail=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=0; sigdays=0
    # 入场漏斗(与种子无关): 信号日t-1候选 -> T+1=t可执行性
    fun=dict(sig_cand=0,burst_cand=0,nonburst_cand=0,exec_cand=0,lu_excl=0,untraded_excl=0,
             inelig_excl=0,lu_or_untraded=0,days_sig=0,days_all_excl=0,days_all_excl_lu=0)
    dayinfo={}
    for t in range(s,e):
        sigdays+=1
        sig=np.where(mask[t-1])[0]; ns=len(sig); fun["sig_cand"]+=ns
        if ns>20:
            burst+=1; fun["burst_cand"]+=ns; dayinfo[t]=(ns,0,0); continue
        fun["nonburst_cand"]+=ns
        if ns: fun["days_sig"]+=1
        ex=traded[t,sig]&~luS[t,sig]&elig[t,sig]
        lu=luS[t,sig]; un=~traded[t,sig]; ine=~elig[t,sig]
        fun["exec_cand"]+=int(ex.sum()); fun["lu_excl"]+=int(lu.sum())
        fun["untraded_excl"]+=int(un.sum()); fun["inelig_excl"]+=int(ine.sum())
        fun["lu_or_untraded"]+=int((lu|un).sum())
        if ns and not ex.any():
            fun["days_all_excl"]+=1
            if lu.any(): fun["days_all_excl_lu"]+=1
        idx=sig[ex]
        dayinfo[t]=(ns,int(ex.sum()),int(lu.sum()))
        if len(idx): cands[t]=idx
    nc=len(COSTS); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); curves=[]
    per=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc))
        st=dict(buys=0,sells=0,hold_days=[],defer_days=0,defer_dn=0,defer_untraded=0,
                trades_deferred=0,forced_end=0,exit_attempts=0,buy_turn=0.0,sell_turn=0.0,
                slot_days_occ=0,free_opp=0,unfilled_slots=0,unfilled_pool_empty=0,
                buy_turn_by_year={},buys_by_year={})
        deferred_flag=[False]*8
        for t in range(s,e+1):
            # 离场前NAV(0.5%列市值)
            def nav_now():
                tot=0.0
                for j in range(8):
                    i=hold[j]
                    tot+=cap[j,CI]*(P[t,i]/P[ent[j],i] if i>=0 else 1.0)
                return tot
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j]:
                    st["exit_attempts"]+=1
                    if traded[t,i] and not dnS[t,i] or t==e:
                        nav=nav_now(); marked=cap[j,CI]*P[t,i]/P[ent[j],i]
                        st["sell_turn"]+=marked/nav if nav>0 else 0
                        if t==e and not (traded[t,i] and not dnS[t,i]): st["forced_end"]+=1
                        r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS))
                        st["sells"]+=1; st["hold_days"].append(t-ent[j])
                        if deferred_flag[j]: st["trades_deferred"]+=1
                        hold[j]=-1; deferred_flag[j]=False
                    else:
                        st["defer_days"]+=1; deferred_flag[j]=True
                        if dnS[t,i]: st["defer_dn"]+=1
                        if not traded[t,i]: st["defer_untraded"]+=1
            if t<e:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    st["free_opp"]+=len(free)
                    filled=0
                    if cands[t] is not None:
                        held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                        nav=nav_now()
                        for j,i in zip(free,pick):
                            frac=cap[j,CI]/nav if nav>0 else 0
                            st["buy_turn"]+=frac; st["buys"]+=1; filled+=1
                            y=days[t][:4]
                            st["buy_turn_by_year"][y]=st["buy_turn_by_year"].get(y,0.0)+frac
                            st["buys_by_year"][y]=st["buys_by_year"].get(y,0)+1
                            hold[j]=int(i); ent[j]=t; exd[j]=t+10; deferred_flag[j]=False
                    st["unfilled_slots"]+=len(free)-filled
                    if filled==0: st["unfilled_pool_empty"]+=len(free)
            st["slot_days_occ"]+=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0)
        if curve: curves.append(eq)
        per.append(st)
    return dict(fin=fin,mdd=mdd,burst=burst,sigdays=sigdays,s=s,e=e,fun=fun,per=per,
                curves=np.array(curves) if curve else None)

def med_p(x): x=np.array(x,float); return np.median(x),np.percentile(x,10),np.percentile(x,90)
def show(tag,o,detail=False):
    nd=o['e']-o['s']+1; yrs=nd/252
    sells=[p['sells'] for p in o['per']]; buys=[p['buys'] for p in o['per']]
    print(f"[{tag}] days={nd} years252={yrs:.4f} burst_days={o['burst']}/{o['sigdays']} "
          f"buys_med={np.median(buys):.0f} sells_med={np.median(sells):.0f} "
          f"trades_per_year_med={np.median(sells)/yrs:.2f} per_slot_year={np.median(sells)/yrs/8:.2f}")
    for ci,c in enumerate(COSTS):
        f=o['fin'][:,ci]
        print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}")
    if not detail: return
    f=o['fun']; nb=f['nonburst_cand']
    print(f"FUNNEL sig_cand_days={f['sig_cand']} burst_suppressed={f['burst_cand']} ({f['burst_cand']/f['sig_cand']:.4f}) "
          f"nonburst={nb} exec={f['exec_cand']} ({f['exec_cand']/nb:.4f})")
    print(f"FUNNEL excl_of_nonburst lu_sealed={f['lu_excl']} ({f['lu_excl']/nb:.4f}) untraded={f['untraded_excl']} ({f['untraded_excl']/nb:.4f}) "
          f"inelig={f['inelig_excl']} ({f['inelig_excl']/nb:.4f}) lu_or_untraded={f['lu_or_untraded']} ({f['lu_or_untraded']/nb:.4f}) total_excl={nb-f['exec_cand']} ({(nb-f['exec_cand'])/nb:.4f})")
    print(f"FUNNEL days_with_sig={f['days_sig']} days_all_excluded={f['days_all_excl']} ({f['days_all_excl']/max(f['days_sig'],1):.4f}) "
          f"of_which_any_lu={f['days_all_excl_lu']}")
    bt=[p['buy_turn'] for p in o['per']]; st_=[p['sell_turn'] for p in o['per']]
    for name,x in [("buy_turn_total",bt),("sell_turn_total",st_),
                   ("buy_turn_ann",[v/yrs for v in bt]),("sell_turn_ann",[v/yrs for v in st_]),
                   ("twoway_turn_ann",[(a+b)/yrs for a,b in zip(bt,st_)])]:
        a,b,c=med_p(x); print(f"TURN {name} med={a:.4f} p10={b:.4f} p90={c:.4f}")
    hd=np.concatenate([p['hold_days'] for p in o['per']])
    print(f"HOLD pooled_trades={len(hd)} mean_days={hd.mean():.4f} med={np.median(hd):.1f} p90={np.percentile(hd,90):.1f} max={hd.max()} "
          f"eq10={np.mean(hd==10):.4f} gt10={np.mean(hd>10):.4f} lt10={np.mean(hd<10):.4f}")
    print(f"HOLD per_seed_mean med={np.median([np.mean(p['hold_days']) for p in o['per']]):.4f} "
          f"slot_occupancy med={np.median([p['slot_days_occ']/(8*nd) for p in o['per']]):.4f} "
          f"avg_slots_occupied med={np.median([p['slot_days_occ']/nd for p in o['per']]):.4f}")
    dd=[p['defer_days'] for p in o['per']]; dn=[p['defer_dn'] for p in o['per']]
    un=[p['defer_untraded'] for p in o['per']]; td=[p['trades_deferred']/p['sells'] for p in o['per']]
    ea=[p['exit_attempts'] for p in o['per']]
    print(f"EXIT defer_days_med={np.median(dd):.1f} defer_dn_med={np.median(dn):.1f} defer_untraded_med={np.median(un):.1f} "
          f"exit_attempts_med={np.median(ea):.0f} defer_share_of_attempts med={np.median([a/b for a,b in zip(dd,ea)]):.4f} "
          f"trades_deferred_share med={np.median(td):.4f} forced_end_med={np.median([p['forced_end'] for p in o['per']]):.1f}")
    print(f"ENTRY free_slot_opps_med={np.median([p['free_opp'] for p in o['per']]):.0f} "
          f"unfilled_slots_med={np.median([p['unfilled_slots'] for p in o['per']]):.0f} "
          f"unfilled_share med={np.median([p['unfilled_slots']/p['free_opp'] for p in o['per']]):.4f} "
          f"unfilled_pool_empty_med={np.median([p['unfilled_pool_empty'] for p in o['per']]):.0f}")
    for y in sorted({y for p in o['per'] for y in p['buys_by_year']}):
        print(f"YEAR_TURN {y} buys_med={np.median([p['buys_by_year'].get(y,0) for p in o['per']]):.0f} "
              f"buy_turn_med={np.median([p['buy_turn_by_year'].get(y,0.0) for p in o['per']]):.4f}")

o=run(curve=True); show("FULL 2021-01-04..2026-11-30",o,detail=True)
base_med=float(np.median(o['fin'][:,CI]))
print(f"REPLICA cost0.50% med={base_med:.4f} target3071/5017=2.7307 diff={base_med-2.7307:+.6f}")
assert abs(base_med-2.7307)<5e-4, "replica fail, stop"
for tag,kw in [("SEG 2021-23",dict(end="2023-12-29")),("SEG 2024-26",dict(start="2024-01-02"))]:
    oo=run(**kw); show(tag,oo)
    nd=oo['e']-oo['s']+1; yrs=nd/252
    print(f"  SEG_TURN buy_ann med={np.median([p['buy_turn']/yrs for p in oo['per']]):.4f} "
          f"hold_mean med={np.median([np.mean(p['hold_days']) for p in oo['per']]):.4f} "
          f"lu_excl_share={oo['fun']['lu_excl']/max(oo['fun']['nonburst_cand'],1):.4f} "
          f"defer_share_attempts med={np.median([p['defer_days']/p['exit_attempts'] for p in oo['per']]):.4f}")
for y in range(2021,2027):
    oo=run(start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
    print(f"[YEAR {y}] cost0.50% med={np.median(oo['fin'][:,CI]):.4f} sells_med={np.median([p['sells'] for p in oo['per']]):.0f}")
cur=np.median(o['curves'][:,:,CI],axis=0); dd=days[o['s']:o['e']+1]
lr=np.diff(np.log(cur)); br=mret[o['s']+1:o['e']+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
    wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
ex=a-b; tstat=ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))
eqw=float(np.prod(1+mret[o['s']+1:o['e']+1]))
print(f"WEEKLY cost0.50% n={len(ex)} excess_mean={ex.mean():.6f} t={tstat:.4f} (vs mainboard EQW, median curve) mainboard_EQW_terminal={eqw:.4f}")
print("formal_pass=0 (换手/交易次数审计;未做五线+代码末位奇偶分半,不报过线)")
