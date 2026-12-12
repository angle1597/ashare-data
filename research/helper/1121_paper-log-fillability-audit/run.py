#!/usr/bin/env python3
"""1121 paper-log audit (09:32 signal vs ex-post fillability) + 3-leg drill.
Formal paper starts 2026-12-14 (task statement); audit date 2026-12-12.
Drill (NOT paper log): pre-entry-filter signal pools of frozen 3 legs
(981 engine, 942 ext panel), entry-day classification:
 suspended/no-trade row (not traded: C nonfinite or V<=0; suspension vs
 delisted/no-row indistinguishable, unverified), sealed limit-up (luS),
 buyable (traded & not luS). W4 extra: open-band trigger vs out-of-band.
 Cold pool: gate-open days, maskA[t-1], entry t close. W4 pool: LU[t-1],
 no LU[t-2], main/nonST/price>=3/rp60<=0.5, entry t open. Panic pool:
 nDN[t-1]>=50, top-3 ranked picks at t-1, entry t close (slot occupancy
 ignored, declared; engine skips to next ranked / picks among buyable,
 so signal-level rate is conservative vs slot fill). trials=1, offline,
 paper only, no orders, no symbols/holdings printed."""
import os, csv, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec=importlib.util.spec_from_file_location("eng981",os.path.expanduser("~/workspace/helper981/run.py"))
eng=importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
WS=os.path.expanduser("~/workspace")
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

# ---- 1. log audit (counts only, no symbols/holdings) ----
print("AUDIT1121 audit_date=2026-12-12 formal_paper_start=2026-12-14 (task statement) note=log_has_1_pre_start_forced_signal_day_checked_below_counts_only")
hits=[]
for root,dirs,files in os.walk(WS):
    dirs[:]=[d for d in dirs if d not in ("self_improvement",".hatch-browser",".git","__pycache__","node_modules")]
    if root.count(os.sep)-WS.count(os.sep)>3: dirs[:]=[]
    for fn in files:
        if "daily-pick-log" in fn or "daily_pick_log" in fn: hits.append(os.path.join(root,fn))
print(f"LOG1121 daily_pick_log_files={len(hits)}")
pt=f"{WS}/ashare-data/research/paper_tracking.md"
if os.path.exists(pt):
    rows=[l for l in open(pt,encoding='utf-8',errors='ignore') if l.startswith("| 20")]
    print(f"LOG1121 paper_tracking_md_exists=1 dated_rows={len(rows)} empty_or_observe_rows={sum('空仓' in r or '| 无 |' in r for r in rows)} filled_signal_rows={len(rows)-sum('空仓' in r or '| 无 |' in r for r in rows)}")
else: print("LOG1121 paper_tracking_md_exists=0")
rc=f"{WS}/helper947/paper_log_recon_20261201_1211.csv"
if os.path.exists(rc):
    with open(rc,encoding='utf-8') as f: rr=list(csv.DictReader(f))
    from collections import Counter
    print(f"LOG1121 recon947_rows={len(rr)} row_types={dict(Counter(r['row_type'] for r in rr))} signal_rows={sum(r['row_type']=='SIGNAL' for r in rr)} notes_marked_nonformal={sum('非正式' in r.get('notes','') for r in rr)} assumed_exec_rows={sum('假设成交' in r.get('exec_status','') for r in rr)} exec_unverified_rows={sum('未核实' in r.get('exec_status','') for r in rr)}")
w4log=f"{WS}/helper763/paper_log.csv"
if os.path.exists(w4log):
    with open(w4log,encoding='utf-8') as f: rr=list(csv.DictReader(f))
    from collections import Counter
    print(f"LOG1121 w4sim763_rows={len(rr)} status={dict(Counter(r['status'] for r in rr))} actual_buy_unverified={sum(r.get('actual_buy_price')=='未核实' for r in rr)} date_range={min(r['signal_date'] for r in rr)}..{max(r['signal_date'] for r in rr)}")
dp=[f for f in os.listdir(WS) if f.startswith("daily-pick-2026-")]
print(f"LOG1121 daily_pick_md_files={len(dp)} (pick memos, not fill log; no ex-post fill outcome field audited)")

