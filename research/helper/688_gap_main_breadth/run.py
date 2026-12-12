"""688 gap multi body-strength weekly source: breadth vs body-count composition.
683: multi ex-2024 body 10/10 wk positive, LOWO wk avg still >+3%.
Here per-week body n/return vs single-high weeks same years, judge breadth vs count.
Descriptive only, no filter, 0 new params. Reuses 683/678 caliber verbatim:
635 build_cold, gap=entry open/prior close-1, high>3%, body=-3%..+3%,
paired unit=ISO week, net@0.5% (diff cost-invariant). Paper only."""

import os, time, datetime as _dt, gc, hashlib
import numpy as np, pandas as pd
T0=time.time()
for p in ["~/workspace/18w-work/data/cache_full5_9y.npz","~/workspace/18w-work/bs_aligned_9y.npz"]:
    fp=os.path.expanduser(p); h=hashlib.sha256()
    with open(fp,"rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""): h.update(chunk)
    print(f"MANIFEST {fp} sha256={h.hexdigest()} bytes={os.path.getsize(fp)}")

src=open(os.path.expanduser("~/workspace/helper635_636/635_run.py")).read()
a=src.index("def build_cold():"); b=src.index("# ---- 635 appended")
ns={}; exec(src[a:b],ns)
days,P,cand,gate,exidx,ev_t,ev_gross=ns["build_cold"](); gc.collect()
assert len(ev_t)==7923, len(ev_t)
net=ev_gross-0.005
print(f"REPRO cold gate-open n={len(net)} net_mean@0.5%={net.mean()*100:+.3f}% (658 anchor 7923/+0.104%)")
assert abs(net.mean()*100-0.104)<0.0005

W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_9y.npz",allow_pickle=False)
O,C,V=(d[k].astype(float) for k in "OCV")
days2=[str(x)[:10] for x in d["days"]]
assert days2==list(days)
T,N=C.shape
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
ev_i=[]; chk_t=[]
for t in range(1,T-1):
    if gate[t]:
        idx=np.where(cand[t])[0]
        if len(idx): ev_i.extend(idx.tolist()); chk_t.extend([t]*len(idx))
ev_i=np.array(ev_i); chk_t=np.array(chk_t)
assert len(ev_i)==len(ev_t) and (chk_t==ev_t).all()
gap=O[ev_t,ev_i]/Cf[ev_t-1,ev_i]-1.0
df=pd.DataFrame(dict(entry_date=[days[t] for t in ev_t],
                     year=np.array([int(days[t][:4]) for t in ev_t]),
                     gross=ev_gross,net=net,gap=gap))
def lab(g):
    if not np.isfinite(g): return "gap_nan"
    return "gap<-3%" if g<-0.03 else ("gap-3~0%" if g<0 else ("gap0~3%" if g<=0.03 else "gap>3%"))
df["bin"]=df.gap.map(lab)
print(f"FUNNEL gate_open={len(df)} gap_finite={int(np.isfinite(gap).sum())} "
      f"low<-3%={int((df.bin=='gap<-3%').sum())} body-3~+3%={int(df.bin.isin(['gap-3~0%','gap0~3%']).sum())} "
      f"high>3%={int((df.bin=='gap>3%').sum())} nan={int((df.bin=='gap_nan').sum())}")
high=df[df.bin=="gap>3%"].copy()
body=df[df.bin.isin(["gap-3~0%","gap0~3%"])].copy()
assert len(high)==88 and len(body)==7777
print(f"ANCHOR653 high_n=88 net={high.net.mean()*100:+.3f}% (ref -2.035%) body_n=7777 net={body.net.mean()*100:+.3f}% (ref +0.152%)")
assert abs(high.net.mean()*100-(-2.035))<0.001 and abs(body.net.mean()*100-0.152)<0.001
for c in (0.0025,0.005,0.01):
    print(f"COST cost={c*100:.2f}% high_net={(high.gross.mean()-c)*100:+.3f}% body_net={(body.gross.mean()-c)*100:+.3f}% diff={(high.gross.mean()-body.gross.mean())*100:+.3f}pp (cost-invariant)")

def wk_key(dt):
    y,w,_=_dt.date.fromisoformat(dt).isocalendar(); return (y,w)
hw={}; bw={}; hdates={}
for dt,v in zip(high.entry_date,high.net):
    hw.setdefault(wk_key(dt),[]).append(v); hdates.setdefault(wk_key(dt),[]).append(dt)
bw_dates={}
for dt,v in zip(body.entry_date,body.net):
    bw.setdefault(wk_key(dt),[]).append(v); bw_dates.setdefault(wk_key(dt),[]).append(dt)
paired=[dict(iso_year=k[0],week=k[1],high_dates=",".join(hdates[k]),
             high_mean=np.mean(hw[k]),body_mean=np.mean(bw[k]),
             diff=np.mean(hw[k])-np.mean(bw[k]),n_high=len(hw[k]),n_body=len(bw[k]))
        for k in sorted(hw) if k in bw]
pdf=pd.DataFrame(paired)
def tstat(x):
    x=np.asarray(x,float)
    if len(x)<3 or x.std(ddof=1)==0: return float("nan")
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
dmean=pdf["diff"].values
single=pdf[pdf.n_high==1]; multi=pdf[pdf.n_high>=2]
x1=single["diff"].values; x2=multi["diff"].values
print(f"ANCHOR668 paired63 mean={dmean.mean()*100:+.3f}pp med={np.median(dmean)*100:+.3f}pp t={tstat(dmean):+.3f} neg={int((dmean<0).sum())}/63 (ref -3.498pp/-4.701pp/t=-4.032/44neg)")
print(f"ANCHOR668 single47 mean={x1.mean()*100:+.3f}pp t={tstat(x1):+.3f} neg={int((x1<0).sum())}/47 (ref -3.438pp/t=-3.524/32neg)")
print(f"ANCHOR668 multi16 mean={x2.mean()*100:+.3f}pp med={np.median(x2)*100:+.3f}pp p10={np.quantile(x2,.1)*100:+.3f}pp p90={np.quantile(x2,.9)*100:+.3f}pp sd={x2.std(ddof=1)*100:.3f}pp t={tstat(x2):+.3f} neg={int((x2<0).sum())}/16 high_n={int(multi.n_high.sum())} body_n={int(multi.n_body.sum())} (ref -3.675pp/-4.016pp/t=-1.918/12neg/41high)")
assert len(pdf)==63 and len(single)==47 and len(multi)==16
assert abs(dmean.mean()*100-(-3.498))<0.001 and abs(x1.mean()*100-(-3.438))<0.001 and abs(x2.mean()*100-(-3.675))<0.001
assert abs(tstat(dmean)-(-4.032))<0.001 and abs(tstat(x2)-(-1.918))<0.001
vc=pdf.n_high.value_counts().sort_index()
print("N_HIGH_DIST "+" ".join(f"n_high={int(k)}:{int(v)}wk({int(v)*int(k)}high)" for k,v in vc.items())+f" total_wk={len(pdf)} total_high={int(pdf.n_high.sum())}")


# ---- 678: multi ex-2024 10wk per-week + single same-year contrast ----
def summ(tag, s):
    x=s["diff"].values
    if len(x)==0:
        print(f"{tag} weeks=0"); return x
    sd=x.std(ddof=1) if len(x)>1 else float("nan")
    print(f"{tag} weeks={len(x)} high_n={int(s.n_high.sum())} body_n={int(s.n_body.sum())} "
          f"mean={x.mean()*100:+.3f}pp med={np.median(x)*100:+.3f}pp p10={np.quantile(x,.1)*100:+.3f}pp p90={np.quantile(x,.9)*100:+.3f}pp "
          f"sd={sd*100:.3f}pp t={tstat(x):+.3f} neg={int((x<0).sum())}/{len(x)} diff_sum={x.sum()*100:+.3f}pp "
          f"wk_high_avg={s.high_mean.mean()*100:+.3f}% wk_body_avg={s.body_mean.mean()*100:+.3f}%")
    return x
def welch(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float)
    if len(a)<2 or len(b)<2: return float("nan")
    return float((a.mean()-b.mean())/np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)))

