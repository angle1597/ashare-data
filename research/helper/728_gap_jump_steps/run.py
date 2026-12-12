"""713 gap 2019-W16/W17 adjacent-cluster composition (708 follow-up, descriptive only).
693: multi ex-2024 body neg_mean -3.181% vs single same-year -5.248%,
Shapley neg-mean effect +0.817pp = 28.7% of +2.852pp gap.
Here conditional negative-trade quantiles / left-tail shares / floored &
trimmed neg means, judge left-tail truncation vs overall shift.
Descriptive only, no filter, 0 new params (tail thresholds descriptive
accounting only). Reuses 693/688 caliber verbatim. Paper only."""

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



# ---- 693: per-trade decomposition multi body vs single body ----
def pooled(frame):
    return np.concatenate([np.array(bw[(int(r.iso_year),int(r.week))],float) for _,r in frame.iterrows()])
pool_m=pooled(m_ex); pool_s=pooled(s_same)
assert len(pool_m)==499 and len(pool_s)==756
assert abs(pool_m.mean()*100-3.498)<0.001 and abs(pool_s.mean()*100-0.646)<0.001
assert abs((pool_m>0).mean()*100-69.7)<0.05 and abs((pool_s>0).mean()*100-51.2)<0.05
print("\n== 693 PER-TRADE DECOMP (net@0.5%, pooled body trades) ==")
def decomp(tag,x):
    pos=x[x>0]; neg=x[x<0]; zero=int((x==0).sum())
    p=len(pos)/len(x); mu_pos=pos.mean(); mu_neg=neg.mean()
    payoff=mu_pos/abs(mu_neg)
    qs={q:np.quantile(x,q) for q in (0,.01,.05,.10,.25,.50,.75,.90,.95,.99,1)}
    print(f"{tag} n={len(x)} mean={x.mean()*100:+.3f}% med={qs[.5]*100:+.3f}% sd={x.std(ddof=1)*100:.3f}pp "
          f"win={p*100:.1f}% n_pos={len(pos)} n_neg={len(neg)} n_zero={zero}")
    print(f"{tag}_QUANT "+" ".join(f"p{int(q*100)}={v*100:+.3f}%" for q,v in qs.items()))
    print(f"{tag}_POSNEG pos_mean={mu_pos*100:+.3f}% pos_med={np.median(pos)*100:+.3f}% neg_mean={mu_neg*100:+.3f}% "
          f"neg_med={np.median(neg)*100:+.3f}% payoff_ratio_pos_over_absneg={payoff:.3f} "
          f"contrib_pos={p*mu_pos*100:+.3f}pp contrib_neg={(1-p)*mu_neg*100:+.3f}pp check_sum={(p*mu_pos+(1-p)*mu_neg)*100:+.3f}%")
    srt=np.sort(x)[::-1]; tot=x.sum(); possum=pos.sum(); negsum=neg.sum()
    for frac in (0.01,0.05,0.10,0.20):
        k=max(1,int(round(frac*len(x)))); top=srt[:k]
        print(f"{tag}_TAIL top{int(frac*100)}pct k={k} thresh_min_in_top={top.min()*100:+.3f}% top_mean={top.mean()*100:+.3f}% "
              f"share_of_net_sum={top.sum()/tot*100:+.1f}% share_of_pos_sum={top.sum()/possum*100:.1f}% "
              f"mean_ex_top={srt[k:].mean()*100:+.3f}% win_ex_top={(srt[k:]>0).mean()*100:.1f}%")
    # bottom tail symmetric descriptive
    asc=np.sort(x)
    for frac in (0.05,0.10):
        k=max(1,int(round(frac*len(x)))); bot=asc[:k]
        print(f"{tag}_BOT bot{int(frac*100)}pct k={k} bot_mean={bot.mean()*100:+.3f}% share_of_neg_sum={bot.sum()/negsum*100:.1f}% mean_ex_bot={asc[k:].mean()*100:+.3f}%")
    # winsor-ish descriptive: cap at p90/p95 (not a filter/rule)
    for q in (.90,.95):
        cap=np.quantile(x,q); xc=np.minimum(x,cap)
        print(f"{tag}_CAP p{int(q*100)} cap={cap*100:+.3f}% capped_mean={xc.mean()*100:+.3f}%")
    return dict(n=len(x),mean=x.mean(),p=p,mu_pos=mu_pos,mu_neg=mu_neg,payoff=payoff,qs=qs)
dm=decomp("MULTI_BODY",pool_m)
ds=decomp("SINGLE_BODY",pool_s)
gap=(dm['mean']-ds['mean'])*100
print(f"\nGAP pooled_mean_gap={gap:+.3f}pp win_gap={(dm['p']-ds['p'])*100:+.1f}pp pos_mean_gap={(dm['mu_pos']-ds['mu_pos'])*100:+.3f}pp "
      f"neg_mean_gap={(dm['mu_neg']-ds['mu_neg'])*100:+.3f}pp payoff_multi={dm['payoff']:.3f} payoff_single={ds['payoff']:.3f} payoff_ratio_of_ratios={dm['payoff']/ds['payoff']:.3f}")
# Counterfactuals / Oaxaca-Shapley two-fold: mean(p,mu_pos,mu_neg)
def cf(p,mp,mn): return p*mp+(1-p)*mn
# win-rate effect averaged over both conditional-mean sets (Shapley for p vs conditional means block)
win_eff=0.5*((cf(dm['p'],ds['mu_pos'],ds['mu_neg'])-cf(ds['p'],ds['mu_pos'],ds['mu_neg']))+
             (cf(dm['p'],dm['mu_pos'],dm['mu_neg'])-cf(ds['p'],dm['mu_pos'],dm['mu_neg'])))
cond_eff=(dm['mean']-ds['mean'])-win_eff
print(f"COUNTERFACTUAL multi_win_single_condmeans={cf(dm['p'],ds['mu_pos'],ds['mu_neg'])*100:+.3f}% "
      f"single_win_multi_condmeans={cf(ds['p'],dm['mu_pos'],dm['mu_neg'])*100:+.3f}% "
      f"multi_actual={dm['mean']*100:+.3f}% single_actual={ds['mean']*100:+.3f}%")
print(f"SHAPLEY_DECOMP gap={gap:+.3f}pp win_rate_effect={win_eff*100:+.3f}pp ({win_eff*100/gap*100:.1f}% of gap) "
      f"conditional_means_effect={cond_eff*100:+.3f}pp ({cond_eff*100/gap*100:.1f}% of gap)")
# split conditional-means effect into pos-mean vs neg-mean (Shapley over p,mu_pos,mu_neg via permutations)
import itertools
vals_m=dict(p=dm['p'],mp=dm['mu_pos'],mn=dm['mu_neg']); vals_s=dict(p=ds['p'],mp=ds['mu_pos'],mn=ds['mu_neg'])
keys=['p','mp','mn']; shap={k:0.0 for k in keys}
for perm in itertools.permutations(keys):
    cur=dict(vals_s); prev=cf(cur['p'],cur['mp'],cur['mn'])
    for k in perm:
        cur[k]=vals_m[k]; new=cf(cur['p'],cur['mp'],cur['mn']); shap[k]+=new-prev; prev=new
for k in keys: shap[k]/=6
print(f"SHAPLEY3 win_rate={shap['p']*100:+.3f}pp ({shap['p']*100/gap*100:.1f}%) pos_mean={shap['mp']*100:+.3f}pp ({shap['mp']*100/gap*100:.1f}%) "
      f"neg_mean={shap['mn']*100:+.3f}pp ({shap['mn']*100/gap*100:.1f}%) sum={(shap['p']+shap['mp']+shap['mn'])*100:+.3f}pp")
# quantile gaps
print("QUANT_GAP "+" ".join(f"p{int(q*100)}={(dm['qs'][q]-ds['qs'][q])*100:+.3f}pp" for q in dm['qs']))
# cost sensitivity of win/payoff (same trades, net at other costs): gross=net+0.005
for c in (0.0025,0.005,0.01):
    for tag,x in [("MULTI",pool_m),("SINGLE",pool_s)]:
        y=x+0.005-c; pos=y[y>0]; neg=y[y<0]
        print(f"COST_DECOMP cost={c*100:.2f}% {tag} mean={y.mean()*100:+.3f}% win={(y>0).mean()*100:.1f}% pos_mean={pos.mean()*100:+.3f}% neg_mean={neg.mean()*100:+.3f}% payoff={pos.mean()/abs(neg.mean()):.3f}")
# P2 segments body pooled (inherited): multi vs single all weeks in segment
for lab2,lo,hi in [("2021-23",2021,2023),("2024-26",2024,2026)]:
    pm=pooled(multi[(multi.iso_year>=lo)&(multi.iso_year<=hi)]); ps=pooled(single[(single.iso_year>=lo)&(single.iso_year<=hi)])
    for tag,x in [("MULTI",pm),("SINGLE",ps)]:
        pos=x[x>0]; neg=x[x<0]
        print(f"P2_SEG_DECOMP {lab2} {tag} n={len(x)} mean={x.mean()*100:+.3f}% med={np.median(x)*100:+.3f}% win={(x>0).mean()*100:.1f}% "
              f"pos_mean={pos.mean()*100:+.3f}% neg_mean={neg.mean()*100:+.3f}% payoff={pos.mean()/abs(neg.mean()):.3f}")
# by year pooled for multi years
for y in years_ex:
    pm=pooled(m_ex[m_ex.iso_year==y]); ps=pooled(s_same[s_same.iso_year==y])
    print(f"YEAR_DECOMP {y} multi_n={len(pm)} multi_mean={pm.mean()*100:+.3f}% multi_win={(pm>0).mean()*100:.1f}% | "
          f"single_n={len(ps)} single_mean={ps.mean()*100:+.3f}% single_win={(ps>0).mean()*100:.1f}%")

# ---- 698: negative-trade conditional distribution, tail vs shift ----
print("\n== 698 NEGATIVE-TRADE DECOMP (net@0.5%, conditional on net<0) ==")
neg_m=pool_m[pool_m<0]; neg_s=pool_s[pool_s<0]
assert len(neg_m)==151 and len(neg_s)==369
assert abs(neg_m.mean()*100-(-3.181))<0.001 and abs(neg_s.mean()*100-(-5.248))<0.001
print(f"ANCHOR693 neg_mean multi={neg_m.mean()*100:+.3f}% (ref -3.181%) single={neg_s.mean()*100:+.3f}% (ref -5.248%) gap={(neg_m.mean()-neg_s.mean())*100:+.3f}pp shapley_neg_share_ref=28.7%")
for tag,x,pool in [("MULTI_NEG",neg_m,pool_m),("SINGLE_NEG",neg_s,pool_s)]:
    print(f"{tag} n_neg={len(x)} share_of_all={len(x)/len(pool)*100:.1f}% mean={x.mean()*100:+.3f}% med={np.median(x)*100:+.3f}% sd={x.std(ddof=1)*100:.3f}pp min={x.min()*100:+.3f}% max={x.max()*100:+.3f}% mean_minus_med={(x.mean()-np.median(x))*100:+.3f}pp")
    qs=(0,.01,.05,.10,.25,.50,.75,.90,.95,.99,1)
    print(f"{tag}_QUANT "+" ".join(f"p{int(q*100)}={np.quantile(x,q)*100:+.3f}%" for q in qs))
