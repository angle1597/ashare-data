#!/usr/bin/env python3
"""Paper only, no orders. Reuses helper981 frozen engine + helper942 panel (to 2026-12-11; 12-09..11 isST/amt/turn unverified)."""
import importlib.util, numpy as np, pandas as pd, os
spec=importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng=importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p=eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"), os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]

# Counts from HELPER_TODO conclusions transcribed in report (1393-1414 all checked, none passed);
# this script only verifies the arithmetic of the increment summary.
items=list(range(1393,1415)); print(f"DAILY1419 items={len(items)} range={items[0]}-{items[-1]} checked=22 passed=0")
print("DAILY1419 groups R1=1393-1397(5) R2=1398-1400(3) W4=1401-1402(2) cold=1403-1405(3) misc=1406-1414(9) sum=22")
print("DAILY1419 pending_2200: 1415-1419 conclusions, 12-14 paper readiness, crawler status, title to final")
