#!/usr/bin/env python3
"""4811 data-quality audit. Read-only; prints all numbers used in report.md."""
import hashlib, pathlib
import numpy as np, pandas as pd
P = pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("file", P, "bytes", P.stat().st_size)
print("sha256", hashlib.sha256(P.read_bytes()).hexdigest())
df = pd.read_csv(P, dtype={"code":str,"symbol":str,"source":str}, parse_dates=["date"])
df = df.sort_values(["code","date"]).reset_index(drop=True)
n=len(df); print(f"rows {n} dates {df.date.min().date()}..{df.date.max().date()} trading_days {df.date.nunique()} codes {df.code.nunique()} symbols {df.symbol.nunique()}")
print("columns", list(df.columns))
print("source_counts", df.source.value_counts(dropna=False).to_dict())
print("dup_date_code", int(df.duplicated(["date","code"]).sum()), "dup_date_symbol", int(df.duplicated(["date","symbol"]).sum()))
print("code_prefix", df.code.str[:3].value_counts().sort_index().to_dict())
# OHLC sanity
o,h,l,c = df.open,df.high,df.low,df.close
checks = {
 "ohlc_any_nan": (df[["open","high","low","close"]].isna().any(axis=1)),
 "ohlc_any_le0": ((df[["open","high","low","close"]]<=0).any(axis=1)),
 "high_lt_max_ocl": h < df[["open","close","low"]].max(axis=1)-1e-9,
 "low_gt_min_och": l > df[["open","close","high"]].min(axis=1)+1e-9,
 "high_lt_low": h < l-1e-9,
 "close_lt3": c < 3,
}
for k,v in checks.items(): print(k, int(v.sum()), f"{v.mean()*100:.4f}%")
# missing / zero by field and year
for col in ["volume","amount","isST","turnover","prev_close"]:
    print(f"missing_{col}", int(df[col].isna().sum()), f"{df[col].isna().mean()*100:.4f}%")
print("volume_eq0", int((df.volume==0).sum()), "volume_lt0", int((df.volume<0).sum()),
      "amount_eq0", int((df.amount==0).sum()), "turnover_eq0", int((df.turnover==0).sum()))
df["year"]=df.date.dt.year
g=df.groupby("year").agg(rows=("code","size"),days=("date","nunique"),codes=("code","nunique"),
    vol0=("volume",lambda s:int((s==0).sum())), vol_na=("volume",lambda s:int(s.isna().sum())),
    amt_na=("amount",lambda s:int(s.isna().sum())), isst_na=("isST",lambda s:int(s.isna().sum())),
    turn_na=("turnover",lambda s:int(s.isna().sum())), prev_na=("prev_close",lambda s:int(s.isna().sum())))
print("by_year\n", g.to_string())
print("isST_value_counts", df.isST.value_counts(dropna=False).to_dict())
# per-code lag quantities
grp=df.groupby("code",sort=False)
df["prior_close"]=grp.close.shift(1); df["prior_date"]=grp.date.shift(1)
df["next_close"]=grp.close.shift(-1); df["next_open"]=grp.open.shift(-1)
# trading-day index gap
tdays=sorted(df.date.unique()); tix={d:i for i,d in enumerate(tdays)}
df["tix"]=df.date.map(tix); df["prior_tix"]=df.groupby("code",sort=False).tix.shift(1)
df["td_gap"]=df.tix-df.prior_tix  # 1 = consecutive trading day
df["cal_gap"]=(df.date-df.prior_date).dt.days
has_prior=df.prior_close.notna()
print("rows_with_prior", int(has_prior.sum()))
# prev_close vs prior close (only where prev_close present)
m=has_prior & df.prev_close.notna()
diff=(df.loc[m,"prev_close"]-df.loc[m,"prior_close"]).abs()
rel=diff/df.loc[m,"prior_close"]
for tol in [0,0.001,0.005,0.01]:
    print(f"prev_close_vs_priorclose_absdiff_gt_{tol}", int((diff>tol).sum()), f"{(diff>tol).mean()*100:.4f}% of {int(m.sum())}")