qs=(0,.01,.05,.10,.25,.50,.75,.90,.95,.99,1)
print("NEG_QUANT_GAP "+" ".join(f"p{int(q*100)}={(np.quantile(neg_m,q)-np.quantile(neg_s,q))*100:+.3f}pp" for q in qs))
# bins of negative returns: composition vs within-bin mean (Shapley/Oaxaca 2-way)
edges=[-np.inf,-0.15,-0.10,-0.07,-0.05,-0.03,-0.01,0.0]
labels=["<=-15%","-15~-10%","-10~-7%","-7~-5%","-5~-3%","-3~-1%","-1~0%"]
def binstats(x):
    sh=[]; mn=[]
    for lo,hi in zip(edges[:-1],edges[1:]):
        b=x[(x>lo)&(x<=hi)] if lo!=-np.inf else x[x<=hi]
        # first bin <=-15, others (lo,hi]; -1~0 excludes 0 (neg only anyway)
        sh.append(len(b)/len(x)); mn.append(b.mean() if len(b) else 0.0)
        print(f"  bin {labels[len(sh)-1]} n={len(b)} share_neg={len(b)/len(x)*100:.1f}% bin_mean={(b.mean()*100 if len(b) else float('nan')):+.3f}% share_neg_sum={(b.sum()/x.sum()*100 if len(b) else 0):.1f}% contrib_to_neg_mean={b.sum()/len(x)*100:+.3f}pp")
    return np.array(sh),np.array(mn)
print("MULTI_NEG_BINS"); sh_m,mn_m=binstats(neg_m)
print("SINGLE_NEG_BINS"); sh_s,mn_s=binstats(neg_s)
# Shapley: composition (shares) vs within-bin means, averaging both orders
comp=0.5*((sh_m@mn_s-sh_s@mn_s)+(sh_m@mn_m-sh_s@mn_m))
within=0.5*((sh_s@mn_m-sh_s@mn_s)+(sh_m@mn_m-sh_m@mn_s))
gap_neg=neg_m.mean()-neg_s.mean()
print(f"BIN_DECOMP gap={gap_neg*100:+.3f}pp composition_share_effect={comp*100:+.3f}pp ({comp/gap_neg*100:.1f}%) within_bin_mean_effect={within*100:+.3f}pp ({within/gap_neg*100:.1f}%) sum={(comp+within)*100:+.3f}pp")
for i,lab in enumerate(labels):
    print(f"BIN_GAP {lab} share_m={sh_m[i]*100:.1f}% share_s={sh_s[i]*100:.1f}% share_gap={(sh_m[i]-sh_s[i])*100:+.1f}pp binmean_m={mn_m[i]*100:+.3f}% binmean_s={mn_s[i]*100:+.3f}% contrib_gap={(sh_m[i]*mn_m[i]-sh_s[i]*mn_s[i])*100:+.3f}pp")
# deep-tail thresholds
for thr in (-0.15,-0.10,-0.09,-0.07,-0.05,-0.03,-0.01):
    line=f"TAIL thr<={thr*100:.0f}%"
    contribs={}
    for tag,x,pool in [("multi",neg_m,pool_m),("single",neg_s,pool_s)]:
        t=x[x<=thr]; rest=x[x>thr]; contribs[tag]=t.sum()/len(x)
        line+=(f" | {tag} n={len(t)} share_neg={len(t)/len(x)*100:.1f}% share_all={len(t)/len(pool)*100:.1f}% "
               f"tail_mean={(t.mean()*100 if len(t) else float('nan')):+.3f}% share_neg_sum={(t.sum()/x.sum()*100 if len(t) else 0):.1f}% "
               f"contrib_neg_mean={t.sum()/len(x)*100:+.3f}pp rest_n={len(rest)} rest_mean={rest.mean()*100:+.3f}%")
    line+=f" | tail_contrib_gap={(contribs['multi']-contribs['single'])*100:+.3f}pp ({(contribs['multi']-contribs['single'])/gap_neg*100:.1f}% of neg gap)"
    print(line)
# floored (winsorize left at floor) and trimmed neg means
for floor in (-0.15,-0.10,-0.09,-0.07,-0.05,-0.03):
    fm=np.maximum(neg_m,floor); fs=np.maximum(neg_s,floor)
    print(f"FLOOR at {floor*100:.0f}% multi_neg_mean={fm.mean()*100:+.3f}% single_neg_mean={fs.mean()*100:+.3f}% gap={(fm.mean()-fs.mean())*100:+.3f}pp gap_remaining={(fm.mean()-fs.mean())/gap_neg*100:.1f}%")
for thr in (-0.10,-0.07,-0.05,-0.03):
    tm=neg_m[neg_m>thr]; ts=neg_s[neg_s>thr]
    print(f"TRIM drop<={thr*100:.0f}% multi_rest n={len(tm)} mean={tm.mean()*100:+.3f}% med={np.median(tm)*100:+.3f}% | single_rest n={len(ts)} mean={ts.mean()*100:+.3f}% med={np.median(ts)*100:+.3f}% | gap={(tm.mean()-ts.mean())*100:+.3f}pp gap_remaining={(tm.mean()-ts.mean())/gap_neg*100:.1f}%")
for frac in (0.05,0.10,0.20,0.30):
    def dropworst(x,f):
        k=int(round(f*len(x))); return np.sort(x)[k:],k
    tm,km=dropworst(neg_m,frac); ts,ks=dropworst(neg_s,frac)
    print(f"DROP_WORST {int(frac*100)}pct_of_neg multi k={km} rest_mean={tm.mean()*100:+.3f}% single k={ks} rest_mean={ts.mean()*100:+.3f}% gap={(tm.mean()-ts.mean())*100:+.3f}pp gap_remaining={(tm.mean()-ts.mean())/gap_neg*100:.1f}%")
# shallow half vs deep half of negatives (split at own median descriptive)
for tag,x in [("MULTI_NEG",neg_m),("SINGLE_NEG",neg_s)]:
    med=np.median(x); deep=x[x<=med]; shal=x[x>med]
    print(f"{tag}_HALVES deep_half n={len(deep)} mean={deep.mean()*100:+.3f}% share_neg_sum={deep.sum()/x.sum()*100:.1f}% shallow_half n={len(shal)} mean={shal.mean()*100:+.3f}% share_neg_sum={shal.sum()/x.sum()*100:.1f}%")
# cost sensitivity of neg gap (same trades)
for c in (0.0025,0.005,0.01):
    ym=pool_m+0.005-c; ys=pool_s+0.005-c
    nm=ym[ym<0]; nsx=ys[ys<0]
    print(f"COST_NEG cost={c*100:.2f}% multi n_neg={len(nm)} neg_mean={nm.mean()*100:+.3f}% neg_med={np.median(nm)*100:+.3f}% | single n_neg={len(nsx)} neg_mean={nsx.mean()*100:+.3f}% neg_med={np.median(nsx)*100:+.3f}% | gap={(nm.mean()-nsx.mean())*100:+.3f}pp")

print(f"\nENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()}")
print("TRIALS 1 descriptive negative-trade tail-vs-shift decomposition of 693 multi ex-2024 body neg 151 vs single same-years neg 369 (threshold +3%, n_high split, 2024 exclusion, tail floors/bins descriptive accounting inherited/chosen for description), 0 new params fitted, 0 filters derived, no param scan")
print("NOTE event layer, overlapping 10d holds, trades within week not independent, no HAC/multiple-testing correction; "
      "survivorship/delisted as inherited panel, unverified (未核实). Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")

# ---- 703: deep-loss (net<=-5%) composition by year/week, breadth vs few weeks ----
print("\n== 703 DEEP-LOSS COMPOSITION (net@0.5%, deep = net<=-5%, descriptive only) ==")
def frame703(frame):
    rows=[]
    for _,r in frame.iterrows():
        k=(int(r.iso_year),int(r.week)); vals=np.array(bw[k],float); dates=bw_dates[k]
        for dt,v in zip(dates,vals):
            rows.append(dict(iso_year=k[0],week=k[1],wk=f"{k[0]}-W{k[1]:02d}",entry_date=dt,net=float(v)))
    return pd.DataFrame(rows)
fm=frame703(m_ex); fs=frame703(s_same)
assert len(fm)==499 and len(fs)==756
assert abs(fm.net.mean()-pool_m.mean())<1e-12 and abs(fs.net.mean()-pool_s.mean())<1e-12
def dstats(x):
    x=np.asarray(x,float); neg=x[x<0]; deep=x[x<=-0.05]
    return dict(n=len(x),n_neg=len(neg),n_deep=len(deep),
                deep_share_neg=(len(deep)/len(neg)*100 if len(neg) else float("nan")),
                deep_share_all=(len(deep)/len(x)*100 if len(x) else float("nan")),
                neg_mean=(neg.mean()*100 if len(neg) else float("nan")),
                deep_mean=(deep.mean()*100 if len(deep) else float("nan")),
                deep_med=(np.median(deep)*100 if len(deep) else float("nan")),
                deep_share_negsum=(deep.sum()/neg.sum()*100 if len(deep) and len(neg) else 0.0),
                deep_contrib_negmean=(deep.sum()/len(neg)*100 if len(neg) else float("nan")),
                deep_sum_pp=deep.sum()*100)
sm703=dstats(fm.net.values); ss703=dstats(fs.net.values)
print(f"ANCHOR698_DEEP multi n={sm703['n']} n_neg={sm703['n_neg']} n_deep={sm703['n_deep']} deep_share_neg={sm703['deep_share_neg']:.1f}% (ref 20.5%) neg_mean={sm703['neg_mean']:+.3f}% (ref -3.181%) deep_mean={sm703['deep_mean']:+.3f}% | "
      f"single n={ss703['n']} n_neg={ss703['n_neg']} n_deep={ss703['n_deep']} deep_share_neg={ss703['deep_share_neg']:.1f}% (ref 43.6%) neg_mean={ss703['neg_mean']:+.3f}% (ref -5.248%) deep_mean={ss703['deep_mean']:+.3f}% | "
      f"deep_share_gap={sm703['deep_share_neg']-ss703['deep_share_neg']:+.1f}pp neg_mean_gap={sm703['neg_mean']-ss703['neg_mean']:+.3f}pp")
assert round(sm703['deep_share_neg'],1)==20.5 and round(ss703['deep_share_neg'],1)==43.6
assert abs(sm703['neg_mean']-(-3.181))<0.001 and abs(ss703['neg_mean']-(-5.248))<0.001
for tag,f in [("MULTI",fm),("SINGLE",fs)]:
    deep=f.net.values[f.net.values<=-0.05]
    print(f"DEEP_MAG {tag} n_deep={len(deep)} mean={deep.mean()*100:+.3f}% med={np.median(deep)*100:+.3f}% sd={deep.std(ddof=1)*100:.3f}pp "
          f"p10={np.quantile(deep,.10)*100:+.3f}% p25={np.quantile(deep,.25)*100:+.3f}% p75={np.quantile(deep,.75)*100:+.3f}% p90={np.quantile(deep,.90)*100:+.3f}% min={deep.min()*100:+.3f}% "
          f"share_neg_sum={deep.sum()/f.net.values[f.net.values<0].sum()*100:.1f}% contrib_neg_mean={deep.sum()/int((f.net.values<0).sum())*100:+.3f}pp")
# by year (same years only: 2019/2021/2022/2025)
year_rows={}
for y in years_ex:
    line=f"YEAR703 {y}"
    year_rows[y]={}
    for tag,f in [("multi",fm),("single",fs)]:
        sub=f[f.iso_year==y]; s=dstats(sub.net.values); year_rows[y][tag]=s
        line+=(f" | {tag} wk={sub.wk.nunique()} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% deep/all={s['deep_share_all']:.1f}% "
               f"neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}% deep_med={s['deep_med']:+.3f}% deep_share_negsum={s['deep_share_negsum']:.1f}% deep_contrib={s['deep_contrib_negmean']:+.3f}pp")
    a,b=year_rows[y]["multi"],year_rows[y]["single"]
    line+=f" | deep_share_gap={a['deep_share_neg']-b['deep_share_neg']:+.1f}pp neg_mean_gap={a['neg_mean']-b['neg_mean']:+.3f}pp deep_mean_gap={a['deep_mean']-b['deep_mean']:+.3f}pp"
    print(line)
