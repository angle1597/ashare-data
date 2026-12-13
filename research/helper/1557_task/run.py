#!/usr/bin/env python3
"""HELPER_TODO 1557: W4 stop-rule (92 line) preregistered execution draft.
Process only: does NOT retire W4, does NOT change any rule/parameter.
Recomputes rolling-50 discrimination state on local 3y panel with the
1552/1542 frozen W4 engine, then prints the paper-ledger field list and
the retirement-judgement flow to be frozen before any further paper trades
are counted. Trials: 0 new parameters.
Frozen W4: signal day en-1 limit-up (valid & R>=9.5%), en-2 not limit-up,
main board, PIT non-ST, close>=3, rp60<=0.5; entry en open if
open/prevclose in [0.96,0.97], single stock random among same-day signals
(30 seeds for historical replay), 10000-yuan lot fraction f, sell en+1
close deferred if suspended/limit-down-ish (R<=-9.5%), cost 0.5% main.
92 stop line: once >=50 filled trades, net mean (gross-0.5%) < 0.005
-> retirement trigger. Primary reading frozen here: rolling last 50
filled executed paper trades; cumulative mean reported as confirmation.
Event layer (all signals) is audit only, never the trigger denominator.
"""
import os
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
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)} amount_missing={int(df.amount.isna().sum())} isST_missing={int(df.isST.isna().sum())}")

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
print(f"ENTRY window {days[S]}..{days[E]} cost={COST} stop_line_net_mean={LINE}")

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
print(f"FUNNEL pre_open_candidates={pre_n} signals={len(sig)} signal_days={len(by)} (1552 target 6416/137/100)")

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
print(f"VALIDATION fin_med={np.median(curves[:,-1]):.4f} seg2026_med={np.median(curves[:,-1]/curves[:,i25]):.4f} "
      f"trades/seed={len(seed_trades[0])} (1552 target 1.2270/0.8369/83)")

print("\n== ROLLING-50 DISCRIMINATION STATE (net = gross-0.5%, line 0.005) ==")
for key in ("net","capnet"):
    cum50, cum_end, roll_end, first_roll, first_cum = [], [], [], [], []
    for tr in seed_trades:
        v = np.array([t[key] for t in tr]); cum = np.cumsum(v)/np.arange(1,len(v)+1)
        roll = np.array([v[j:j+50].mean() for j in range(len(v)-49)])
        cum50.append(cum[49]); cum_end.append(cum[-1]); roll_end.append(roll[-1])
        fr = [j+50 for j in range(len(roll)) if roll[j] < LINE]
        fc = [j+1 for j in range(49,len(v)) if cum[j] < LINE]
        first_roll.append(fr[0] if fr else None); first_cum.append(fc[0] if fc else None)
    for lab, arr in [("cum@50",cum50),("cum@end83",cum_end),("roll50@end",roll_end)]:
        a = np.array(arr)
        print(f"  EXEC {key} {lab}: med={np.median(a):.5f} p10={np.percentile(a,10):.5f} "
              f"p90={np.percentile(a,90):.5f} share<line={np.mean(a<LINE):.3f} dist_med={np.median(a)-LINE:.5f}")
    for lab, fc in [("first_roll50_cross_trade#",first_roll),("first_cum_cross_trade#",first_cum)]:
        got = [c for c in fc if c]
        print(f"  EXEC {key} {lab}: seeds={len(got)}/30 med={np.median(got) if got else None} "
              f"range={(min(got),max(got)) if got else None}")
    v = np.array([s[key] for s in sig]); cum = np.cumsum(v)/np.arange(1,len(v)+1)
    roll = np.array([v[j:j+50].mean() for j in range(len(v)-49)])
    print(f"  EVENT {key}: cum50={cum[49]:.5f} cum137={cum[-1]:.5f} roll50_end={roll[-1]:.5f} "
          f"roll_windows_below={np.mean(roll<LINE):.4f} ({int((roll<LINE).sum())}/{len(roll)}) "
          f"last50_window={sig[-50]['date']}..{sig[-1]['date']}")
    v26 = [s[key] for s in sig if s["year"]==2026]
    n26 = [sum(1 for t in tr if t["year"]==2026) for tr in seed_trades]
    m26 = [np.mean([t[key] for t in tr if t["year"]==2026]) for tr in seed_trades]
    print(f"  2026only {key}: event_n={len(v26)} event_mean={np.mean(v26):.5f} "
          f"exec/seed_med={np.median(n26):.0f} exec_mean_med={np.median(m26):.5f} "
          f"share<line={np.mean(np.array(m26)<LINE):.3f} (restart-count reading: NOT armed, see anti-evasion rule)")

# How far from un-crossing (arithmetic only, not a target / not a rescue plan)
v = np.array([s["net"] for s in sig])
print(f"\n  EVENT net sum_last50={v[-50:].sum():.5f} sum_needed_for_line={50*LINE:.5f} "
      f"deficit={50*LINE-v[-50:].sum():.5f} (= {100*(50*LINE-v[-50:].sum()):.2f}pp summed over 50 trades)")
print(f"  EVENT net cum137_sum={v.sum():.5f} cum_needed={137*LINE:.5f} deficit={137*LINE-v.sum():.5f}")
print(f"  zero_lot_signals(f=0,price>100)={sum(1 for s in sig if s['f']==0)} "
      f"hold>1={sum(1 for s in sig if s['hold']>1)} last_signal={sig[-1]['date']} {sig[-1]['sym']}")

