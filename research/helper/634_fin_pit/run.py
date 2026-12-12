"""634 fin loss-filter PIT audit: pubDate (correct) vs statDate (naive lookahead). Paper only.
Run with venv python (pyarrow): ~/workspace/expert-lane-B/venv/bin/python run.py"""
import os, hashlib, time, glob
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/fin_bs.parquet", f"{W}/data/cache_full5_9y.npz")
for f in FILES: print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
fin=pd.read_parquet(FILES[0]); d=np.load(FILES[1],allow_pickle=False)
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=len(days),len(syms)
print(f"FIN634 rows={len(fin)} cols={list(fin.columns)} panel T={T} N={N} {days[0]}..{days[-1]}")
fin["netProfit"]=pd.to_numeric(fin["netProfit"],errors="coerce")
fin["code_n"]=fin["code"].str.replace(".","",regex=False)
fin["pub"]=pd.to_datetime(fin["pubDate"]); fin["stat"]=pd.to_datetime(fin["statDate"])
fin["lag"]=(fin["pub"]-fin["stat"]).dt.days
print(f"LAG634 pub_minus_stat_days median={fin.lag.median():.0f} p10={fin.lag.quantile(.1):.0f} p90={fin.lag.quantile(.9):.0f} min={fin.lag.min()} max={fin.lag.max()} pub_le_stat={int((fin.lag<=0).sum())} lag_gt_120={int((fin.lag>120).sum())}")
inpanel=fin.code_n.isin(syms)
print(f"COVER634 fin_codes={fin.code_n.nunique()} in_panel={fin[inpanel].code_n.nunique()} not_in_panel={fin[~inpanel].code_n.nunique()} panel_no_fin={N-fin[inpanel].code_n.nunique()} netProfit_missing={int(fin.netProfit.isna().sum())} netProfit_neg_share={float((fin.netProfit<0).mean()):.4f}")
dup=fin.duplicated(["code_n","stat"],keep=False)
g=fin.groupby(["code_n","pub"]); sizes=g.size()
signdiff=int((g.netProfit.apply(lambda x:(x<0).nunique())>1).sum())
print(f"DUP634 same_code_statDate_rows={int(dup.sum())} same_code_pubDate_groups_gt1={int((sizes>1).sum())} max_group={int(sizes.max())} same_pub_sign_differs_groups={signdiff} (e.g. annual+Q1 same day; tie must take latest statDate)")
sidx={s:i for i,s in enumerate(syms)}
f=fin[inpanel].copy(); f["si"]=f.code_n.map(sidx)
day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
def build(datecol):
    # latest row with datecol<=day; tie-break latest statDate then latest pub
    loss=np.zeros((T,N),bool); has=np.zeros((T,N),bool)
    ff=f.sort_values(["si",datecol,"stat","pub"],kind="mergesort")
    for si,grp in ff.groupby("si"):
        ev=np.array([x.toordinal() for x in grp[datecol]]); npv=grp.netProfit.to_numpy(float)
        k=np.searchsorted(ev,day_ord,side="right")-1
        ok=k>=0; has[ok,si]=True
        vals=np.where(ok,npv[np.maximum(k,0)],np.nan)
        loss[:,si]=ok&np.isfinite(vals)&(vals<0)
    return loss,has
loss_c,has_c=build("pub"); loss_n,has_n=build("stat")
dis=loss_c!=loss_n
print(f"FLAG634 stock_days={T*N} correct_loss={int(loss_c.sum())} ({loss_c.mean()*100:.2f}%) naive_loss={int(loss_n.sum())} ({loss_n.mean()*100:.2f}%) disagree={int(dis.sum())} ({dis.mean()*100:.3f}% of stock-days)")
print(f"FLAG634 naive_excludes_correct_keeps={int((loss_n&~loss_c).sum())} naive_keeps_correct_excludes={int((~loss_n&loss_c).sum())} has_correct={int(has_c.sum())} has_naive={int(has_n.sum())}")
yrs=np.array([int(x[:4]) for x in days])
for y in sorted(set(yrs.tolist())):
    m=yrs==y; print(f"YEAR634 {y} disagree_stock_days={int(dis[m].sum())} share={dis[m].mean()*100:.3f}% correct_loss_share={loss_c[m].mean()*100:.2f}%")
pub_set=set(fin.pub.dt.strftime("%Y-%m-%d"))
print(f"SAMEDAY634 pubDates_on_trading_days={sum(1 for x in days if x in pub_set)}/{T} distinct_pubDates={fin.pub.nunique()}")
chg=np.zeros((T,N),bool); chg[1:]=loss_c[1:]!=loss_c[:-1]
print(f"SAMEDAY634 correct_flag_change_stock_days={int(chg.sum())} (filter pubDate<=T uses report on its pubDate; whether disclosed before close unverified)")
tt,ii=np.where(dis); order=np.lexsort((ii,tt))
pick=order[np.linspace(0,len(order)-1,12).astype(int)]
for idx in pick:
    t,i=int(tt[idx]),int(ii[idx]); sub=f[f.si==i]
    rc=sub[sub.pub<=pd.Timestamp(days[t])].sort_values(["pub","stat"])
    rn=sub[sub.stat<=pd.Timestamp(days[t])].sort_values(["stat","pub"])
    def fmt(df): return "none" if len(df)==0 else f"stat={df.iloc[-1].stat.date()} pub={df.iloc[-1].pub.date()} netProfit={df.iloc[-1].netProfit:.4g}"
    print(f"SPOT634 {days[t]} {syms[i]} correct[{fmt(rc)}] loss={bool(loss_c[t,i])} | naive[{fmt(rn)}] loss={bool(loss_n[t,i])}")
pub_files=[]; stat_files=[]
for p in sorted(glob.glob(f"{W}/*.py")):
    txt=open(p,errors="ignore").read()
    if "pubDate" in txt: pub_files.append(os.path.basename(p))
    if "statDate" in txt: stat_files.append(os.path.basename(p))
print(f"CODE634 local_18wwork_py_using_pubDate={pub_files} using_statDate={stat_files}")
print("TRIALS 1 audit, 0 new rules/params; flag=latest disclosed netProfit<0 (23_earnings_filter MAIN caliber), missing!=loss")
print("NOTE pubDate is disclosure date in fin_bs (provenance vs exchange announcements unverified); same-day pubDate<=T may use after-close disclosure (unverified); same code+pubDate multiple reports tie-broken to latest statDate here, 23 code sorts by pubDate only so tie order depends on source row order (unverified in that script); deducted-profit field absent (23 prereg), not proxied.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
