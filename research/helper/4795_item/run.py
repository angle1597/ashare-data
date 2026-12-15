#!/usr/bin/env python3
"""4795 低换手小市值(代理)反转: 冻结单一规则, 不扫参.
信号日每10交易日一个不重叠cohort; 次日open买, 信号+10日收盘卖(入场日计第1日,共10日).
小市值无市值字段: amount_mean20低分位代理(未核实/代理限制). isST缺失fail-closed.
"""
import numpy as np, pandas as pd, math, json
P="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(P,usecols=["date","code","open","close","amount","prev_close","isST","turnover"],dtype={"code":str})
df["date"]=pd.to_datetime(df["date"]); df=df.sort_values(["code","date"]).reset_index(drop=True)
dates=np.array(sorted(df["date"].unique()))
date_idx={d:i for i,d in enumerate(dates)}
df["didx"]=df["date"].map(date_idx)
print(f"rows={len(df)} codes={df.code.nunique()} dates={len(dates)} range={str(dates[0])[:10]}..{str(dates[-1])[:10]}")
print(f"isST missing rows={df.isST.isna().sum()} isST values={df.isST.value_counts(dropna=False).to_dict()}")
g=df.groupby("code",sort=False)
df["turn20"]=g["turnover"].transform(lambda s:s.rolling(20,min_periods=20).mean())
df["amt20"]=g["amount"].transform(lambda s:s.rolling(20,min_periods=20).mean())
df["close5ago"]=g["close"].shift(5)
df["ret5"]=df["close"]/df["close5ago"]-1
# entry/exit lookup by (code,didx)
key=df.set_index(["code","didx"])
entry_open=key["open"]; entry_prev=key["prev_close"]; exit_close=key["close"]

def lookup(series,codes,idxs):
    mi=pd.MultiIndex.from_arrays([codes,idxs])
    return series.reindex(mi).to_numpy(dtype=float)

# cohort signal indices: first >=19 (20d window), step10, need exit idx+10 exists
sig_idx=list(range(19,len(dates)-10,10))
print(f"cohort signal days planned={len(sig_idx)} first={str(dates[sig_idx[0]])[:10]} last={str(dates[sig_idx[-1]])[:10]} exit_last={str(dates[sig_idx[-1]+10])[:10]}")
funnel=dict(signal_rows=0,isST_missing_excl=0,base_eligible=0,low_turn_amt=0,decile_selected=0,
            entry_missing=0,sealed_limitup_excl=0,exit_missing=0,executed=0,
            ctrl_base=0,ctrl_entry_missing=0,ctrl_sealed_excl=0,ctrl_exit_missing=0,ctrl_executed=0)
rows=[]  # per cohort
stock_net=[]  # executed strategy stock net@0.5%
for si in sig_idx:
    day=df[df.didx==si]
    funnel["signal_rows"]+=len(day)
    funnel["isST_missing_excl"]+=int(day.isST.isna().sum())
    base=day[(day.isST==0)&(day.close>=3)&day.turn20.notna()&day.amt20.notna()&day.ret5.notna()].copy()
    funnel["base_eligible"]+=len(base)
    if len(base)==0: continue
    tmed,amed=base.turn20.median(),base.amt20.median()
    low=base[(base.turn20<=tmed)&(base.amt20<=amed)].copy()
    funnel["low_turn_amt"]+=len(low)
    if len(low)==0: continue
    thr=low.ret5.quantile(0.10)
    sel=low[low.ret5<=thr].copy()
    funnel["decile_selected"]+=len(sel)
    def exec_rets(sub,prefix):
        codes=sub.code.to_numpy()
        eo=lookup(entry_open,codes,np.full(len(codes),si+1))
        ep=lookup(entry_prev,codes,np.full(len(codes),si+1))
        xc=lookup(exit_close,codes,np.full(len(codes),si+10))
        miss_e=~np.isfinite(eo)|(eo<=0)
        sealed=np.isfinite(eo)&np.isfinite(ep)&(ep>0)&(eo/ep-1>=0.098)
        miss_x=~np.isfinite(xc)|(xc<=0)
        ok=~miss_e&~sealed&~miss_x
        funnel[prefix+"entry_missing"]+=int(miss_e.sum())
        funnel[prefix+"sealed_excl" if prefix else "sealed_limitup_excl"]+=int((sealed&~miss_e).sum())
        funnel[prefix+"exit_missing"]+=int((miss_x&~miss_e&~sealed).sum())
        funnel[prefix+"executed"]+=int(ok.sum())
        return xc[ok]/eo[ok]-1
    gross=exec_rets(sel,"")
    funnel["ctrl_base"]+=len(base)
    cgross=exec_rets(base,"ctrl_")
    if len(gross)==0: continue
    rec={"signal":str(dates[si])[:10],"year":int(pd.Timestamp(dates[si]).year),
         "n_base":len(base),"n_low":len(low),"n_sel":len(sel),"n_exec":len(gross),"n_ctrl":len(cgross)}
    for c in (0.0025,0.005,0.01):
        rec[f"net_{c}"]=float(np.mean((1+gross)*(1-c)-1))
    rec["ctrl_net_0.005"]=float(np.mean((1+cgross)*(1-0.005)-1)) if len(cgross) else np.nan
    rec["diff"]=rec["net_0.005"]-rec["ctrl_net_0.005"]
    rec["hit50"]=float(np.mean((1+gross)*0.995-1>=0.5))
    rows.append(rec); stock_net.extend(((1+gross)*0.995-1).tolist())