print("\n== 678 ANCHOR673 ex2024 ==")
m_ex=multi[multi.iso_year!=2024]; x_ex=m_ex["diff"].values
summ("ANCHOR673_MULTI_EX2024", m_ex)
assert len(m_ex)==10 and abs(x_ex.mean()*100-(-2.615))<0.001 and int((x_ex<0).sum())==8
assert abs(np.median(x_ex)*100-(-4.016))<0.001 and abs(tstat(x_ex)-(-1.145))<0.001
m24=multi[multi.iso_year==2024]; summ("MULTI_2024_ONLY", m24)
assert len(m24)==6 and abs(m24["diff"].mean()*100-(-5.440))<0.001
print(f"RATIO ex2024_mean/multi16_mean={x_ex.mean()/x2.mean()*100:.1f}% ex2024_mean/single47_mean={x_ex.mean()/x1.mean()*100:.1f}% "
      f"ex2024_mean/multi2024_mean={x_ex.mean()/m24['diff'].mean()*100:.1f}% (magnitudes, all negative)")

print("\n== EX2024 MULTI 10WK PER-WEEK ==")
tot=x_ex.sum()
for _,r in m_ex.iterrows():
    print(f"EX24_WK {int(r.iso_year)}-W{int(r.week):02d} dates={r.high_dates} n_high={int(r.n_high)} n_body={int(r.n_body)} "
          f"high_mean={r.high_mean*100:+.3f}% body_mean={r.body_mean*100:+.3f}% diff={r['diff']*100:+.3f}pp "
          f"share_of_ex24_sum={r['diff']/tot*100:+.1f}% contrib_to_ex24_mean={r['diff']/len(x_ex)*100:+.3f}pp")
