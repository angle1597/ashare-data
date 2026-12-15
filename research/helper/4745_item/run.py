#!/usr/bin/env python3
"""4745 K2再核: 主板等权 2021-01~2026-11 终值复跑 + 与1.41-1.44差异分解. formal_pass=0 对照基线.
口径桥: 4740对照(前日成分,全期1.3597) -> 截窗口 -> 当日成分(K2 FILT) -> 去过滤(ALL)
-> 成本(月换手) ; 另: 周再平衡/只剔ST/只限价/剔退市股(事后诊断)/bad处理/涨跌停占比.
面板 cache_full5_v2+bs_aligned_v2; Cf前填; R=Cf/Cf-1-1; |R|>25%记bad.
isST为bool面板无缺失格(fail-closed无触发,面板外未核实). 复权口径面板未标注,未核实."""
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
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} isST_share={ISST.mean():.4f}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"MAIN all={main.all()} n={main.sum()}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
print(f"BAD |R|>25% cells={bad.sum()} share_of_traded={bad[traded].mean():.6f}")
didx={x:i for i,x in enumerate(days)}
s,e=didx["2021-01-04"],didx["2026-11-30"]
print(f"WINDOW {days[s]}..{days[e]} trading_days={e-s+1} prev_day={days[s-1]}")
yrs=np.array([int(x[:4]) for x in days])

def ew_daily(sel, ret=None):
    """sel[t]=当日计入收益的成分(已含时点处理); 返回全长日收益"""
    ret=Rc if ret is None else ret
    cnt=sel.sum(1); tot=np.where(sel,ret,0).sum(1)
    return np.where(cnt>0,tot/np.maximum(cnt,1),0.0),cnt

def stats_of(name,daily,lo,hi):
    seg=daily[lo:hi+1]; nav=np.cumprod(1+seg); term=nav[-1]
    pk=np.maximum.accumulate(nav); mdd=(nav/pk-1).min()
    y=yrs[lo:hi+1]
    by={yy:float(np.prod(1+seg[y==yy])) for yy in range(2021,2027) if (y==yy).any()}
    s1=float(np.prod(1+seg[y<=2023])); s2=float(np.prod(1+seg[y>=2024]))
    # ISO周末采样周对数收益
    wk={}
    for i in range(lo,hi+1):
        dte=dt.date.fromisoformat(days[i]); wk[dte.isocalendar()[:2]]=i-lo
    ends=sorted(wk.values()); wr=np.diff(np.log(nav[ends]))
    tt=stats.ttest_1samp(wr,0)
    print(f"{name} term={term:.4f} mdd={mdd:.4f} seg21-23={s1:.4f} seg24-26={s2:.4f} "
          f"by_year="+" ".join(f"{k}:{v:.4f}" for k,v in by.items())+
          f" weekly_log n={len(wr)} mean={wr.mean():+.5f} t={tt.statistic:.3f} p={tt.pvalue:.4f}")
    return dict(term=term,mdd=mdd,nav=nav,daily=seg,wr=wr,by=by,s1=s1,s2=s2)

# --- 成分定义 ---
# 4740: 前日成分 main&traded&~ST&Cf>=3, 当日须traded且非bad
prior_mask=main&traded&(~ISST)&(Cf>=3)
sel_4740=np.zeros_like(prior_mask); sel_4740[1:]=prior_mask[:-1]&traded[1:]&~bad[1:]
d4740,cnt4740=ew_daily(sel_4740)
print(f"4740CTRL members_med_window={np.median(cnt4740[s:e+1]):.0f}")
full=stats_of("V0_4740_full_to_2026-12-08",d4740,1,T-1)   # 复现1.3597
v1=stats_of("V1_4740口径_窗口21-01_26-11",d4740,s,e)
# 当日成分(K2): valid=C有限&~bad
valid=np.isfinite(C)&~bad
base=main&valid
variants={
 "V2_当日FILT_非ST_价>=3":base&~ISST&(Cf>=3),
 "V3_当日ALL_不过滤":base,
 "V3a_当日只剔ST":base&~ISST,
 "V3b_当日只限价>=3":base&(Cf>=3),
}
res={}
for nm,sel in variants.items():
    dd,cnt=ew_daily(sel); res[nm]=stats_of(nm,dd,s,e)
    print(f"  {nm} members_med={np.median(cnt[s:e+1]):.0f} stock_days={int(sel[s:e+1].sum())}")
# 前日成分的过滤分解(可执行时点)
def prior_sel(mask):
    sel=np.zeros_like(mask); sel[1:]=mask[:-1]&traded[1:]&~bad[1:]; return sel
for nm,mask in [("V4_前日ALL_不过滤",main&traded),
                ("V4a_前日只剔ST",main&traded&~ISST),
                ("V4b_前日只限价>=3",main&traded&(Cf>=3))]:
    dd,cnt=ew_daily(prior_sel(mask)); res[nm]=stats_of(nm,dd,s,e)
    print(f"  {nm} members_med={np.median(cnt[s:e+1]):.0f}")
