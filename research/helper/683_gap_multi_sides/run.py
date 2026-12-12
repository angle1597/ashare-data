"""683 gap multi ex-2024 10wk two-side composition concentration (per-week high vs body, drop-largest-week). Based on 678 verbatim caliber.
Descriptive only, no filter, 0 new params. Reuses 673/668 caliber verbatim:
635 build_cold, gap=entry open/prior close-1, high>3%, body=-3%..+3%,
paired unit=ISO week, diff=weekly high net mean - same-week body net mean
(net@0.5%; same cost both sides, diff cost-invariant).
First reproduce 673 anchors (multi 16wk -3.675pp; ex-2024 10wk -2.615pp neg8/10),
then list ex-2024 10 multi weeks per-week and compare with single-high weeks in the same
ISO years (2019/2021/2022/2025) and ex-2024 singles. Paper only."""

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
for dt,v in zip(body.entry_date,body.net): bw.setdefault(wk_key(dt),[]).append(v)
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


# ---- 683: ex-2024 multi 10wk two-side (high vs body) concentration + drop-largest-week ----
# "构成相反" (678): multi high wk_avg>0 & body wk_avg large positive (body-strong),
# vs same-year single high wk_avg<0 & body small positive (high-weak).
# Largest week is ambiguous, so test all pre-existing extremal definitions, 0 new params:
# max|diff| (most neg), max diff (most pos)=max high_mean, max body_mean; plus LOWO ranges,
# sign counts, medians, top1/top2 concentration, drop-top2 as concentration check (descriptive).
print("\n== 683 TWO-SIDE PER-WEEK (multi ex2024 10wk, net@0.5%) ==")
m=m_ex.copy()
h=m.high_mean.values; bd=m.body_mean.values; dd=m["diff"].values
labels=[f"{int(r.iso_year)}-W{int(r.week):02d}" for _,r in m.iterrows()]
for lab,hh,bb,df_ in zip(labels,h,bd,dd):
    print(f"SIDE_WK {lab} high={hh*100:+.3f}% body={bb*100:+.3f}% diff={df_*100:+.3f}pp "
          f"share_high_sum={hh/h.sum()*100:+.1f}% share_body_sum={bb/bd.sum()*100:+.1f}% "
          f"high_pos={bool(hh>0)} body_pos={bool(bb>0)}")
def side_summ(tag, hh, bb):
    df_=hh-bb
    print(f"{tag} weeks={len(hh)} high_avg={hh.mean()*100:+.3f}% high_med={np.median(hh)*100:+.3f}% high_pos={int((hh>0).sum())}/{len(hh)} "
          f"body_avg={bb.mean()*100:+.3f}% body_med={np.median(bb)*100:+.3f}% body_pos={int((bb>0).sum())}/{len(bb)} "
          f"diff_mean={df_.mean()*100:+.3f}pp diff_med={np.median(df_)*100:+.3f}pp t={tstat(df_):+.3f} neg={int((df_<0).sum())}/{len(df_)}")
    return df_
side_summ("SIDE_MULTI_EX24_ALL10", h, bd)
# single same-year aggregate sides (678 reference, recomputed from pdf)
sh=s_same.high_mean.values; sb=s_same.body_mean.values
side_summ("SIDE_SINGLE_SAME_YEARS25", sh, sb)
print(f"OPPOSITE_GAP multi_minus_single high_avg_gap={(h.mean()-sh.mean())*100:+.3f}pp body_avg_gap={(bd.mean()-sb.mean())*100:+.3f}pp "
      f"multi_high_pos={bool(h.mean()>0)} single_high_neg={bool(sh.mean()<0)}")