# year-strata Shapley: neg-weight composition vs within-year deep rate
wm=np.array([year_rows[y]["multi"]["n_neg"] for y in years_ex],float); wm/=wm.sum()
ws=np.array([year_rows[y]["single"]["n_neg"] for y in years_ex],float); ws/=ws.sum()
rm=np.array([year_rows[y]["multi"]["deep_share_neg"] for y in years_ex])/100
rs=np.array([year_rows[y]["single"]["deep_share_neg"] for y in years_ex])/100
comp703=0.5*((wm-ws)@rs+(wm-ws)@rm); within703=0.5*(ws@(rm-rs)+wm@(rm-rs)); gap703=rm@wm-rs@ws
print(f"YEAR_DECOMP703 deep_share_gap={gap703*100:+.1f}pp year_composition_effect={comp703*100:+.1f}pp ({comp703/gap703*100:.1f}% of gap) "
      f"within_year_rate_effect={within703*100:+.1f}pp ({within703/gap703*100:.1f}% of gap) neg_weights_multi="+
      ",".join(f"{y}:{w*100:.1f}%" for y,w in zip(years_ex,wm))+" neg_weights_single="+
      ",".join(f"{y}:{w*100:.1f}%" for y,w in zip(years_ex,ws)))
# excess deep count by year vs other group's same-year rate
tot_excess_s=sum(year_rows[y]["single"]["n_deep"]-year_rows[y]["single"]["n_neg"]*year_rows[y]["multi"]["deep_share_neg"]/100 for y in years_ex)
tot_deficit_m=sum(year_rows[y]["multi"]["n_neg"]*year_rows[y]["single"]["deep_share_neg"]/100-year_rows[y]["multi"]["n_deep"] for y in years_ex)
for y in years_ex:
    a,b=year_rows[y]["multi"],year_rows[y]["single"]
    exc=b["n_deep"]-b["n_neg"]*a["deep_share_neg"]/100
    dfi=a["n_neg"]*b["deep_share_neg"]/100-a["n_deep"]
    print(f"EXCESS703 {y} single_deep={b['n_deep']} expected_at_multi_year_rate={b['n_neg']*a['deep_share_neg']/100:.1f} excess={exc:+.1f} ({exc/tot_excess_s*100:.1f}% of total excess {tot_excess_s:.1f}) | "
          f"multi_deep={a['n_deep']} expected_at_single_year_rate={a['n_neg']*b['deep_share_neg']/100:.1f} deficit={dfi:+.1f} ({dfi/tot_deficit_m*100:.1f}% of total deficit {tot_deficit_m:.1f})")
# by week tables + concentration
def week_stats(f):
    out=[]
    for wk,sub in f.groupby("wk",sort=True):
        s=dstats(sub.net.values); s["wk"]=wk; s["iso_year"]=int(sub.iso_year.iloc[0]); out.append(s)
    return out
wk_m=week_stats(fm); wk_s=week_stats(fs)
for tag,wks,tot in [("MULTI",wk_m,sm703),("SINGLE",wk_s,ss703)]:
    for s in wks:
        r_neg=f"{s['deep_share_neg']:.1f}%" if s['n_neg'] else 'NA'
        r_nm=f"{s['neg_mean']:+.3f}%" if s['n_neg'] else 'NA'
        r_dm=f"{s['deep_mean']:+.3f}%" if s['n_deep'] else 'NA'
        print(f"WEEK703_{tag} {s['wk']} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={r_neg} deep/all={s['deep_share_all']:.1f}% "
              f"neg_mean={r_nm} deep_mean={r_dm} "
              f"share_group_deep_count={s['n_deep']/tot['n_deep']*100:.1f}% share_group_deep_loss={abs(s['deep_sum_pp'])/abs(tot['deep_sum_pp'])*100:.1f}%")
for tag,wks,tot,other_rate in [("MULTI",wk_m,sm703,ss703['deep_share_neg']),("SINGLE",wk_s,ss703,sm703['deep_share_neg'])]:
    cnt=np.array([s["n_deep"] for s in wks],float); loss=np.array([abs(s["deep_sum_pp"]) for s in wks],float)
    rates=np.array([s["deep_share_neg"] for s in wks if s["n_neg"]>0]); rates_all=np.array([s["deep_share_all"] for s in wks])
    def topk(v,k): return np.sort(v)[::-1][:k].sum()/v.sum()*100
    hhi_c=float(((cnt/cnt.sum())**2).sum()); hhi_l=float(((loss/loss.sum())**2).sum())
    print(f"CONC703 {tag} weeks={len(wks)} weeks_with_deep={int((cnt>0).sum())} weeks_zero_deep={int((cnt==0).sum())} "
          f"median_week_deep/neg={np.median(rates):.1f}% median_week_deep/all={np.median(rates_all):.1f}% "
          f"weeks_deep/neg_le_other_overall({other_rate:.1f}%)={int((rates<=other_rate).sum())}/{len(rates)} "
          f"top1/2/3_deep_count_share={topk(cnt,1):.1f}%/{topk(cnt,2):.1f}%/{topk(cnt,3):.1f}% "
          f"top1/2/3_deep_loss_share={topk(loss,1):.1f}%/{topk(loss,2):.1f}%/{topk(loss,3):.1f}% "
          f"HHI_count={hhi_c:.3f} eff_weeks_count={1/hhi_c:.1f} HHI_loss={hhi_l:.3f} eff_weeks_loss={1/hhi_l:.1f} "
          f"max_deep_week={wks[int(np.argmax(cnt))]['wk']}({int(cnt.max())}deep)")
# leave-one-week-out and drop-top-k deep-loss weeks
def loo(f,wks):
    rows=[]
    for s in wks:
        sub=f[f.wk!=s["wk"]]; rows.append((s["wk"],dstats(sub.net.values)))
    return rows
loo_m=loo(fm,wk_m); loo_s=loo(fs,wk_s)
for tag,rows,full in [("MULTI",loo_m,sm703),("SINGLE",loo_s,ss703)]:
    sh=[r[1]["deep_share_neg"] for r in rows]; nm=[r[1]["neg_mean"] for r in rows]
    print(f"LOWO703 {tag} full_deep/neg={full['deep_share_neg']:.1f}% loo_range={min(sh):.1f}%({rows[int(np.argmin(sh))][0]})..{max(sh):.1f}%({rows[int(np.argmax(sh))][0]}) "
          f"full_neg_mean={full['neg_mean']:+.3f}% loo_neg_mean_range={min(nm):+.3f}%..{max(nm):+.3f}%")
for k in (1,2,3):
    line=f"DROP_TOPK703 k={k} (drop each group's k largest deep-loss weeks)"
    stats={}
    for tag,f,wks in [("multi",fm,wk_m),("single",fs,wk_s)]:
        drop=[s["wk"] for s in sorted(wks,key=lambda s:abs(s["deep_sum_pp"]),reverse=True)[:k]]
        s=dstats(f[~f.wk.isin(drop)].net.values); stats[tag]=s
        line+=f" | {tag} drop={','.join(drop)} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}%"
    line+=f" | deep_share_gap={stats['multi']['deep_share_neg']-stats['single']['deep_share_neg']:+.1f}pp neg_mean_gap={stats['multi']['neg_mean']-stats['single']['neg_mean']:+.3f}pp"
    print(line)
# leave-one-year-out (paired: drop same year from both)
for y in years_ex:
    a=dstats(fm[fm.iso_year!=y].net.values); b=dstats(fs[fs.iso_year!=y].net.values)
    print(f"LOYO703 drop_{y} multi n_neg={a['n_neg']} deep/neg={a['deep_share_neg']:.1f}% neg_mean={a['neg_mean']:+.3f}% | single n_neg={b['n_neg']} deep/neg={b['deep_share_neg']:.1f}% neg_mean={b['neg_mean']:+.3f}% | "
          f"deep_share_gap={a['deep_share_neg']-b['deep_share_neg']:+.1f}pp neg_mean_gap={a['neg_mean']-b['neg_mean']:+.3f}pp")
# cost sensitivity of deep share (threshold on net at that cost)
for c in (0.0025,0.005,0.01):
    line=f"COST_DEEP703 cost={c*100:.2f}%"
    for tag,pool in [("multi",pool_m),("single",pool_s)]:
        s=dstats(pool+0.005-c)
        line+=f" | {tag} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}%"
    print(line)
# inherited P2 segments (all multi/single weeks in segment, incl 2024; not the ex-2024 main sample)
for lab2,lo,hi in [("2021-23",2021,2023),("2024-26",2024,2026)]:
    line=f"SEG_DEEP703 {lab2} (inherited all-weeks segment sample)"
    for tag,frame in [("multi",multi),("single",single)]:
        s=dstats(pooled(frame[(frame.iso_year>=lo)&(frame.iso_year<=hi)]))
        line+=f" | {tag} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}%"
    print(line)


# ---- 708: 2019 cluster per-week composition (deep = net@0.5%<=-5%, descriptive only) ----
print("\n== 708 2019 CLUSTER PER-WEEK (net@0.5%, deep=net<=-5%, descriptive only) ==")
fm19=fm[fm.iso_year==2019]; fs19=fs[fs.iso_year==2019]
am19=dstats(fm19.net.values); as19=dstats(fs19.net.values)
a_ex19=dstats(fm[fm.iso_year!=2019].net.values); b_ex19=dstats(fs[fs.iso_year!=2019].net.values)
print(f"ANCHOR703 total_gap={sm703['deep_share_neg']-ss703['deep_share_neg']:+.1f}pp (ref -23.1) "
      f"ex2019_gap={a_ex19['deep_share_neg']-b_ex19['deep_share_neg']:+.1f}pp (ref -9.3) "
      f"gap2019={am19['deep_share_neg']-as19['deep_share_neg']:+.1f}pp (ref -52.2) "
      f"multi2019 wk={fm19.wk.nunique()} n={am19['n']} n_neg={am19['n_neg']} n_deep={am19['n_deep']} deep/neg={am19['deep_share_neg']:.1f}% | "
      f"single2019 wk={fs19.wk.nunique()} n={as19['n']} n_neg={as19['n_neg']} n_deep={as19['n_deep']} deep/neg={as19['deep_share_neg']:.1f}%")
assert round(sm703['deep_share_neg']-ss703['deep_share_neg'],1)==-23.1
assert round(a_ex19['deep_share_neg']-b_ex19['deep_share_neg'],1)==-9.3
assert round(am19['deep_share_neg']-as19['deep_share_neg'],1)==-52.2
print(f"WEEKS2019 multi={','.join(sorted(fm19.wk.unique()))} single={','.join(sorted(fs19.wk.unique()))} "
      f"overlap={sorted(set(fm19.wk)&set(fs19.wk))} (disjoint weeks: timing mismatch caveat)")
wk_m19=[s for s in wk_m if s['iso_year']==2019]; wk_s19=[s for s in wk_s if s['iso_year']==2019]
for tag,f19,wks,tot19,totall in [("MULTI",fm19,wk_m19,am19,sm703),("SINGLE",fs19,wk_s19,as19,ss703)]:
    for s in wks:
        dates=sorted(f19[f19.wk==s['wk']].entry_date.astype(str).unique())
        r_dm=f"{s['deep_mean']:+.3f}%" if s['n_deep'] else 'NA'
        r_dmed=f"{s['deep_med']:+.3f}%" if s['n_deep'] else 'NA'
        print(f"WEEK708_{tag} {s['wk']} entries={','.join(dates)} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} "
              f"deep/neg={s['deep_share_neg']:.1f}% deep/all={s['deep_share_all']:.1f}% neg_mean={s['neg_mean']:+.3f}% "
              f"deep_mean={r_dm} deep_med={r_dmed} deep_sum={s['deep_sum_pp']:+.1f}pp "
              f"share_2019_deep_count={s['n_deep']/tot19['n_deep']*100 if tot19['n_deep'] else 0:.1f}% "
              f"share_2019_deep_loss={abs(s['deep_sum_pp'])/abs(tot19['deep_sum_pp'])*100 if tot19['deep_sum_pp'] else 0:.1f}% "
              f"share_allY_deep_count={s['n_deep']/totall['n_deep']*100:.1f}% share_allY_deep_loss={abs(s['deep_sum_pp'])/abs(totall['deep_sum_pp'])*100:.1f}%")
