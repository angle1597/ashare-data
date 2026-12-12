#!/usr/bin/env python3
"""Paper only, no orders. Reuses helper981 frozen engine + helper942 panel (to 2026-12-11; 12-09..11 isST/amt/turn unverified)."""
import importlib.util, numpy as np, pandas as pd, os
spec=importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng=importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p=eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"), os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]

t=b
cold=[p.syms[i] for i in np.where(p.maskA[t])[0]]
w4=[p.syms[i] for i in np.where(p.LU[t]&~p.LU[t-1]&p.main&p.valid[t]&~p.ISST[t]&(p.Cf[t]>=3)&np.isfinite(p.rp60[t])&(p.rp60[t]<=0.5))[0]]
print(f"SNAP1415 date={p.days[t]} cold_maskA={len(cold)} {cold} gate_above_prev={bool(p.above[t-1])} panic_nDN={int(p.nDN[t])} panic_trigger={int(p.nDN[t])>=50}")
print(f"W4PRE1415 n={len(w4)} {w4}")
for s in cold: print(f"LEDGER1415 leg=cold sym={s} prev_close={p.Cf[t,p.syms.index(s)]:.2f} entry_rule=next_close_if_gate_and_not_sealed_LU exit=+10close status=REHEARSAL_NOT_COUNTED")
for s in w4: print(f"LEDGER1415 leg=W4 sym={s} prev_close={p.Cf[t,p.syms.index(s)]:.2f} entry_rule=open_ratio_in_[0.960,0.970] exit=next_close status=REHEARSAL_NOT_COUNTED")
checks=[len(cold)==4,len(w4)==20,bool(p.above[t-1]),int(p.nDN[t])<50]
print(f"CHECKS1415 {sum(checks)}/{len(checks)} fields=leg,sym,prev_close,entry_rule,exit,status empty_fields=open,open_ratio,fill,exit_price,pnl (fill on 2026-12-14)")
print("NOTE1415 eps paper candidate is sz001234 only (DAILY 1350); cold maskA 4 is the research pool, not 4 paper orders. isST 12-09..11 placeholder unverified; sh600818/sh603825 ST suspects (1359).")
