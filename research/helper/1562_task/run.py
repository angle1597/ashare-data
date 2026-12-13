#!/usr/bin/env python3
"""HELPER_TODO 1562: W4 pending-adjudication evidence pack.
SUMMARY ONLY: no adjudication, no retirement, no rule/parameter change.
Recomputes the three readings (rolling-50 / cumulative / event layer) on
the local 3y panel with the frozen 1552/1557 W4 engine and cross-checks
every number against 1557 output.txt constants; prints the anti-evasion
(anti-wash) audit evidence incl. verbatim TODO lines 92/1362/1552/1557
so the adjudicator sees where readings conflict. Trials: 0 new params.
Frozen W4: signal day en-1 limit-up (valid & R>=9.5%), en-2 not limit-up,
main board, PIT non-ST (isST==0), close>=3, rp60<=0.5; entry en open if
open/prevclose in [0.96,0.97], single stock random among same-day signals
(30 seeds historical replay), 10000-yuan lot fraction f, sell en+1 close
deferred if suspended/limit-down-ish (R<=-9.5%), cost 0.5% main, line 0.005.
"""
import hashlib, os, re
import numpy as np, pandas as pd

BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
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
S, E, COST, LINE = 61, T-1, 0.005, 0.005
print(f"SPEC entry_window {days[S]}..{days[E]} open_band=[0.96,0.97] rp60<=0.5 price>=3 "
      f"limitup_R>=0.095 prev2_not_limitup hold=1d cost={COST} line_net_mean={LINE}")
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
                        capnet=float(f*(r-COST)),
                        sig_close=float(Cf[en-1,i]), sig_R=float(R[en-1,i]),
                        prev2_R=float(R[en-2,i]), rp=float(rp60[en-1,i]),
                        isst=float(ISST[en-1,i])))
    if lst: by[en] = lst
sig = [s for en in sorted(by) for s in by[en]]
print(f"FUNNEL pre_open_candidates={pre_n} -> in_band_signals={len(sig)} "
      f"signal_days={len(by)} zero_lot_f0={sum(1 for s in sig if s['f']==0)} "
      f"hold_gt1={sum(1 for s in sig if s['hold']>1)}")
for y in sorted({s['year'] for s in sig}):
    ys = [s for s in sig if s['year']==y]
    print(f"  YEAR {y}: signals={len(ys)} signal_days={len({s['date'] for s in ys})} "
          f"net_mean={np.mean([s['net'] for s in ys]):.5f} gross_mean={np.mean([s['r'] for s in ys]):.5f}")

def run_w4(nsim=30):
    curves = np.zeros((nsim, E-S+1)); all_trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = 1.0; cur = None; free_after = -1; tr = []
        for t in range(S, E+1):
            if cur and t >= cur["x"]:
                cap *= (1 + cur["capnet"]); free_after = cur["x"]; tr.append(cur); cur = None
            if cur is None and t > free_after and t in by and t < E:
                cur = dict(by[t][int(rng.choice(len(by[t])))])
            curves[k, t-S] = cap*(1+cur["f"]*(Cf[t,cur["i"]]/cur["px"]-1)) if cur else cap
        if cur:
            curves[k,-1] = cap*(1+cur["capnet"]); tr.append(cur)
        all_trades.append(tr)
    return curves, all_trades
curves, seed_trades = run_w4()
i25 = max(i for i,d in enumerate(days) if d <= "2025-12-31") - S
fin = float(np.median(curves[:,-1])); seg26 = float(np.median(curves[:,-1]/curves[:,i25]))
print(f"VALIDATION fin_med={fin:.4f} seg2026_med={seg26:.4f} trades/seed={len(seed_trades[0])} "
      f"(1557/1552 target 1.2270/0.8369/83)")
print(f"  exec trades/seed all30={[len(t) for t in seed_trades]}")
print(f"  exec zero_lot_in_trades per seed: min={min(sum(1 for t in tr if t['f']==0) for tr in seed_trades)} "
      f"max={max(sum(1 for t in tr if t['f']==0) for tr in seed_trades)} "
      f"(note: engine counts f=0 picks as trades; 1557 flow S06 says only shares>0 counts)")

