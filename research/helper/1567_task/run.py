#!/usr/bin/env python3
"""HELPER_TODO 1567: W4 caliber-conflict sensitivity.
Compare-only, NO adjudication/retirement/rule change. Trials: 0 new params.
Three calibers, same frozen W4 engine as 1552/1557/1562 (local 3y panel):
 A) 1362 event layer: all in-band events, same-day all count, f=0 included,
    net=gross-0.5% unweighted, first batch reaching >=50 by entry day taken
    whole, gray zone extends once to 100, forward count from 2026-12-14,
    weekly t = ISO-week event-net means, one-sample t (ddof=1).
 B) 1557 execution layer: single random pick/day (30 seeds historical
    replay), occupied days skipped, only filled shares>0 count (S06),
    rolling-50 net mean, single-direction latch.
 C) f=0 denominator variants cross-cutting A/B:
    C1 engine-historical exec incl f=0 (83/seed), C2 exec excl f=0 (82/seed,
    =1557 S06), C3 event incl f=0 (137, =1362), C4 event excl f=0 (135).
    capnet=f*net shown as对照 only (f=0 contributes 0 but occupies denominator).
Historical readings are sensitivity only: 92/1362 forward batch from
2026-12-14 has 0 events in this panel; applying lines to history does not
adjudicate which text governs.
Frozen W4: signal day en-1 limit-up (valid & R>=9.5%), en-2 not limit-up,
main board, PIT isST==0, close>=3, rp60<=0.5; entry en open if
open/prevclose in [0.96,0.97], 10000-yuan lot fraction f, sell en+1 close
deferred if suspended/limit-down-ish (R<=-9.5%), cost 0.5% main, line 0.005,
maintain line 0.01 + weekly t>2.
"""
import datetime, os
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","amount","isST"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V,AMT = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("amount")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)} "
      f"amount_missing={int(df.amount.isna().sum())} isST_missing={int(df.isST.isna().sum())}")

main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60,1e-12)
S, E, COST, LINE, MAINT = 61, T-1, 0.005, 0.005, 0.01
print(f"SPEC entry_window {days[S]}..{days[E]} open_band=[0.96,0.97] rp60<=0.5 price>=3 "
      f"limitup_R>=0.095 prev2_not_limitup hold=1d cost={COST} line={LINE} maintain={MAINT}+weekly_t>2")
print(f"UNIVERSE symbols_with_rows={N} main_board={int(main.sum())} "
      f"(1557 report: 3282 with rows, universe 3446 incl delisted - not re-derived here)")

