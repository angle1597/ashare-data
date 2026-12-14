#!/usr/bin/env python3
"""2931 S2 desktop check: mechanical self-check of hardcoded verdict table.
No network, no fetching, no paper start. Asserts 6 cells all unverified."""
CELLS = [
    # (source, gate, evidence_present, verdict)
    ("S2", "G1", 0, "unverified"),
    ("S2", "G2", 0, "unverified"),
    ("S2", "G3", 0, "unverified"),
    ("S2", "G4", 0, "unverified"),
    ("S2", "G5", 0, "unverified"),
    ("S2", "G6", 0, "unverified"),
]
TIER = 2
SHADOW_STARTED = 0
PAPER_STARTED = 0
MID_BLOCKED = 1
FORMAL_PASS = 0

def main():
    gates = [c[1] for c in CELLS]
    assert len(CELLS) == 6, len(CELLS)
    assert gates == ["G1", "G2", "G3", "G4", "G5", "G6"], gates
    assert all(c[0] == "S2" for c in CELLS)
    n_pass = sum(1 for c in CELLS if c[3] == "pass")
    n_fail = sum(1 for c in CELLS if c[3] == "fail")
    n_unv = sum(1 for c in CELLS if c[3] == "unverified")
    ev_present = sum(c[2] for c in CELLS)
    ev_missing = len(CELLS) - ev_present
    assert n_unv == 6 and n_pass == 0 and n_fail == 0, (n_pass, n_fail, n_unv)
    assert ev_present == 0 and ev_missing == 6
    assert FORMAL_PASS == 0 and SHADOW_STARTED == 0 and PAPER_STARTED == 0
    assert MID_BLOCKED == 1
    shadow_eligible = 1 if n_pass == 6 else 0
    assert shadow_eligible == 0
    print("2931 S2 desktop check (Tushare daily_basic turnover_rate, tier=2)")
    for s, g, ev, v in CELLS:
        print(f"{s}-{g} evidence_present={ev} verdict={v}")
    print(f"cells=6 pass={n_pass} fail={n_fail} unverified={n_unv}")
    print(f"evidence_present={ev_present} evidence_missing={ev_missing}")
    print(f"shadow_eligible={shadow_eligible} shadow_started={SHADOW_STARTED} paper_started={PAPER_STARTED} mid_blocked={MID_BLOCKED}")
    print(f"formal_pass={FORMAL_PASS}")
    print("CHECKS OK: 6/6 unverified, pass=0, formal_pass=0, fail-closed")

if __name__ == "__main__":
    main()
