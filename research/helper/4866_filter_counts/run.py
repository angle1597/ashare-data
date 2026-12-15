"""4866 62候选三过滤(>=3元/最近财报不亏/非涨停封死)逐项剔除计数,只记录.

机制:三过滤意在剔困境尾部(低价/*ST邻近、亏损、封死买不到);本项只数
逐周逐项/累计剔除量与剩余池规模,不测收益优劣、不作买信号,formal_pass=0.
起点池(可复刻口径,非62冻结规则复刻):每ISO周最后交易日t(t>=20,t+6存在);
当日有成交->isST已知且=0(缺失fail-closed)->近20日平均换手(含t,>=15非空)
在该池内横截面分位<=20% = 冷门候选起点池.注:4807/4864冷门池v2的分位
作用于已过价>=3+eps>0的合格池,三过滤在其上恒剔0,故本项分位前置,
与v2池规模/成分有差异(脚本另算v2池作对照并报重叠).
三过滤按题面顺序累计: F1 close[t]>=3; F2 pubDate<=t最近一期epsTTM>0(PIT,
缺失剔除并单列); F3 形成日t非涨停封死近似(close/prev_close-1>=9.5%且
close>=high*0.999剔除).另报:每过滤单独作用于起点池的剔除数(独立口径)、
两两/三重重叠、入场日t+1一字封死近似剔除数(可执行口径,4807/4864同式).
收益仅描述:T+1 open[t+1]买 close[t+6]卖,入场封死/无价无量剔除计数,
成本0.25/0.5/1%往返直接扣;对照=起点池(未加三过滤)同法;两段=周序列前后半.
trial:1个冻结定义无扫描;累计trial精确数未核实.
"""
import sys, os, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import Counter
WS=os.path.expanduser("~/workspace")
DAILY=os.environ.get("ASHARE_DAILY",f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN=os.environ.get("ASHARE_FIN",f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
COSTS=(0.0025,0.005,0.01)
d=pd.read_csv(DAILY,usecols=["date","code","open","high","low","close","volume","prev_close","isST","turnover"],dtype={"code":str})
d["code"]=d["code"].str.zfill(6); d["date"]=pd.to_datetime(d["date"])
print(f"DAILY rows={len(d)} dates={d.date.min().date()}..{d.date.max().date()} ndates={d.date.nunique()} codes={d.code.nunique()}")
miss=d[d.isST.isna()]
print(f"ISST_MISSING rows={len(miss)} range={(str(miss.date.min().date())+'..'+str(miss.date.max().date())) if len(miss) else 'none'} policy=fail_closed_exclude")
def piv(c): return d.pivot_table(index="date",columns="code",values=c,aggfunc="last").sort_index()
panels={c:piv(c) for c in ["open","high","low","close","volume","prev_close","isST","turnover"]}
dates=list(panels["close"].index); codes=list(panels["close"].columns); T,N=panels["close"].shape
O,H,L,C,V,PC,ST,TO=[panels[c].values.astype(float) for c in ["open","high","low","close","volume","prev_close","isST","turnover"]]
print(f"PANEL T={T} N={N} {dates[0].date()}..{dates[-1].date()} delisted_included=未核实(数据内全部代码)")
fin=pd.read_parquet(FIN); fin["code6"]=fin["code"].astype(str).str[-6:]
fin["pubDate"]=pd.to_datetime(fin["pubDate"],errors="coerce"); fin["epsTTM"]=pd.to_numeric(fin["epsTTM"],errors="coerce")
fin=fin.dropna(subset=["pubDate"]).sort_values(["code6","pubDate"])
print(f"FIN rows={len(fin)} codes={fin.code6.nunique()} pubDate={fin.pubDate.min().date()}..{fin.pubDate.max().date()}")
fin_by={c:(g.pubDate.values.astype("datetime64[ns]").astype(np.int64),g.epsTTM.values.astype(float)) for c,g in fin.groupby("code6")}
iso=pd.DataFrame({"date":dates}); iso["key"]=[f"{x.isocalendar()[0]}-W{x.isocalendar()[1]:02d}" for x in dates]
form_idx=[int(g.index.max()) for _,g in iso.groupby("key",sort=True)]
form_idx=[t for t in form_idx if t>=20 and t+6<T]
print(f"FORMATIONS weeks={len(form_idx)} first={dates[form_idx[0]].date()} last={dates[form_idx[-1]].date()}")
to_f=np.where(np.isfinite(TO),TO,0.0); to_n=np.isfinite(TO).astype(float)
cs=np.vstack([np.zeros((1,N)),np.cumsum(to_f,0)]); cn=np.vstack([np.zeros((1,N)),np.cumsum(to_n,0)])
def to20(t):
    s=cs[t+1]-cs[t-19]; n=cn[t+1]-cn[t-19]
    return np.where(n>=15,s/np.maximum(n,1),np.nan)
def eps_at(t):
    ts=np.datetime64(dates[t]).astype("datetime64[ns]").astype(np.int64); out=np.full(N,np.nan)
    for j,c in enumerate(codes):
        if c in fin_by:
            pdts,eps=fin_by[c]; k=np.searchsorted(pdts,ts,side="right")-1
            if k>=0: out[j]=eps[k]
    return out
def sealed_t(t,idx):
    with np.errstate(invalid="ignore",divide="ignore"):
        s=(C[t,idx]/PC[t,idx]-1>=0.095)&(C[t,idx]>=H[t,idx]*0.999)
    return np.where(np.isfinite(s),s,False)
def sealed_entry(t,idx):
    e=t+1
    with np.errstate(invalid="ignore",divide="ignore"):
        s=(O[e,idx]/PC[e,idx]-1>=0.095)&(O[e,idx]>=H[e,idx]*0.999)&(L[e,idx]>=O[e,idx]*0.999)
    return np.where(np.isfinite(s),s,False)
def weekly_ret(t,idx):
    """T+1 open[t+1]->close[t+6]等权毛收益;返回(mean,used,sealed_entry,dropped)."""
    if len(idx)==0: return np.nan,0,0,0
    e,x=t+1,t+6; se=sealed_entry(t,idx)
    ok=(~se)&np.isfinite(O[e,idx])&(O[e,idx]>0)&np.isfinite(C[x,idx])&(C[x,idx]>0)&(V[e,idx]>0)&(V[x,idx]>0)
    used=idx[ok]
    r=C[x,used]/O[e,used]-1 if len(used) else np.array([])
    return (float(np.mean(r)) if len(r) else np.nan),int(len(used)),int(se.sum()),int((~ok&~se).sum()),r
recs=[]; tot=Counter(); allr={"base":[],"final":[]}
for t in form_idx:
    traded=np.isfinite(C[t])&(V[t]>0)
    st_ok=traded&np.isfinite(ST[t])&(ST[t]==0)
    tv=to20(t); cand=np.where(st_ok&np.isfinite(tv))[0]
    ranks=pd.Series(tv[cand]).rank(pct=True).values
    base=cand[ranks<=0.20]
    eps=eps_at(t)
    f1_fail=~(C[t,base]>=3)
    eps_b=eps[base]; eps_missing=~np.isfinite(eps_b); f2_fail=eps_missing|~(eps_b>0)
    f3_fail=sealed_t(t,base)
    # 累计顺序 F1->F2->F3
    s1=base[~f1_fail]
    eps1=eps[s1]; f2_seq=~np.isfinite(eps1)|~(eps1>0); s2=s1[~f2_seq]
    f3_seq=sealed_t(t,s2); s3=s2[~f3_seq]
    # v2对照池(4807口径)
    price_ok=st_ok&(C[t]>=3); eps_ok=price_ok&np.isfinite(eps)&(eps>0)
    cand2=np.where(eps_ok&np.isfinite(tv))[0]
    r2=pd.Series(tv[cand2]).rank(pct=True).values; v2=cand2[r2<=0.20]
    overlap=len(set(s3.tolist())&set(v2.tolist()))
    rb=weekly_ret(t,base); rf=weekly_ret(t,s3)
    allr["base"].append(rb[4]); allr["final"].append(rf[4])
    rec=dict(date=dates[t],year=dates[t].year,traded=int(traded.sum()),nonST=int(st_ok.sum()),
      to20_avail=int(len(cand)),base=int(len(base)),
      f1_alone=int(f1_fail.sum()),f2_alone=int(f2_fail.sum()),f2_alone_missing=int(eps_missing.sum()),
      f2_alone_nonpos=int((np.isfinite(eps_b)&~(eps_b>0)).sum()),f3_alone=int(f3_fail.sum()),
      ov12=int((f1_fail&f2_fail).sum()),ov13=int((f1_fail&f3_fail).sum()),ov23=int((f2_fail&f3_fail).sum()),
      ov123=int((f1_fail&f2_fail&f3_fail).sum()),
      seq_f1=int(f1_fail.sum()),after_f1=int(len(s1)),seq_f2=int(f2_seq.sum()),after_f2=int(len(s2)),
      seq_f3=int(f3_seq.sum()),final=int(len(s3)),
      entry_sealed_final=int(sealed_entry(t,s3).sum()),entry_sealed_base=int(sealed_entry(t,base).sum()),
      v2=int(len(v2)),overlap_final_v2=int(overlap),
      base_ret=rb[0],base_used=rb[1],base_sealed=rb[2],base_dropped=rb[3],
      final_ret=rf[0],final_used=rf[1],final_sealed=rf[2],final_dropped=rf[3])
    recs.append(rec); tot.update({k:v for k,v in rec.items() if isinstance(v,int)})
R=pd.DataFrame(recs)
def q(s): return f"med={s.median():.1f} p10={s.quantile(.1):.1f} p90={s.quantile(.9):.1f} min={s.min():.0f} max={s.max():.0f} mean={s.mean():.2f}"
for k in ["traded","nonST","to20_avail","base","f1_alone","f2_alone","f3_alone","after_f1","after_f2","final","v2","entry_sealed_final"]:
    print(f"WEEKLY {k} total={int(R[k].sum())} {q(R[k])} share_of_base_total={R[k].sum()/R['base'].sum():.4f}" if k not in("traded","nonST","to20_avail") else f"WEEKLY {k} total={int(R[k].sum())} {q(R[k])}")
print(f"SEQ seq_f1={int(R.seq_f1.sum())} seq_f2={int(R.seq_f2.sum())} seq_f3={int(R.seq_f3.sum())} "
      f"seq_shares_of_base={R.seq_f1.sum()/R.base.sum():.4f}/{R.seq_f2.sum()/R.base.sum():.4f}/{R.seq_f3.sum()/R.base.sum():.4f} "
      f"final_share={R.final.sum()/R.base.sum():.4f}")
print(f"F2_DETAIL alone_missing={int(R.f2_alone_missing.sum())} alone_nonpos={int(R.f2_alone_nonpos.sum())}")
print(f"OVERLAP ov12={int(R.ov12.sum())} ov13={int(R.ov13.sum())} ov23={int(R.ov23.sum())} ov123={int(R.ov123.sum())}")
print(f"V2_COMPARE v2_total={int(R.v2.sum())} overlap_total={int(R.overlap_final_v2.sum())} "
      f"overlap_share_final={R.overlap_final_v2.sum()/R.final.sum():.4f} overlap_share_v2={R.overlap_final_v2.sum()/R.v2.sum():.4f}")
print(f"ENTRY_SEALED base_total={int(R.entry_sealed_base.sum())} final_total={int(R.entry_sealed_final.sum())} final_med={R.entry_sealed_final.median():.1f} final_max={R.entry_sealed_final.max():.0f} weeks_final_gt0={int((R.entry_sealed_final>0).sum())}/{len(R)}")
def tstat(s):
    s=pd.Series(s).dropna(); return float(s.mean()/(s.std(ddof=1)/math.sqrt(len(s)))) if len(s)>1 and s.std(ddof=1)>0 else float("nan")
for g in ["base","final"]:
    r=np.concatenate(allr[g]) if allr[g] else np.array([])
    wk=R[g+"_ret"]
    print(f"RET {g} used_total={int(R[g+'_used'].sum())} sealed_entry={int(R[g+'_sealed'].sum())} dropped={int(R[g+'_dropped'].sum())} "
          f"stock_med={np.median(r):.4f} p10={np.quantile(r,.1):.4f} p90={np.quantile(r,.9):.4f} "
          f"weekly_mean_gross={wk.mean():.4f} t={tstat(wk):.2f} " +
          " ".join(f"net_c{c}_mean={wk.mean()-c:.4f}_t={tstat(wk-c):.2f}" for c in COSTS))
diff=R.final_ret-R.base_ret
print(f"RET_DIFF final-base weekly_mean={diff.mean():.4f} t={tstat(diff):.2f}")
h=len(R)//2
for name,sub in [("first_half",R.iloc[:h]),("second_half",R.iloc[h:])]:
    print(f"HALF {name} weeks={len(sub)} {sub.date.iloc[0].date()}..{sub.date.iloc[-1].date()} base_med={sub.base.median():.1f} "
          f"seq_f1_med={sub.seq_f1.median():.1f} seq_f2_med={sub.seq_f2.median():.1f} seq_f3_med={sub.seq_f3.median():.1f} "
          f"final_med={sub.final.median():.1f} final_share={sub.final.sum()/sub.base.sum():.4f} "
          f"final_ret_net05_mean={sub.final_ret.mean()-0.005:.4f} t={tstat(sub.final_ret-0.005):.2f} "
          f"base_ret_net05_mean={sub.base_ret.mean()-0.005:.4f} diff_mean={(sub.final_ret-sub.base_ret).mean():.4f} diff_t={tstat(sub.final_ret-sub.base_ret):.2f}")
for y,sub in R.groupby("year"):
    print(f"YEAR {y} weeks={len(sub)} base_med={sub.base.median():.1f} f1_alone_med={sub.f1_alone.median():.1f} "
          f"f2_alone_med={sub.f2_alone.median():.1f} f3_alone_med={sub.f3_alone.median():.1f} final_med={sub.final.median():.1f} "
          f"final_share={sub.final.sum()/sub.base.sum():.4f}")
print("WEEKLY_SERIES date base f1_alone f2_alone f3_alone after_f1 after_f2 final entry_sealed_final v2")
for _,r in R.iterrows():
    print(f"{r.date.date()} {r.base} {r.f1_alone} {r.f2_alone} {r.f3_alone} {r.after_f1} {r.after_f2} {r.final} {r.entry_sealed_final} {r.v2}")
print("formal_pass=0 note=只记录剔除计数与池规模,不作买信号/过线判定")
