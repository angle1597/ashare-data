#!/usr/bin/env python3
"""HELPER_TODO 1552: W4 late-segment decay & capacity. Descriptive only, no tuning.
W4 caliber identical to 1542 engine (helper981 frozen leg on local 3y panel):
signal en-1 limit-up (valid & R>=9.5%), en-2 not limit-up, main board, valid,
PIT non-ST, close>=3, rp60<=0.5; entry en open if open/prevclose in [0.96,0.97],
single stock random among signals (30 seeds), 10000-yuan lot fraction f,
sell en+1 close deferred if suspended/limit-down-ish (R<=-9.5%),
cap *= 1+f*(r-cost), cost 0.5% main (0.25/1% sensitivity only as in 1542).
Validation targets from 1542: pre-open candidates 6416, signals 137/100 days,
trades 83/seed, 0.5% fin_med 1.2270, 2026 segment 0.8369.
Layers: (a) event layer = all 137 signals hypothetical; (b) executed layer =
30 seeds x 83 trades (occupancy + random pick). Year = entry date year.
92 stop rule: after 50 trades, net mean <0.005 -> retire. Reported as
cumulative-mean and rolling-last-50 mean (unweighted r-cost and capital
f*(r-cost)) across seeds, plus event-layer chronological equivalents.
Capacity: amount column (full-day, ex post; auction amount unknown/unverified).
Participation caps 1/5/10% of entry-day amount are descriptive yardsticks,
not searched parameters. Trials: 0 new parameters.
"""
import os, json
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
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)} amount_missing={int(df.amount.isna().sum())}")

main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60,1e-12)
S, E = 61, T-1
COST = 0.005
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days)")

