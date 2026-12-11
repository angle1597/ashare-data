#!/usr/bin/env python3
"""409: PIT isST label audit. Sample frozen: all isST transitions with
effective date >=2021-01-01, sorted by (date,sym), split on(戴帽)/off(摘帽),
10 each at linspace indices round(linspace(0,n-1,10)) -> 20 events.
Internal checks per event + full-population transition stats:
 prev trading day suspended? transition-day traded? return vs last traded
 close (limit-cap consistency: on->|r|<=~5.5% unless long suspension,
 off->|r|<=~10.5% unless relisting), spell length, flicker (next transition
 gap), meta.csv current-name consistency.
External announcement verification for 6/20 sampled events was done by web
search 2026-12-12 (URLs in report.md, hardcoded below as EXT dict with the
announcement effective date); other 14 = 未核实 externally, internal only.
No parameter search; trials=1 audit design. Paper only."""
import os, hashlib, csv, collections
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/data/meta.csv"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
IS=bs["isST"].astype(bool); T,N=C.shape
meta={r['code'].replace('.',''):r for r in csv.DictReader(open(f"{W}/data/meta.csv"))}
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} everST={int(IS.any(0).sum())} alwaysST={int(IS.all(0).sum())} ST_stockdays={int(IS.sum())} ST_share={IS.mean():.4f}")
# transitions
trans=[]
for j,s in enumerate(syms):
    ch=np.where(IS[1:,j]!=IS[:-1,j])[0]+1
    for t in ch: trans.append((days[t],s,'on' if IS[t,j] else 'off',int(t),j))
trans.sort()
print(f"TRANSITIONS total={len(trans)} on={sum(1 for x in trans if x[2]=='on')} off={sum(1 for x in trans if x[2]=='off')}")
print("BY_YEAR "+str(sorted(collections.Counter((x[0][:4],x[2]) for x in trans).items())))
print("BY_MONTH "+str(sorted(collections.Counter((x[0][5:7],x[2]) for x in trans).items())))
per=collections.Counter(x[1] for x in trans)
print(f"TRANS_PER_STOCK dist={sorted(collections.Counter(per.values()).items())} stocks_with_trans={len(per)}")
# spells
spells=[]
for j,s in enumerate(syms):
    col=IS[:,j]; st=None
    for t in range(T+1):
        v=col[t] if t<T else False
        if v and st is None: st=t
        if not v and st is not None: spells.append((t-st,s,days[st],days[t-1])); st=None
lens=np.array([x[0] for x in spells])
print(f"ST_SPELLS n={len(spells)} len_med={np.median(lens):.0f} p10={np.percentile(lens,10):.0f} p90={np.percentile(lens,90):.0f} le5={int((lens<=5).sum())} le20={int((lens<=20).sum())} censored_start={sum(1 for x in spells if x[2]==days[0])} censored_end={sum(1 for x in spells if x[3]==days[-1])}")
print("SHORTEST_SPELLS "+str(sorted(spells)[:8]))
# population internal checks on all transitions >=2021
def last_traded_close(t,j):
    k=t-1
    while k>=0 and not traded[k,j]: k-=1
    return k
rows=[]
for dt,s,typ,t,j in trans:
    if dt<"2021-01-01": continue
    k=last_traded_close(t,j); gap=t-1-k  # suspended trading days immediately before
    r=C[t,j]/C[k,j]-1 if k>=0 and traded[t,j] else np.nan
    rows.append(dict(dt=dt,s=s,typ=typ,t=t,j=j,gap=gap,r=r,traded_t=bool(traded[t,j])))
for typ in ("on","off"):
    g=[x for x in rows if x['typ']==typ]
    cap=0.055 if typ=="on" else 0.105
    print(f"POP {typ} n={len(g)} traded_on_effday={sum(x['traded_t'] for x in g)} prevday_suspended(gap>=1)={sum(x['gap']>=1 for x in g)} gap_med={np.median([x['gap'] for x in g]):.0f} gap_p90={np.percentile([x['gap'] for x in g],90):.0f} gap_max={max(x['gap'] for x in g)} "
          f"ret_med={np.nanmedian([x['r'] for x in g]):+.4f} ret_p10={np.nanpercentile([x['r'] for x in g],10):+.4f} ret_p90={np.nanpercentile([x['r'] for x in g],90):+.4f} "
          f"|r|>{cap}={sum(1 for x in g if np.isfinite(x['r']) and abs(x['r'])>cap)} |r|>{cap}_and_gap<=1={sum(1 for x in g if np.isfinite(x['r']) and abs(x['r'])>cap and x['gap']<=1)}")
    big=sorted([x for x in g if np.isfinite(x['r']) and abs(x['r'])>cap and x['gap']<=1],key=lambda x:-abs(x['r']))[:8]
    for x in big: print(f"  CAP_BREACH {typ} {x['dt']} {x['s']} r={x['r']:+.4f} gap={x['gap']} meta={meta.get(x['s'],{}).get('name','NA')}")
