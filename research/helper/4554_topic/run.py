#!/usr/bin/env python3
"""4554 Delisted share in 62 cold pool and terminal-value impact.
Frozen 62 rule as in 4541 engine (mainboard incl panel delisted, PIT isST<0.5,
price>=3, nhist>=120, bad60=0, r20 pct>0.6/amt20 pct<=0.2/off60 pct<=0.2,
burst signal-day cand>20 no entry, signal t-1 close, entry t close,
exit t+10 close dnS-deferred, sealed luS no entry, 8 slots, 30 seeds).
Delisted identifier: meta.csv outDate non-empty (status=0), cross-checked
against delisted.json; ex-post identifier, so exclusion counterfactuals are
lookahead attribution only, NOT tradable rules. formal_pass=0.
Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings, csv, json, collections
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
print("ITEM 4554 topic=delisted_share_cold62_terminal_impact date=2026-12-15 trials_new=2_counterfactual_attribution formal_pass=0")

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"FUNNEL npz T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
last_traded=np.full(N,-1); first_traded=np.full(N,-1)
for i in range(N):
    idx=np.where(traded[:,i])[0]
    if len(idx): first_traded[i]=idx[0]; last_traded[i]=idx[-1]
print(f"FUNNEL mainboard_syms={int(main.sum())} never_traded_syms={int((last_traded<0).sum())}")

# ---- delisted identifier cross-check ----
meta={}
with open(W/"18w-work/data/meta.csv") as f:
    for r in csv.DictReader(f): meta[r['code'].replace('.','')]=r
meta_out={k:v['outDate'] for k,v in meta.items() if v['outDate']}
dj=json.load(open(W/"18w-work/delisted.json"))
notin=[s for s in syms if s not in meta]
print(f"DELIST_ID meta_rows={len(meta)} meta_outDate_nonempty={len(meta_out)} meta_status0={sum(1 for v in meta.values() if v['status']=='0')} "
      f"delisted_json={len(dj)} agree_syms={len(set(meta_out)&set(dj))} agree_dates={sum(meta_out[s]==dj[s] for s in set(meta_out)&set(dj))} "
      f"meta_only={len(set(meta_out)-set(dj))} json_only={len(set(dj)-set(meta_out))}")
print(f"DELIST_ID panel_not_in_meta={len(notin)} panel_not_in_meta_never_traded={sum(1 for s in notin if last_traded[syms.index(s)]<0)} "
      f"(status unverified, empty columns, never eligible)")
out_date=[meta_out.get(s) for s in syms]
ever=np.array([o is not None for o in out_date])
out_ord=np.array([datetime.date.fromisoformat(o).toordinal() if o else 10**9 for o in out_date])
day_ord=np.array([datetime.date.fromisoformat(x).toordinal() for x in days])
print(f"DELIST_ID ever_delisted_panel={int(ever.sum())} share_of_panel={ever.mean():.4f} share_of_meta={len(meta_out)/len(meta):.4f} "
      f"out_year={dict(sorted(collections.Counter(o[:4] for o in meta_out.values()).items()))}")
print(f"DELIST_ID out_before_2021={sum(1 for o in meta_out.values() if o<'2021-01-01')} out_2021_2026={sum(1 for o in meta_out.values() if '2021-01-01'<=o<='2026-12-08')} "
      f"out_after_panel_end={sum(1 for o in meta_out.values() if o>days[-1])} max_out={max(meta_out.values())}")

Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
print(f"WINDOW hist {days[s]}..{days[e]} days={L_} seg_split={days[t23]}")

# bench PIT EW incl vs excl ever-delisted (excl is lookahead attribution)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
def bench(excl):
    elig_b=np.zeros_like(valid)
    keep=~ever if excl else np.ones(N,bool)
    elig_b[1:]=(main[None,:]&keep[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
    cnt=elig_b.sum(1)
    r=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
    return r,cnt,elig_b
r_b,cnt_b,elig_b=bench(False); r_bx,cnt_bx,elig_bx=bench(True)
print(f"FUNNEL bench_elig_stockdays={int(elig_b[s:e+1].sum())} per_day_mean={cnt_b[s:e+1].mean():.1f} "
      f"bench_elig_delisted_stockdays={int((elig_b[s:e+1]&ever[None,:]).sum())} "
      f"delisted_share={float((elig_b[s:e+1]&ever[None,:]).sum()/elig_b[s:e+1].sum()):.4f}")

elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
    return Pp
pr,pa,po=pct(r20),pct(amt20),pct(off60)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
def share(mask2d,lo,hi,label):
    tot=int(mask2d[lo:hi].sum()); dl=int((mask2d[lo:hi]&ever[None,:]).sum())
    uniq=np.where(mask2d[lo:hi].any(0))[0]; uniq_dl=int(ever[uniq].sum())
    print(f"SHARE {label} stockdays={tot} delisted_stockdays={dl} share={dl/max(tot,1):.4f} "
          f"unique_syms={len(uniq)} unique_delisted={uniq_dl} unique_share={uniq_dl/max(len(uniq),1):.4f}")
    return tot,dl
share(elig,s,e,"elig_signal_window")
share(mask,s,e,"cold_mask_signal_window_pre_burst")
cv={}; burst_days=0; sealed_excl=0; cand_pre_seal=0
for t in range(s,e):
    if int(mask[t-1].sum())>20: burst_days+=1; continue
    pre=np.where(mask[t-1]&traded[t]&elig[t])[0]
    cand_pre_seal+=len(pre); sealed_excl+=int(luS[t,pre].sum()) if len(pre) else 0
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
cand_pairs=[(t,int(i)) for t,ii in cv.items() for i in ii]
cand_dl=[(t,i) for t,i in cand_pairs if ever[i]]
print(f"FUNNEL burst_skip_days={burst_days} cand_days={len(cv)} cand_total={len(cand_pairs)} cand_pre_seal={cand_pre_seal} "
      f"sealed_lu_excluded={sealed_excl} sealed_frac={sealed_excl/max(cand_pre_seal,1):.4f}")
uniq_cand=sorted(set(i for _,i in cand_pairs))
print(f"SHARE entry_cand stockdays={len(cand_pairs)} delisted={len(cand_dl)} share={len(cand_dl)/len(cand_pairs):.4f} "
      f"unique_syms={len(uniq_cand)} unique_delisted={sum(ever[i] for i in uniq_cand)} unique_share={np.mean([ever[i] for i in uniq_cand]):.4f}")
for label,lo,hi in [("seg1_2021_2023",s,t23+1),("seg2_2024_2026",t23+1,e+1)]:
    cp=[(t,i) for t,i in cand_pairs if lo<=t<hi]; dl=sum(ever[i] for _,i in cp)
    print(f"SHARE_CAND {label} n={len(cp)} delisted={dl} share={dl/max(len(cp),1):.4f}")
for yr in range(2021,2027):
    cp=[(t,i) for t,i in cand_pairs if days[t][:4]==str(yr)]
    if cp: print(f"SHARE_CAND_YEAR {yr} n={len(cp)} delisted={sum(ever[i] for _,i in cp)} share={np.mean([ever[i] for _,i in cp]):.4f}")
# days from entry to outDate for delisted candidates
dto=np.array([out_ord[i]-day_ord[t] for t,i in cand_dl]) if cand_dl else np.array([])
if len(dto):
    for lab,cond in [("<=10",dto<=10),("11_30",(dto>10)&(dto<=30)),("31_120",(dto>30)&(dto<=120)),
                     ("121_365",(dto>120)&(dto<=365)),(">365",dto>365),("<0_already_out",dto<0)]:
        print(f"CAND_DAYS_TO_OUT {lab} n={int(cond.sum())} share_of_delisted_cand={cond.mean():.4f}")
    print(f"CAND_DAYS_TO_OUT med={np.median(dto):.0f} p10={np.percentile(dto,10):.0f} p90={np.percentile(dto,90):.0f} min={dto.min()}")
# candidate fwd10 (no slot, no defer) delisted vs not
for lab,sel in [("delisted",cand_dl),("non_delisted",[(t,i) for t,i in cand_pairs if not ever[i]])]:
    g=np.array([P[min(t+10,e),i]/P[t,i] for t,i in sel])
    print(f"CAND_FWD10 {lab} n={len(g)} gross_mean={g.mean()-1:+.4f} gross_med={np.median(g)-1:+.4f} win={(g>1).mean():.4f} p10={np.percentile(g,10)-1:+.4f}")

def make_cv(mode):
    out={}
    for t,ii in cv.items():
        if mode=="base": keep=ii
        elif mode=="excl_ever": keep=np.array([i for i in ii if not ever[i]])
        elif mode=="excl_near120": keep=np.array([i for i in ii if not (ever[i] and 0<=out_ord[i]-day_ord[t]<=120)])
        if len(keep): out[t]=keep
    return out
def run62(seed,cost,cvv):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); leg_list=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                gross=float(P[t,hold_i[j]]/ent_f[j]); cap[j]*=float(gross-cost)
                lg=open_leg[j]; lg['exit_t']=t; lg['gross']=gross; lg['net']=gross-cost
                leg_list.append(lg); open_leg[j]=None; hold_i[j]=-1
        if t<e and t in cvv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cvv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
                    open_leg[j]=dict(seed=seed,stock=int(i),sym=syms[int(i)],entry_t=t)
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    for j in range(K):
        if open_leg[j] is not None:
            lg=open_leg[j]; lg['exit_t']=e+1; lg['gross']=float(P[e,hold_i[j]]/ent_f[j]); lg['net']=lg['gross']-cost
            leg_list.append(lg)
    return eq,leg_list
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)
for lab,rb in [("bench_incl",r_b),("bench_excl_ever_lookahead",r_bx)]:
    nav=np.cumprod(1+rb[s:e+1])
    print(f"BENCH {lab} gross_term={nav[-1]:.4f} seg1={nav[t23-s]:.4f} seg2={nav[-1]/nav[t23-s]:.4f} "
          f"dd={np.min(nav/np.maximum.accumulate(nav)-1):.4f} week_t={tstat(np.diff(np.log(nav[wk_endk]))):.3f} weeks={len(wk_endk)-1}")
bench_nav=np.cumprod(1+r_b[s:e+1]); bwk=np.diff(np.log(bench_nav[wk_endk]))

results={}
for mode in ("base","excl_ever","excl_near120"):
    cvv=make_cv(mode)
    print(f"MODE {mode} cand_total={sum(len(v) for v in cvv.values())} cand_days={len(cvv)}")
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,cvv) for sd in range(30)]
        eqs=np.array([q[0] for q in rr]); med=np.median(eqs,axis=0)
        wk=np.diff(np.log(med[wk_endk]))
        legs=[len(q[1]) for q in rr]
        print(f"RESULT mode={mode} cost={cost:.4f} term_med={med[-1]:.4f} term_p10={np.percentile(eqs[:,-1],10):.4f} "
              f"term_p90={np.percentile(eqs[:,-1],90):.4f} dd_med={np.min(med/np.maximum.accumulate(med)-1):.4f} "
              f"seg1={med[t23-s]:.4f} seg2={med[-1]/med[t23-s]:.4f} legs_med={np.median(legs):.1f} "
              f"week_t={tstat(wk):.3f} excess_week_t_vs_bench_gross={tstat(wk-bwk):.3f} weeks={len(wk)}")
        results[(mode,cost)]=(eqs,[lg for q in rr for lg in q[1]])
    # paired vs base at 0.5%
    if mode!="base":
        ratio=results[(mode,0.005)][0][:,-1]/results[("base",0.005)][0][:,-1]
        print(f"PAIRED mode={mode} cost=0.0050 term_ratio_med={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} "
              f"p90={np.percentile(ratio,90):.4f} excl_better_frac={(ratio>1).mean():.4f} "
              f"med_term_ratio_of_meds={np.median(results[(mode,0.005)][0][:,-1])/np.median(results[('base',0.005)][0][:,-1]):.4f}")

# leg attribution, base 0.5%
all_legs=results[("base",0.005)][1]
closed=[lg for lg in all_legs if lg['exit_t']<=e]
for lab,sel in [("all",closed),("delisted",[lg for lg in closed if ever[lg['stock']]]),
                ("non_delisted",[lg for lg in closed if not ever[lg['stock']]])]:
    g=np.array([lg['gross'] for lg in sel]); net=g-0.005
    uniq=len(set(lg['stock'] for lg in sel))
    print(f"LEG {lab} n_pooled={len(sel)} share={len(sel)/len(closed):.4f} unique_syms={uniq} "
          f"gross_mean={g.mean()-1:+.4f} net05_mean={net.mean()-1:+.4f} net05_med={np.median(net)-1:+.4f} "
          f"win={(net>1).mean():.4f} p10={np.percentile(net,10)-1:+.4f} p90={np.percentile(net,90)-1:+.4f}")
dl_legs=[lg for lg in closed if ever[lg['stock']]]
if dl_legs:
    dto_l=np.array([out_ord[lg['stock']]-day_ord[lg['entry_t']] for lg in dl_legs])
    for lab,cond in [("<=10",dto_l<=10),("11_30",(dto_l>10)&(dto_l<=30)),("31_120",(dto_l>30)&(dto_l<=120)),
                     ("121_365",(dto_l>120)&(dto_l<=365)),(">365",dto_l>365)]:
        sel=[lg for lg,c in zip(dl_legs,cond) if c]
        if sel:
            g=np.array([lg['gross'] for lg in sel])-0.005
            print(f"LEG_DAYS_TO_OUT {lab} n={len(sel)} share_of_delisted_legs={len(sel)/len(dl_legs):.4f} net05_mean={g.mean()-1:+.4f} win={(g>1).mean():.4f}")
    print(f"LEG_DAYS_TO_OUT med={np.median(dto_l):.0f} min={dto_l.min()}")
    out_during=sum(1 for lg in dl_legs if day_ord[lg['entry_t']]<=out_ord[lg['stock']]<=day_ord[lg['exit_t']])
    exit_after_last=sum(1 for lg in closed if lg['exit_t']>last_traded[lg['stock']])
    exit_after_out=sum(1 for lg in dl_legs if day_ord[lg['exit_t']]>out_ord[lg['stock']])
    print(f"LEG_STUCK out_during_hold={out_during} exit_after_last_traded_all={exit_after_last} exit_after_outDate_delisted={exit_after_out} "
          f"of delisted_legs={len(dl_legs)} closed={len(closed)}")
for label,lo,hi in [("seg1",s,t23+1),("seg2",t23+1,e+1)]:
    sel=[lg for lg in closed if lo<=lg['entry_t']<hi]
    print(f"LEG_SEG {label} n={len(sel)} delisted={sum(ever[lg['stock']] for lg in sel)} share={np.mean([ever[lg['stock']] for lg in sel]):.4f}")
for yr in range(2021,2027):
    sel=[lg for lg in closed if days[lg['entry_t']][:4]==str(yr)]
    if sel:
        g=np.array([lg['gross'] for lg in sel])-0.005
        gd=np.array([lg['gross'] for lg in sel if ever[lg['stock']]])-0.005
        print(f"YEARLEG {yr} n_pooled={len(sel)} delisted={sum(ever[lg['stock']] for lg in sel)} "
              f"share={np.mean([ever[lg['stock']] for lg in sel]):.4f} net05_mean={g.mean()-1:+.4f} "
              f"delisted_net05_mean={(gd.mean()-1 if len(gd) else float('nan')):+.4f}")
print("NOTE excl_ever/excl_near120 use ex-post outDate (lookahead) = attribution only, not tradable; "
      "base includes delisted PIT (entry before outDate, isST filter applied point-in-time); "
      "exit price after last trade is frozen Cf in panel (stuck count above); delisting recovery/OTC value unverified")
print("formal_pass=0")