# concentration
for name,arr in [("HIGH",h),("BODY",bd)]:
    pos=arr[arr>0]; neg=arr[arr<0]
    srt=np.sort(arr)[::-1]
    print(f"CONC_{name} sum={arr.sum()*100:+.3f}pp pos_sum={pos.sum()*100:+.3f}pp pos_n={len(pos)} neg_sum={neg.sum()*100:+.3f}pp neg_n={len(neg)} "
          f"top1={srt[0]*100:+.3f}% top1_share_pos_sum={srt[0]/pos.sum()*100:.1f}% top2_share_pos_sum={srt[:2].sum()/pos.sum()*100:.1f}% "
          f"top3_share_pos_sum={srt[:3].sum()/pos.sum()*100:.1f}% sorted_desc="+" ".join(f"{v*100:+.3f}" for v in srt))
negd=dd[dd<0]; posd=dd[dd>0]
print(f"CONC_DIFF neg_sum={negd.sum()*100:+.3f}pp neg_n={len(negd)} pos_sum={posd.sum()*100:+.3f}pp pos_n={len(posd)} "
      f"top3_neg_share_neg_sum={np.sort(negd)[:3].sum()/negd.sum()*100:.1f}% top1_neg_share={np.sort(negd)[0]/negd.sum()*100:.1f}%")
# LOWO ranges for each side
for name,arr in [("HIGH",h),("BODY",bd),("DIFF",dd)]:
    lowos=np.array([np.delete(arr,i).mean() for i in range(len(arr))])
    print(f"LOWO_{name} avg_range={lowos.min()*100:+.3f}..{lowos.max()*100:+.3f}% crosses_zero={bool(lowos.min()<0<lowos.max())} "
          f"min_drop={labels[int(np.argmin(lowos))]} max_drop={labels[int(np.argmax(lowos))]}")
# drop-largest-week variants
variants=[("DROP_MAX_ABSDIFF_MOST_NEG", int(np.argmin(dd))),
          ("DROP_MAX_DIFF_MOST_POS_EQ_MAX_HIGH", int(np.argmax(dd))),
          ("DROP_MAX_BODY", int(np.argmax(bd))),
          ("DROP_MIN_BODY", int(np.argmin(bd))),
          ("DROP_MIN_HIGH", int(np.argmin(h)))]
assert int(np.argmax(dd))==int(np.argmax(h))
for tag,i in variants:
    print(f"-- {tag} dropped={labels[i]} high={h[i]*100:+.3f}% body={bd[i]*100:+.3f}% diff={dd[i]*100:+.3f}pp")
    hh=np.delete(h,i); bb=np.delete(bd,i)
    side_summ(tag, hh, bb)
    print(f"{tag}_VS_SINGLE high_avg_gap={(hh.mean()-sh.mean())*100:+.3f}pp body_avg_gap={(bb.mean()-sb.mean())*100:+.3f}pp "
          f"high_still_pos={bool(hh.mean()>0)} body_still_gt_single={bool(bb.mean()>sb.mean())} high_still_gt_single={bool(hh.mean()>sh.mean())}")
# drop top-2 concentration checks (descriptive)
for tag,idxs in [("DROP_TOP2_HIGH", np.argsort(h)[-2:]), ("DROP_TOP2_BODY", np.argsort(bd)[-2:]),
                 ("DROP_TOP2_POS_DIFF_BOTH_POS_WK", np.where(dd>0)[0])]:
    keep=np.array([i for i in range(len(h)) if i not in set(idxs.tolist())])
    print(f"-- {tag} dropped={','.join(labels[i] for i in idxs)}")
    side_summ(tag, h[keep], bd[keep])
    print(f"{tag}_VS_SINGLE high_avg_gap={(h[keep].mean()-sh.mean())*100:+.3f}pp body_avg_gap={(bd[keep].mean()-sb.mean())*100:+.3f}pp "
          f"high_still_pos={bool(h[keep].mean()>0)}")
print(f"\nENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()}")
print("TRIALS 1 descriptive two-side concentration decomposition of 678 ex-2024 multi 10wk (threshold +3%, n_high split, 2024 exclusion inherited), 0 new params, 0 filters derived, no param scan")
print("NOTE event layer, overlapping 10d holds, paired weeks not independent, t no HAC/multiple-testing correction; "
      "survivorship/delisted as inherited panel, unverified (未核实). Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")