FIELDS = [
 ("ledger_id","seq, immutable, append-only; corrections as new row referencing old id"),
 ("rule_version","frozen W4 spec hash/date; any change = new rule, new ledger, old one closed not edited"),
 ("signal_date / entry_date","en-1 close signal; en entry; both trading-day dates, no backdating"),
 ("symbol / name_at_signal","code + name as of signal day (PIT; later ST/name change does not rewrite row)"),
 ("isST_signal_day","0/1/unknown from PIT source; unknown = ineligible, never assumed 0"),
 ("signal_close, signal_R, prev2_R","limit-up evidence: R>=9.5% and en-2 not limit-up"),
 ("rp60, price_ge3","60d relative position value + close>=3 flag, with warm-up window stated"),
 ("candidates_that_day","all pre-open candidates + all in-band signals that day (funnel denominator)"),
 ("selection_method+seed","same-day pick: pre-registered RNG seed/algorithm fixed before open, or 'only signal'; seed logged before 09:25"),
 ("open_ratio, entry_open_px","en open / signal close, must be in [0.96,0.97]; auction indicative ratio at 09:25 if available, else 'unverified'"),
 ("fill_status","filled / no-fill(reason: out-of-band, suspended, no open, zero-lot f=0, occupied) ; only filled counts toward 50"),
 ("shares, lot_fraction_f, notional","100-share lots on 10000 paper capital; f=shares*px/10000"),
 ("exit_date, exit_close_px, hold_days","en+1 close; deferral reason if suspended/limit-down (each deferred day logged)"),
 ("gross_r, cost_rate, net_r","net = gross - 0.005 fixed; capnet f*net reported alongside, never substituted for net in trigger"),
 ("cum_n, cum_mean_net","filled count and cumulative net mean after this trade closes"),
 ("roll50_mean_net, dist_to_line","mean of last 50 filled (blank until n>=50) and roll50-0.005"),
 ("trigger_flag","ARMED(n<50)/OK(roll50>=line)/TRIGGERED(roll50<line, latched) after each close-out"),
 ("data_source+snapshot","file/source + as-of timestamp for every price/isST input; amount missing flagged, not blocking return"),
 ("recorder / reviewer","who/what script wrote the row and who independently checked it; timestamps"),
 ("notes_deviation","any deviation from frozen spec, verbatim; deviation trade still counted, flagged, never silently dropped"),
]
print("\n== PAPER LEDGER FIELDS (one row per signal day decision + one per filled trade) ==")
for i,(a,b) in enumerate(FIELDS,1): print(f"  F{i:02d} {a}: {b}")
print("  CSV_HEADER " + ",".join(a.split()[0].strip(',') for a,_ in FIELDS))

FLOW = [
 "T-1 after close: script scans frozen W4, writes candidate list + selection seed BEFORE entry day open; no manual add/remove.",
 "T 09:25: record auction indicative open ratio if source exists (else 'unverified'); T open: fill only if actual open ratio in [0.96,0.97] and not occupied and shares>0, else no-fill row with reason.",
 "T+1 close: exit at close; suspended/limit-down -> defer day by day, each day logged; T+1 executability is the only bookkeeping (no same-day-close returns).",
 "Close-out day after data lands: recorder appends gross/cost/net/cum/roll50/trigger_flag; reviewer independently recomputes from raw snapshot within 1 trading day; mismatch -> correction row, original kept.",
 "Missing data: isST unknown -> ineligible that day; open missing -> no-fill; exit price missing -> stay open, do not mark at stale price for trigger; amount missing -> flag only. Missing never filled with assumed values.",
 "Denominator: only filled trades (shares>0) count toward 50; no-fill/occupied/out-of-band/zero-lot rows are logged but never pad or shrink the count; event layer (all signals) is audit only.",
 "Trigger (primary, frozen here): after a close-out with cum_n>=50, if roll50_mean_net < 0.005 -> TRIGGERED, latched one-way; later roll50 back above line does NOT auto-cancel. Cumulative mean reported as confirmation, not an alternative to shop between.",
 "Anti-evasion: no restart of count (e.g. 2026-only 49 trades), no cost/layer/denominator switch, no parameter retune to rescue; any such change closes this ledger as TRIGGERED-unresolved and starts a new preregistration with fresh OOS.",
 "On TRIGGERED: within 1 trading day notify mainline with ledger + recomputation; freeze new paper entries pending adjudication (signal recording continues, event layer only); no real money at any stage (paper only).",
 "Review checklist before any retirement decision: PIT isST, no lookahead, fills at open not close, cost 0.5% applied once, deferrals correct, seed pre-dated open, full-period (2021-) ledger reconciled or marked unverified, independent rerun matches.",
 "Adjudication is mainline's, not this draft's: confirm -> retire W4 and archive ledger; reject only for documented data/process error (not for 'mean might recover'), with error and corrected numbers published in ledger.",
 "Reinstatement after retirement requires new preregistration + fresh 50 filled OOS paper trades under unchanged-or-new spec declared in advance; historical crossed state stays on record.",
 "Current state entering this draft: historical replay already TRIGGERED on both readings (see above), so status = TRIGGERED-pending-adjudication, not OK and not retired; this draft only freezes how that is recorded and decided.",
]
print("\n== RETIREMENT JUDGEMENT FLOW (process only, no retirement executed here) ==")
for i,s in enumerate(FLOW,1): print(f"  S{i:02d} {s}")
print("\nTRIALS new_params=0; frozen W4, cost 0.5%, line 0.005, window 50 all pre-existing (92/1552); "
      "primary-reading freeze (rolling50 executed) is post-hoc relative to already-crossed data and is declared as such; "
      "base rule from prior ~15000 sets, selection bias not removed; 2021-23 full-period ledger unverified in 3y window")