print(f"prev_close_rel_diff_gt_0.1pct {int((rel>0.001).sum())} gt_1pct {int((rel>0.01).sum())} max_abs {diff.max():.4f}")
# also consecutive-trading-day only
m1=m & (df.td_gap==1); d1=(df.loc[m1,"prev_close"]-df.loc[m1,"prior_close"]).abs()
print(f"consecutive_only n {int(m1.sum())} absdiff_gt_0.005 {int((d1>0.005).sum())} ({(d1>0.005).mean()*100:.4f}%)")
# returns: vs prev_close (file) and vs prior close (same thing if prev_close derived)
df["ret_prev"]=df.close/df.prev_close-1
df["ret_prior"]=df.close/df.prior_close-1
df["open_gap"]=df.open/df.prev_close-1
for col in ["ret_prev","ret_prior"]:
    s=df[col].dropna()
    print(col, f"n {len(s)} mean {s.mean()*100:.4f}% median {s.median()*100:.4f}% "
          f"gt11 {int((s>0.11).sum())} lt-11 {int((s<-0.11).sum())} abs_gt11 {int((s.abs()>0.11).sum())} ({(s.abs()>0.11).mean()*100:.4f}%) "
          f"gt20 {int((s>0.20).sum())} lt-20 {int((s<-0.20).sum())} min {s.min()*100:.2f}% max {s.max()*100:.2f}%")
    print(col+"_by_year_abs_gt11", df.groupby("year")[col].apply(lambda s:int((s.abs()>0.11).sum())).to_dict())
# extreme-return context: gap vs consecutive, volume
ext=df[df.ret_prior.abs()>0.11]
print(f"extreme_ret_prior n {len(ext)} td_gap_gt1 {int((ext.td_gap>1).sum())} td_gap_eq1 {int((ext.td_gap==1).sum())} "
      f"first_row_no_prior_excluded; codes {ext.code.nunique()}")
print("extreme_examples\n", ext[["date","code","open","close","prior_close","ret_prior","td_gap","volume","isST"]].head(10).to_string(index=False))
# sealed limit-up proxy: ret>=9.5% and close==high (main board 10%; ST 5% pre-2026-07 approx)
sealed=(df.ret_prev>=0.095)&(df.close>=df.high-1e-9)
sealed_st=(df.isST==1)&(df.ret_prev>=0.045)&(df.close>=df.high-1e-9)
print(f"sealed_limitup_proxy_nonSTrule rows {int(sealed.sum())} ({sealed.mean()*100:.3f}% of rows) codes {df.loc[sealed,'code'].nunique()}")
print(f"sealed_limitup_proxy_ST5pct rows {int(sealed_st.sum())}")
# if a backtest buys at that close (unfillable) vs next open: next-day close return
for name,mask in [("sealed_proxy",sealed),("all_rows",pd.Series(True,index=df.index))]:
    sub=df[mask & df.next_close.notna()]
    r=sub.next_close/sub.close-1
    print(f"next_close_ret_after_{name} n {len(sub)} mean {r.mean()*100:.4f}% median {r.median()*100:.4f}% share_pos {(r>0).mean()*100:.2f}%")
# volume=0 rows: next return
sub=df[(df.volume==0)&df.next_close.notna()]; r=sub.next_close/sub.close-1
print(f"volume0_next_close_ret n {len(sub)} mean {r.mean()*100:.4f}% median {r.median()*100:.4f}%")
# first/last per code
per=df.groupby("code").agg(first_d=("date","min"),last_d=("date","max"),rows=("date","size"),last_close=("close","last"))
print("per_code_rows describe\n", per.rows.describe().to_string())
print("first_date_year", per.first_d.dt.year.value_counts().sort_index().to_dict())
print("last_date_year", per.last_d.dt.year.value_counts().sort_index().to_dict())
for cut in ["2024-12-31","2025-12-31","2026-06-30","2026-11-30","2026-12-01","2026-12-08","2026-12-15"]:
    print(f"codes_last_before_{cut}", int((per.last_d<pd.Timestamp(cut)).sum()), f"codes_last_eq_or_after {int((per.last_d>=pd.Timestamp(cut)).sum())}")