print(f"EX24_NHIGH_DIST "+" ".join(f"n_high={int(k)}:{int(v)}wk" for k,v in m_ex.n_high.value_counts().sort_index().items())+f" high_total={int(m_ex.n_high.sum())}")
# sorted diffs, leave-one-week-out
xs=np.sort(x_ex)
print("EX24_SORTED_DIFFS "+" ".join(f"{v*100:+.3f}pp" for v in xs))
lowos=[np.delete(x_ex,i).mean() for i in range(len(x_ex))]
print(f"EX24_LOWO mean_range={min(lowos)*100:+.3f}..{max(lowos)*100:+.3f}pp all_neg={bool(max(lowos)<0)} "
      f"drop_most_neg_mean={np.delete(x_ex,int(np.argmin(x_ex))).mean()*100:+.3f}pp drop_most_pos_mean={np.delete(x_ex,int(np.argmax(x_ex))).mean()*100:+.3f}pp")
# by year within ex2024
for y in sorted(m_ex.iso_year.unique()):
    summ(f"EX24_YEAR_{y}", m_ex[m_ex.iso_year==y])

print("\n== SINGLE-HIGH SAME-YEAR CONTRAST ==")
years_ex=sorted(m_ex.iso_year.unique())
s_same=single[single.iso_year.isin(years_ex)]; xs_same=summ("SINGLE_SAME_YEARS_2019_2021_2022_2025", s_same)
s_ex=single[single.iso_year!=2024]; xs_ex=summ("SINGLE_EX2024_ALLYEARS", s_ex)
s_24=single[single.iso_year==2024]; summ("SINGLE_2024_ONLY", s_24)
summ("SINGLE_ALL47", single)
summ("PAIRED_EX2024", pdf[pdf.iso_year!=2024])
summ("PAIRED_2024_ONLY", pdf[pdf.iso_year==2024])
for y in years_ex:
    sm=m_ex[m_ex.iso_year==y]; ss=single[single.iso_year==y]
    xm=sm["diff"].values; xss=ss["diff"].values
    print(f"YEAR_CONTRAST {y} multi_wk={len(sm)} multi_mean={xm.mean()*100:+.3f}pp multi_neg={int((xm<0).sum())}/{len(sm)} | "
          f"single_wk={len(ss)} single_mean={xss.mean()*100:+.3f}pp single_med={np.median(xss)*100:+.3f}pp single_t={tstat(xss):+.3f} single_neg={int((xss<0).sum())}/{len(ss)} | "
          f"multi_minus_single={(xm.mean()-xss.mean())*100:+.3f}pp")
