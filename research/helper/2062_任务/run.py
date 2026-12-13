#!/usr/bin/env python3
"""2062 spell156/146 weekly decomposition vs spell152-June whole-month type.
spell156 contrib approx -0.000827 (n=16), spell146 approx +0.000301 (n=6);
weekly fwd10, descriptive only, no new threshold. Same caliber as 2057/2052.
Frozen 2032 gate / 2047 age / 2052 spell caliber reused verbatim:
 age0based=age2042-1; age11+ = age0>=11 = 2042 age>=12.
 Gate: lvl=cumprod(1+mret), mret=daily mean Rc over main&traded&~bad(|R|>0.25),
 gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10=prod_{s+1..s+10}(1+mret)-1.
 Sample s 2021-01-04..2026-11-10 (1417d, closed602/open815).
 Contrib cell=(n_cell/602)*(mean_cell-mu_open_all).
 Week = ISO calendar week of signal date, as 2057; boundary weeks partial.
 EW path: lvl normalised to close of day before first deep signal (=1).
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,time,datetime as dt
import numpy as np,pandas as pd
from scipy import stats
from collections import defaultdict
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2032 gate / 2047 age0based / 2052 spell, no new threshold/scan, descriptive only")
print("AGE_MAP age0based=age2042-1; age11+_0based=age2042>=12 (2047口径)")
print("WEEK_DEF ISO calendar week of signal date; partial at month boundary; fwd10 window extends past signal week/month")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
T,N=C.shape;di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0);Cf=C.copy()
for t in range(1,T):Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
bad=np.abs(R)>0.25;Rc=np.where(bad,0.,R)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret);ma20=pd.Series(lvl).rolling(20).mean().values
above=lvl>ma20
age=np.ones(T,dtype=int);spell=np.zeros(T,dtype=int)
for s in range(1,T):
    if above[s]==above[s-1]:age[s]=age[s-1]+1;spell[s]=spell[s-1]
    else:age[s]=1;spell[s]=spell[s-1]+1
def win(s,a,b):return np.prod(1+mret[s+a:s+b+1])-1
rows=[]
for s in range(di["2021-01-04"],di["2026-11-30"]+1):
    if s+20>=T or s-19<0:continue
    rows.append(dict(s=s,date=days[s],year=int(days[s][:4]),month=days[s][:7],
        open=bool(above[s]),age2042=int(age[s]),age0=int(age[s]-1),spell=int(spell[s]),
        fwd10=win(s,1,10)))
def vals(sel):return np.array([x['fwd10'] for x in rows if sel(x)],float)
vc,vo=vals(lambda x:not x['open']),vals(lambda x:x['open'])
D=vc.mean()-vo.mean();muO=vo.mean();NC=len(vc)
tt=stats.ttest_ind(vc,vo,equal_var=False)
print(f"SAMPLE signal_days={len(rows)} {rows[0]['date']}..{rows[-1]['date']} closed={NC} open={len(vo)}")
print(f"HEADLINE fwd10 closed_mean={vc.mean():+.4f} open_mean={muO:+.4f} diff={D:+.6f} naive_t_overlap={tt.statistic:+.3f}")
for lab,lo,hi in (("2021-23",2021,2023),("2024-26",2024,2026)):
    a=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and not x['open']);b=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and x['open'])
    print(f"SEG {lab} closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} open_mean={b.mean():+.4f} diff={a.mean()-b.mean():+.4f}")
for y in range(2021,2027):
    a=vals(lambda x,y=y:x['year']==y and not x['open']);b=vals(lambda x,y=y:x['year']==y and x['open'])
    print(f"YEAR_DIFF {y} closed_n={len(a)} open_n={len(b)} diff={a.mean()-b.mean():+.4f}")
wk={}
for x in rows:
    k=dt.date.fromisoformat(x['date']).isocalendar()[:2];wk.setdefault(k,[]).append(x['s'])
wret=np.array([np.prod(1+mret[v])-1 for v in wk.values()])
print(f"WEEKLY_EW n_weeks={len(wret)} mean={wret.mean():+.4f} med={np.median(wret):+.4f} t_vs0={stats.ttest_1samp(wret,0).statistic:+.3f} (descriptive)")

def cell(sel_rows):
    v=np.array([x['fwd10'] for x in sel_rows],float)
    if len(v)==0:return dict(n=0,mean=np.nan,med=np.nan,contrib=0.0,spells=0,pos=np.nan,mn=np.nan,mx=np.nan)
    return dict(n=len(v),mean=v.mean(),med=np.median(v),mn=v.min(),mx=v.max(),
                contrib=len(v)/NC*(v.mean()-muO),
                spells=len(set(x['spell'] for x in sel_rows)),pos=np.mean(v>0))
def fmt(tag,c,extra=""):
    print(f"{tag} n={c['n']} spells={c['spells']} fwd10_mean={c['mean']:+.4f} med={c['med']:+.4f} "
          f"min={c['mn']:+.4f} max={c['mx']:+.4f} pos={c['pos']:.3f} diff_vs_open_all={c['mean']-muO:+.4f} "
          f"contrib={c['contrib']:+.6f} share_of_diff={c['contrib']/D*100:+.1f}% {extra}")

closed=[x for x in rows if not x['open']]
deep=[x for x in closed if x['age0']>=11]
deep26=[x for x in deep if x['year']==2026]
c26=cell(deep26)
print("\n== RECONCILE 2052/2057 ANCHORS ==")
fmt("DEEP2026_TOTAL",c26)
segs={}
for sp in (146,152,156):
    xs=[x for x in deep if x['spell']==sp];segs[sp]=xs
    fmt(f"SPELL{sp}_DEEP {xs[0]['date']}..{xs[-1]['date']} age0={xs[0]['age0']}..{xs[-1]['age0']}",cell(xs),
        extra=f"share_of_deep2026={cell(xs)['contrib']/c26['contrib']*100:+.1f}%")
jun152=[x for x in segs[152] if x['month']=="2026-06"]
fmt(f"SPELL152_JUNE_REF {jun152[0]['date']}..{jun152[-1]['date']}",cell(jun152),
    extra=f"share_of_spell152={cell(jun152)['contrib']/cell(segs[152])['contrib']*100:+.1f}%")

def analyse(tag,xs):
    """Weekly decomposition identical in口径 to 2057 (ISO week of signal date)."""
    ctot=cell(xs);base_s=xs[0]['s']-1
    print(f"\n== {tag} DAILY (signal day, EW path) ==")
    print(f"EW_BASE {tag} date={days[base_s]} lvl_norm=1.0000 (day before first deep signal)")
    for x in xs:
        s=x['s']
        print(f"DAY {tag} {x['date']} dow={dt.date.fromisoformat(x['date']).strftime('%a')} iso_week={dt.date.fromisoformat(x['date']).isocalendar()[1]} "
              f"age0={x['age0']} mret={mret[s]:+.4f} lvl_norm={lvl[s]/lvl[base_s]:.4f} gap_vs_ma20={lvl[s]/ma20[s]-1:+.4f} fwd10={x['fwd10']:+.4f} fwd10_end={days[s+10]}")
    end_s=xs[-1]['s']+10
    print(f"EW_PATH_SPAN {tag} {days[base_s]}..{days[end_s]} lvl_norm_end={lvl[end_s]/lvl[base_s]:.4f} cum_ret={lvl[end_s]/lvl[base_s]-1:+.4f} "
          f"min_lvl_norm={lvl[base_s:end_s+1].min()/lvl[base_s]:.4f} min_date={days[base_s+int(np.argmin(lvl[base_s:end_s+1]))]} "
          f"max_lvl_norm={lvl[base_s:end_s+1].max()/lvl[base_s]:.4f} max_date={days[base_s+int(np.argmax(lvl[base_s:end_s+1]))]}")
    print(f"EW_SIGNAL_SPAN {tag} {xs[0]['date']}..{xs[-1]['date']} cum_ret_from_base_to_last_signal={lvl[xs[-1]['s']]/lvl[base_s]-1:+.4f} "
          f"cum_ret_signal_days_only={np.prod([1+mret[x['s']] for x in xs])-1:+.4f}")
    print(f"\n== {tag} BY ISO WEEK ==")
    bywk=defaultdict(list)
    for x in xs:bywk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x)
    wk_rows=[]
    for k in sorted(bywk):
        ys=bywk[k];c=cell(ys);wk_rows.append((k,ys,c))
        ew_week=np.prod([1+mret[x['s']] for x in ys])-1
        fmt(f"WEEK {tag} iso={k[0]}-W{k[1]:02d} {ys[0]['date']}..{ys[-1]['date']} age0={ys[0]['age0']}..{ys[-1]['age0']}",c,
            extra=f"share_of_seg={c['contrib']/ctot['contrib']*100:+.1f}% share_of_deep2026={c['contrib']/c26['contrib']*100:+.1f}% "
                  f"neg_day_share={np.mean([x['fwd10']<0 for x in ys]):.3f} ew_ret_signal_days={ew_week:+.4f} "
                  f"lvl_norm_first={lvl[ys[0]['s']]/lvl[base_s]:.4f} lvl_norm_last={lvl[ys[-1]['s']]/lvl[base_s]:.4f} "
                  f"fwd10_end_range={days[ys[0]['s']+10]}..{days[ys[-1]['s']+10]}")
    wk_n=sum(c['n'] for _,_,c in wk_rows);wk_sum=sum(c['contrib'] for _,_,c in wk_rows)
    print(f"WEEK_SUM {tag} n_weeks={len(wk_rows)} n={wk_n} contrib={wk_sum:+.6f} residual_vs_seg={wk_sum-ctot['contrib']:+.2e}")
    neg=[(k,c) for k,_,c in wk_rows if c['contrib']<0];pos=[(k,c) for k,_,c in wk_rows if c['contrib']>0]
    same=[c for _,_,c in wk_rows if np.sign(c['contrib'])==np.sign(ctot['contrib'])]
    print(f"WEEK_SIGNS {tag} n_neg_weeks={len(neg)}/{len(wk_rows)} n_pos_weeks={len(pos)}/{len(wk_rows)} "
          f"neg_contrib_sum={sum(c['contrib'] for _,c in neg):+.6f} pos_contrib_sum={sum(c['contrib'] for _,c in pos):+.6f} "
          f"max_single_week_share_of_seg_abs={max(abs(c['contrib']) for _,_,c in wk_rows)/abs(ctot['contrib'])*100:.1f}% "
          f"same_sign_weeks={len(same)}/{len(wk_rows)}")
    # top-2 weeks in segment's own sign direction
    srt=sorted([c['contrib'] for _,_,c in wk_rows],reverse=(ctot['contrib']>0))
    print(f"TOP2 {tag} top2_same_sign_share_of_seg={sum(srt[:2])/ctot['contrib']*100:+.1f}% top1_share={srt[0]/ctot['contrib']*100:+.1f}%")
    for k,ys,c in wk_rows:
        rest=[x for x in xs if x not in ys];cr=cell(rest)
        print(f"LEAVE_ONE_WEEK_OUT {tag} drop_iso={k[0]}-W{k[1]:02d} rest_n={cr['n']} rest_mean={cr['mean']:+.4f} rest_contrib={cr['contrib']:+.6f} "
              f"rest_share_of_seg_contrib={cr['contrib']/ctot['contrib']*100:+.1f}%")
    h=len(xs)//2
    for lab,ys in ((f"FIRST{h}",xs[:h]),(f"LAST{len(xs)-h}",xs[h:])):
        c=cell(ys)
        fmt(f"HALF {tag} {lab} {ys[0]['date']}..{ys[-1]['date']}",c,extra=f"share_of_seg={c['contrib']/ctot['contrib']*100:+.1f}% neg_day_share={np.mean([x['fwd10']<0 for x in ys]):.3f}")
    # month split (2052 reconcile)
    bym=defaultdict(list)
    for x in xs:bym[x['month']].append(x)
    for mo in sorted(bym):
        c=cell(bym[mo])
        fmt(f"MONTH {tag} {mo}",c,extra=f"share_of_seg={c['contrib']/ctot['contrib']*100:+.1f}% neg_day_share={np.mean([x['fwd10']<0 for x in bym[mo]]):.3f}")
    worst=min(xs,key=lambda x:x['fwd10']);best=max(xs,key=lambda x:x['fwd10'])
    print(f"DAY_EXTREMES {tag} worst {worst['date']} fwd10={worst['fwd10']:+.4f} best {best['date']} fwd10={best['fwd10']:+.4f} "
          f"n_neg_days={sum(1 for x in xs if x['fwd10']<0)}/{len(xs)} n_pos_days={sum(1 for x in xs if x['fwd10']>0)}/{len(xs)} "
          f"neg_day_share={np.mean([x['fwd10']<0 for x in xs]):.3f}")
    covered=set()
    for x in xs:covered.update(range(x['s']+1,x['s']+11))
    print(f"FWD10_COVERAGE {tag} distinct_calendar_trading_days={len(covered)} {days[min(covered)]}..{days[max(covered)]} "
          f"sum_window_days={10*len(xs)} overlap_factor={10*len(xs)/len(covered):.2f}")
    return wk_rows

wk156=analyse("SPELL156",segs[156])
wk146=analyse("SPELL146",segs[146])
wk152j=analyse("SPELL152_JUNE_REF",jun152)

print("\n== CONTRAST SUMMARY (156 / 146 vs 152-June whole-month type) ==")
for tag,xs,wkr in (("SPELL156",segs[156],wk156),("SPELL146",segs[146],wk146),("SPELL152_JUNE_REF",jun152,wk152j)):
    c=cell(xs)
    print(f"CONTRAST {tag} n={c['n']} n_weeks={len(wkr)} contrib={c['contrib']:+.6f} fwd10_mean={c['mean']:+.4f} "
          f"neg_weeks={sum(1 for _,_,w in wkr if w['contrib']<0)}/{len(wkr)} pos_weeks={sum(1 for _,_,w in wkr if w['contrib']>0)}/{len(wkr)} "
          f"max_week_share_abs={max(abs(w['contrib']) for _,_,w in wkr)/abs(c['contrib'])*100:.1f}% "
          f"neg_days={sum(1 for x in xs if x['fwd10']<0)}/{len(xs)}")

print("\n== CHECKS ==")
c146,c152,c156=cell(segs[146]),cell(segs[152]),cell(segs[156]);cj=cell(jun152)
checks=[("reconcile_headline",len(rows)==1417 and NC==602 and len(vo)==815 and round(D,6)==-0.006855),
 ("reconcile_deep2026",c26['n']==62 and c26['spells']==3 and round(c26['contrib'],6)==-0.001559),
 ("anchor_spell156",c156['n']==16 and round(c156['mean'],4)==-0.0249 and round(c156['contrib'],6)==-0.000827),
 ("anchor_spell146",c146['n']==6 and round(c146['mean'],4)==0.0364 and round(c146['contrib'],6)==0.000301),
 ("anchor_spell152",c152['n']==40 and round(c152['mean'],4)==-0.0094 and round(c152['contrib'],6)==-0.001033),
 ("anchor_spell152_june",cj['n']==18 and round(cj['mean'],4)==-0.0283 and round(cj['contrib'],6)==-0.001032),
 ("three_seg_sum_eq_deep2026",abs(c146['contrib']+c152['contrib']+c156['contrib']-c26['contrib'])<1e-12 and c146['n']+c152['n']+c156['n']==62),
 ("week_partition_156",sum(w['n'] for _,_,w in wk156)==16 and abs(sum(w['contrib'] for _,_,w in wk156)-c156['contrib'])<1e-12),
 ("week_partition_146",sum(w['n'] for _,_,w in wk146)==6 and abs(sum(w['contrib'] for _,_,w in wk146)-c146['contrib'])<1e-12),
 ("week_partition_152june",sum(w['n'] for _,_,w in wk152j)==18 and abs(sum(w['contrib'] for _,_,w in wk152j)-cj['contrib'])<1e-12),
 ("segs_all_deep_closed",all(x['age0']>=11 and not x['open'] for sp in (146,152,156) for x in segs[sp]))]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; overlapping fwd10 windows recount same calendar days; "
      "contrib accounting vs full-sample open mean; week=ISO week of signal date (partial at segment boundary); "
      "fwd10 outcomes realise after signal week; no new threshold, no pass claim; paper only.")
