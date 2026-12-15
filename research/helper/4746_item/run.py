#!/usr/bin/env python3
"""4746 K1再核: 10日+50%随机命中率 0.221% vs 0.217% 差异分解. formal_pass=0 基线考题非策略.
出处(HELPER_TODO K1行 + 18w-work/30_target_10d50_prereg.md:46):
 dynamic_adjust写0.221%; debate-verdict写0.217%(1661笔,旧宇宙).
主口径(BASE,沿3038/32_pool_split): 周五收盘入场 t>=250, t+20<T; 主板前缀, 点时~isST[t],
 C[t]>=3, R[t]<9.5%(入场日非涨停), C[t]/C[t+10]有限; 命中 Cf[t+10]/Cf[t]-1>=50%, Cf前填.
变体逐项量化口径差(pp): 含ST/不限价/不剔涨停/次日开盘(T+1可执行)/t+9/期内触及/
 窗口(tmin60,tail10,截2026-11-30)/每日入场/未来完整性/坏格/退市代理/旧宇宙.
isST bool无缺失格(fail-closed无触发,面板外未核实); 复权口径面板未标注,未核实."""
import os, datetime as dt
import numpy as np
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} main_all={main.all()} isST_share={ISST.mean():.4f}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
print(f"BAD |R|>25% cells={bad.sum()}")
dow=np.array([dt.date.fromisoformat(x).weekday() for x in days])
yrs_all=np.array([int(x[:4]) for x in days])

def base_sel(ent, st=True, price=True, limit=True, futfin=True):
    sel=main[None,:]&np.isfinite(C[ent])&(C[ent]>0)
    if futfin: sel&=np.isfinite(C[ent+10])
    if st: sel&=~ISST[ent]
    if price: sel&=C[ent]>=3
    if limit: sel&=R[ent]<0.095
    return sel

def weekly_rates(ent,sel,hit):
    # 按入场ISO周聚合(周五入场时一周一格; 每日入场时周内合并)
    wk={}
    for i,t in enumerate(ent):
        k=dt.date.fromisoformat(days[t]).isocalendar()[:2]
        a=wk.setdefault(k,[0,0]); a[0]+=int(hit[i].sum()); a[1]+=int(sel[i].sum())
    return np.array([a[0]/a[1] for a in wk.values() if a[1]>0])

results={}
def evaluate(name,ent,ret,sel,paired_base=None):
    hit=sel&(ret>=0.5); n=int(sel.sum()); h=int(hit.sum()); p=h/n if n else np.nan
    wr=weekly_rates(ent,sel,hit)
    tt=stats.ttest_1samp(wr,0) if len(wr)>2 else None
    line=f"{name} weeks_or_entries={len(ent)} {days[ent[0]]}..{days[ent[-1]]} n={n} hit={h} pct={p*100:.4f}%"
    if paired_base is not None:
        bn,bh,bp,bwr=paired_base
        line+=f" diff_pp={(p-bp)*100:+.4f}"
        if len(wr)==len(bwr):
            dif=wr-bwr; td=stats.ttest_1samp(dif,0)
            line+=f" paired_weekly_diff_mean_pp={dif.mean()*100:+.4f} t={td.statistic:.3f} p={td.pvalue:.4f}"
    if tt is not None:
        line+=f" weekly_rate_mean={wr.mean()*100:.4f}% weekly_t_vs0={tt.statistic:.3f} nweeks={len(wr)}"
    print(line)
    results[name]=(n,h,p,wr)
    return n,h,p,wr

fri=np.where(dow==4)[0]
ent=np.array([t for t in fri if t>=250 and t+20<T])
ret10=Cf[ent+10]/Cf[ent]-1
sel=base_sel(ent)
BASE=evaluate("BASE_周五收盘_非ST_价>=3_非涨停_t+10",ent,ret10,sel)
print(f"BASE_check_1519_687993={(BASE[1],BASE[0])==(1519,687993)} pct_3dp={BASE[2]*100:.3f}%")
r=ret10[sel]
print(f"BASE_ret10 mean={r.mean()*100:.4f}% median={np.median(r)*100:.4f}% p10={np.percentile(r,10)*100:.4f}% p90={np.percentile(r,90)*100:.4f}%")
print(f"BASE_terminal_1+ret median={1+np.median(r):.4f} p10={1+np.percentile(r,10):.4f} p90={1+np.percentile(r,90):.4f}")
for c in (0.0025,0.005,0.01):
    hc=int((sel&(ret10>=0.5+c)).sum())
    print(f"BASE_cost{c*100:.2f}%_net_hit={hc} pct={hc/BASE[0]*100:.4f}% (净收益>=50%,成本一次性扣)")
yrs=yrs_all[ent]; hit=sel&(ret10>=0.5)
for lab,m in [("2021-23",yrs<=2023),("2024-26",yrs>=2024)]:
    nn=int(sel[m].sum()); hh=int(hit[m].sum()); print(f"BASE_seg_{lab} n={nn} hit={hh} pct={hh/nn*100:.4f}%")
for y in sorted(set(yrs)):
    m=yrs==y; nn=int(sel[m].sum()); hh=int(hit[m].sum())
    print(f"BASE_year_{y} entries={int(m.sum())} n={nn} hit={hh} pct={hh/nn*100:.4f}%")