# years with single but no multi ex2024, for coverage
for y in sorted(pdf.iso_year.unique()):
    if y not in years_ex:
        ss=single[single.iso_year==y]
        if len(ss): print(f"YEAR_NO_MULTI_EX24 {y} single_wk={len(ss)} single_mean={ss['diff'].mean()*100:+.3f}pp neg={int((ss['diff']<0).sum())}/{len(ss)} multi_wk={int((multi.iso_year==y).sum())}")
print(f"DIFF_OF_DIFFS multi_ex24_minus_single_same_years={(x_ex.mean()-xs_same.mean())*100:+.3f}pp welch_t={welch(x_ex,xs_same):+.3f} (descriptive, overlapping holds)")
print(f"DIFF_OF_DIFFS multi_ex24_minus_single_ex24={(x_ex.mean()-xs_ex.mean())*100:+.3f}pp welch_t={welch(x_ex,xs_ex):+.3f}")
print(f"DIFF_OF_DIFFS multi16_minus_single47={(x2.mean()-x1.mean())*100:+.3f}pp welch_t={welch(x2,x1):+.3f}")
print(f"MAGNITUDE multi_ex24_abs={abs(x_ex.mean())*100:.3f}pp single_same_abs={abs(xs_same.mean())*100:.3f}pp ratio={abs(x_ex.mean())/abs(xs_same.mean())*100:.1f}%")
# segments ex2024 multi vs single same years
for lab2,mask_m,mask_s in [("2018-20",m_ex.iso_year<=2020,s_same.iso_year<=2020),
                           ("2021-23",(m_ex.iso_year>=2021)&(m_ex.iso_year<=2023),(s_same.iso_year>=2021)&(s_same.iso_year<=2023)),
                           ("2025",m_ex.iso_year==2025,s_same.iso_year==2025)]:
    summ(f"SEG_MULTI_EX24_{lab2}", m_ex[mask_m]); summ(f"SEG_SINGLE_SAME_{lab2}", s_same[mask_s])


# ---- 688: body-strength source: breadth (across/within weeks) vs body-count composition ----
# Questions, 0 new params, no filter:
#  (a) per-week body n/mean multi10 vs single-same-years25; week-equal vs trade-weighted (pooled)
#  (b) does larger n_body predict higher body_mean? corr + descriptive OLS slope, predicted n-gap share
#  (c) within-week breadth: win rate, median trade, drop-top1-body-trade-per-week mean
#  (d) entry-day spread of body trades within week
print("\n== 688 BODY PER-WEEK: MULTI EX2024 10WK ==")
def wk_body_rows(frame):
    rows=[]
    for _,r in frame.iterrows():
        k=(int(r.iso_year),int(r.week)); arr=np.array(bw[k],float); dts=bw_dates[k]
        rows.append(dict(label=f"{k[0]}-W{k[1]:02d}",iso_year=k[0],n_body=len(arr),n_high=int(r.n_high),
                         body_mean=arr.mean(),body_med=np.median(arr),win=(arr>0).mean(),
                         body_sd=(arr.std(ddof=1) if len(arr)>1 else float('nan')),body_sum=arr.sum(),top1=arr.max(),
                         mean_ex_top1=(np.sort(arr)[:-1].mean() if len(arr)>1 else float('nan')),distinct_days=len(set(dts)),
                         high_mean=r.high_mean,diff=r["diff"]))
    return rows