print("\n== THREE READINGS (net=gross-0.5%, line=0.005; dist=value-line) ==")
res = {}
for key in ("net","capnet"):
    cum50, cum_end, roll_end, first_roll, first_cum, last50_start = [], [], [], [], [], []
    for tr in seed_trades:
        v = np.array([t[key] for t in tr]); cum = np.cumsum(v)/np.arange(1,len(v)+1)
        roll = np.array([v[j:j+50].mean() for j in range(len(v)-49)])
        cum50.append(cum[49]); cum_end.append(cum[-1]); roll_end.append(roll[-1])
        last50_start.append(tr[-50]['date'])
        fr = [j+50 for j in range(len(roll)) if roll[j] < LINE]
        fc = [j+1 for j in range(49,len(v)) if cum[j] < LINE]
        first_roll.append(fr[0] if fr else None); first_cum.append(fc[0] if fc else None)
    for lab, arr in [("cum@50",cum50),("cum@end",cum_end),("roll50@end",roll_end)]:
        a = np.array(arr); res[(key,lab)] = float(np.median(a))
        print(f"  EXEC {key} {lab}: med={np.median(a):.5f} p10={np.percentile(a,10):.5f} "
              f"p90={np.percentile(a,90):.5f} share<line={np.mean(a<LINE):.3f} "
              f"({int((a<LINE).sum())}/30) dist_med={np.median(a)-LINE:.5f}")
    for lab, fc in [("first_roll50_cross",first_roll),("first_cum_cross",first_cum)]:
        got = [c for c in fc if c]
        print(f"  EXEC {key} {lab}: seeds={len(got)}/30 med_trade#={np.median(got) if got else None} "
              f"range={(min(got),max(got)) if got else None}")
    print(f"  EXEC {key} last50_start_date range={min(last50_start)}..{max(last50_start)}")
    v = np.array([s[key] for s in sig]); cum = np.cumsum(v)/np.arange(1,len(v)+1)
    roll = np.array([v[j:j+50].mean() for j in range(len(v)-49)])
    res[(key,"event_cum50")] = float(cum[49]); res[(key,"event_cum_end")] = float(cum[-1])
    res[(key,"event_roll50")] = float(roll[-1])
    print(f"  EVENT {key}: cum@50={cum[49]:.5f} cum@end137={cum[-1]:.5f} roll50@end={roll[-1]:.5f} "
          f"dist_roll={roll[-1]-LINE:.5f} dist_cum={cum[-1]-LINE:.5f} "
          f"roll_windows_below={int((roll<LINE).sum())}/{len(roll)}={np.mean(roll<LINE):.4f} "
          f"last50_window={sig[-50]['date']}..{sig[-1]['date']}")
    print(f"  EVENT {key} sum_last50={v[-50:].sum():.5f} needed={50*LINE:.5f} "
          f"deficit={50*LINE-v[-50:].sum():.5f}; sum_all137={v.sum():.5f} "
          f"needed={137*LINE:.5f} deficit={137*LINE-v.sum():.5f}")
    v26 = [s[key] for s in sig if s["year"]==2026]
    n26 = [sum(1 for t in tr if t["year"]==2026) for tr in seed_trades]
    m26 = [np.mean([t[key] for t in tr if t["year"]==2026]) for tr in seed_trades]
    res[(key,"2026_event")] = float(np.mean(v26)); res[(key,"2026_exec")] = float(np.median(m26))
    print(f"  2026only {key}: event_n={len(v26)} event_mean={np.mean(v26):.5f} "
          f"exec/seed_med={np.median(n26):.0f} exec_mean_med={np.median(m26):.5f} "
          f"share<line={np.mean(np.array(m26)<LINE):.3f}")

fwd = [s for s in sig if s['date'] >= "2026-12-14"]
print(f"\nFORWARD92 signals_on_or_after_2026-12-14={len(fwd)} panel_last_day={days[-1]} "
      f"(92 original text: only record new signals from 2026-12-14, judge at 50 filled)")
print(f"LAST_SIGNAL {sig[-1]['date']} {sig[-1]['sym']} FIRST_SIGNAL {sig[0]['date']} {sig[0]['sym']}")

