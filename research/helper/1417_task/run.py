#!/usr/bin/env python3
"""Paper only, no orders. Reuses helper981 frozen engine + helper942 panel (to 2026-12-11; 12-09..11 isST/amt/turn unverified)."""
import importlib.util, numpy as np, pandas as pd, os
spec=importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng=importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p=eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"), os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]

by=eng.w4_events(p,a,b); rows=[]
for en,lst in by.items():
    for i,op,x in lst: rows.append((p.days[en],p.syms[i],op,p.Cf[x,i]/p.O[en,i]-1))
ev=pd.DataFrame(rows,columns=["d","s","op","gross"])
for c in eng.COSTS: ev[f"net{int(c*10000)}"]=ev.gross-c
y26=ev[ev.d>="2026-01-01"]
print(f"TOTAL1417 events={len(ev)} 2026_n={len(y26)} 2026_net025={y26.net25.mean():.4f} net05={y26.net50.mean():.4f} net10={y26.net100.mean():.4f} win05={(y26.net50>0).mean():.4f}")
for m,g in y26.groupby(y26.d.str[:7]):
    print(f"MONTH1417 {m} n={len(g)} net05_mean={g.net50.mean():.4f} win05={(g.net50>0).mean():.4f} cum_factor05={np.prod(1+g.net50):.4f}")
for y,g in ev.groupby(ev.d.str[:4]):
    print(f"YEAR1417 {y} n={len(g)} net05_mean={g.net50.mean():.4f} win05={(g.net50>0).mean():.4f}")
print(f"ALIGN1417 1412 ledger 2026 n=93 net05=-0.0049 vs here n={len(y26)} net05={y26.net50.mean():.4f} match={len(y26)==93 and abs(y26.net50.mean()+0.0049)<0.00005}")
print("NOTE1417 descriptive only, no parameter change; Dec-2026 partial to 12-11.")
