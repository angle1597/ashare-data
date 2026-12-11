#!/usr/bin/env python3
"""159: SUMMARY/WEEKLY count increment preview to item 155.
Mechanical count of HELPER_TODO.md: one numbered item per line
(^<n>. ), line containing ✅ counts as checked. K1/K2 listed separately.
Usage: python3 run.py [path-to-HELPER_TODO.md]  (default ../../HELPER_TODO.md;
accepts plain text or the PAT helper JSON wrapper with a "content" field)
"""
import json, re, sys
from pathlib import Path

p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "HELPER_TODO.md"
raw = p.read_text(encoding="utf-8")
try:
    d = json.loads(raw)
    text = d["content"] if isinstance(d, dict) and "content" in d else raw
except Exception:
    text = raw

items, dups = {}, []
for ln in text.splitlines():
    m = re.match(r"^(\d+)\.\s", ln)
    if m:
        n = int(m.group(1))
        if n in items:
            dups.append(n)
        items[n] = ln

def rng(a, b):
    sel = [i for i in range(a, b + 1) if i in items]
    ck = [i for i in sel if "✅" in items[i]]
    un = [i for i in sel if "✅" not in items[i]]
    print(f"{a}-{b}: total={len(sel)} checked={len(ck)} unchecked={len(un)} unchecked_list={un}")
    return len(sel), len(ck), un

print(f"source={p} items_found={len(items)} min={min(items)} max={max(items)} dups={dups}")
print(f"missing_1_160={[i for i in range(1, 161) if i not in items]}")
for a, b in [(1, 140), (121, 140), (141, 145), (146, 150), (151, 155),
             (141, 155), (1, 155), (156, 160), (1, 160)]:
    rng(a, b)
for k in ("K1", "K2"):
    hit = [ln for ln in text.splitlines() if ln.startswith(k + " ")]
    print(f"{k}: found={len(hit)} checked={sum('✅' in h for h in hit)} (separate, not in numbered denominator)")
print("\n-- increment check vs drafts (both 1-140: 128 checked / 12 unchecked) --")
_, ck155, un155 = rng(1, 155)
print(f"delta_checked_vs_140={ck155 - 128} delta_unchecked_vs_140={len(un155) - 12}")
print("\n-- 141-155 item lines verbatim --")
for i in range(141, 156):
    print(items[i])