print("\n== COST ARITHMETIC (gross mean minus cost; no new backtest) ==")
for lab, vals in [("event_all137", [s['r'] for s in sig]),
                  ("event_last50", [s['r'] for s in sig[-50:]]),
                  ("event_2026", [s['r'] for s in sig if s['year']==2026])]:
    g = float(np.mean(vals))
    print(f"  {lab}: n={len(vals)} gross_mean={g:.5f} net@0.25%={g-0.0025:.5f} "
          f"net@0.5%={g-0.005:.5f} net@1%={g-0.01:.5f} breakeven_cost={g:.5f}")

print("\n== SIGNAL-SPEC AUDIT (every in-band signal, recomputed) ==")
print(f"  open_ratio min={min(s['op'] for s in sig):.5f} max={max(s['op'] for s in sig):.5f} band=[0.96,0.97]")
print(f"  sig_R min={min(s['sig_R'] for s in sig):.5f} (>=0.095 required); "
      f"prev2_limitup_count={sum(1 for s in sig if s['prev2_R']>=0.095)} (0 required)")
print(f"  rp60 max={max(s['rp'] for s in sig):.5f} (<=0.5); sig_close min={min(s['sig_close'] for s in sig):.2f} (>=3)")
print(f"  isST_signal_day values={sorted({s['isst'] for s in sig})} (0 only); "
      f"hold_days dist={ {h: sum(1 for s in sig if s['hold']==h) for h in sorted({s['hold'] for s in sig})} }")
print(f"  f lot_fraction: min={min(s['f'] for s in sig):.4f} med={np.median([s['f'] for s in sig]):.4f} "
      f"max={max(s['f'] for s in sig):.4f} zero={sum(1 for s in sig if s['f']==0)}")

print("\n== CROSS-CHECK vs 1557 output.txt constants (tol 5e-5) ==")
target = {("net","cum@50"):0.01218, ("net","cum@end"):0.00213, ("net","roll50@end"):-0.00490,
          ("capnet","cum@50"):0.01198, ("capnet","cum@end"):0.00431, ("capnet","roll50@end"):-0.00168,
          ("net","event_cum50"):0.00649, ("net","event_cum_end"):-0.00180, ("net","event_roll50"):-0.00533,
          ("capnet","event_cum50"):0.00660, ("capnet","event_cum_end"):0.00044, ("capnet","event_roll50"):-0.00137,
          ("net","2026_event"):-0.00628, ("net","2026_exec"):-0.00518}
allok = True
for k, tv in target.items():
    ok = abs(res[k]-tv) <= 5e-5; allok &= ok
    print(f"  {'PASS' if ok else 'DIFF'} {k}: recomputed={res[k]:.5f} 1557={tv:.5f}")
print(f"  funnel 6416/137/100: {'PASS' if (pre_n,len(sig),len(by))==(6416,137,100) else 'DIFF'} "
      f"fin1.2270/seg26_0.8369: {'PASS' if abs(fin-1.2270)<5e-5 and abs(seg26-0.8369)<5e-5 else 'DIFF'}")
print(f"  ALL_CROSSCHECK={'PASS' if allok else 'DIFF'}")

print("\n== ANTI-EVASION EVIDENCE: verbatim TODO lines (local copy) ==")
todo_path = os.path.join(BASE, "helper-1157-1213/HELPER_TODO.md")
try:
    lines = open(todo_path, encoding="utf-8").read().splitlines()
    for num in ("92","442","550","1362","1552","1557","1562"):
        hits = [ln for ln in lines if re.match(rf"^{num}\.\s", ln)]
        for h in hits: print(f"  TODO[{num}] {h}")
        if not hits: print(f"  TODO[{num}] NOT_FOUND in local copy (unverified)")
except Exception as e:
    print(f"  TODO read failed: {e} (unverified)")

for rel in ("helper-1147-1213/1557_task/run.py", "helper-1147-1213/1557_task/output.txt",
            "helper-1147-1213/1557_task/report.md"):
    p = os.path.join(BASE, rel)
    try:
        h = hashlib.sha256(open(p,'rb').read()).hexdigest()[:16]
        print(f"  SHA256[:16] {rel} = {h} bytes={os.path.getsize(p)}")
    except Exception as e:
        print(f"  SHA256 {rel} failed: {e} (unverified)")

print("\nTRIALS new_params=0; no adjudication/retirement/rule change in this pack; "
      "base W4 from prior ~15000 sets (1557 report), selection bias not removed; "
      "2021-23 full-period ledger, weekly-t maintain line, auction fill/slippage: unverified here")