# ---- 2. panel + drill ----
ext=f"{WS}/helper942"
p=eng.Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
for f in p.files: print(f"MANIFEST1121 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]
def classify(t,i):
    if not p.traded[t,i]: return "suspended_or_norow"
    if p.luS[t,i]: return "sealed_lu"
    return "buyable"
def report_leg(name,items,extra=None):
    # items: list of (entry_t, i, cls)
    from collections import Counter
    c=Counter(x[2] for x in items); n=len(items)
    hard=c["suspended_or_norow"]+c["sealed_lu"]
    days=sorted(set(x[0] for x in items))
    print(f"DRILL1121 {name} pool_n={n} entry_days={len(days)} suspended_or_norow={c['suspended_or_norow']} sealed_lu={c['sealed_lu']} buyable={c['buyable']} hard_unbuyable={hard} hard_rate={hard/n:.4f} susp_rate={c['suspended_or_norow']/n:.4f} sealed_rate={c['sealed_lu']/n:.4f} buyable_rate={c['buyable']/n:.4f}")
    for seg,lo,hi in (("2021-23",2021,2023),("2024-26",2024,2026)):
        s=[x for x in items if lo<=int(p.days[x[0]][:4])<=hi]; cc=Counter(x[2] for x in s); h=cc["suspended_or_norow"]+cc["sealed_lu"]
        print(f"DRILLSEG1121 {name} {seg} n={len(s)} hard={h} hard_rate={h/len(s):.4f} susp={cc['suspended_or_norow']} sealed={cc['sealed_lu']}")
    yr={}
    for y in range(2021,2027):
        s=[x for x in items if int(p.days[x[0]][:4])==y]; cc=Counter(x[2] for x in s); h=cc["suspended_or_norow"]+cc["sealed_lu"]
        yr[y]=f"{h}/{len(s)}={h/len(s):.4f}" if s else "0/0"
    print(f"DRILLYR1121 {name} "+" ".join(f"{y}:{yr[y]}" for y in yr))
    if extra: print(extra)
    return c

# formal 09:32 log: parse locally, print COUNTS ONLY (no symbol/email/holding)
import re as _re
_lf=f"{WS}/goals/goal-4/hidden_files/daily-pick-log.md"
if os.path.exists(_lf):
    _txt=open(_lf,encoding='utf-8',errors='ignore').read()
    _secs=_re.split(r"^## ",_txt,flags=_re.M)[1:]
    _sig=0; _checked=0; _buy=0; _hard=0; _inband=0; _bandknown=0; _outcome=0
    for _sec in _secs:
        _m=_re.match(r"(20\d\d-\d\d-\d\d)",_sec)
        if not _m: continue
        _syms=_re.findall(r"\b(?:sh|sz)\d{6}\b",_sec)
        # forced-pick line only (first symbol in section, declared)
        if "强制票" in _sec and _syms:
            _sig+=1; _dt=_m.group(1); _sym=_syms[0]
            if _dt in p.di and _sym in p.syms:
                _t=p.di[_dt]; _i=p.syms.index(_sym); _checked+=1
                _cl=classify(_t,_i)
                if _cl=="buyable": _buy+=1
                else: _hard+=1
                _bm=_re.search(r"买入价带\s*([0-9.]+)[–-]([0-9.]+)",_sec)
                if _bm and np.isfinite(p.O[_t,_i]):
                    _bandknown+=1; _inband+=int(float(_bm.group(1))<=p.O[_t,_i]<=float(_bm.group(2)))
            if _re.search(r"实际成交|成交价|已买入|买入成交",_sec): _outcome+=1
    print(f"FORMAL1121 log_exists=1 sections={len(_secs)} forced_signal_days={_sig} panel_checked={_checked} buyable_close_proxy={_buy} hard_unbuyable={_hard} open_in_stated_band={_inband}/{_bandknown} fill_outcome_recorded={_outcome} formal_sample={_sig} buy_unfillable_rate={'%.4f'%(_hard/_checked) if _checked else 'unverified'} (n=1, pre-2026-12-14 start, forced pick; rate not estimable)")
else:
    print("FORMAL1121 log_exists=0 formal_sample=0 buy_unfillable_rate=unverified_sample0")

# cold
cold=[]
for t in range(a,b+1):
    if t==a or not p.above[t-1]: continue
    for i in np.where(p.maskA[t-1])[0]: cold.append((t,int(i),classify(t,int(i))))
cdays={}
for t,i,cl in cold: cdays.setdefault(t,[]).append(cl)
report_leg("cold",cold,f"DRILLDAY1121 cold entry_days={len(cdays)} days_zero_buyable={sum(all(x!='buyable' for x in v) for v in cdays.values())} pool_per_day_med={np.median([len(v) for v in cdays.values()]):.1f}")
# W4 pre-band pool
w4=[]; w4band=0; w4out=0
for en in range(max(a,2),b+1):
    cnd=np.where(p.LU[en-1]&~p.LU[en-2]&p.main&p.valid[en-1]&~p.ISST[en-1]&(p.Cf[en-1]>=3)&np.isfinite(p.rp60[en-1])&(p.rp60[en-1]<=0.5))[0]
    for i in cnd:
        i=int(i)
        # W4 buys at OPEN: close-sealed does not block open fill; hard =
        # no trade/open, or open at limit-up (queue fill unverified)
        if not p.traded[en,i] or not np.isfinite(p.O[en,i]) or p.O[en,i]<=0: cl="suspended_or_norow"
        elif p.O[en,i]/p.Cf[en-1,i]>=1.095: cl="sealed_lu"
        else: cl="buyable"
        w4.append((en,i,cl))
        if cl=="buyable":
            op=p.O[en,i]/p.Cf[en-1,i]
            if 0.96<=op<=0.97: w4band+=1
            else: w4out+=1
wdays={}
for t,i,cl in w4: wdays.setdefault(t,[]).append((i,cl))
# days with >=1 in-band
band_days=0
for en in wdays:
    ok=False
    for i,cl in wdays[en]:
        if cl=="buyable" and np.isfinite(p.O[en,i]) and 0.96<=p.O[en,i]/p.Cf[en-1,i]<=0.97: ok=True
    band_days+=ok
report_leg("w4",w4,f"DRILLBAND1121 w4 buyable_in_band={w4band} buyable_out_of_band={w4out} trigger_rate_of_pool={w4band/len(w4):.4f} entry_days={len(wdays)} days_with_inband={band_days} days_no_inband={len(wdays)-band_days}")
# panic top3
pan=[]; events=0; ev_all_hard=0; ev_any_buy=0
for t in range(a,b+1):
    if t-1<a or p.nDN[t-1]<50: continue
    events+=1; picks=eng.panic_picks(p,t-1)[:3]; cls=[]
    for i in picks:
        cl=classify(t,i); pan.append((t,i,cl)); cls.append(cl)
    if cls and all(x!="buyable" for x in cls): ev_all_hard+=1
    if any(x=="buyable" for x in cls): ev_any_buy+=1
report_leg("panic_top3",pan,f"DRILLDAY1121 panic events={events} events_any_buyable_top3={ev_any_buy} events_all_hard_top3={ev_all_hard}")
allitems=cold+w4+pan
from collections import Counter
c=Counter(x[2] for x in allitems); hard=c["suspended_or_norow"]+c["sealed_lu"]
print(f"DRILL1121 pooled pool_n={len(allitems)} suspended_or_norow={c['suspended_or_norow']} sealed_lu={c['sealed_lu']} buyable={c['buyable']} hard_unbuyable={hard} hard_rate={hard/len(allitems):.4f} (pooled dominated by cold pool size; per-leg rates are the readout)")

# ---- 3. P2 curves (frozen legs, combo net) ----
by=eng.w4_events(p,a,b)
print(f"WINDOW1121 {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals_inband={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])])
ew_w=eng.weekly_log(ew,dates)
print(f"EW1121 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
ret_yrs=np.array([int(x[:4]) for x in dates[1:]])
def summ(name,eqs):
    eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
    tm,t10,t90=eng.stats(eqs[:,-1]); dm,_,_=eng.stats([eng.mdd(e) for e in eqs])
    seg={nm:float(np.median([np.prod(1+rets[k,m]) for k in range(len(eqs))])) for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024))}
    yrs={y:float(np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))])) for y in range(2021,2027)}
    ts,te=[],[]
    for k in range(len(eqs)):
        lw=eng.weekly_log(eqs[k],dates); ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
        te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1
    roll={f"{y}-{y+1}":float(np.prod(1+r[(ret_yrs>=y)&(ret_yrs<=y+1)])) for y in range(2021,2025)}
    print(f"P2_1121 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          +" ".join(f"yr{y}={yrs[y]:.4f}" for y in yrs)+f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} nweeks={len(ew_w)} "
          +" ".join(f"roll{k}={v:.4f}" for k,v in roll.items()))
    return tm
