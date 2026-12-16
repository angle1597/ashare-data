#!/usr/bin/env python3
"""5002 decay monitor: rolling 12w where per-trade ledger exists (548 only, per 4995 audit);
others use latest verified aggregate / 2026 segment, rolling HOLD. No reconstruction."""
import csv, json, re, statistics as st
from datetime import date, timedelta
from pathlib import Path
W=Path.home()/"workspace"
rows=list(csv.DictReader(open(W/"18w-work/548b_qturn_events.csv")))
ev=[(date.fromisoformat(r['date']), float(r['r'])-0.005, r['sym']) for r in rows]  # net @0.5%
ev.sort()
print(f"548 ledger events={len(ev)} span={ev[0][0]}..{ev[-1][0]} mean_net_pct={100*st.mean(x[1] for x in ev):.4f}")
# funnel
print("FUNNEL candidates=4 (62/548/632/W4) per_trade_ledger=1 (548) aggregate_only=3 rolling_computable=1 rolling_HOLD=3")
# rolling 12w = trailing 84 calendar days ending at each unique event date, >=3 events
wins=[]
for d in sorted({x[0] for x in ev}):
    sel=[x[1] for x in ev if d-timedelta(days=84)<x[0]<=d]
    if len(sel)>=3: wins.append((d,len(sel),st.mean(sel)))
means=[w[2] for w in wins]
def pct(v): return 100*sum(1 for m in means if m<=v)/len(means)
last_d,last_n,last_m=wins[-1]
print(f"548 rolling12w windows={len(wins)} (>=3 events, trailing84d, mean net/event)")
print(f"548 rolling12w latest end={last_d} n={last_n} mean_net_pct={100*last_m:.4f} hist_percentile={pct(last_m):.2f}")
print(f"548 rolling12w hist mean_net_pct p10={100*sorted(means)[len(means)//10]:.4f} median={100*st.median(means):.4f} p90={100*sorted(means)[9*len(means)//10]:.4f} frac_negative={sum(1 for m in means if m<0)/len(means):.4f}")
# trailing to data end 2026-12-08 (cache end) and 2026 segment, yearly
for label,cut in [("trail84_to_2026-12-08",date(2026,12,8)),("trail182_to_2026-12-08",date(2026,12,8))]:
    span=84 if '84' in label else 182
    sel=[x[1] for x in ev if cut-timedelta(days=span)<x[0]<=cut]
    print(f"548 {label} n={len(sel)} mean_net_pct={100*st.mean(sel):.4f}" if sel else f"548 {label} n=0")
for y in sorted({x[0].year for x in ev}):
    sel=[x[1] for x in ev if x[0].year==y]
    print(f"548 year {y} n={len(sel)} mean_net_pct={100*st.mean(sel):.4f} hit={sum(1 for v in sel if v>0)/len(sel):.4f}")
# cost sensitivity on latest window mean (gross = net+0.005)
sel=[x[1]+0.005 for x in ev if last_d-timedelta(days=84)<x[0]<=last_d]
for c in (0.0025,0.005,0.01):
    print(f"548 latest12w mean_net_pct cost={c}: {100*(st.mean(sel)-c):.4f}")
# aggregates
j548=json.load(open(W/"18w-work/548_qturn_lowcold.json"))['grids']['A_hold5']
j632=json.load(open(W/"18w-work/632_bidincseq_lowcold.json"))['grids']['A_hold5']
print(f"548 aggregate basket_median={j548['basket']['median']} segments={j548['basket']['segments']} event_n={j548['event']['n']}")
print(f"632 aggregate basket_median={j632['basket']['median']} segments={j632['basket']['segments']} event_n={j632['event']['n']} mean_net={j632['event']['mean_net']} rolling12w=HOLD(no per-trade ledger,4995)")
notes=(W/"ashare-18w-notes.md").read_text(errors='ignore')
m=re.search(r"3071爆发日不进槽.*?终值中位([\d.]+)@0\.5%、2026段([\d.]+)",notes)
print(f"62burst aggregate basket_median={m.group(1)} segment2026={m.group(2)} rolling12w=HOLD(no per-trade ledger,4995) source=ashare-18w-notes.md" if m else "62 aggregate NOT FOUND HOLD")
m2=re.search(r"2380 W4/117滚动样本外均不正式过线（W4 2026年([\d.]+)、单笔均值(-?[\d.]+)%）",notes)
print(f"W4 aggregate year2026_terminal={m2.group(1)} per_trade_mean_pct={m2.group(2)} rolling12w=HOLD(no per-trade ledger,4995) source=ashare-18w-notes.md" if m2 else "W4 aggregate NOT FOUND HOLD")
print("paper_status 62/548/632=0/30 unchanged; W4=observation only")
print("weakening: 62 segment2026<1, W4 2026<1 & per-trade mean<0; 548 see latest12w percentile; 632 segment24-26>segment21-23 but recency unverified (no dates)")
print("formal_pass=0 (monitor diagnostic, no five-line/split-half claim)")