# ---- events (1542 w4_events verbatim logic, plus bookkeeping) ----
pre = []          # (en, i, open_ratio or nan) all pre-open candidates
by = {}           # en -> list of signal dicts
for en in range(max(S,2), E):
    cnd = np.where(LU[en-1] & ~LU[en-2] & main & valid[en-1] & (ISST[en-1]==0)
                   & (Cf[en-1]>=3) & np.isfinite(rp60[en-1]) & (rp60[en-1]<=0.5))[0]
    lst = []
    for i in cnd:
        op = O[en,i]/Cf[en-1,i] if np.isfinite(O[en,i]) and O[en,i]>0 else np.nan
        pre.append((en, int(i), float(op) if np.isfinite(op) else np.nan))
        if not np.isfinite(op) or not (0.96 <= op <= 0.97): continue
        x = en+1
        while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x += 1
        if x >= T: continue
        px = O[en,i]; sh = int(10000//(px*100))*100; f = sh*px/10000 if sh>0 else 0.0
        r = Cf[min(x,E),i]/px - 1
        lst.append(dict(en=en, i=int(i), sym=syms[i], date=days[en], year=int(days[en][:4]),
                        op=float(op), px=float(px), f=float(f), x=int(min(x,E)),
                        hold=int(min(x,E)-en), r=float(r), net=float(r-COST),
                        capnet=float(f*(r-COST)),
                        amt_sig=float(AMT[en-1,i]), amt_en=float(AMT[en,i]),
                        amt_ex=float(AMT[min(x,E),i])))
    if lst: by[en] = lst
sig = [s for en in sorted(by) for s in by[en]]
print(f"FUNNEL pre_open_candidates={len(pre)} signals={len(sig)} signal_days={len(by)} "
      f"(1542 target 6416/137/100)")

# ---- executed layer: 30 seeds, 1542 run_w4 verbatim + trade records ----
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
fin = curves[:,-1]
i25 = max(i for i,d in enumerate(days) if d <= "2025-12-31") - S
seg26 = curves[:,-1]/curves[:,i25]
print(f"VALIDATION fin_med={np.median(fin):.4f} seg2026_med={np.median(seg26):.4f} "
      f"trades/seed={len(seed_trades[0])} (1542 target 1.2270/0.8369/83)")

def stats(rs):
    rs = np.asarray(rs, float)
    if len(rs)==0: return dict(n=0)
    return dict(n=int(len(rs)), mean=round(float(rs.mean()),5), med=round(float(np.median(rs)),5),
                win=round(float((rs>0).mean()),4), sd=round(float(rs.std(ddof=1)),5) if len(rs)>1 else None,
                p10=round(float(np.percentile(rs,10)),5), p90=round(float(np.percentile(rs,90)),5),
                min=round(float(rs.min()),5), max=round(float(rs.max()),5))

out = {}
# ---- per-year funnel + event/executed stats ----
print("\n== PER-YEAR ==")
for y in (2024,2025,2026,None):
    lab = str(y) if y else "ALL"
    pre_y = [p for p in pre if y is None or int(days[p[0]][:4])==y]
    sig_y = [s for s in sig if y is None or s["year"]==y]
    days_y = len({s["en"] for s in sig_y})
    # executed: pool seed trades (each seed counted; also per-seed count median)
    ex_pool = [t for tr in seed_trades for t in tr if y is None or t["year"]==y]
    ex_per_seed = [sum(1 for t in tr if y is None or t["year"]==y) for tr in seed_trades]
    # trading days in entry window for year
    td = sum(1 for t in range(S,E) if y is None or int(days[t][:4])==y)
    row = dict(pre=len(pre_y), signals=len(sig_y), signal_days=days_y, trade_days_window=td,
               band_fill=round(len(sig_y)/len(pre_y),5) if pre_y else None,
               sig_per_100td=round(100*len(sig_y)/td,2), sigdays_per_100td=round(100*days_y/td,2),
               exec_per_seed_med=float(np.median(ex_per_seed)),
               exec_fill_of_signals=round(float(np.median(ex_per_seed))/len(sig_y),4) if sig_y else None,
               event_net=stats([s["net"] for s in sig_y]),
               event_gross=stats([s["r"] for s in sig_y]),
               exec_net_pool=stats([t["net"] for t in ex_pool]),
               exec_capnet_pool=stats([t["capnet"] for t in ex_pool]),
               hold_med=float(np.median([s["hold"] for s in sig_y])) if sig_y else None,
               hold_gt1=int(sum(1 for s in sig_y if s["hold"]>1)))
    out[lab] = row
    print(f"YEAR {lab}: pre={row['pre']} signals={row['signals']} sig_days={days_y} td={td} "
          f"band_fill={row['band_fill']} sig/100td={row['sig_per_100td']} sigdays/100td={row['sigdays_per_100td']} "
          f"exec/seed_med={row['exec_per_seed_med']} exec/signals={row['exec_fill_of_signals']}")
    print(f"  EVENT net(0.5%): {row['event_net']}")
    print(f"  EVENT gross    : {row['event_gross']}")
    print(f"  EXEC  net pool : {row['exec_net_pool']}")
    print(f"  EXEC  capnet   : {row['exec_capnet_pool']} hold_med={row['hold_med']} hold>1={row['hold_gt1']}")

# half-year 2026 + rolling event means (descriptive decay)
print("\n== DECAY SLICES (event layer, net) ==")
for lab, sel in [("2024H1(part)", lambda s: s["date"]<"2024-07-01"),
                 ("2024H2", lambda s: "2024-07-01"<=s["date"]<"2025-01-01"),
                 ("2025H1", lambda s: "2025-01-01"<=s["date"]<"2025-07-01"),
                 ("2025H2", lambda s: "2025-07-01"<=s["date"]<"2026-01-01"),
                 ("2026H1", lambda s: "2026-01-01"<=s["date"]<"2026-07-01"),
                 ("2026H2(to12-11)", lambda s: s["date"]>="2026-07-01")]:
    ss = [s for s in sig if sel(s)]
    print(f"  {lab}: {stats([s['net'] for s in ss])}")
nets = np.array([s["net"] for s in sig])
for w in (20,30,50):
    roll = [nets[j:j+w].mean() for j in range(len(nets)-w+1)]
    print(f"  ROLL event last{w} final={roll[-1]:.5f} min={min(roll):.5f} max={max(roll):.5f} "
          f"share_below_0.005={np.mean(np.array(roll)<0.005):.4f} n_windows={len(roll)}")

# ---- open-band landing distribution (pre candidates) ----
print("\n== OPEN-RATIO LANDING (pre candidates) ==")
bins = [(-np.inf,0.90),(0.90,0.93),(0.93,0.95),(0.95,0.96),(0.96,0.965),(0.965,0.97),
        (0.97,0.98),(0.98,1.00),(1.00,1.03),(1.03,np.inf)]
labels = ["<0.90","0.90-0.93","0.93-0.95","0.95-0.96","0.96-0.965","0.965-0.97",
          "0.97-0.98","0.98-1.00","1.00-1.03",">1.03"]
for y in (2024,2025,2026,None):
    lab = str(y) if y else "ALL"
    ops = np.array([p[2] for p in pre if y is None or int(days[p[0]][:4])==y])
    miss = int(np.isnan(ops).sum()); ops = ops[np.isfinite(ops)]
    cnts = [int(((ops>=a)&(ops<b)).sum()) for a,b in bins]
    print(f"  {lab}: n={len(ops)} missing_open={miss} " +
          " ".join(f"{l}={c}({c/len(ops):.3f})" for l,c in zip(labels,cnts)))
# within-band sub-bin event returns (descriptive only)
for a,b in [(0.96,0.9625),(0.9625,0.965),(0.965,0.9675),(0.9675,0.97)]:
    ss = [s for s in sig if a<=s["op"]<b or (b==0.97 and s["op"]==0.97)]
    print(f"  INBAND {a}-{b}: {stats([s['net'] for s in ss])} op_med={np.median([s['op'] for s in ss]) if ss else None}")
op_all = np.array([s["op"] for s in sig])
print(f"  INBAND op percentiles p10={np.percentile(op_all,10):.4f} med={np.median(op_all):.4f} p90={np.percentile(op_all,90):.4f}")

# ---- capacity ----
print("\n== CAPACITY (signal layer; amount=full-day CNY, ex post) ==")
for y in (2024,2025,2026,None):
    lab = str(y) if y else "ALL"
    ss = [s for s in sig if y is None or s["year"]==y]
    for key in ("amt_sig","amt_en","amt_ex"):
        a = np.array([s[key] for s in ss]); a = a[np.isfinite(a)]
        print(f"  {lab} {key}: n={len(a)}/{len(ss)} p10={np.percentile(a,10)/1e8:.3f}yi "
              f"med={np.median(a)/1e8:.3f}yi p90={np.percentile(a,90)/1e8:.3f}yi min={a.min()/1e8:.3f}yi")
    a = np.array([s["amt_en"] for s in ss]); a = a[np.isfinite(a)]
    for cap in (0.01,0.05,0.10):
        c = cap*a
        print(f"  {lab} cap@{cap:.0%} entry_amt: p10={np.percentile(c,10)/1e4:.1f}wan med={np.median(c)/1e4:.1f}wan p90={np.percentile(c,90)/1e4:.1f}wan")
    part = np.array([10000/s["amt_en"] for s in ss if np.isfinite(s["amt_en"]) and s["amt_en"]>0])
    print(f"  {lab} 1wan/entry_amt: med={np.median(part):.6f} p90={np.percentile(part,90):.6f} max={part.max():.6f}")
    print(f"  {lab} price med={np.median([s['px'] for s in ss]):.2f} lot_f med={np.median([s['f'] for s in ss]):.4f} "
          f"f_p10={np.percentile([s['f'] for s in ss],10):.4f} f_min={min(s['f'] for s in ss):.4f} "
          f"zero_lot={sum(1 for s in ss if s['f']==0)}")

# ---- 92 stop rule distance ----
print("\n== 92 STOP RULE (50 trades, net mean <0.005 retire) ==")
for key in ("net","capnet"):
    # executed seeds: cumulative mean at 50/83, rolling last-50 at end, first crossing
    cum50, cum_end, roll50_end, first_cross = [], [], [], []
    for tr in seed_trades:
        v = np.array([t[key] for t in tr]); cum = np.cumsum(v)/np.arange(1,len(v)+1)
        cum50.append(cum[49]); cum_end.append(cum[-1]); roll50_end.append(v[-50:].mean())
        cr = [j+1 for j in range(49,len(v)) if cum[j] < 0.005]
        first_cross.append(cr[0] if cr else None)
    print(f"  EXEC {key}: cum50 med={np.median(cum50):.5f} p10={np.percentile(cum50,10):.5f} p90={np.percentile(cum50,90):.5f} "
          f"share<0.005={np.mean(np.array(cum50)<0.005):.3f}")
    print(f"  EXEC {key}: cum83 med={np.median(cum_end):.5f} p10={np.percentile(cum_end,10):.5f} p90={np.percentile(cum_end,90):.5f} "
          f"share<0.005={np.mean(np.array(cum_end)<0.005):.3f} dist_med_to_0.005={np.median(cum_end)-0.005:.5f}")
    print(f"  EXEC {key}: roll50_end med={np.median(roll50_end):.5f} p10={np.percentile(roll50_end,10):.5f} "
          f"p90={np.percentile(roll50_end,90):.5f} share<0.005={np.mean(np.array(roll50_end)<0.005):.3f} "
          f"dist_med={np.median(roll50_end)-0.005:.5f}")
    fc = [c for c in first_cross if c]
    print(f"  EXEC {key}: seeds_ever_cross_cum={len(fc)}/30 first_cross_med={np.median(fc) if fc else None} "
          f"range={(min(fc),max(fc)) if fc else None}")
    # event layer chronological
    v = np.array([s[key] for s in sig]); cum = np.cumsum(v)/np.arange(1,len(v)+1)
    cr = [j+1 for j in range(49,len(v)) if cum[j] < 0.005]
    print(f"  EVENT {key}: cum50={cum[49]:.5f} cum137={cum[-1]:.5f} roll50_end={v[-50:].mean():.5f} "
          f"first_cross={cr[0] if cr else None} date50={sig[49]['date']} date_last={sig[-1]['date']}")
    # 2026-only executed count vs 50
    n26 = [sum(1 for t in tr if t['year']==2026) for tr in seed_trades]
    v26 = [np.mean([t[key] for t in tr if t['year']==2026]) for tr in seed_trades]
    print(f"  EXEC2026 {key}: trades/seed med={np.median(n26):.0f} mean_of_means={np.mean(v26):.5f} "
          f"med={np.median(v26):.5f} share<0.005={np.mean(np.array(v26)<0.005):.3f} (n<50, rule not yet armed on 2026 alone)")
# trades needed: at 2026 pace, to accumulate 50 fresh trades
print(f"  PACE exec/seed/yr med: " + " ".join(
    f"{y}={np.median([sum(1 for t in tr if t['year']==y) for tr in seed_trades]):.0f}" for y in (2024,2025,2026)))

print("\nJSON " + json.dumps(out, ensure_ascii=False))
print("TRIALS new_params=0; frozen W4 rule, descriptive slices only "
      "(year/half-year/open-bin/participation yardsticks pre-declared in docstring, none selected on); "
      "base rule from prior ~15000 sets selection, bias not removed")