for tag,wks,tot19 in [("MULTI",wk_m19,am19),("SINGLE",wk_s19,as19)]:
    cnt=np.array([s["n_deep"] for s in wks],float); loss=np.array([abs(s["deep_sum_pp"]) for s in wks],float)
    rates=np.array([s["deep_share_neg"] for s in wks if s["n_neg"]>0])
    def topk708(v,k): return np.sort(v)[::-1][:k].sum()/v.sum()*100 if v.sum() else float("nan")
    hhi_c=float(((cnt/cnt.sum())**2).sum()) if cnt.sum() else float("nan")
    hhi_l=float(((loss/loss.sum())**2).sum()) if loss.sum() else float("nan")
    print(f"CONC708_2019 {tag} weeks={len(wks)} weeks_with_deep={int((cnt>0).sum())} weeks_zero_deep={int((cnt==0).sum())} "
          f"unweighted_median_week_deep/neg={np.median(rates):.1f}% weighted_deep/neg={tot19['deep_share_neg']:.1f}% "
          f"weeks_deep/neg>=45%={int((rates>=45).sum())}/{len(rates)} weeks_deep/neg>0={int((rates>0).sum())}/{len(rates)} "
          f"top1/2/3_deep_count_share={topk708(cnt,1):.1f}%/{topk708(cnt,2):.1f}%/{topk708(cnt,3):.1f}% "
          f"top1/2/3_deep_loss_share={topk708(loss,1):.1f}%/{topk708(loss,2):.1f}%/{topk708(loss,3):.1f}% "
          f"HHI_count={hhi_c:.3f} eff_weeks_count={1/hhi_c:.1f} HHI_loss={hhi_l:.3f} eff_weeks_loss={1/hhi_l:.1f}")
# magnitude within 2019 deep trades; worst-2 deep-loss weeks vs rest (single)
for tag,f19 in [("MULTI",fm19),("SINGLE",fs19)]:
    deep=f19.net.values[f19.net.values<=-0.05]
    if len(deep):
        print(f"DEEP_MAG708_2019 {tag} n_deep={len(deep)} mean={deep.mean()*100:+.3f}% med={np.median(deep)*100:+.3f}% "
              f"sd={deep.std(ddof=1)*100 if len(deep)>1 else float('nan'):.3f}pp p10={np.quantile(deep,.10)*100:+.3f}% "
              f"p25={np.quantile(deep,.25)*100:+.3f}% p75={np.quantile(deep,.75)*100:+.3f}% min={deep.min()*100:+.3f}% "
              f"deep_sum={deep.sum()*100:+.1f}pp share_neg_sum={deep.sum()/f19.net.values[f19.net.values<0].sum()*100:.1f}%")
worst2=[s["wk"] for s in sorted(wk_s19,key=lambda s:abs(s["deep_sum_pp"]),reverse=True)[:2]]
for lab,mask in [("worst2_"+ "+".join(worst2),fs19.wk.isin(worst2)),("rest2019",~fs19.wk.isin(worst2))]:
    sub=fs19[mask]; s=dstats(sub.net.values); deep=sub.net.values[sub.net.values<=-0.05]
    print(f"SPLIT708_SINGLE2019 {lab} wk={sub.wk.nunique()} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} "
          f"deep/neg={s['deep_share_neg']:.1f}% deep/all={s['deep_share_all']:.1f}% neg_mean={s['neg_mean']:+.3f}% "
          f"deep_mean={s['deep_mean']:+.3f}% deep_med={s['deep_med']:+.3f}% deep_min={deep.min()*100:+.3f}% "
          f"share_2019_deep_count={s['n_deep']/as19['n_deep']*100:.1f}% share_2019_deep_loss={abs(s['deep_sum_pp'])/abs(as19['deep_sum_pp'])*100:.1f}%")
# excess deep by week vs two benchmarks: multi-2019 rate, single ex-2019 rate
for bench_lab,bench in [("multi2019_rate",am19['deep_share_neg']),("single_ex2019_rate",b_ex19['deep_share_neg'])]:
    tot_exc=as19['n_deep']-as19['n_neg']*bench/100
    print(f"EXCESS708_BENCH {bench_lab}={bench:.1f}% single2019_deep={as19['n_deep']} expected={as19['n_neg']*bench/100:.1f} excess={tot_exc:+.1f}")
    for s in wk_s19:
        exc=s['n_deep']-s['n_neg']*bench/100
        print(f"EXCESS708_WK {bench_lab} {s['wk']} n_neg={s['n_neg']} n_deep={s['n_deep']} expected={s['n_neg']*bench/100:.1f} "
              f"excess={exc:+.1f} share_of_2019_excess={exc/tot_exc*100:.1f}%")
# sequential drop of single-2019 weeks by deep-loss size: effect on 2019 gap and overall gap
order=[s["wk"] for s in sorted(wk_s19,key=lambda s:abs(s["deep_sum_pp"]),reverse=True)]
print(f"DROP_ORDER708 single2019_by_deep_loss={','.join(order)}")
for k in range(0,len(order)+1):
    drop=order[:k]
    s19=dstats(fs19[~fs19.wk.isin(drop)].net.values)
    sall=dstats(fs[~fs.wk.isin(drop)].net.values)
    print(f"DROP708 k={k} drop={','.join(drop) if drop else 'none'} single2019_left n_neg={s19['n_neg']} n_deep={s19['n_deep']} "
          f"deep/neg={s19['deep_share_neg']:.1f}% neg_mean={s19['neg_mean']:+.3f}% gap2019={am19['deep_share_neg']-s19['deep_share_neg']:+.1f}pp | "
          f"overall single deep/neg={sall['deep_share_neg']:.1f}% neg_mean={sall['neg_mean']:+.3f}% overall_gap={sm703['deep_share_neg']-sall['deep_share_neg']:+.1f}pp "
          f"overall_neg_mean_gap={sm703['neg_mean']-sall['neg_mean']:+.3f}pp")
# leave-one-2019-week-out (single side) on overall gap; multi side for symmetry
for s in wk_s19:
    sall=dstats(fs[fs.wk!=s["wk"]].net.values)
    print(f"LOWO708_SINGLE drop={s['wk']} overall_single_deep/neg={sall['deep_share_neg']:.1f}% overall_gap={sm703['deep_share_neg']-sall['deep_share_neg']:+.1f}pp "
          f"(full {sm703['deep_share_neg']-ss703['deep_share_neg']:+.1f}pp) neg_mean_gap={sm703['neg_mean']-sall['neg_mean']:+.3f}pp")
for s in wk_m19:
    mall=dstats(fm[fm.wk!=s["wk"]].net.values)
    print(f"LOWO708_MULTI drop={s['wk']} overall_multi_deep/neg={mall['deep_share_neg']:.1f}% overall_gap={mall['deep_share_neg']-ss703['deep_share_neg']:+.1f}pp "
          f"neg_mean_gap={mall['neg_mean']-ss703['neg_mean']:+.3f}pp")
# cost sensitivity of 2019 gap
for c in (0.0025,0.005,0.01):
    a=dstats(fm19.net.values+0.005-c); b=dstats(fs19.net.values+0.005-c)
    print(f"COST708_2019 cost={c*100:.2f}% multi n_neg={a['n_neg']} n_deep={a['n_deep']} deep/neg={a['deep_share_neg']:.1f}% neg_mean={a['neg_mean']:+.3f}% | "
          f"single n_neg={b['n_neg']} n_deep={b['n_deep']} deep/neg={b['deep_share_neg']:.1f}% neg_mean={b['neg_mean']:+.3f}% | gap={a['deep_share_neg']-b['deep_share_neg']:+.1f}pp")
print("TRIALS708 1 descriptive per-week decomposition of 703 2019 cluster (deep<=-5% inherited, benchmarks/drop-k descriptive accounting), 0 new params fitted, 0 filters derived, no param scan")
print("NOTE708 multi/single 2019 weeks disjoint, week counts 2 vs 8, overlapping 10d holds not independent, no HAC/multiple-testing; survivorship/delisted unverified (未核实). Descriptive only, no filter, no candidate, paper only.")
print("DONE708")


# ---- 713: 2019-W16/W17 adjacent cluster composition (descriptive only, no filter) ----
print("\n== 713 GAP 2019-W16/W17 ADJACENT CLUSTER (net@0.5%, deep=net<=-5%, descriptive only) ==")
W16,W17="2019-W16","2019-W17"; PAIR=[W16,W17]
s16=fs19[fs19.wk==W16]; s17=fs19[fs19.wk==W17]
spair=fs19[fs19.wk.isin(PAIR)]; srest=fs19[~fs19.wk.isin(PAIR)]
def mag713(x):
    x=np.asarray(x,float); deep=x[x<=-0.05]; neg=x[x<0]
    return dict(mean=x.mean()*100,med=np.median(x)*100,win=(x>0).mean()*100,
                deep_sd=(deep.std(ddof=1)*100 if len(deep)>1 else float("nan")),
                deep_p10=(np.quantile(deep,.10)*100 if len(deep) else float("nan")),
                deep_min=(deep.min()*100 if len(deep) else float("nan")),
                neg_sum=neg.sum()*100)
for lab,sub in [(W16,s16),(W17,s17),("W16+W17",spair),("REST6WK",srest),("SINGLE2019_ALL8WK",fs19)]:
    s=dstats(sub.net.values); m=mag713(sub.net.values)
    print(f"WEEK713_SINGLE {lab} wk={sub.wk.nunique()} entries={','.join(sorted(sub.entry_date.astype(str).unique()))} "
          f"n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% deep/all={s['deep_share_all']:.1f}% "
          f"mean={m['mean']:+.3f}% med={m['med']:+.3f}% win={m['win']:.1f}% neg_mean={s['neg_mean']:+.3f}% neg_sum={m['neg_sum']:+.1f}pp "
          f"deep_mean={s['deep_mean']:+.3f}% deep_med={s['deep_med']:+.3f}% deep_sd={m['deep_sd']:.3f}pp deep_p10={m['deep_p10']:+.3f}% deep_min={m['deep_min']:+.3f}% "
          f"deep_sum={s['deep_sum_pp']:+.1f}pp share_2019single_deep_count={s['n_deep']/as19['n_deep']*100:.1f}% "
          f"share_2019single_deep_loss={abs(s['deep_sum_pp'])/abs(as19['deep_sum_pp'])*100:.1f}% "
          f"share_2019single_neg_count={s['n_neg']/as19['n_neg']*100:.1f}% share_2019single_n={s['n']/as19['n']*100:.1f}%")
# anchor: 708 pair deep-loss share 61.8%
pair_share=abs(dstats(spair.net.values)['deep_sum_pp'])/abs(as19['deep_sum_pp'])*100
print(f"ANCHOR708 pair_deep_loss_share={pair_share:.1f}% (ref 61.8%) pair_deep_count={dstats(spair.net.values)['n_deep']} (ref 44) "
      f"pair_deep_mean={dstats(spair.net.values)['deep_mean']:+.3f}% (ref -14.056%) rest6_deep_mean={dstats(srest.net.values)['deep_mean']:+.3f}% (ref -7.208%)")