early=per[per.last_d<pd.Timestamp("2026-12-01")]
print(f"early_end_lt_2026-12-01 n {len(early)} share_of_codes {len(early)/len(per)*100:.3f}% last_close_median {early.last_close.median():.3f} share_last_close_lt3 {(early.last_close<3).mean()*100:.2f}%")
print("early_end_examples\n", early.sort_values("last_d").head(15).to_string())
# last-20-trading-row return of early enders (what is in file before disappearance)
def tail_ret(x):
    x=x.sort_values("date"); 
    return x.close.iloc[-1]/x.close.iloc[-21]-1 if len(x)>=21 else np.nan
tr=df[df.code.isin(early.index)].groupby("code").apply(tail_ret)
print(f"early_end_last20row_ret n {tr.notna().sum()} mean {tr.mean()*100:.3f}% median {tr.median()*100:.3f}% p10 {tr.quantile(.1)*100:.3f}% share_neg {(tr<0).mean()*100:.2f}%")
# hypothetical missing terminal leg: if held to delisting at 0 vs last close, per early code -100% on that leg;
# equal-weight over all codes ever: share * (-100% - 0) ; over a 20-slot basket containing k early names: k/20*-100%
print(f"hypothetical_terminal_to_zero_equalweight_all_codes_pp {-len(early)/len(per)*100:.3f}pp (upper-bound illustration, NOT measured delisting recovery)")
# suspension gaps
for thr in [2,6,11,21,61]:
    s=df[df.td_gap>=thr]
    print(f"td_gap_ge_{thr} events {len(s)} codes {s.code.nunique()}")
gap=df[df.td_gap>=11].copy(); gap["gap_ret"]=gap.close/gap.prior_close-1; gap["gap_open_ret"]=gap.open/gap.prior_close-1
print(f"gap_ge11_trading_days n {len(gap)} cal_gap_median {gap.cal_gap.median():.0f} cal_gap_max {gap.cal_gap.max():.0f} "
      f"resume_close_ret mean {gap.gap_ret.mean()*100:.4f}% median {gap.gap_ret.median()*100:.4f}% p10 {gap.gap_ret.quantile(.1)*100:.3f}% share_neg {(gap.gap_ret<0).mean()*100:.2f}%")