# 入场日涨停代理构成
lim=main[None,:]&np.isfinite(C[ent])&np.isfinite(C[ent+10])&~ISST[ent]&(C[ent]>=3)&(R[ent]>=0.095)
sealed=lim&(H[ent]==L[ent])
print(f"ENTRY_limitup_proxy_R>=9.5%_excluded={int(lim.sum())} of_which_H==L_sealed_proxy={int(sealed.sum())} hit_among_excluded={int((lim&(ret10>=0.5)).sum())}")

# --- 同入场集变体(配对周差) ---
evaluate("V_含ST",ent,ret10,base_sel(ent,st=False),BASE)
evaluate("V_不限价_含<3元",ent,ret10,base_sel(ent,price=False),BASE)
evaluate("V_不剔入场涨停",ent,ret10,base_sel(ent,limit=False),BASE)
evaluate("V_未来完整性放宽_不要求C[t+10]有限",ent,ret10,base_sel(ent,futfin=False),BASE)
alltr=np.ones_like(sel)
for k in range(1,11): alltr&=traded[ent+k]
evaluate("V_未来10日全成交要求",ent,ret10,sel&alltr,BASE)
anybad=np.zeros_like(sel)
for k in range(1,11): anybad|=bad[ent+k]
evaluate("V_剔未来10日含bad格",ent,ret10,sel&~anybad,BASE)
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
didx={x:i for i,x in enumerate(days)}; e=didx["2026-11-30"]
delisted=last_tr<e-60
print(f"DELISTED_PROXY n={int(delisted.sum())} (末次成交早于2026-11-30前60日,含长期停牌,事后诊断)")
evaluate("V_事后剔退市代理",ent,ret10,sel&~delisted[None,:],BASE)
evaluate("V_期限t+9_含入场日10日",ent,Cf[ent+9]/Cf[ent]-1,sel,BASE)
evaluate("V_期限t+11",ent,Cf[ent+11]/Cf[ent]-1,sel,BASE)
mx=np.max(np.stack([Cf[ent+k] for k in range(1,11)]),axis=0)/Cf[ent]-1
evaluate("V_期内最高收盘触及+50%",ent,mx,sel,BASE)
# T+1可执行: 次日开盘买
sel_o=sel&np.isfinite(O[ent+1])&(O[ent+1]>0)
evaluate("V_T+1次日开盘买_卖t+10收盘",ent,Cf[ent+10]/O[ent+1]-1,sel_o,BASE)
sel_o11=sel_o&np.isfinite(C[ent+11])
ret_o11=Cf[ent+11]/O[ent+1]-1
evaluate("V_T+1次日开盘买_持10日卖t+11收盘",ent,ret_o11,sel_o11,BASE)
for c in (0.0025,0.005,0.01):
    hc=int((sel_o11&(ret_o11>=0.5+c)).sum()); nn=int(sel_o11.sum())
    print(f"NEXTOPEN11_cost{c*100:.2f}%_net_hit={hc} pct={hc/nn*100:.4f}%")

# --- 窗口/入场频率变体(入场集不同,不配对) ---
for name,ee in [
    ("V_窗口tmin60_tail20",np.array([t for t in fri if t>=60 and t+20<T])),
    ("V_窗口tmin250_tail10",np.array([t for t in fri if t>=250 and t+10<T])),
    ("V_窗口tmin60_tail10",np.array([t for t in fri if t>=60 and t+10<T])),
    ("V_窗口入场<=2026-11-30且t+10<=2026-11-30_tmin250",
     np.array([t for t in fri if t>=250 and t+10<=e])),
    ("V_每日入场_t>=250_tail20",np.array([t for t in range(T) if t>=250 and t+20<T])),
]:
    evaluate(name,ee,Cf[ee+10]/Cf[ee]-1,base_sel(ee),BASE)

# --- 旧宇宙(诊断: 0.217%出处假设) ---
for cache,tmin,tail in [("cache_full5_stfiltered.npz",250,20),
                        ("cache_full5_stfiltered.npz",60,10),
                        ("cache_full5_stfiltered.npz",60,20)]:
    dd=np.load(f"{W}/data/{cache}",allow_pickle=True)
    Co=dd["C"].astype(float); dayso=[str(x)[:10] for x in dd["days"]]; symso=[str(s) for s in dd["syms"]]
    assert dayso==days
    Cfo=Co.copy()
    for t in range(1,T): Cfo[t]=np.where(np.isfinite(Cfo[t]),Cfo[t],Cfo[t-1])
    Ro=np.zeros_like(Co); Ro[1:]=Cfo[1:]/Cfo[:-1]-1; Ro[~np.isfinite(Ro)]=0
    ee=np.array([t for t in fri if t>=tmin and t+tail<T])
    selo=np.isfinite(Co[ee])&np.isfinite(Co[ee+10])&(Co[ee]>=3)&(Ro[ee]<0.095)
    evaluate(f"V_旧宇宙{len(symso)}只_tmin{tmin}_tail{tail}_无isST面板",ee,Cfo[ee+10]/Cfo[ee]-1,selo,BASE)

print(f"REPORTED dynamic_adjust=0.221% debate-verdict=0.217% hits=1661 implied_n_if_exact={1661/0.00217:.0f} diff_pp=0.0040")
print(f"TRIALS variants_evaluated={len(results)} (1主口径+{len(results)-1}变体,无参数搜索)")
print("SUMMARY formal_pass=0 baseline_exam_not_strategy split_half=not_applicable rolling_oos=not_applicable")
