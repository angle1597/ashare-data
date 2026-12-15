#!/usr/bin/env python3
"""4676 ST真实剔除口径(isST) vs 名称含ST口径差异.
Local daily has no name column (symbol=sh600000 style); name-file search done
outside script (limited filename search, none found) -> name half HOLD.
Here quantify isST itself + 5% limit consistency as corroboration.
"""
import os, glob
import pandas as pd, numpy as np
P=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
# limited filename search (maxdepth-ish via glob patterns, no content scan of big files)
pats=["~/workspace/*name*","~/workspace/*stock_list*","~/workspace/*名称*",
      "~/workspace/*/*name*","~/workspace/*/*stock_list*","~/workspace/*/*名称*",
      "~/workspace/*/*/*name*","~/workspace/*/*/*stock_list*"]
hits=sorted({os.path.expanduser(p) for pat in pats for p in glob.glob(os.path.expanduser(pat))})
print(f"name_file_search_patterns={len(pats)} hits={hits}")

df=pd.read_csv(P,usecols=["date","code","symbol","close","prev_close","isST"],dtype={"code":str})
df["date"]=pd.to_datetime(df["date"]); df=df.sort_values(["code","date"])
print(f"rows={len(df)} codes={df.code.nunique()} date_min={df.date.min().date()} date_max={df.date.max().date()}")
print(f"symbol_sample={df.symbol.iloc[0]} symbol_has_ST_substr_rows={df.symbol.str.contains('ST',na=False).sum()}")
print("isST_value_counts:"); print(df.isST.value_counts(dropna=False).to_string())
for v in [0,1]:
    s=df[df.isST==v]; print(f"isST={v} rows={len(s)} codes={s.code.nunique()} share_rows={len(s)/len(df):.6f}")
nan=df[df.isST.isna()]
print(f"isST_NaN rows={len(nan)} codes={nan.code.nunique()} date_min={nan.date.min().date() if len(nan) else 'NA'} date_max={nan.date.max().date() if len(nan) else 'NA'}")
print("by_year:")
g=df.assign(y=df.date.dt.year).groupby(["y","isST"],dropna=False).agg(rows=("code","size"),codes=("code","nunique")).reset_index()
print(g.to_string(index=False))
# ever-ST codes, always/never among non-NaN
nn=df[df.isST.notna()]
per=nn.groupby("code").isST.agg(["min","max","mean","count"])
print(f"codes_nonNaN={len(per)} ever_ST_codes={(per['max']==1).sum()} never_ST_codes={(per['max']==0).sum()} always_ST_codes={(per['min']==1).sum()} mixed_codes={((per['min']==0)&(per['max']==1)).sum()}")
# transitions consecutive non-NaN per code
nn=nn.copy(); nn["prev_isST"]=nn.groupby("code").isST.shift(1)
tr=nn[nn.prev_isST.notna() & (nn.isST!=nn.prev_isST)]
print(f"transitions_total={len(tr)} 0to1={((tr.prev_isST==0)&(tr.isST==1)).sum()} 1to0={((tr.prev_isST==1)&(tr.isST==0)).sum()} codes_with_transition={tr.code.nunique()}")
if len(tr): print("transitions_by_year:"); print(tr.assign(y=tr.date.dt.year).groupby(["y","prev_isST","isST"]).size().to_string())
# ST spells (runs of isST=1)
nn["new_spell"]=((nn.isST==1)&(nn.prev_isST!=1)).astype(int)
spells=int(nn.new_spell.sum()); print(f"ST_spells={spells} mean_ST_rows_per_spell={(nn.isST==1).sum()/spells if spells else float('nan'):.2f}")
# return vs limit consistency
df["ret"]=df.close/df.prev_close-1
for v in [0,1]:
    r=df.loc[df.isST==v,"ret"].dropna()
    q=r.quantile([0,.001,.01,.5,.99,.999,1])
    print(f"ret isST={v} n={len(r)} min={r.min():.6f} p0.1%={q.iloc[1]:.6f} p1%={q.iloc[2]:.6f} median={q.iloc[3]:.6f} p99%={q.iloc[4]:.6f} p99.9%={q.iloc[5]:.6f} max={r.max():.6f}")
    for lo,hi,label in [(0.048,0.052,"near_+5pct[4.8,5.2]"),(-0.052,-0.048,"near_-5pct"),(0.098,0.102,"near_+10pct[9.8,10.2]"),(-0.102,-0.098,"near_-10pct")]:
        print(f"  {label} n={((r>=lo)&(r<=hi)).sum()} share={((r>=lo)&(r<=hi)).mean():.6f}")
    for th in [0.055,0.08,0.105]:
        print(f"  |ret|>{th} n={(r.abs()>th).sum()} share={(r.abs()>th).mean():.6f} ret>{th} n={(r>th).sum()} ret<-{th} n={(r<-th).sum()}")
# violations detail for isST=1 beyond 5.5% : by year (ex-div/prev_close artefacts possible, unverified)
viol=df[(df.isST==1)&(df.ret.abs()>0.055)]
print(f"isST1_absret_gt5.5pct rows={len(viol)} codes={viol.code.nunique()}")
if len(viol): print(viol.assign(y=viol.date.dt.year).groupby("y").size().to_string())
print("isST1_ret_by_year:")
s1=df[df.isST==1].dropna(subset=["ret"]).assign(y=lambda x:x.date.dt.year)
for y,r in s1.groupby("y").ret:
    print(f"  {y} n={len(r)} near+5%={((r>=0.048)&(r<=0.052)).mean():.6f} near+10%={((r>=0.098)&(r<=0.102)).mean():.6f} abs>5.5%={(r.abs()>0.055).mean():.6f} abs>8%={(r.abs()>0.08).mean():.6f} p99={r.quantile(0.99):.6f} max={r.max():.6f} min={r.min():.6f}")
print("formal_pass=0 name_half=HOLD_no_name_file_found_in_limited_search")