mrows=wk_body_rows(m_ex); srows=wk_body_rows(s_same)
for r in mrows:
    print(f"BODY_WK_MULTI {r['label']} n_high={r['n_high']} n_body={r['n_body']} distinct_body_days={r['distinct_days']} "
          f"body_mean={r['body_mean']*100:+.3f}% body_med_trade={r['body_med']*100:+.3f}% win={r['win']*100:.1f}% "
          f"body_sd={r['body_sd']*100:.3f}pp top1_trade={r['top1']*100:+.3f}% mean_ex_top1={r['mean_ex_top1']*100:+.3f}% "
          f"high_mean={r['high_mean']*100:+.3f}% diff={r['diff']*100:+.3f}pp")
print("\n== 688 BODY PER-WEEK: SINGLE SAME-YEARS 25WK (sorted by n_body desc) ==")
for r in sorted(srows,key=lambda z:-z['n_body']):
    print(f"BODY_WK_SINGLE {r['label']} n_high={r['n_high']} n_body={r['n_body']} distinct_body_days={r['distinct_days']} "
          f"body_mean={r['body_mean']*100:+.3f}% body_med_trade={r['body_med']*100:+.3f}% win={r['win']*100:.1f}% "
          f"mean_ex_top1={r['mean_ex_top1']*100:+.3f}% high_mean={r['high_mean']*100:+.3f}% diff={r['diff']*100:+.3f}pp")

def body_agg(tag, rows):
    bm=np.array([r['body_mean'] for r in rows]); nb=np.array([r['n_body'] for r in rows],float)
    pooled=np.concatenate([np.array(bw[(r['iso_year'],int(r['label'].split('-W')[1]))],float) for r in rows])
    wk_win=np.array([r['win'] for r in rows]); wk_med=np.array([r['body_med'] for r in rows])
    ex1=np.array([r['mean_ex_top1'] for r in rows]); dd=np.array([r['distinct_days'] for r in rows],float)
    print(f"{tag} weeks={len(rows)} body_trades={int(nb.sum())} n_body_per_wk mean={nb.mean():.2f} med={np.median(nb):.1f} "
          f"min={int(nb.min())} max={int(nb.max())} sd={nb.std(ddof=1):.2f} distinct_days_per_wk mean={dd.mean():.2f} med={np.median(dd):.1f}")
    print(f"{tag}_RET wk_equal_body_avg={bm.mean()*100:+.3f}% wk_med={np.median(bm)*100:+.3f}% wk_p10={np.quantile(bm,.1)*100:+.3f}% "
          f"wk_p90={np.quantile(bm,.9)*100:+.3f}% wk_pos={int((bm>0).sum())}/{len(bm)} wk_t={tstat(bm):+.3f} "
          f"trade_weighted_pooled={pooled.mean()*100:+.3f}% pooled_med_trade={np.median(pooled)*100:+.3f}% "
          f"pooled_win={(pooled>0).mean()*100:.1f}% pooled_p10={np.quantile(pooled,.1)*100:+.3f}% pooled_p90={np.quantile(pooled,.9)*100:+.3f}%")
    print(f"{tag}_BREADTH wk_equal_win_avg={wk_win.mean()*100:.1f}% wk_win_med={np.median(wk_win)*100:.1f}% "
          f"wk_equal_med_trade_avg={wk_med.mean()*100:+.3f}% med_trade_pos_wk={int((wk_med>0).sum())}/{len(wk_med)} "
          f"drop_top1_per_wk_wk_avg={np.nanmean(ex1)*100:+.3f}% drop_top1_pos_wk={int((ex1>0).sum())}/{int(np.isfinite(ex1).sum())}")
    return bm,nb,pooled