assert round(pair_share,1)==61.8 and dstats(spair.net.values)['n_deep']==44
assert abs(dstats(spair.net.values)['deep_mean']-(-14.056))<0.001
# per-entry-date granularity across the W16->W17 boundary
for dt,sub in fs19[fs19.wk.isin(PAIR)].groupby("entry_date",sort=True):
    s=dstats(sub.net.values); m=mag713(sub.net.values)
    print(f"DAY713 {sub.wk.iloc[0]} {dt} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% "
          f"mean={m['mean']:+.3f}% neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}% deep_min={m['deep_min']:+.3f}% deep_sum={s['deep_sum_pp']:+.1f}pp")
# entry-date gap / holding-window overlap (exit index exidx aligned with ev_t/df rows)
d16=sorted(s16.entry_date.astype(str).unique()); d17=sorted(s17.entry_date.astype(str).unique())
gap_cal=(_dt.date.fromisoformat(d17[0])-_dt.date.fromisoformat(d16[-1])).days
day_pos={dt:i for i,dt in enumerate(days)}
print(f"GAP713 W16_entries={','.join(d16)} W17_entries={','.join(d17)} boundary={d16[-1]}->{d17[0]} "
      f"calendar_gap_days={gap_cal} trading_day_steps={day_pos[d17[0]]-day_pos[d16[-1]]} "
      f"W16_span_trading_steps={day_pos[d16[-1]]-day_pos[d16[0]]} W17_span_trading_steps={day_pos[d17[-1]]-day_pos[d17[0]]} "
      f"first_to_first_trading_steps={day_pos[d17[0]]-day_pos[d16[0]]}")
# reconstruct stock identity: df row order == ev_t/ev_i order; syms from panel
syms713=[str(x) for x in d["syms"]]
b713=body.copy(); b713["stock_idx"]=ev_i[b713.index.values]
b713["sym"]=[syms713[i] for i in b713.stock_idx]
b713["wk"]=[f"{wk_key(dt)[0]}-W{wk_key(dt)[1]:02d}" for dt in b713.entry_date]
b713["exit_date"]=[days[exidx[ev_t[i],ev_i[i]]] for i in b713.index.values]
for wk,sub in [(W16,s16),(W17,s17)]:
    bb=b713[b713.wk==wk]
    assert len(bb)==len(sub) and abs(bb.net.mean()-sub.net.mean())<1e-12, (wk,len(bb),len(sub))
    print(f"IDENT713 {wk} body_n={len(bb)} unique_stocks={bb.sym.nunique()} dup_stock_entries={len(bb)-bb.sym.nunique()} "
          f"exit_dates={','.join(sorted(bb.exit_date.astype(str).unique()))}")
b16=b713[b713.wk==W16]; b17=b713[b713.wk==W17]
for lab,mask in [("all",lambda f:np.ones(len(f),bool)),("neg",lambda f:(f.net<0).values),("deep",lambda f:(f.net<=-0.05).values)]:
    A=set(b16.sym[mask(b16)]); B=set(b17.sym[mask(b17)]); ov=A&B
    print(f"OVERLAP713 {lab} W16_unique={len(A)} W17_unique={len(B)} overlap_unique={len(ov)} "
          f"overlap_share_W16={len(ov)/len(A)*100 if A else float('nan'):.1f}% overlap_share_W17={len(ov)/len(B)*100 if B else float('nan'):.1f}% "
          f"jaccard={len(ov)/len(A|B)*100 if A|B else float('nan'):.1f}% overlap_syms={','.join(sorted(ov)) if ov else 'none'}")
# holding windows of the two weeks (entry..exit trading-day spans)
for wk,bb in [(W16,b16),(W17,b17)]:
    print(f"HOLD713 {wk} entry_range={bb.entry_date.min()}..{bb.entry_date.max()} exit_range={bb.exit_date.min()}..{bb.exit_date.max()} "
          f"hold_trading_steps_med={np.median([day_pos[e]-day_pos[s] for s,e in zip(bb.entry_date,bb.exit_date)]):.0f}")
ov_start=max(b16.entry_date.min(),b17.entry_date.min()); ov_end=min(b16.exit_date.max(),b17.exit_date.max())
print(f"HOLD713 overlap_window={ov_start}..{ov_end} overlap_trading_steps={day_pos[ov_end]-day_pos[ov_start]} "
      f"(W17 entries fall inside W16 holding window: {bool(b17.entry_date.min()<=b16.exit_date.max())})")
# distribution similarity W16 vs W17 (KS D descriptive, no p: holds overlap, not independent)
def ks713(a,b):
    grid=np.sort(np.concatenate([a,b]))
    return max(abs((a<=g).mean()-(b<=g).mean()) for g in grid)
print(f"SIM713 ksD_all={ks713(s16.net.values,s17.net.values):.3f} ksD_deep={ks713(s16.net.values[s16.net.values<=-0.05],s17.net.values[s17.net.values<=-0.05]):.3f} "
      f"deep_mean_diff_W17minusW16={dstats(s17.net.values)['deep_mean']-dstats(s16.net.values)['deep_mean']:+.3f}pp "
      f"neg_mean_diff={dstats(s17.net.values)['neg_mean']-dstats(s16.net.values)['neg_mean']:+.3f}pp "
      f"deep/neg_diff={dstats(s17.net.values)['deep_share_neg']-dstats(s16.net.values)['deep_share_neg']:+.1f}pp "
      f"vs pair_vs_rest6 deep_mean_diff={dstats(spair.net.values)['deep_mean']-dstats(srest.net.values)['deep_mean']:+.3f}pp "
      f"deep/neg_diff={dstats(spair.net.values)['deep_share_neg']-dstats(srest.net.values)['deep_share_neg']:+.1f}pp")
# multi side in the same two weeks + neighbouring-week context (all body/high, any classification)
for wk in ["2019-W15",W16,W17,"2019-W18"]:
    y,w=int(wk[:4]),int(wk[-2:])
    prow=pdf[(pdf.iso_year==y)&(pdf.week==w)]
    bb=b713[b713.wk==wk]; hh=high[[wk_key(dt)==(y,w) for dt in high.entry_date]]
    cls=("multi" if len(prow) and prow.n_high.iloc[0]>=2 else ("single" if len(prow) else "no_high_week"))
    s=dstats(bb.net.values) if len(bb) else None
    print(f"CONTEXT713 {wk} class={cls} n_high={len(hh)} body_n={len(bb)} "
          + (f"body_neg={s['n_neg']} body_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}% " if s and s['n_deep'] else
             (f"body_neg={s['n_neg']} body_deep={s['n_deep']} " if s else ""))
          + f"in_multi_frame={wk in set(fm.wk)} in_single_frame={wk in set(fs.wk)}")
print(f"MULTI713 multi2019_weeks={','.join(sorted(fm19.wk.unique()))} W16W17_in_multi={sorted(set(PAIR)&set(fm.wk))} "
      f"(no multi-side trades in W16/W17: both weeks classified single, n_high=1 each)")
# cost sensitivity, three tiers as in 708, per week / pair / rest6
for c in (0.0025,0.005,0.01):
    line=f"COST713 cost={c*100:.2f}%"
    for lab,sub in [(W16,s16),(W17,s17),("W16+W17",spair),("REST6WK",srest)]:
        s=dstats(sub.net.values+0.005-c)
        line+=f" | {lab} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}% deep_sum={s['deep_sum_pp']:+.1f}pp"
    sp=dstats(spair.net.values+0.005-c); sr=dstats(srest.net.values+0.005-c); sa=dstats(fs19.net.values+0.005-c)
    line+=f" | pair_deep_loss_share={abs(sp['deep_sum_pp'])/abs(sa['deep_sum_pp'])*100:.1f}% pair_vs_rest6_deep/neg_diff={sp['deep_share_neg']-sr['deep_share_neg']:+.1f}pp"
    print(line)
print("TRIALS713 1 descriptive adjacent-week composition of 708 W16+W17 cluster (deep<=-5% inherited, overlap/hold accounting), 0 new params fitted, 0 filters derived, no param scan")
print("NOTE713 W16/W17 single-side only (no multi trades those weeks), 10d holds overlap across boundary, trades not independent, no HAC/multiple-testing; stock identity from panel syms+ev_i reconstruction asserted vs 708 frames; survivorship/delisted unverified (未核实). Descriptive only, no filter, no candidate, paper only.")
print("DONE713")


# ---- 718: event-window spillover around 713 core 2019-04-17..04-23 (descriptive only, no filter) ----
# Core = the 5 consecutive entry days with deep/neg=100% in 713; flanks = 5 trading
# days immediately before / after the core (this item's defined window, 0 new fitted params).
# Population = all body (-3%~+3% gap) gate-open entries (b713), any week classification,
# so pre/post days outside the single-week frame are not silently dropped.
print("\n== 718 GAP EVENT WINDOW SPILLOVER (net@0.5%, deep=net<=-5%, descriptive only) ==")
CORE718=["2019-04-17","2019-04-18","2019-04-19","2019-04-22","2019-04-23"]
cpos=[day_pos[d] for d in CORE718]
assert cpos==list(range(cpos[0],cpos[0]+5)), cpos  # 5 consecutive trading days
PRE718=days[cpos[0]-5:cpos[0]]; POST718=days[cpos[-1]+1:cpos[-1]+6]
print(f"WINDOW718 core={','.join(CORE718)} pre5={','.join(PRE718)} post5={','.join(POST718)}")
def seg718(dates): return b713[b713.entry_date.isin(dates)]
def fmt718(lab,dates,sub):
    s=dstats(sub.net.values)
    if s['n']==0:
        print(f"{lab} dates={','.join(dates)} n=0 n_neg=0 n_deep=0 deep/neg=NA deep/all=NA mean=NA neg_mean=NA deep_mean=NA unique_stocks=0")
        return s
    m=mag713(sub.net.values)
    dm=f"{s['deep_mean']:+.3f}%" if s['n_deep'] else "NA"
    dmed=f"{s['deep_med']:+.3f}%" if s['n_deep'] else "NA"
    dmin=f"{m['deep_min']:+.3f}%" if s['n_deep'] else "NA"
    print(f"{lab} dates={','.join(dates)} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} "
          f"deep/neg={s['deep_share_neg']:.1f}% deep/all={s['deep_share_all']:.1f}% "
          f"mean={m['mean']:+.3f}% med={m['med']:+.3f}% win={m['win']:.1f}% neg_mean={s['neg_mean']:+.3f}% "
          f"deep_mean={dm} deep_med={dmed} deep_min={dmin} deep_sum={s['deep_sum_pp']:+.1f}pp "
          f"unique_stocks={sub.sym.nunique()}")
    return s
# per-day profile across pre5 + core5 + post5
day_stats718={}
for seg,dates in [("PRE",PRE718),("CORE",CORE718),("POST",POST718)]:
    for j,dt in enumerate(dates):
        rel=(day_pos[dt]-cpos[0])
        day_stats718[dt]=fmt718(f"DAY718 {seg} rel{rel:+d} {dt}",[dt],seg718([dt]))
# anchor vs 713 DAY713 rows: core days n=7/8/8/5/5, all neg, all deep
core718=seg718(CORE718); sc718=dstats(core718.net.values)
print(f"ANCHOR713 core n={sc718['n']} (ref 33) n_neg={sc718['n_neg']} (ref 33) n_deep={sc718['n_deep']} (ref 33) "
      f"deep/neg={sc718['deep_share_neg']:.1f}% (ref 100.0%) deep_mean={sc718['deep_mean']:+.3f}% deep_sum={sc718['deep_sum_pp']:+.1f}pp")