# 退市诊断: 末次成交<2026-11-30前60交易日 视为面板内退市/长期停牌(事后信息,仅诊断)
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
delisted=last_tr<e-60
print(f"DELISTED_PROXY last_traded<e-60 n={delisted.sum()} of {N} (含长期停牌,未核实真退市名单)")
dd,_=ew_daily(sel_4740&~delisted[None,:]); res["V5_前日FILT_剔退市代理"]=stats_of("V5_前日FILT_剔退市代理(事后)",dd,s,e)
dd,_=ew_daily(variants["V3_当日ALL_不过滤"]&~delisted[None,:]); res["V5b_当日ALL_剔退市代理"]=stats_of("V5b_当日ALL_剔退市代理(事后)",dd,s,e)
# bad处理: 不清零直接用R(当日FILT)
dd,_=ew_daily(variants["V2_当日FILT_非ST_价>=3"],ret=R); stats_of("V6_当日FILT_bad不清零",dd,s,e)
# 周再平衡: 每周末定成分(前日口径FILT), 周内等权买入持有(权重漂移), 周收益=成分周收益均值
wk_ends={}
for t in range(s-1,e+1):
    dte=dt.date.fromisoformat(days[t]); wk_ends[dte.isocalendar()[:2]]=t
ends=sorted(wk_ends.values())
nav_w=1.0; wr_w=[]
for a,b in zip(ends[:-1],ends[1:]):
    m=prior_mask[a]
    # 成分在a..b的价格比(停牌前填=0收益; bad周收益不清零,未核实)
    r=Cf[b,m]/Cf[a,m]-1; r=r[np.isfinite(r)]
    g=r.mean(); nav_w*=1+g; wr_w.append(np.log1p(g))
wr_w=np.array(wr_w); tt=stats.ttest_1samp(wr_w,0)
print(f"V7_周再平衡_前日FILT_周内买入持有 term={nav_w:.4f} weeks={len(wr_w)} weekly_log_mean={wr_w.mean():+.5f} t={tt.statistic:.3f} p={tt.pvalue:.4f}")
# 日再平衡但只在周末计成分变化的对照已由V1给出; 涨跌停占比(前日成分中当日|R|>=9.5%)
selw=sel_4740[s:e+1]
print(f"LIMIT member_days={int(selw.sum())} up>=9.5%_share={(selw&(R[s:e+1]>=0.095)).sum()/selw.sum():.4f} "
      f"down<=-9.5%_share={(selw&(R[s:e+1]<=-0.095)).sum()/selw.sum():.4f} (封板未核实,仅收益代理)")

# --- 成本: 月换手法(K2同法) 对当日FILT与前日FILT, 0.25/0.5/1% 单向费率 ---
def cost_terms(name,sel,daily_full):
    selw=sel[s:e+1]; daily=daily_full[s:e+1]; nd=len(daily)
    turn=np.zeros(nd)
    for i in range(nd-1):
        nt=selw[i].sum()
        if nt==0: continue
        w=np.zeros(N); w[selw[i]]=(1/nt)*(1+Rc[s+i,selw[i]])/(1+daily[i])
        tgt=np.zeros(N); tgt[selw[i+1]]=1/max(selw[i+1].sum(),1)
        turn[i]=0.5*np.abs(w-tgt).sum()
    months={}
    for i in range(nd-1): months[days[s+i][:7]]=months.get(days[s+i][:7],0)+turn[i]
    print(f"COST {name} total_oneway_turnover={turn.sum():.4f} months={len(months)} mean_monthly={np.mean(list(months.values())):.4f}")
    eq=np.cumprod(1+daily)
    for rate in (0.0025,0.005,0.01):
        eqc=eq.copy()
        for i in range(nd-1):
            if days[s+i][:7]!=days[s+i+1][:7]: eqc[i:]*=(1-rate*months[days[s+i][:7]])
        pk=np.maximum.accumulate(eqc)
        print(f"COST {name} rate={rate:.4f} term={eqc[-1]:.4f} mdd={(eqc/pk-1).min():.4f} drag={eqc[-1]/eq[-1]:.4f}")
d_filt,_=ew_daily(variants["V2_当日FILT_非ST_价>=3"])
cost_terms("当日FILT",variants["V2_当日FILT_非ST_价>=3"],d_filt)
cost_terms("前日FILT(4740)",sel_4740,d4740)
d_all,_=ew_daily(variants["V3_当日ALL_不过滤"])
cost_terms("当日ALL",variants["V3_当日ALL_不过滤"],d_all)

# --- 配对差 t (按周) ---
def paired(name,a,b):
    n=min(len(a["wr"]),len(b["wr"])); diff=a["wr"][:n]-b["wr"][:n]
    tt=stats.ttest_1samp(diff,0)
    print(f"PAIRED_WEEKLY {name} mean={diff.mean():+.5f} t={tt.statistic:.3f} p={tt.pvalue:.4f} n={n} term_ratio={a['term']/b['term']:.4f}")
paired("当日FILT-当日ALL",res["V2_当日FILT_非ST_价>=3"],res["V3_当日ALL_不过滤"])
paired("当日FILT-前日FILT",res["V2_当日FILT_非ST_价>=3"],v1)
print(f"BRIDGE 4740full={full['term']:.4f} -> window={v1['term']:.4f} (x{v1['term']/full['term']:.4f}) "
      f"-> 当日FILT毛={res['V2_当日FILT_非ST_价>=3']['term']:.4f} (x{res['V2_当日FILT_非ST_价>=3']['term']/v1['term']:.4f}) "
      f"-> 当日ALL毛={res['V3_当日ALL_不过滤']['term']:.4f}")
print("SUMMARY formal_pass=0 baseline_not_strategy split_half=not_run rolling_oos=not_applicable")