for typ in ("on","off"):
    g=[x for x in rows if x['typ']==typ]
    print(f"POP2 {typ} gap_bucket 1={sum(x['gap']==1 for x in g)} 2-5={sum(2<=x['gap']<=5 for x in g)} 6-20={sum(6<=x['gap']<=20 for x in g)} >20={sum(x['gap']>20 for x in g)} "
          f"meta_status0={sum(meta.get(x['s'],{}).get('status')=='0' for x in g)} not_traded_eff={sum(not x['traded_t'] for x in g)}")
    cap=0.055 if typ=="on" else 0.105
    print(f"POP2 {typ} cap_breach_by_year={sorted(collections.Counter(x['dt'][:4] for x in g if np.isfinite(x['r']) and abs(x['r'])>cap).items())}")
# flicker: gap to next transition same stock
nxt={}
by={}
for x in trans: by.setdefault(x[1],[]).append(x)
gaps=[]
for s,lst in by.items():
    for a,b in zip(lst,lst[1:]): gaps.append((b[3]-a[3],s,a[0],a[2],b[0],b[2]))
print(f"FLICKER next_trans_gap_td min={min(gaps)[0]} le20={sum(1 for g in gaps if g[0]<=20)} le60={sum(1 for g in gaps if g[0]<=60)} of {len(gaps)}; shortest={sorted(gaps)[:5]}")
# meta consistency at panel end
mm=[]
for j,s in enumerate(syms):
    m=meta.get(s)
    if m and ('ST' in m['name'])!=bool(IS[-1,j]): mm.append((s,m['name'],bool(IS[-1,j]),m['status'],m['outDate']))
print(f"META_END nameST_vs_isST mismatch={len(mm)} by_status={dict(collections.Counter(x[3] for x in mm))} meta_missing={sum(1 for s in syms if s not in meta)}")
print(f"META_END status1_mismatches={[x for x in mm if x[3]=='1']}")
# delisted: isST on last traded day vs after
dl=[]
for j,s in enumerate(syms):
    m=meta.get(s)
    if m and m['status']=='0':
        lt=np.where(traded[:,j])[0]
        if len(lt): dl.append((s,bool(IS[lt[-1],j]),bool(IS[-1,j]),days[lt[-1]]))
print(f"DELISTED meta_status0_in_panel={len(dl)} isST_last_traded={sum(x[1] for x in dl)} isST_panel_end={sum(x[2] for x in dl)}")
# ---- sample 20 ----
EXT={ # external announcement effective dates verified 2026-12-12 (report.md URLs)
 ('2021-02-19','sh600221'):"announce 2021-02-10 court restructuring; suspended 2021-02-18, ST resumption 2021-02-19 (label=first traded ST day)",
 ('2021-05-06','sz000525'):"announcement: other-risk-warning from 2021-05-06 open, exact match",
 ('2024-05-06','sh603023'):"announcement: delisting-risk-warning from 2024-05-06, exact match",
 ('2021-05-12','sz000408'):"announcement: suspended 2021-05-11, revocation from 2021-05-12 open, exact match",
 ('2021-08-10','sz000792'):"announcement: relisting+revocation 2021-08-10, no price limit that day, exact match",
 ('2024-07-30','sh603117'):"announcement: suspended 2024-07-29, revocation 2024-07-30, exact match",
}
sample=[]
for typ in ("on","off"):
    lst=[x for x in trans if x[2]==typ and x[0]>="2021-01-01"]
    idx=np.linspace(0,len(lst)-1,10).round().astype(int)
    print(f"SAMPLE_POOL {typ} n={len(lst)} idx={list(idx)}")
    sample += [lst[i] for i in idx]
for dt,s,typ,t,j in sample:
    k=last_traded_close(t,j); gap=t-1-k
    r=C[t,j]/C[k,j]-1 if k>=0 and traded[t,j] else np.nan
    # spell / time to next transition
    lst=by[s]; pos=[x[0] for x in lst].index(dt) if dt in [x[0] for x in lst] else -1
    nxt_s=lst[pos+1][0] if 0<=pos<len(lst)-1 else "none_in_panel"
    prev_s=lst[pos-1][0] if pos>0 else "none_in_panel"
    m=meta.get(s,{})
    print(f"SAMPLE {typ} eff={dt} sym={s} meta_name={m.get('name','NA')} status={m.get('status','NA')} prev_trans={prev_s} next_trans={nxt_s} "
          f"susp_days_before={gap} last_traded={days[k] if k>=0 else 'before_panel'} close_last={(f'{C[k,j]:.3f}' if k>=0 else 'NA')} close_eff={C[t,j]:.3f} ret_eff={r:+.4f} traded_eff={bool(traded[t,j])} "
          f"isST_prev={bool(IS[t-1,j])} isST_eff={bool(IS[t,j])} ext={EXT.get((dt,s),'未核实')}")
print(f"EXT_VERIFIED {len(EXT)}/20 exact_or_resumption_match={len(EXT)} (600221 label starts first traded day after 1d suspension, announcement 9d earlier during holiday+suspension)")
print("TRIALS 1 audit design (20 sampled events + full-population transition census), no parameter search, no strategy backtest")
print("NOTE isST is a traded-day label: on suspended days before resumption label may still show old state (600221); PIT use at t-1 for entry t is unaffected if entry requires traded t. *ST vs ST not distinguished (binary). 14/20 external dates 未核实.")