assert sc718['n']==33 and sc718['n_neg']==33 and sc718['n_deep']==33
assert [day_stats718[d]['n'] for d in CORE718]==[7,8,8,5,5]
# aggregate windows
pre718=seg718(PRE718); post718=seg718(POST718); flank718=seg718(PRE718+POST718)
sp718=fmt718("WIN718 PRE5",PRE718,pre718)
sc718=fmt718("WIN718 CORE5",CORE718,core718)
so718=fmt718("WIN718 POST5",POST718,post718)
sf718=fmt718("WIN718 FLANK10",PRE718+POST718,flank718)
for lab,a in [("core_minus_pre5",sp718),("core_minus_post5",so718),("core_minus_flank10",sf718)]:
    print(f"DIFF718 {lab} deep/neg={sc718['deep_share_neg']-a['deep_share_neg']:+.1f}pp "
          f"deep/all={sc718['deep_share_all']-a['deep_share_all']:+.1f}pp "
          f"deep_mean={sc718['deep_mean']-a['deep_mean']:+.3f}pp neg_mean={sc718['neg_mean']-a['neg_mean']:+.3f}pp "
          f"n_ratio_core_over_flank={sc718['n']/a['n'] if a['n'] else float('nan'):.3f}")
# entry-day availability inside each flank (rate vs no-entry are different boundaries)
for seg,dates in [("PRE5",PRE718),("CORE5",CORE718),("POST5",POST718)]:
    nz=[d for d in dates if day_stats718[d]['n']>0]; zz=[d for d in dates if day_stats718[d]['n']==0]
    rates=[day_stats718[d]['deep_share_neg'] for d in nz if day_stats718[d]['n_neg']>0]
    print(f"AVAIL718 {seg} entry_days={len(nz)}/5 zero_entry_days={','.join(zz) if zz else 'none'} "
          f"day_deep/neg_range={min(rates):.1f}%..{max(rates):.1f}% day_deep/neg_list={','.join(f'{r:.1f}%' for r in rates)}")
# boundary steps: last pre day -> first core day; last core day -> first post day(s)
def step718(d_from,d_to):
    a,b=day_stats718[d_from],day_stats718[d_to]
    if a['n']==0 or b['n']==0:
        print(f"STEP718 {d_from}->{d_to} n {a['n']}->{b['n']} deep/neg NA (zero-entry side)")
    else:
        print(f"STEP718 {d_from}->{d_to} n {a['n']}->{b['n']} deep/neg {a['deep_share_neg']:.1f}%->{b['deep_share_neg']:.1f}% "
              f"({b['deep_share_neg']-a['deep_share_neg']:+.1f}pp) deep_mean {a['deep_mean']:+.3f}%->{b['deep_mean']:+.3f}% "
              f"({b['deep_mean']-a['deep_mean']:+.3f}pp) mean {mag713(seg718([d_from]).net.values)['mean']:+.3f}%->{mag713(seg718([d_to]).net.values)['mean']:+.3f}%")
step718(PRE718[-2],PRE718[-1]); step718(PRE718[-1],CORE718[0])
step718(CORE718[-1],POST718[0])
nxt=[d for d in POST718 if day_stats718[d]['n']>0]
if nxt: step718(CORE718[-1],nxt[0])
step718(POST718[0],POST718[-1]) if day_stats718[POST718[0]]['n'] and day_stats718[POST718[-1]]['n'] else None
# stock overlap core vs flanks (same names spilling over, or new names)
for lab,sub in [("PRE5",pre718),("POST5",post718),("FLANK10",flank718)]:
    A=set(core718.sym); B=set(sub.sym); ov=A&B
    print(f"OVERLAP718 core_vs_{lab} core_unique={len(A)} flank_unique={len(B)} overlap_unique={len(ov)} "
          f"overlap_share_core={len(ov)/len(A)*100 if A else float('nan'):.1f}% "
          f"overlap_share_flank={len(ov)/len(B)*100 if B else float('nan'):.1f}% jaccard={len(ov)/len(A|B)*100 if A|B else float('nan'):.1f}%")
# holding-window spillover: flank entries still held through the core, core exits after post window
for lab,sub in [("PRE5",pre718),("CORE5",core718),("POST5",post718)]:
    if len(sub)==0:
        print(f"HOLD718 {lab} n=0"); continue
    print(f"HOLD718 {lab} entry_range={sub.entry_date.min()}..{sub.entry_date.max()} exit_range={sub.exit_date.min()}..{sub.exit_date.max()} "
          f"share_exit_on_or_after_core_start={(sub.exit_date>=CORE718[0]).mean()*100:.1f}% "
          f"share_exit_after_core_end={(sub.exit_date>CORE718[-1]).mean()*100:.1f}% "
          f"share_exit_after_post5_end={(sub.exit_date>POST718[-1]).mean()*100:.1f}%")
# cost sensitivity, three tiers as in 713, per window
for c in (0.0025,0.005,0.01):
    line=f"COST718 cost={c*100:.2f}%"
    for lab,sub in [("PRE5",pre718),("CORE5",core718),("POST5",post718),("FLANK10",flank718)]:
        s=dstats(sub.net.values+0.005-c)
        line+=f" | {lab} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}% deep_sum={s['deep_sum_pp']:+.1f}pp"
    print(line)
print("TRIALS718 1 descriptive event-window spillover of 713 core 2019-04-17..04-23 (deep<=-5% inherited, +-5 trading-day flanks defined by this item), 0 new params fitted, 0 filters derived, no param scan")
print("NOTE718 body entries any week class; core defined ex post from 713 realized deep/neg=100% run, flanks overlap core via 10d holds, trades not independent, no HAC/multiple-testing; survivorship/delisted unverified (未核实). Descriptive only, no filter, no candidate, paper only.")
print("DONE718")


# ---- 723: left-wing warming day-by-day ramp vs jump (descriptive only, no filter) ----
# 718 pre5 deep/neg daily 55.6%..83.3%, pooled 71.9%. Here: per-day deep rate /
# magnitude / count over rel-5..-1 plus core first day rel0 (2019-04-17), adjacent
# steps, monotonicity counts, slope/correlation accounting, jump-share of the
# boundary step. All windows/thresholds inherited from 718, 0 new fitted params.
print("\n== 723 GAP LEFT-WING RAMP (net@0.5%, deep=net<=-5%, descriptive only) ==")
RAMP723=PRE718+[CORE718[0]]  # rel-5..-1, rel0
assert RAMP723==["2019-04-10","2019-04-11","2019-04-12","2019-04-15","2019-04-16","2019-04-17"]
rows723=[]
for dt in RAMP723:
    sub=seg718([dt]); s=dstats(sub.net.values); m=mag713(sub.net.values)
    rows723.append(dict(dt=dt,rel=day_pos[dt]-cpos[0],n=s['n'],n_neg=s['n_neg'],n_deep=s['n_deep'],
                        rate=s['deep_share_neg'],rate_all=s['deep_share_all'],
                        mean=m['mean'],med=m['med'],win=m['win'],neg_mean=s['neg_mean'],
                        deep_mean=s['deep_mean'],deep_med=s['deep_med'],deep_min=m['deep_min'],
                        deep_sum=s['deep_sum_pp'],uniq=int(sub.sym.nunique())))
# anchor vs 718: pre5 pooled + daily rate list + core first day
pre_rates723=[r['rate'] for r in rows723[:5]]
print(f"ANCHOR718 pre5 n={sp718['n']} (ref 34) n_neg={sp718['n_neg']} (ref 32) n_deep={sp718['n_deep']} (ref 23) "
      f"deep/neg={sp718['deep_share_neg']:.1f}% (ref 71.9%) deep_mean={sp718['deep_mean']:+.3f}% (ref -9.601%) "
      f"daily_deep/neg={','.join(f'{r:.1f}%' for r in pre_rates723)} (ref 75.0%,55.6%,80.0%,75.0%,83.3%) "
      f"range={min(pre_rates723):.1f}%..{max(pre_rates723):.1f}% (ref 55.6%..83.3%) "
      f"core_day0 {rows723[5]['dt']} n={rows723[5]['n']} n_neg={rows723[5]['n_neg']} n_deep={rows723[5]['n_deep']} "
      f"deep/neg={rows723[5]['rate']:.1f}% deep_mean={rows723[5]['deep_mean']:+.3f}% (ref 7/7/7, 100.0%, -14.825%)")
assert sp718['n']==34 and sp718['n_neg']==32 and sp718['n_deep']==23
assert abs(sp718['deep_share_neg']-71.875)<0.001 and abs(sp718['deep_mean']-(-9.601))<0.001
assert [round(r,1) for r in pre_rates723]==[75.0,55.6,80.0,75.0,83.3]
assert rows723[5]['n']==7 and rows723[5]['n_neg']==7 and rows723[5]['n_deep']==7
assert abs(rows723[5]['deep_mean']-(-14.825))<0.001
for r in rows723:
    seg="CORE1" if r['rel']==0 else "PRE"
    print(f"DAY723 {seg} rel{r['rel']:+d} {r['dt']} n={r['n']} n_neg={r['n_neg']} n_deep={r['n_deep']} "
          f"deep/neg={r['rate']:.1f}% deep/all={r['rate_all']:.1f}% mean={r['mean']:+.3f}% med={r['med']:+.3f}% win={r['win']:.1f}% "
          f"neg_mean={r['neg_mean']:+.3f}% deep_mean={r['deep_mean']:+.3f}% deep_med={r['deep_med']:+.3f}% deep_min={r['deep_min']:+.3f}% "
          f"deep_sum={r['deep_sum']:+.1f}pp unique_stocks={r['uniq']} one_neg_trade_flip={100.0/r['n_neg']:.1f}pp_of_rate")
# adjacent steps rel-5->-4 ... rel-1->0
steps723=[]
for a,b in zip(rows723[:-1],rows723[1:]):
    st=dict(frm=a['dt'],to=b['dt'],d_rate=b['rate']-a['rate'],d_deep_mean=b['deep_mean']-a['deep_mean'],
            d_neg_mean=b['neg_mean']-a['neg_mean'],d_mean=b['mean']-a['mean'],d_n=b['n']-a['n'],
            d_n_deep=b['n_deep']-a['n_deep'],boundary=(b['rel']==0))
    steps723.append(st)
    print(f"STEP723 {st['frm']}->{st['to']}{' BOUNDARY' if st['boundary'] else ''} d_deep/neg={st['d_rate']:+.1f}pp "
          f"d_deep_mean={st['d_deep_mean']:+.3f}pp d_neg_mean={st['d_neg_mean']:+.3f}pp d_mean={st['d_mean']:+.3f}pp "
          f"d_n={st['d_n']:+d} d_n_deep={st['d_n_deep']:+d}")
def mono723(key,sign=+1):
    # sign=+1: warming = increase (rate); sign=-1: warming = decrease (deep_mean/mean)
    ds=[sign*(b[key]-a[key]) for a,b in zip(rows723[:5],rows723[1:5])]  # pre5 internal 4 steps
    dall=[sign*(b[key]-a[key]) for a,b in zip(rows723[:-1],rows723[1:])]  # incl boundary, 5 steps
    def cnt(v): return (sum(1 for x in v if x>1e-9),sum(1 for x in v if x<-1e-9),sum(1 for x in v if abs(x)<=1e-9))
    return ds,dall,cnt(ds),cnt(dall)