print("FUNNEL",json.dumps(funnel,ensure_ascii=False))
R=pd.DataFrame(rows)
print(f"cohorts={len(R)} seats_exec={int(R.n_exec.sum())} seats_per_cohort mean={R.n_exec.mean():.2f} min={R.n_exec.min()} max={R.n_exec.max()}")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float('nan')
for c in (0.0025,0.005,0.01):
    col=f"net_{c}"; term=float(np.prod(1+R[col]))
    print(f"cost={c:.4f} cohort_mean={R[col].mean():.6f} median={R[col].median():.6f} p10={R[col].quantile(.1):.6f} p90={R[col].quantile(.9):.6f} terminal_compound={term:.6f} t={tstat(R[col]):.4f}")
eq=np.cumprod(1+R["net_0.005"].to_numpy()); peak=np.maximum.accumulate(eq); dd=eq/peak-1
print(f"max_drawdown@0.5%={dd.min():.6f} terminal@0.5%={eq[-1]:.6f}")
print(f"control cohort_mean@0.5%={R["ctrl_net_0.005"].mean():.6f} median={R["ctrl_net_0.005"].median():.6f} terminal={np.prod(1+R["ctrl_net_0.005"]):.6f} t={tstat(R["ctrl_net_0.005"]):.4f}")
print(f"diff mean={R['diff'].mean():.6f} median={R['diff'].median():.6f} t_paired={tstat(R['diff']):.4f}")
sn=np.array(stock_net)
print(f"stock net@0.5% n={len(sn)} mean={sn.mean():.6f} median={np.median(sn):.6f} hit50={(sn>=0.5).mean():.6f} hit50_count={int((sn>=0.5).sum())}")
half=len(R)//2
for name,sub in [("first_half",R.iloc[:half]),("second_half",R.iloc[half:])]:
    print(f"{name} cohorts={len(sub)} {sub.signal.iloc[0]}..{sub.signal.iloc[-1]} mean@0.5%={sub['net_0.005'].mean():.6f} median={sub['net_0.005'].median():.6f} terminal={np.prod(1+sub['net_0.005']):.6f} t={tstat(sub['net_0.005']):.4f} ctrl_mean={sub["ctrl_net_0.005"].mean():.6f} diff_mean={sub['diff'].mean():.6f} diff_t={tstat(sub['diff']):.4f}")
for y,sub in R.groupby("year"):
    print(f"year={y} cohorts={len(sub)} seats={int(sub.n_exec.sum())} mean@0.5%={sub['net_0.005'].mean():.6f} median={sub['net_0.005'].median():.6f} terminal={np.prod(1+sub['net_0.005']):.6f} ctrl_mean={sub["ctrl_net_0.005"].mean():.6f} diff_mean={sub['diff'].mean():.6f} hit50_stock={(sub.hit50*sub.n_exec).sum()/sub.n_exec.sum():.6f}")
print("trials=1 frozen rule, no parameter scan")
print("split_half_code_last_digit=NOT_DONE formal_pass=0")
print("rolling_oos=NOT_DONE")