pre_n = 0; by = {}
for en in range(max(S,2), E):
    cnd = np.where(LU[en-1] & ~LU[en-2] & main & valid[en-1] & (ISST[en-1]==0)
                   & (Cf[en-1]>=3) & np.isfinite(rp60[en-1]) & (rp60[en-1]<=0.5))[0]
    pre_n += len(cnd); lst = []
    for i in cnd:
        op = O[en,i]/Cf[en-1,i] if np.isfinite(O[en,i]) and O[en,i]>0 else np.nan
        if not np.isfinite(op) or not (0.96 <= op <= 0.97): continue
        x = en+1
        while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x += 1
        if x >= T: continue
        px = O[en,i]; sh = int(10000//(px*100))*100; f = sh*px/10000 if sh>0 else 0.0
        r = Cf[min(x,E),i]/px - 1
        lst.append(dict(en=en, i=int(i), sym=syms[i], date=days[en], sig_date=days[en-1],
                        year=int(days[en][:4]), op=float(op), px=float(px), f=float(f),
                        shares=int(sh), x=int(min(x,E)), exit_date=days[min(x,E)],
                        hold=int(min(x,E)-en), r=float(r), net=float(r-COST),
                        capnet=float(f*(r-COST))))
    if lst: by[en] = lst
sig = [s for en in sorted(by) for s in by[en]]
print(f"FUNNEL pre_open_candidates={pre_n} -> in_band_signals={len(sig)} "
      f"signal_days={len(by)} zero_lot_f0={sum(1 for s in sig if s['f']==0)} "
      f"hold_gt1={sum(1 for s in sig if s['hold']>1)}")
for y in sorted({s['year'] for s in sig}):
    ys = [s for s in sig if s['year']==y]
    print(f"  YEAR {y}: signals={len(ys)} signal_days={len({s['date'] for s in ys})} "
          f"net_mean={np.mean([s['net'] for s in ys]):.5f} gross_mean={np.mean([s['r'] for s in ys]):.5f} "
          f"f0={sum(1 for s in ys if s['f']==0)}")
print("F0_SIGNALS (event layer, chronological index 1-based):")
for idx, s in enumerate(sig, 1):
    if s['f'] == 0:
        print(f"  f0 event#{idx} entry={s['date']} sym={s['sym']} px={s['px']:.2f} "
              f"gross={s['r']:.5f} net={s['net']:.5f} capnet={s['capnet']:.5f} hold={s['hold']}")

def run_w4(cost=COST, nsim=30):
    curves = np.zeros((nsim, E-S+1)); all_trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = 1.0; cur = None; free_after = -1; tr = []
        for t in range(S, E+1):
            if cur and t >= cur["x"]:
                cap *= (1 + cur["f"]*(cur["r"]-cost)); free_after = cur["x"]; tr.append(cur); cur = None
            if cur is None and t > free_after and t in by and t < E:
                cur = dict(by[t][int(rng.choice(len(by[t])))])
            curves[k, t-S] = cap*(1+cur["f"]*(Cf[t,cur["i"]]/cur["px"]-1)) if cur else cap
        if cur:
            curves[k,-1] = cap*(1+cur["f"]*(cur["r"]-cost)); tr.append(cur)
        all_trades.append(tr)
    return curves, all_trades

curves, seed_trades = run_w4()
i25 = max(i for i,d in enumerate(days) if d <= "2025-12-31") - S
fin = float(np.median(curves[:,-1])); seg26 = float(np.median(curves[:,-1]/curves[:,i25]))
print(f"VALIDATION fin_med={fin:.4f} seg2026_med={seg26:.4f} trades/seed={len(seed_trades[0])} "
      f"(1557/1552/1562 target 1.2270/0.8369/83)")
print(f"  exec trades/seed all30={[len(t) for t in seed_trades]}")
print(f"  exec f0 per seed: min={min(sum(1 for t in tr if t['f']==0) for tr in seed_trades)} "
      f"max={max(sum(1 for t in tr if t['f']==0) for tr in seed_trades)}")
f0pos = [[j+1 for j,t in enumerate(tr) if t['f']==0] for tr in seed_trades]
print(f"  exec f0 trade# per seed: {f0pos}")

# ---- P2 portfolio stats (exec engine, f-weighted capital; f=0 occupies slot, capnet=0) ----
print("\n== P2 PORTFOLIO (exec 30 seeds, capital f-weighted) ==")
for cost in (0.0025, 0.005, 0.01):
    cv, _ = run_w4(cost=cost)
    print(f"  cost={cost:.4f} fin_med={np.median(cv[:,-1]):.4f} "
          f"p10={np.percentile(cv[:,-1],10):.4f} p90={np.percentile(cv[:,-1],90):.4f}")
dd = []
for k in range(30):
    peak = np.maximum.accumulate(curves[k]); dd.append(float(np.min(curves[k]/peak-1)))
print(f"  cost=0.0050 maxdd_med={np.median(dd):.4f} p10={np.percentile(dd,10):.4f} p90={np.percentile(dd,90):.4f}")
seg_pre = float(np.median(curves[:,i25]/curves[:,0]))
print(f"  seg {days[S]}..2025-12-31 med_ratio={seg_pre:.4f} (1562 cites 1.5156 from 1557; "
      f"ratio-to-start here may differ in base) seg2026_med={seg26:.4f}")
for y in (2024, 2025, 2026):
    idx = [i for i,d in enumerate(days[S:E+1]) if int(d[:4])==y]
    ratios = curves[:,idx[-1]]/(curves[:,idx[0]-1] if idx[0]>0 else 1.0)
    print(f"  year {y}: terminal_ratio_med={np.median(ratios):.4f} window={days[S+idx[0]]}..{days[S+idx[-1]]}")

def weekly_t(items, key="net"):
    """1362 definition: ISO year-week groups, week value=mean net, one-sample t ddof=1."""
    wk = {}
    for s in items:
        iso = datetime.date.fromisoformat(s['date']).isocalendar()
        wk.setdefault((iso[0], iso[1]), []).append(s[key])
    vals = np.array([np.mean(v) for v in wk.values()])
    if len(vals) < 2 or np.std(vals, ddof=1) == 0:
        return len(vals), float('nan'), float(np.mean(vals)) if len(vals) else float('nan')
    t = float(np.mean(vals)/(np.std(vals, ddof=1)/np.sqrt(len(vals))))
    return len(vals), t, float(np.mean(vals))

def classify(mean, wt):
    if mean < LINE: return "below_retire_line(<0.005)"
    if mean >= MAINT and wt == wt and wt > 2: return "maintain(>=0.01 & weekly_t>2)"
    return "gray(extend_to_100_per_1362; undefined_per_92; binary_per_1557)"

def readings_event(items, label, key="net"):
    v = np.array([s[key] for s in items]); n = len(v)
    cum = np.cumsum(v)/np.arange(1,n+1)
    roll = np.array([v[j:j+50].mean() for j in range(n-49)]) if n>=50 else np.array([])
    # 1362 whole-batch: first entry day where cumulative count >=50 (and >=100)
    def batch(thr):
        c = 0
        for d in sorted({s['date'] for s in items}):
            c += sum(1 for s in items if s['date']==d)
            if c >= thr:
                sub = [s for s in items if s['date']<=d]
                return c, d, float(np.mean([s[key] for s in sub]))
        return None
    b50, b100 = batch(50), batch(100)
    nw, wt, wm = weekly_t(items, key)
    nw50, wt50, _ = weekly_t(items[-50:], key) if n>=50 else (0,float('nan'),float('nan'))
    print(f"  {label} {key}: n={n} cum@50={cum[49]:.5f} batch50(n={b50[0]},day={b50[1]},mean={b50[2]:.5f}) "
          f"batch100(n={b100[0]},day={b100[1]},mean={b100[2]:.5f}) cum@end={cum[-1]:.5f} "
          f"roll50@end={roll[-1]:.5f} dist_roll={roll[-1]-LINE:.5f} dist_cum={cum[-1]-LINE:.5f} "
          f"roll_windows_below={int((roll<LINE).sum())}/{len(roll)}={np.mean(roll<LINE):.4f} "
          f"last50_window={items[-50]['date']}..{items[-1]['date']}")
    print(f"  {label} {key} weekly_t(1362def) all: weeks={nw} t={wt:.4f} weekmean={wm:.5f}; "
          f"last50: weeks={nw50} t={wt50:.4f}")
    print(f"  {label} {key} classify cum@end={classify(cum[-1],wt)} batch50={classify(b50[2],wt)} "
          f"roll50@end={classify(roll[-1],wt50)}")
    v26 = [s for s in items if s['year']==2026]
    print(f"  {label} {key} 2026only: n={len(v26)} mean={np.mean([s[key] for s in v26]):.5f}")
    return dict(n=n, cum50=float(cum[49]), batch50=b50, batch100=b100, cum_end=float(cum[-1]),
                roll50=float(roll[-1]), wt=wt, wt50=wt50)

def readings_exec(trades_list, label, key="net"):
    cum50,cum_end,roll_end,first_roll,first_cum,ns,wt_all,wt_roll = [],[],[],[],[],[],[],[]
    for tr in trades_list:
        v = np.array([t[key] for t in tr]); n=len(v); ns.append(n)
        cum = np.cumsum(v)/np.arange(1,n+1)
        roll = np.array([v[j:j+50].mean() for j in range(n-49)])
        cum50.append(cum[49]); cum_end.append(cum[-1]); roll_end.append(roll[-1])
        fr=[j+50 for j in range(len(roll)) if roll[j]<LINE]
        fc=[j+1 for j in range(49,n) if cum[j]<LINE]
        first_roll.append(fr[0] if fr else None); first_cum.append(fc[0] if fc else None)
        wt_all.append(weekly_t(tr,key)[1]); wt_roll.append(weekly_t(tr[-50:],key)[1])
    out={}
    print(f"  {label} {key}: n/seed={sorted(set(ns))}")
    for lab, arr in [("cum@50",cum50),("cum@end",cum_end),("roll50@end",roll_end)]:
        a=np.array(arr); out[lab]=float(np.median(a))
        print(f"  {label} {key} {lab}: med={np.median(a):.5f} p10={np.percentile(a,10):.5f} "
              f"p90={np.percentile(a,90):.5f} share<line={np.mean(a<LINE):.3f} "
              f"({int((a<LINE).sum())}/30) dist_med={np.median(a)-LINE:.5f}")
    for lab, fc in [("first_roll50_cross",first_roll),("first_cum_cross",first_cum)]:
        got=[c for c in fc if c]
        print(f"  {label} {key} {lab}: seeds={len(got)}/30 med_trade#={np.median(got) if got else None} "
              f"range={(min(got),max(got)) if got else None}")
    print(f"  {label} {key} weekly_t(1362def applied to exec, sensitivity only) "
          f"all_med={np.median(wt_all):.4f} last50_med={np.median(wt_roll):.4f} "
          f"(1557 does not define exec weekly t: unverified as trigger)")
    n26=[sum(1 for t in tr if t['year']==2026) for tr in trades_list]
    m26=[np.mean([t[key] for t in tr if t['year']==2026]) for tr in trades_list]
    print(f"  {label} {key} 2026only: n/seed_med={np.median(n26):.0f} mean_med={np.median(m26):.5f} "
          f"share<line={np.mean(np.array(m26)<LINE):.3f}")
    return out

print("\n== A) 1362 EVENT LAYER (incl f=0, same-day all count, unweighted net) ==")
ev_incl = readings_event(sig, "EVENT_incl_f0(=1362/C3)")
print("\n== C4) EVENT EXCL f=0 (sensitivity; 1362 explicitly includes, this is NOT 1362) ==")
ev_excl = readings_event([s for s in sig if s['f']>0], "EVENT_excl_f0(C4)")
print("\n== B/C2) 1557 EXECUTION LAYER (only filled shares>0 count, S06) ==")
ex_excl = readings_exec([[t for t in tr if t['f']>0] for tr in seed_trades], "EXEC_excl_f0(=1557/C2)")
print("\n== C1) ENGINE-HISTORICAL EXEC INCL f=0 (83/seed; conflicts with 1557 S06) ==")
ex_incl = readings_exec(seed_trades, "EXEC_incl_f0(C1)")

print("\n== CAPNET对照 (f*net; never trigger per 1557/1362 sensitivity-only) ==")
readings_event(sig, "EVENT_incl_f0", key="capnet")
readings_exec([[t for t in tr if t['f']>0] for tr in seed_trades], "EXEC_excl_f0", key="capnet")
readings_exec(seed_trades, "EXEC_incl_f0", key="capnet")

print("\n== DELTAS f=0 denominator (excl minus incl) ==")
for lab in ("cum50","cum_end","roll50"):
    print(f"  event {lab}: incl={ev_incl[lab]:.5f} excl={ev_excl[lab]:.5f} delta={ev_excl[lab]-ev_incl[lab]:+.5f}")
for lab in ("cum@50","cum@end","roll50@end"):
    print(f"  exec(med) {lab}: incl={ex_incl[lab]:.5f} excl={ex_excl[lab]:.5f} delta={ex_excl[lab]-ex_incl[lab]:+.5f}")
print(f"  event batch50: incl n={ev_incl['batch50'][0]} mean={ev_incl['batch50'][2]:.5f} "
      f"excl n={ev_excl['batch50'][0]} mean={ev_excl['batch50'][2]:.5f}")
print(f"  event batch100: incl n={ev_incl['batch100'][0]} mean={ev_incl['batch100'][2]:.5f} "
      f"excl n={ev_excl['batch100'][0]} mean={ev_excl['batch100'][2]:.5f}")

print("\n== CROSS-CHECK vs 1562/1557 constants (tol 5e-5) ==")
checks = [
    ("event_incl cum50", ev_incl['cum50'], 0.00649),
    ("event_incl cum_end", ev_incl['cum_end'], -0.00180),
    ("event_incl roll50", ev_incl['roll50'], -0.00533),
    ("exec_incl cum@50 med", ex_incl['cum@50'], 0.01218),
    ("exec_incl cum@end med", ex_incl['cum@end'], 0.00213),
    ("exec_incl roll50 med", ex_incl['roll50@end'], -0.00490),
    ("fin_med", fin, 1.2270), ("seg2026_med", seg26, 0.8369),
]
allok=True
for lab, got, tv in checks:
    ok = abs(got-tv) <= 5e-5; allok &= ok
    print(f"  {'PASS' if ok else 'DIFF'} {lab}: recomputed={got:.5f} target={tv:.5f}")
print(f"  funnel 6416/137/100: {'PASS' if (pre_n,len(sig),len(by))==(6416,137,100) else 'DIFF'}")
print(f"  ALL_CROSSCHECK={'PASS' if allok else 'DIFF'}")

fwd = [s for s in sig if s['date'] >= "2026-12-14"]
print(f"\nFORWARD92/1362 events_on_or_after_2026-12-14={len(fwd)} panel_last_day={days[-1]} "
      f"(forward batch not started; historical readings above are sensitivity only)")
print(f"LAST_SIGNAL {sig[-1]['date']} {sig[-1]['sym']} FIRST_SIGNAL {sig[0]['date']} {sig[0]['sym']}")
print("\nTRIALS new_params=0; compare-only, no adjudication/retirement/rule change; "
      "base W4 from prior ~15000 sets (1557 report), selection bias not removed; "
      "2021-23 full-period ledger, control equal-weight diff t (cited 0.122 in 1557), "
      "auction fill/slippage, exact limit-up price source, price adjustment caliber: unverified here")
