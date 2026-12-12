#!/usr/bin/env python3
"""1051 DAILY_20261212 final3 counter: counts numbered/check/today in local HELPER_TODO snapshot."""
import re,sys
p=sys.argv[1] if len(sys.argv)>1 else '/tmp/HELPER_TODO_new.md'
t=open(p).read()
num=[l for l in t.splitlines() if re.match(r'^\d+\. ',l)]
checked=[l for l in num if '✅' in l]
today=[l for l in num if '✅ 2026-12-12' in l]
print(f"DAILY1051 numbered={len(num)} checked={len(checked)} unchecked={len(num)-len(checked)} today_checked={len(today)}")
print("NOTE counts taken before marking 1051 itself; after marking checked+1 today+1 unchecked-1")