for cost in eng.COSTS:
    legs={}
    for leg in ("cold","w4","panic"):
        seeds=range(30) if leg in ("cold","w4") else [0]; eqs=[]; ntr=[]
        for sd in seeds:
            if leg=="cold": eq,tr=eng.run_cold(p,a,b,cost,sd)
            elif leg=="w4": eq,tr=eng.run_w4(p,a,b,cost,sd,by)
            else: eq,tr,_=eng.run_panic(p,a,b,cost,sd)
            eqs.append(eq); ntr.append(len(tr))
        legs[leg]=np.array(eqs)
        print(f"TRADES1121 cost={cost:.4f} {leg} nseeds={len(seeds)} trades_seed0={ntr[0]} trades_med={np.median(ntr):.1f}")
        summ(f"cost{cost:.4f}_{leg}",legs[leg])
    combos=[]
    for sd in range(30):
        lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        combos.append(eng.combine(lr,dates,"eq",cost)[0])
    summ(f"cost{cost:.4f}_combo_eq_net",combos)
print("TRIALS1121 trials=1 descriptive audit+drill, 0 new parameters; drill is NOT paper log; formal sample 0 so paper buy-unfillable rate unverified")
print("NOTE1121 suspension vs delisted/no-row indistinguishable in panel (unverified); sealed-LU=luS proxy (R>=9.5% & close at high), intraday queue fill unverified; 2026-12-09..11 isST placeholder False unverified (942); engine entry filters already exclude sealed/suspended so filled-trade rate=0 by construction, hence pre-filter pools; slot occupancy/held-name exclusion ignored in drill (declared)")
print("DONE1121")