print("\n== 688 AGGREGATES: WEEK-EQUAL vs TRADE-WEIGHTED ==")
bm_m,nb_m,pool_m=body_agg("BODY_MULTI_EX24_10WK",mrows)
bm_s,nb_s,pool_s=body_agg("BODY_SINGLE_SAME_25WK",srows)
body_agg("BODY_SINGLE_EX24_40WK",wk_body_rows(s_ex))
body_agg("BODY_PAIRED_EX24_50WK",wk_body_rows(pdf[pdf.iso_year!=2024]))
assert abs(bm_m.mean()*100-3.646)<0.001 and abs(bm_s.mean()*100-0.457)<0.001
assert int(nb_m.sum())==499 and int(nb_s.sum())==756 and int((bm_m>0).sum())==10
print(f"BODY_GAP wk_equal_gap={(bm_m.mean()-bm_s.mean())*100:+.3f}pp trade_weighted_gap={(pool_m.mean()-pool_s.mean())*100:+.3f}pp "
      f"n_body_per_wk_gap={nb_m.mean()-nb_s.mean():+.2f} welch_t_n={welch(nb_m,nb_s):+.3f} welch_t_wk_body={welch(bm_m,bm_s):+.3f} "
      f"(descriptive, overlapping holds)")

def corr_slope(tag, nb, bm):
    # Pearson + Spearman (rank Pearson) + OLS slope pp per +10 body trades; descriptive only
    def pear(a,b): return float(np.corrcoef(a,b)[0,1]) if len(a)>2 and np.std(a)>0 and np.std(b)>0 else float('nan')
    ra=pd.Series(nb).rank().values; rb=pd.Series(bm).rank().values
    slope=float(np.polyfit(nb,bm,1)[0]) if len(nb)>2 else float('nan')
    print(f"{tag} weeks={len(nb)} pearson_n_body_vs_body_mean={pear(nb,bm):+.3f} spearman={pear(ra,rb):+.3f} "
          f"ols_slope_pp_per_10_trades={slope*10*100:+.3f}pp")
    return slope
print("\n== 688 COUNT COMPOSITION: n_body vs body_mean ==")
sl_m=corr_slope("CORR_MULTI10",nb_m,bm_m)
sl_s=corr_slope("CORR_SINGLE25",nb_s,bm_s)
sl_c=corr_slope("CORR_COMBINED35",np.concatenate([nb_m,nb_s]),np.concatenate([bm_m,bm_s]))
allrows=wk_body_rows(pdf); corr_slope("CORR_PAIRED63",np.array([r['n_body'] for r in allrows],float),np.array([r['body_mean'] for r in allrows]))
exrows=wk_body_rows(pdf[pdf.iso_year!=2024]); corr_slope("CORR_PAIRED_EX24_50",np.array([r['n_body'] for r in exrows],float),np.array([r['body_mean'] for r in exrows]))
gap=(bm_m.mean()-bm_s.mean())*100; dnb=nb_m.mean()-nb_s.mean()
for tag,sl in [("combined35",sl_c),("single25",sl_s),("multi10",sl_m)]:
    pred=sl*dnb*100
    print(f"N_GAP_ACCOUNTING slope_from={tag} dn={dnb:+.2f} predicted_body_gap={pred:+.3f}pp actual_wk_gap={gap:+.3f}pp "
          f"predicted_share_of_gap={pred/gap*100:+.1f}% residual={gap-pred:+.3f}pp (linear descriptive accounting, not causal)")
# reweight single weeks to multi n distribution is trade-weighting above; also equal-n check:
# week-equal body avg if each multi week weighted by 1/n (inverse-count) vs n (trade) vs equal
for tag,bm,nb in [("MULTI10",bm_m,nb_m),("SINGLE25",bm_s,nb_s)]:
    print(f"WEIGHTING_{tag} equal={bm.mean()*100:+.3f}% n_weighted={np.average(bm,weights=nb)*100:+.3f}% "
          f"inv_n_weighted={np.average(bm,weights=1/nb)*100:+.3f}%")