for key,sign,lab in [("rate",+1,"deep/neg_rate_up=warming"),("deep_mean",-1,"deep_mean_down=warming"),
                     ("neg_mean",-1,"neg_mean_down=warming"),("mean",-1,"mean_down=warming"),
                     ("n",+1,"n_up"),("n_deep",+1,"n_deep_up")]:
    ds,dall,cpre,call=mono723(key,sign)
    print(f"MONO723 {lab} pre5_steps_warming={','.join(f'{x:+.3f}' for x in ds)} up/down/flat={cpre[0]}/{cpre[1]}/{cpre[2]} "
          f"incl_boundary_up/down/flat={call[0]}/{call[1]}/{call[2]} monotonic_pre5={cpre[1]==0} monotonic_incl_boundary={call[1]==0}")
# slope / rank correlation accounting (descriptive; 5-6 points, holds overlap, no p-value)
def spear723(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    rx=pd.Series(x).rank().values; ry=pd.Series(y).rank().values
    return float(np.corrcoef(rx,ry)[0,1])
def slope723(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    return float(((x-x.mean())*(y-y.mean())).sum()/((x-x.mean())**2).sum())
for key,lab,unit in [("rate","deep/neg","pp/day"),("deep_mean","deep_mean","pp/day"),("mean","mean","pp/day"),("n","n","trades/day")]:
    for lab2,rr in [("pre5",rows723[:5]),("pre5+core1",rows723)]:
        x=[r['rel'] for r in rr]; y=[r[key] for r in rr]
        print(f"TREND723 {lab} {lab2} slope={slope723(x,y):+.3f}{unit} spearman_rho={spear723(x,y):+.3f} "
              f"first={y[0]:+.3f} last={y[-1]:+.3f} net_change={y[-1]-y[0]:+.3f} range={min(y):+.3f}..{max(y):+.3f} sd={np.std(y,ddof=1):.3f}")
# jump share: boundary step vs net change and vs gross step movement; last-2-steps share
for key,lab in [("rate","deep/neg"),("deep_mean","deep_mean"),("neg_mean","neg_mean"),("mean","mean")]:
    net=rows723[5][key]-rows723[0][key]
    bnd=rows723[5][key]-rows723[4][key]
    last2=rows723[5][key]-rows723[3][key]
    gross=sum(abs(b[key]-a[key]) for a,b in zip(rows723[:-1],rows723[1:]))
    gross_pre=sum(abs(b[key]-a[key]) for a,b in zip(rows723[:5],rows723[1:5]))
    maxpre=max((abs(b[key]-a[key]),a['dt'],b['dt']) for a,b in zip(rows723[:5],rows723[1:5]))
    print(f"JUMP723 {lab} first_pre={rows723[0][key]:+.3f} last_pre={rows723[4][key]:+.3f} core1={rows723[5][key]:+.3f} "
          f"net_first_to_core1={net:+.3f} boundary_step={bnd:+.3f} boundary_share_of_net={bnd/net*100 if net else float('nan'):.1f}% "
          f"last2_steps={last2:+.3f} last2_share_of_net={last2/net*100 if net else float('nan'):.1f}% "
          f"gross_abs_steps_incl_boundary={gross:.3f} boundary_share_of_gross={abs(bnd)/gross*100:.1f}% "
          f"max_abs_pre5_step={maxpre[0]:.3f}({maxpre[1]}->{maxpre[2]}) boundary_vs_max_pre={abs(bnd)/maxpre[0]:.2f}x "
          f"pre5_mean_of_daily={np.mean([r[key] for r in rows723[:5]]):+.3f} core1_minus_pre5_daily_mean={rows723[5][key]-np.mean([r[key] for r in rows723[:5]]):+.3f}")
# pooled pre5 vs core1 and vs core5 (718 aggregates, for scale)
print(f"CONTRAST723 pooled_pre5 deep/neg={sp718['deep_share_neg']:.1f}% deep_mean={sp718['deep_mean']:+.3f}% n={sp718['n']} | "
      f"core1 deep/neg={rows723[5]['rate']:.1f}% deep_mean={rows723[5]['deep_mean']:+.3f}% n={rows723[5]['n']} | "
      f"core1_minus_pre5 deep/neg={rows723[5]['rate']-sp718['deep_share_neg']:+.1f}pp deep_mean={rows723[5]['deep_mean']-sp718['deep_mean']:+.3f}pp | "
      f"core5 deep/neg={sc718['deep_share_neg']:.1f}% deep_mean={sc718['deep_mean']:+.3f}% n={sc718['n']}")
# halves of pre5 (first2 vs last2 entry days, middle day shown separately; descriptive)
for lab,dates in [("pre_first2",PRE718[:2]),("pre_mid1",PRE718[2:3]),("pre_last2",PRE718[3:]),("pre_last1",PRE718[4:])]:
    sub=seg718(dates); s=dstats(sub.net.values); m=mag713(sub.net.values)
    print(f"HALF723 {lab} dates={','.join(dates)} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% "
          f"mean={m['mean']:+.3f}% neg_mean={s['neg_mean']:+.3f}% deep_mean={s['deep_mean']:+.3f}% deep_sum={s['deep_sum_pp']:+.1f}pp")
# cost sensitivity per day, three tiers as in 718
for c in (0.0025,0.005,0.01):
    line=f"COST723 cost={c*100:.2f}%"
    for r in rows723:
        s=dstats(seg718([r['dt']]).net.values+0.005-c)
        line+=f" | rel{r['rel']:+d} {r['dt']} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% deep_mean={s['deep_mean']:+.3f}%"
    print(line)
print("TRIALS723 1 descriptive day-by-day ramp-vs-jump accounting of 718 left wing (deep<=-5% inherited, pre5+core-first-day inherited), 0 new params fitted, 0 filters derived, no param scan")
print("NOTE723 single event, per-day n=5..9 so one negative trade flips daily deep/neg by 11.1..25.0pp; 10d holds overlap, days/trades not independent, slope/rho descriptive without p-value, no HAC/multiple-testing; survivorship/delisted unverified (未核实). Descriptive only, no filter, no candidate, paper only.")
print("DONE723")


# ---- 728: composition of the last two jump steps (descriptive only, no filter) ----
# 723: deep_mean net change rel-5..0 = -6.279pp, last two steps
# (2019-04-15->04-16, 04-16->04-17) = -5.674pp = 90.4% of net.
# Here: per-day deep count/magnitude/stock sets for those two steps vs the
# pre-jump platform days, overlap (adjacent day / platform pooled / all prior
# window days), new-vs-repeat deep-trade magnitude, and a step accounting
# split (continuing-stock deepening vs inflow magnitude vs exits).
# Windows/thresholds inherited from 718/723, 0 new fitted params.
print("\n== 728 GAP JUMP LAST-TWO-STEPS COMPOSITION (net@0.5%, deep=net<=-5%, descriptive only) ==")
PLAT728=RAMP723[:4]   # 2019-04-10,04-11,04-12,04-15 (pre-jump platform, rel-5..-2)
JUMP728=RAMP723[4:]   # 2019-04-16,04-17 (rel-1,0)
assert PLAT728==["2019-04-10","2019-04-11","2019-04-12","2019-04-15"]
assert JUMP728==["2019-04-16","2019-04-17"]
# anchor vs 723 jump share
dm728={r['dt']:r['deep_mean'] for r in rows723}
net728=dm728["2019-04-17"]-dm728["2019-04-10"]
last2_728=dm728["2019-04-17"]-dm728["2019-04-15"]
print(f"ANCHOR723 deep_mean 04-10={dm728['2019-04-10']:+.3f}% 04-15={dm728['2019-04-15']:+.3f}% "
      f"04-16={dm728['2019-04-16']:+.3f}% 04-17={dm728['2019-04-17']:+.3f}% net={net728:+.3f}pp (ref -6.279pp) "
      f"step1_04-15->04-16={dm728['2019-04-16']-dm728['2019-04-15']:+.3f}pp (ref -2.686pp) "
      f"step2_04-16->04-17={dm728['2019-04-17']-dm728['2019-04-16']:+.3f}pp (ref -2.989pp) "
      f"last2={last2_728:+.3f}pp last2_share_of_net={last2_728/net728*100:.1f}% (ref 90.4%)")
assert abs(net728-(-6.279))<0.001 and abs(last2_728/net728*100-90.4)<0.05
def day728(dt):
    sub=seg718([dt]).copy(); sub["is_deep"]=sub.net<=-0.05; sub["is_neg"]=sub.net<0
    return sub
days728={dt:day728(dt) for dt in RAMP723}
# per-day deep roster (sym:net%), counts, magnitude, unique stocks
for dt in RAMP723:
    sub=days728[dt]; deep=sub[sub.is_deep].sort_values("net"); s=dstats(sub.net.values)
    roster=",".join(f"{r.sym}:{r.net*100:+.2f}%" for r in deep.itertuples())
    print(f"DAY728 {dt} rel{day_pos[dt]-cpos[0]:+d} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} "
          f"deep/neg={s['deep_share_neg']:.1f}% mean={sub.net.mean()*100:+.3f}% deep_mean={s['deep_mean']:+.3f}% "
          f"deep_med={s['deep_med']:+.3f}% deep_min={deep.net.min()*100:+.3f}% deep_max={deep.net.max()*100:+.3f}% "
          f"deep_sum={s['deep_sum_pp']:+.1f}pp unique_stocks={sub.sym.nunique()} unique_deep_stocks={deep.sym.nunique()} "
          f"deep_roster={roster}")
# pooled platform vs jump segments
def pool728(lab,dates):
    sub=pd.concat([days728[d] for d in dates]); s=dstats(sub.net.values); deep=sub[sub.is_deep]
    print(f"POOL728 {lab} dates={','.join(dates)} n={s['n']} n_neg={s['n_neg']} n_deep={s['n_deep']} "
          f"deep/neg={s['deep_share_neg']:.1f}% deep/all={s['deep_share_all']:.1f}% mean={sub.net.mean()*100:+.3f}% "
          f"med={np.median(sub.net.values)*100:+.3f}% win={(sub.net>0).mean()*100:.1f}% neg_mean={s['neg_mean']:+.3f}% "
          f"deep_mean={s['deep_mean']:+.3f}% deep_med={s['deep_med']:+.3f}% deep_min={deep.net.min()*100:+.3f}% "
          f"deep_sum={s['deep_sum_pp']:+.1f}pp unique_stocks={sub.sym.nunique()} unique_deep_stocks={deep.sym.nunique()} "
          f"deep_trades_per_unique_deep_stock={s['n_deep']/deep.sym.nunique():.2f} "
          f"avg_n_per_day={s['n']/len(dates):.2f} avg_n_deep_per_day={s['n_deep']/len(dates):.2f} "
          f"avg_deep_sum_per_day={s['deep_sum_pp']/len(dates):+.1f}pp")
    return sub,s
plat728,sp728=pool728("PLATFORM_rel-5..-2",PLAT728)
plat3_728,sp3_728=pool728("PLATFORM_FIRST3_rel-5..-3",PLAT728[:3])
jump728,sj728=pool728("JUMP_rel-1..0",JUMP728)
for dt in JUMP728: pool728(f"JUMP_DAY_{dt}",[dt])
print(f"CONTRAST728 jump_minus_platform deep/neg={sj728['deep_share_neg']-sp728['deep_share_neg']:+.1f}pp "
      f"deep_mean={sj728['deep_mean']-sp728['deep_mean']:+.3f}pp neg_mean={sj728['neg_mean']-sp728['neg_mean']:+.3f}pp "
      f"mean={jump728.net.mean()*100-plat728.net.mean()*100:+.3f}pp "
      f"avg_n_deep_per_day {sp728['n_deep']/4:.2f}->{sj728['n_deep']/2:.2f} "
      f"avg_deep_sum_per_day {sp728['deep_sum_pp']/4:+.1f}pp->{sj728['deep_sum_pp']/2:+.1f}pp")
# overlap matrices: deep sets and all-entry sets, adjacent steps + vs platform pooled
def sets728(dates):
    sub=pd.concat([days728[d] for d in dates])
    return set(sub.sym), set(sub[sub.is_deep].sym), set(sub[sub.is_neg].sym)
def overlap728(lab,dates_a,dates_b):
    A,Ad,An=sets728(dates_a); B,Bd,Bn=sets728(dates_b)
    for kind,X,Y in [("all",A,B),("neg",An,Bn),("deep",Ad,Bd)]:
        ov=X&Y
        print(f"OVERLAP728 {lab} {kind} A_unique={len(X)} B_unique={len(Y)} overlap={len(ov)} "
              f"overlap_share_A={len(ov)/len(X)*100 if X else float('nan'):.1f}% "
              f"overlap_share_B={len(ov)/len(Y)*100 if Y else float('nan'):.1f}% "
              f"jaccard={len(ov)/len(X|Y)*100 if X|Y else float('nan'):.1f}% "
              f"new_in_B={len(Y-X)} exited_from_A={len(X-Y)} "
              f"overlap_syms={','.join(sorted(ov)) if ov else 'none'} "
              f"new_syms={','.join(sorted(Y-X)) if Y-X else 'none'}")
overlap728("step1_04-15->04-16",["2019-04-15"],["2019-04-16"])
overlap728("step2_04-16->04-17",["2019-04-16"],["2019-04-17"])
overlap728("platform4->04-16",PLAT728,["2019-04-16"])
overlap728("platform4->04-17",PLAT728,["2019-04-17"])
overlap728("platform4->jump2",PLAT728,JUMP728)
overlap728("prior5->04-17",RAMP723[:5],["2019-04-17"])
# platform-internal adjacent overlaps as baseline churn
for a,b in zip(PLAT728[:-1],PLAT728[1:]):
    overlap728(f"platform_step_{a}->{b}",[a],[b])
# new-vs-repeat classification of each jump day's deep trades, two reference frames:
# (i) all prior window days, (ii) platform pooled. Categories: repeat_deep (stock
# was deep before), prior_nondeep (stock entered before, never deep), new_stock.
def classify728(dt,prior_dates,frame_lab):
    prior=pd.concat([days728[d] for d in prior_dates])
    prior_all=set(prior.sym); prior_deep=set(prior[prior.is_deep].sym)
    sub=days728[dt]; deep=sub[sub.is_deep]
    def cat(sym):
        return "repeat_deep" if sym in prior_deep else ("prior_nondeep" if sym in prior_all else "new_stock")
    for scope,frame in [("deep",deep),("all",sub)]:
        cats=frame.sym.map(cat)
        for c in ["repeat_deep","prior_nondeep","new_stock"]:
            g=frame[cats==c]
            if len(g)==0:
                print(f"CLASS728 {dt} frame={frame_lab} scope={scope} cat={c} n=0 share=0.0% mean=NA deep_sum=0.0pp syms=none")
            else:
                print(f"CLASS728 {dt} frame={frame_lab} scope={scope} cat={c} n={len(g)} share={len(g)/len(frame)*100:.1f}% "
                      f"mean={g.net.mean()*100:+.3f}% med={np.median(g.net.values)*100:+.3f}% min={g.net.min()*100:+.3f}% "
                      f"sum={g.net.sum()*100:+.1f}pp share_of_scope_sum={g.net.sum()/frame.net.sum()*100 if frame.net.sum() else float('nan'):.1f}% "
                      f"syms={','.join(f'{r.sym}:{r.net*100:+.2f}%' for r in g.sort_values('net').itertuples())}")
    # prior deep magnitude of the repeat_deep stocks (their platform/prior deep trades)
    rep=[s for s in deep.sym if s in prior_deep]
    if rep:
        pdp=prior[prior.is_deep & prior.sym.isin(rep)]
        print(f"CLASS728_PRIOR {dt} frame={frame_lab} repeat_deep_stocks={len(rep)} their_prior_deep_trades={len(pdp)} "
              f"prior_deep_mean={pdp.net.mean()*100:+.3f}% prior_deep_med={np.median(pdp.net.values)*100:+.3f}% "
              f"today_repeat_deep_mean={deep[deep.sym.isin(rep)].net.mean()*100:+.3f}% "
              f"deepening_vs_own_prior_deep_mean={deep[deep.sym.isin(rep)].net.mean()*100-pdp.net.mean()*100:+.3f}pp")
classify728("2019-04-16",PLAT728,"platform4")
classify728("2019-04-17",RAMP723[:5],"prior5")
classify728("2019-04-17",PLAT728,"platform4")
# pooled jump2 deep trades vs platform frame
prior_deep728=set(plat728[plat728.is_deep].sym); prior_all728=set(plat728.sym)
jd728=jump728[jump728.is_deep]
for c,mask in [("repeat_deep",jd728.sym.isin(prior_deep728)),
               ("prior_nondeep",jd728.sym.isin(prior_all728-prior_deep728)),
               ("new_stock",~jd728.sym.isin(prior_all728))]:
    g=jd728[mask]
    print(f"CLASS728_JUMP2 frame=platform4 cat={c} n={len(g)} share_of_jump_deep={len(g)/len(jd728)*100:.1f}% "
          f"mean={(g.net.mean()*100 if len(g) else float('nan')):+.3f}% med={(np.median(g.net.values)*100 if len(g) else float('nan')):+.3f}% "
          f"sum={g.net.sum()*100:+.1f}pp share_of_jump_deep_sum={g.net.sum()/jd728.net.sum()*100:.1f}% "
          f"unique_stocks={g.sym.nunique()}")
# step accounting: deep_mean change split into continuing-stock deepening,
# inflow (new-to-prior-day deep) magnitude, and exit composition.
# Identity: mean_B - mean_A = w_cont*(mean_cont_B-mean_cont_A)
#   + w_new*(mean_new_B-mean_cont_A) + (mean_cont_A-mean_A)   [exit/composition]
def step_decomp728(a_dt,b_dt):
    A=days728[a_dt]; B=days728[b_dt]
    Ad=A[A.is_deep]; Bd=B[B.is_deep]
    cont=sorted(set(Ad.sym)&set(Bd.sym)); new=sorted(set(Bd.sym)-set(Ad.sym)); exited=sorted(set(Ad.sym)-set(Bd.sym))
    # one trade per stock per day asserted by unique counts in DAY728; verify
    assert Ad.sym.nunique()==len(Ad) and Bd.sym.nunique()==len(Bd)
    mA,mB=Ad.net.mean()*100,Bd.net.mean()*100
    cA=Ad[Ad.sym.isin(cont)].net; cB=Bd[Bd.sym.isin(cont)].net
    nB=Bd[Bd.sym.isin(new)].net; eA=Ad[Ad.sym.isin(exited)].net
    w_cont=len(cont)/len(Bd); w_new=len(new)/len(Bd)
    deepening=w_cont*(cB.mean()*100-cA.mean()*100) if cont else 0.0
    inflow=w_new*(nB.mean()*100-cA.mean()*100) if new and cont else (w_new*(nB.mean()*100-mA) if new else 0.0)
    exit_eff=(cA.mean()*100-mA) if cont else 0.0
    print(f"STEPDECOMP728 {a_dt}->{b_dt} n_deep {len(Ad)}->{len(Bd)} deep_mean {mA:+.3f}%->{mB:+.3f}% change={mB-mA:+.3f}pp "
          f"continuing={len(cont)}({','.join(cont) if cont else 'none'}) new_deep={len(new)}({','.join(new) if new else 'none'}) "
          f"exited_deep={len(exited)}({','.join(exited) if exited else 'none'}) "
          f"cont_mean_A={(cA.mean()*100 if cont else float('nan')):+.3f}% cont_mean_B={(cB.mean()*100 if cont else float('nan')):+.3f}% "
          f"new_mean_B={(nB.mean()*100 if new else float('nan')):+.3f}% exited_mean_A={(eA.mean()*100 if exited else float('nan')):+.3f}% "
          f"w_cont={w_cont*100:.1f}% w_new={w_new*100:.1f}% "
          f"contrib_continuing_deepening={deepening:+.3f}pp contrib_inflow_magnitude={inflow:+.3f}pp "
          f"contrib_exit_composition={exit_eff:+.3f}pp sum={deepening+inflow+exit_eff:+.3f}pp")
    assert abs((deepening+inflow+exit_eff)-(mB-mA))<1e-9
    # paired per-stock deltas for continuing deep stocks
    amap=dict(zip(Ad.sym,Ad.net)); bmap=dict(zip(Bd.sym,Bd.net))
    for sym in cont:
        print(f"PAIRED728 {a_dt}->{b_dt} {sym} deep_net {amap[sym]*100:+.3f}%->{bmap[sym]*100:+.3f}% delta={(bmap[sym]-amap[sym])*100:+.3f}pp")
    # where did new deep stocks come from yesterday / where did exited go today
    amap_all=dict(zip(A.sym,A.net)); bmap_all=dict(zip(B.sym,B.net))
    for sym in new:
        prev=f"{amap_all[sym]*100:+.3f}%" if sym in amap_all else "not_entered"
        print(f"INFLOW728 {a_dt}->{b_dt} {sym} today_deep={bmap[sym]*100:+.3f}% yesterday_entry={prev}")
    for sym in exited:
        today=f"{bmap_all[sym]*100:+.3f}%" if sym in bmap_all else "not_entered"
        print(f"EXIT728 {a_dt}->{b_dt} {sym} yesterday_deep={amap[sym]*100:+.3f}% today_entry={today}")
step_decomp728("2019-04-15","2019-04-16")
step_decomp728("2019-04-16","2019-04-17")
# platform steps same decomposition, as churn baseline
for a,b in zip(PLAT728[:-1],PLAT728[1:]):
    step_decomp728(a,b)
# repeat-entry intensity: entries per stock across window, platform vs jump
for lab,sub in [("platform4",plat728),("jump2",jump728),("window6",pd.concat([days728[d] for d in RAMP723]))]:
    vc=sub.sym.value_counts(); vcd=sub[sub.is_deep].sym.value_counts()
    print(f"REPEAT728 {lab} n={len(sub)} unique={sub.sym.nunique()} entries_per_stock={len(sub)/sub.sym.nunique():.2f} "
          f"stocks_entered_ge2={int((vc>=2).sum())} max_entries={int(vc.max())} "
          f"n_deep={int(sub.is_deep.sum())} unique_deep={sub[sub.is_deep].sym.nunique()} "
          f"deep_per_unique_deep={sub.is_deep.sum()/sub[sub.is_deep].sym.nunique():.2f} "
          f"deep_stocks_ge2_deep_days={int((vcd>=2).sum())}")
# cost sensitivity: platform vs jump deep count/mean at three tiers
for c in (0.0025,0.005,0.01):
    line=f"COST728 cost={c*100:.2f}%"
    for lab,sub in [("platform4",plat728),("04-16",days728["2019-04-16"]),("04-17",days728["2019-04-17"]),("jump2",jump728)]:
        s=dstats(sub.net.values+0.005-c)
        line+=f" | {lab} n_neg={s['n_neg']} n_deep={s['n_deep']} deep/neg={s['deep_share_neg']:.1f}% deep_mean={s['deep_mean']:+.3f}% deep_sum={s['deep_sum_pp']:+.1f}pp"
    print(line)
print("TRIALS728 1 descriptive composition accounting of 723 last two jump steps (deep<=-5% inherited, platform=rel-5..-2 / jump=rel-1..0 inherited split), 0 new params fitted, 0 filters derived, no param scan")
print("NOTE728 single event, per-day deep n=3..7 in jump steps, same-stock adjacent-day trades share 9/10 holding days so deepening is largely window-shift accounting, trades/days not independent, no HAC/multiple-testing; survivorship/delisted unverified (未核实). Descriptive only, no filter, no candidate, paper only.")
print("DONE728")