print(f"gap_ge11_resume_open_ret mean {gap.gap_open_ret.mean()*100:.4f}% median {gap.gap_open_ret.median()*100:.4f}%")
# dropping gap-resume legs inflates mean leg return by: mean(all ret_prior) vs mean(excluding gap>=11 resume rows)
allr=df.ret_prior.dropna(); exr=df.loc[~(df.td_gap>=11),"ret_prior"].dropna()
print(f"mean_daily_ret_all {allr.mean()*100:.5f}% excl_gap11_resume {exr.mean()*100:.5f}% diff_pp_per_day {(exr.mean()-allr.mean())*100:.5f}")
# longest gaps
print("longest_gaps\n", df.nlargest(10,"td_gap")[["code","prior_date","date","td_gap","cal_gap","prior_close","open","close"]].to_string(index=False))
# missing-field segment Dec 2026 and ST leak estimate
dec=df[df.date>=pd.Timestamp("2026-12-09")]
print(f"rows_from_2026-12-09 {len(dec)} isST_na {int(dec.isST.isna().sum())} amount_na {int(dec.amount.isna().sum())} turnover_na {int(dec.turnover.isna().sum())} dates {sorted(dec.date.dt.date.unique())}")
last_known=df[df.date==pd.Timestamp("2026-12-08")]
print(f"2026-12-08 rows {len(last_known)} isST1 {int((last_known.isST==1).sum())} share {(last_known.isST==1).mean()*100:.3f}%")
print(f"estimated_ST_rows_leaked_if_NaN_treated_nonST_in_dec_segment {len(dec)*(last_known.isST==1).mean():.0f} (estimate from 12-08 share, not measured)")
# adjustment proxy: consecutive-day ret < -11% (cannot be ordinary 10% limit move; split/ex-rights/resumption/data)
consec_ext=df[(df.td_gap==1)&(df.ret_prior.abs()>0.11)]
print(f"consecutive_abs_ret_gt11 {len(consec_ext)} gt11 {int((consec_ext.ret_prior>0.11).sum())} lt-11 {int((consec_ext.ret_prior<-0.11).sum())} lt-20 {int((consec_ext.ret_prior<-0.20).sum())}")
# mean daily return if extreme legs dropped (outlier-drop inflation illustration)
print(f"mean_daily_ret_excl_abs_gt11 {df.loc[df.ret_prior.abs()<=0.11,'ret_prior'].mean()*100:.5f}% vs all {allr.mean()*100:.5f}% diff_pp {(df.loc[df.ret_prior.abs()<=0.11,'ret_prior'].mean()-allr.mean())*100:.5f}")
flat=(df.open==df.high)&(df.high==df.low)&(df.low==df.close)
print(f"flat_ohlc_rows {int(flat.sum())} ({flat.mean()*100:.3f}%) flat_and_ret0 {int((flat&(df.ret_prior==0)).sum())} ret_eq0 {int((df.ret_prior==0).sum())} ({(df.ret_prior==0).mean()*100:.3f}% of rows)")
print(f"codes_with_all_729_rows {int((per.rows==729).sum())} codes_rows_lt700 {int((per.rows<700).sum())} codes_rows_lt365 {int((per.rows<365).sum())}")
print("rows_per_date_min_max", int(df.groupby("date").size().min()), int(df.groupby("date").size().max()))
print(f"prev_close_na_by_td_gap gt1 {int((df.prev_close.isna()&(df.td_gap>1)).sum())} eq1 {int((df.prev_close.isna()&(df.td_gap==1)).sum())} no_prior {int((df.prev_close.isna()&df.td_gap.isna()).sum())}")
print("top_ret_prev\n", df.nlargest(5,"ret_prev")[["date","code","open","close","prev_close","prior_close","ret_prev","td_gap","volume"]].to_string(index=False))
print("bottom_ret_prior\n", df.nsmallest(5,"ret_prior")[["date","code","open","close","prev_close","prior_close","ret_prior","td_gap","volume"]].to_string(index=False))
# price precision: >2 decimals suggests adjusted series segment
frac=(df.close*100-np.round(df.close*100)).abs()>1e-6
print(f"close_gt2decimals rows {int(frac.sum())} ({frac.mean()*100:.4f}%) codes {df.loc[frac,'code'].nunique()} by_year {df.groupby('year').apply(lambda x:int(((x.close*100-np.round(x.close*100)).abs()>1e-6).sum())).to_dict()}")
print("gt2dec_examples\n", df.loc[frac,["date","code","open","close","prev_close","source"]].head(8).to_string(index=False))
# ret_prev vs ret_prior mean gap (prev_close NaN drops gap-resume legs)
print(f"mean_ret_prev {df.ret_prev.mean()*100:.5f}% mean_ret_prior {df.ret_prior.mean()*100:.5f}% diff_pp_per_day {(df.ret_prev.mean()-df.ret_prior.mean())*100:.5f} approx_pp_per_242d {(df.ret_prev.mean()-df.ret_prior.mean())*242*100:.4f}")
# gt2dec segment structure per code: does scaling stop at a date (forward-adj past) ?
fr=df[frac].groupby("code").agg(frac_first=("date","min"),frac_last=("date","max"),frac_rows=("date","size"))
allc=df.groupby("code").agg(all_first=("date","min"),all_last=("date","max"),all_rows=("date","size"))
j=fr.join(allc); j["frac_share"]=j.frac_rows/j.all_rows
print(f"gt2dec_codes {len(j)} frac_share_median {j.frac_share.median():.3f} codes_frac_share_gt0.9 {int((j.frac_share>0.9).sum())} codes_frac_last_lt_all_last {int((j.frac_last<j.all_last).sum())} codes_frac_last_eq_all_last {int((j.frac_last==j.all_last).sum())}")
print("gt2dec_frac_last_year", j.frac_last.dt.year.value_counts().sort_index().to_dict())
print("FORMAL_PASS 0")
