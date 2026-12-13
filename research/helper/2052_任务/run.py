#!/usr/bin/env python3
"""2052 2026 three long closed-spell deep-segment (age11+ 0-based) decomposition
vs 2024-01 single segment. Descriptive only, no new threshold.
Frozen 2032 gate / 2047 age口径 reused verbatim:
 age0based=age2042-1; age11+ = age0>=11 = 2042 age>=12.
 Gate: lvl=cumprod(1+mret), mret=daily mean Rc over main&traded&~bad(|R|>0.25),
 gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10=prod_{s+1..s+10}(1+mret)-1.
 Sample s 2021-01-04..2026-11-10 (1417d, closed602/open815, as 2047).
 Contrib cell=(n_cell/602)*(mean_cell-mu_open_all); sum closed = diff D.
 2026 deep age11+ contrib -0.001559 (2047) split by spell (segment);
 segment length = full closed-spell length in panel + deep days in sample.
 2024-01 contrast: Jan deep slice, its full spell deep segment, full spell.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,time,datetime as dt
import numpy as np,pandas as pd
from scipy import stats
from collections import defaultdict
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2032 gate / 2047 age0based, no new threshold/scan, descriptive only")
print("AGE_MAP age0based=age2042-1; age11+_0based=age2042>=12 (2047口径)")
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
age=np.ones(T,dtype=int);spell=np.zeros(T,dtype=int)  # age=2042 1-based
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
assert len(rows)==1417 and NC==602 and len(vo)==815 and round(D,6)==-0.006855
print("RECONCILE_2047_headline OK (1417/815/602 diff=-0.006855)")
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
print("\n== 2026 DEEP age11+ TOTAL (2047 reconcile) ==")
fmt("DEEP2026_TOTAL",c26)
assert c26['n']==62 and c26['spells']==3 and round(c26['contrib'],6)==-0.001559 and round(c26['mean'],4)==-0.0090
print("RECONCILE_2047_deep2026 OK (n=62 spells=3 mean=-0.0090 contrib=-0.001559)")
# 2026 year context
c26all=cell([x for x in closed if x['year']==2026])
fmt("CLOSED2026_ALLAGES",c26all,extra=f"deep_share_of_2026closed_contrib={c26['contrib']/c26all['contrib']*100:+.1f}%")

# full spell extent in PANEL (not just sample): indices where spell==sp
def spell_panel(sp):
    idx=np.where(spell==sp)[0]
    return idx[0],idx[-1],len(idx),bool(above[idx[0]])
def spell_sample_rows(sp):
    return [x for x in rows if x['spell']==sp]

print("\n== 2026 DEEP BY SEGMENT (spell, chronological) ==")
byspell=defaultdict(list)
for x in deep26:byspell[x['spell']].append(x)
seg_rows=[]
for sp in sorted(byspell,key=lambda k:byspell[k][0]['s']):
    xs=byspell[sp];c=cell(xs)
    a,b,plen,popen=spell_panel(sp)
    srows=spell_sample_rows(sp);sclosed=[x for x in srows if not x['open']]
    # censored? spell continues past sample end / panel end
    cens_sample = b>rows[-1]['s']; cens_panel = b==T-1
    # calendar months touched by deep days
    months=sorted(set(x['month'] for x in xs))
    print(f"SEG2026 spell={sp} full_spell_panel={days[a]}..{days[b]} full_len_panel={plen} open_spell={popen} "
          f"sample_closed_days={len(sclosed)} censored_past_sample={cens_sample} censored_at_panel_end={cens_panel}")
    fmt(f"SEG2026_DEEP spell={sp} deep={xs[0]['date']}..{xs[-1]['date']} age0={xs[0]['age0']}..{xs[-1]['age0']} months={','.join(months)}",c,
        extra=f"share_of_deep2026_contrib={c['contrib']/c26['contrib']*100:+.1f}% share_of_2026closed_contrib={c['contrib']/c26all['contrib']*100:+.1f}%")
    # whole closed spell in sample (all ages) for length context
    fmt(f"SEG2026_WHOLESPELL_SAMPLE spell={sp}",cell(sclosed))
    # monthly split of deep days (calendar, descriptive)
    for mo in months:
        fmt(f"SEG2026_DEEP_MONTH spell={sp} month={mo}",cell([x for x in xs if x['month']==mo]),
            extra=f"share_of_deep2026_contrib={cell([x for x in xs if x['month']==mo])['contrib']/c26['contrib']*100:+.1f}%")
    # first / last deep day fwd10 (endpoints, descriptive)
    print(f"SEG2026_ENDPOINTS spell={sp} first {xs[0]['date']} fwd10={xs[0]['fwd10']:+.4f} last {xs[-1]['date']} fwd10={xs[-1]['fwd10']:+.4f} "
          f"worst {min(xs,key=lambda x:x['fwd10'])['date']} {min(x['fwd10'] for x in xs):+.4f} best {max(xs,key=lambda x:x['fwd10'])['date']} {max(x['fwd10'] for x in xs):+.4f}")
    seg_rows.append((sp,c))
seg_sum=sum(c['contrib'] for _,c in seg_rows);seg_n=sum(c['n'] for _,c in seg_rows)
print(f"SEG2026_SUM n={seg_n} contrib={seg_sum:+.6f} residual_vs_deep2026={seg_sum-c26['contrib']:+.2e}")
neg=[(sp,c) for sp,c in seg_rows if c['contrib']<0];pos=[(sp,c) for sp,c in seg_rows if c['contrib']>0]
print(f"SEG2026_SIGNS n_neg_segments={len(neg)}/{len(seg_rows)} neg_contrib_sum={sum(c['contrib'] for _,c in neg):+.6f} "
      f"pos_contrib_sum={sum(c['contrib'] for _,c in pos):+.6f} "
      f"max_single_share_of_deep2026={max(abs(c['contrib']) for _,c in seg_rows)/abs(c26['contrib'])*100:.1f}% (abs)")

print("\n== 2024-01 SINGLE-SEGMENT CONTRAST ==")
jan_deep=[x for x in deep if x['month']=="2024-01"]
cj=cell(jan_deep)
fmt("JAN2024_DEEP_SLICE",cj,extra=f"ratio_abs_vs_deep2026_total={abs(cj['contrib'])/abs(c26['contrib']):.3f} share_of_deep2026_magnitude={cj['contrib']/c26['contrib']*100:+.1f}%")
assert cj['n']==8 and round(cj['mean'],4)==-0.1083 and round(cj['contrib'],6)==-0.001522
print("RECONCILE_2047_jan_deep OK (n=8 mean=-0.1083 contrib=-0.001522)")
jan_spells=sorted(set(x['spell'] for x in jan_deep))
print(f"JAN2024_DEEP_SPELLS {jan_spells}")
for sp in jan_spells:
    a,b,plen,popen=spell_panel(sp)
    xs=[x for x in deep if x['spell']==sp];c=cell(xs)
    sclosed=[x for x in spell_sample_rows(sp) if not x['open']]
    jan_closed=[x for x in sclosed if x['month']=="2024-01"]
    print(f"JANSPELL spell={sp} full_spell_panel={days[a]}..{days[b]} full_len_panel={plen} sample_closed_days={len(sclosed)} jan_closed_days={len(jan_closed)}")
    fmt(f"JANSPELL_DEEP_FULL spell={sp} deep={xs[0]['date']}..{xs[-1]['date']} age0={xs[0]['age0']}..{xs[-1]['age0']}",c)
    fmt(f"JANSPELL_WHOLE_SAMPLE spell={sp}",cell(sclosed))
    fmt(f"JANSPELL_JAN_ALLAGES spell={sp}",cell(jan_closed))
    # Feb part of deep (calendar split showing offset)
    for mo in sorted(set(x['month'] for x in xs)):
        fmt(f"JANSPELL_DEEP_MONTH spell={sp} month={mo}",cell([x for x in xs if x['month']==mo]))
    print(f"JANSPELL_ENDPOINTS spell={sp} jan_deep_first {jan_deep[0]['date']} fwd10={jan_deep[0]['fwd10']:+.4f} "
          f"jan_deep_last {jan_deep[-1]['date']} fwd10={jan_deep[-1]['fwd10']:+.4f} "
          f"worst {min(jan_deep,key=lambda x:x['fwd10'])['date']} {min(x['fwd10'] for x in jan_deep):+.4f}")

print("\n== CONTRAST SUMMARY (ratios of printed quantities) ==")
# per-day intensity: contrib per deep day; mean diff
print(f"CONTRAST deep2026 n={c26['n']} mean={c26['mean']:+.4f} contrib={c26['contrib']:+.6f} contrib_per_day={c26['contrib']/c26['n']:+.6f} segments={c26['spells']}")
print(f"CONTRAST jan2024deep n={cj['n']} mean={cj['mean']:+.4f} contrib={cj['contrib']:+.6f} contrib_per_day={cj['contrib']/cj['n']:+.6f} segments={cj['spells']}")
print(f"CONTRAST ratio_n_2026_over_jan={c26['n']/cj['n']:.2f} ratio_abs_mean_jan_over_2026={abs(cj['mean'])/abs(c26['mean']):.2f} "
      f"ratio_abs_contrib_jan_over_2026={abs(cj['contrib'])/abs(c26['contrib']):.3f} "
      f"ratio_abs_contrib_per_day_jan_over_2026={abs(cj['contrib']/cj['n'])/abs(c26['contrib']/c26['n']):.2f}")
for sp,c in seg_rows:
    print(f"CONTRAST_SEG spell={sp} n={c['n']} mean={c['mean']:+.4f} contrib={c['contrib']:+.6f} "
          f"abs_contrib_ratio_vs_jan_deep={abs(c['contrib'])/abs(cj['contrib']):.3f} n_ratio_vs_jan_deep={c['n']/cj['n']:.2f}")

print("\n== CHECKS ==")
checks=[("reconcile_headline",len(rows)==1417 and NC==602 and round(D,6)==-0.006855),
 ("reconcile_deep2026",c26['n']==62 and c26['spells']==3 and round(c26['contrib'],6)==-0.001559),
 ("reconcile_jan_deep",cj['n']==8 and round(cj['contrib'],6)==-0.001522),
 ("seg2026_partition_n",seg_n==62),
 ("seg2026_contrib_exact",abs(seg_sum-c26['contrib'])<1e-12),
 ("jan_single_spell",len(jan_spells)==1),
 ("deep2026_all_closed_age11plus",all((not x['open']) and x['age0']>=11 and x['year']==2026 for x in deep26))]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; overlapping fwd10 windows recount same calendar days; "
      "contrib accounting vs full-sample open mean; segment=closed spell; full_len_panel may exceed sample (censor flags printed); "
      "no new threshold, no pass claim; paper only.")
