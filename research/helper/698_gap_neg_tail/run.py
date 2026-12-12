"""698 gap main-body negative-mean shallowness source.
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