# LOWO body (683 anchor) + n range of dropped week
lowos=np.array([np.delete(bm_m,i).mean() for i in range(len(bm_m))])
print(f"LOWO_BODY_MULTI10 avg_range={lowos.min()*100:+.3f}..{lowos.max()*100:+.3f}% all_above_3pct={bool(lowos.min()>0.03)}")
# by year / segment body side
print("\n== 688 BODY BY YEAR/SEGMENT (multi vs single same years) ==")
for y in years_ex:
    mm=[r for r in mrows if r['iso_year']==y]; ss=[r for r in srows if r['iso_year']==y]
    print(f"BODY_YEAR {y} multi_wk={len(mm)} multi_n_per_wk={np.mean([r['n_body'] for r in mm]):.2f} multi_body_wk_avg={np.mean([r['body_mean'] for r in mm])*100:+.3f}% "
          f"multi_pos={int(sum(r['body_mean']>0 for r in mm))}/{len(mm)} | single_wk={len(ss)} single_n_per_wk={np.mean([r['n_body'] for r in ss]):.2f} "
          f"single_body_wk_avg={np.mean([r['body_mean'] for r in ss])*100:+.3f}% single_pos={int(sum(r['body_mean']>0 for r in ss))}/{len(ss)} | "
          f"body_gap={(np.mean([r['body_mean'] for r in mm])-np.mean([r['body_mean'] for r in ss]))*100:+.3f}pp")
for lab2,cond in [("2018-20",lambda y:y<=2020),("2021-23",lambda y:2021<=y<=2023),("2025",lambda y:y==2025)]:
    mm=[r for r in mrows if cond(r['iso_year'])]; ss=[r for r in srows if cond(r['iso_year'])]
    print(f"BODY_SEG {lab2} multi_wk={len(mm)} multi_body_wk_avg={np.mean([r['body_mean'] for r in mm])*100:+.3f}% multi_n_per_wk={np.mean([r['n_body'] for r in mm]):.2f} | "
          f"single_wk={len(ss)} single_body_wk_avg={np.mean([r['body_mean'] for r in ss])*100:+.3f}% single_n_per_wk={np.mean([r['n_body'] for r in ss]):.2f} | "
          f"body_gap={(np.mean([r['body_mean'] for r in mm])-np.mean([r['body_mean'] for r in ss]))*100:+.3f}pp")
# P2 fixed segments (inherited segment definition, descriptive)
for lab2,lo,hi in [("2021-23",2021,2023),("2024-26",2024,2026)]:
    mm=wk_body_rows(multi[(multi.iso_year>=lo)&(multi.iso_year<=hi)])
    ss=wk_body_rows(single[(single.iso_year>=lo)&(single.iso_year<=hi)])
    print(f"P2_SEG {lab2} multi_wk={len(mm)} multi_body_wk_avg={np.mean([r['body_mean'] for r in mm])*100:+.3f}% multi_n_per_wk={np.mean([r['n_body'] for r in mm]):.2f} multi_pos={int(sum(r['body_mean']>0 for r in mm))}/{len(mm)} | "
          f"single_wk={len(ss)} single_body_wk_avg={np.mean([r['body_mean'] for r in ss])*100:+.3f}% single_n_per_wk={np.mean([r['n_body'] for r in ss]):.2f} single_pos={int(sum(r['body_mean']>0 for r in ss))}/{len(ss)} | "
          f"body_gap={(np.mean([r['body_mean'] for r in mm])-np.mean([r['body_mean'] for r in ss]))*100:+.3f}pp")
print(f"\nENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()}")
print("TRIALS 1 descriptive body-breadth/count decomposition of 683 multi ex-2024 10wk vs single same-years 25wk (threshold +3%, n_high split, 2024 exclusion inherited), 0 new params, 0 filters derived, no param scan")
print("NOTE event layer, overlapping 10d holds, paired weeks not independent, t/corr no HAC/multiple-testing correction; "
      "survivorship/delisted as inherited panel, unverified (未核实). Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")
