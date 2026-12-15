#!/usr/bin/env python3
"""4836: freeze 548/632 paper-ledger header alignment spec (4825 core-10).
Spec only: reads 548 ledger header (read-only), synthetic checks, writes
ledger_header_spec.csv next to this script. Books nothing; paper stays 0/30.
"""
import csv, hashlib, os, statistics
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER_548 = Path.home() / "workspace/goals/goal-4/hidden_files/paper-548/ledger.csv"
DIR_632 = Path.home() / "workspace/goals/goal-4/hidden_files/paper-632"

CORE10 = ["date","code","direction","signal_price","p0927","p0932",
          "fill_price","slippage_pct","sealed_deferred","downgrade_mark"]
# Extensions after core, frozen order. candidate distinguishes 548/632 in one schema.
EXT = ["candidate","signal_pub_date","stat_date","eps_prev","eps_ttm","buy_date",
       "pos60_prev","ret20_prev","prev_close","open_paper","shares_paper",
       "exit_date_paper","exit_close_paper","slippage_buy_bps",
       "slippage_sell_bps","net_ret","status","note"]
UNIFIED = CORE10 + EXT

# Every 548 legacy field -> primary disposition in unified schema.
# layer: core / ext / core+ext / derived-core+ext ; leg: buy/sell/both/roundtrip
MAPPING_548 = {
 "signal_pub_date":   ("ext",            "both",      "retain as extension; signal disclosure date, NOT core date"),
 "stat_date":         ("ext",            "both",      "retain as extension; report period end"),
 "code":              ("core",           "both",      "-> core code (6-digit string, keep leading zeros)"),
 "eps_prev":          ("ext",            "both",      "retain as extension; signal audit"),
 "eps_ttm":           ("ext",            "both",      "retain as extension; signal audit"),
 "buy_date":          ("core+ext",       "buy",       "buy leg core date=buy_date; also retained ext on both legs as round-trip key"),
 "pos60_prev":        ("ext",            "both",      "retain as extension; gate audit (point-in-time prev day)"),
 "ret20_prev":        ("ext",            "both",      "retain as extension; gate audit"),
 "prev_close":        ("ext",            "both",      "retain ext; buy-leg signal_price=prev_close (audit only, never slippage denominator)"),
 "open_paper":        ("core+ext",       "buy",       "buy leg fill_price=open_paper; retained ext; does NOT substitute p0927/p0932"),
 "shares_paper":      ("ext",            "both",      "retain as extension; paper lot size"),
 "exit_date_paper":   ("core+ext",       "sell",      "sell leg core date=exit_date_paper; retained ext on both legs"),
 "exit_close_paper":  ("core+ext",       "sell",      "sell leg fill_price=exit_close_paper; retained ext; sell signal_price=exit_close_paper audit only"),
 "slippage_buy_bps":  ("derived+ext",    "buy",       "buy leg slippage_pct=slippage_buy_bps/100 IF bps adverse-positive vs p0927 (legacy def undocumented: unverified); bps retained ext, empty on sell leg"),
 "slippage_sell_bps": ("derived+ext",    "sell",      "sell leg slippage_pct=slippage_sell_bps/100 IF bps adverse-positive vs p0927 (legacy def undocumented: unverified); bps retained ext, empty on buy leg"),
 "net_ret":           ("ext",            "sell",      "retain ext, sell leg only (round-trip result; empty on buy leg, never double-count)"),
 "status":            ("ext",            "both",      "retain as extension; e.g. open/closed/deferred"),
 "note":              ("ext",            "both",      "retain as extension; e.g. fill proxied by p0932 must be noted here"),
}
# Core fields with no 548 legacy source: must be newly collected/derived at entry.
NEW_CORE = {
 "direction": "derived by leg split: one row per leg, buy/sell (548 legacy was one row per round trip)",
 "signal_price": "new: 548 buy=prev_close, sell=exit_close_paper (audit only); 632 = signal reference at decision, audit only",
 "p0927": "new, must collect at entry/exit day 09:27; cannot derive from open_paper/exit_close_paper; missing => slippage_pct=NA and leg not adjudicable",
 "p0932": "new, must collect 09:32; audit vs fill_price; fill may differ from p0932",
 "sealed_deferred": "new, explicit 0/1 every row (no silent default); 1 => fill empty, slippage NA, not booked/counted",
 "downgrade_mark": "derived: 1 iff unrounded slippage_pct > 0.15 (strict), else 0; sealed => 0 per 4825",
}

def bps_to_pct(bps): return Decimal(str(bps)) / Decimal(100)   # 1bp = 0.01%
def pct_to_bps(pct): return Decimal(str(pct)) * Decimal(100)
def fmt_pct(x):  # percent-points, 4dp, half-up; judgement uses unrounded
    return str(Decimal(str(x)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
def downgrade(slippage_pct): return 1 if Decimal(str(slippage_pct)) > Decimal("0.15") else 0
def slippage(direction, p0927, fill):
    if fill is None: return None
    p, f = Decimal(str(p0927)), Decimal(str(fill))
    return (f - p) / p * 100 if direction == "buy" else (p - f) / p * 100

def main():
    # --- read real 548 ledger (read-only) ---
    if LEDGER_548.exists():
        raw = LEDGER_548.read_bytes()
        sha_before = hashlib.sha256(raw).hexdigest()
        rows = list(csv.reader(raw.decode("utf-8-sig").splitlines()))
        header548, data548 = rows[0], [r for r in rows[1:] if any(c.strip() for c in r)]
        src = "local paper-548/ledger.csv"
    else:  # repo rerun fallback: header as verified 4831/4836, labelled
        header548 = list(MAPPING_548); data548 = []; sha_before = "NA"; src = "embedded fallback (local ledger absent)"
    print(f"ledger548_source={src}")
    print(f"ledger548_header_fields={len(header548)} data_rows={len(data548)} sha256={sha_before}")
    print(f"ledger548_header={','.join(header548)}")
    assert len(header548) == 18 and len(data548) == 0, "548 must be header-only 0 rows"

    # --- mapping completeness ---
    assert set(MAPPING_548) == set(header548), (set(header548) ^ set(MAPPING_548))
    assert len(MAPPING_548) == len(header548) == 18
    from collections import Counter
    layers = Counter(v[0] for v in MAPPING_548.values())
    print(f"mapping_548_covered={len(MAPPING_548)}/18 layers={dict(sorted(layers.items()))}")
    for f in header548:
        layer, leg, note = MAPPING_548[f]
        print(f"map {f} -> {layer} leg={leg} :: {note}")
    for f, note in NEW_CORE.items():
        print(f"new_core {f} :: {note}")

    # --- unified header freeze ---
    assert UNIFIED[:10] == CORE10 and len(UNIFIED) == len(set(UNIFIED)) == 28
    assert set(header548) - {"code"} == set(EXT) - {"candidate"}  # all legacy ext retained
    header632 = list(UNIFIED)  # 632 from zero: identical header, 548-only ext left empty
    assert header632 == UNIFIED
    print(f"core10={','.join(CORE10)}")
    print(f"unified_fields={len(UNIFIED)} header={','.join(UNIFIED)}")
    print(f"header_548_aligned=core10+{len(EXT)}ext header_632_identical=1 candidate_col=candidate(548|632)")
    print(f"paper632_dir_exists={int(DIR_632.exists())} paper_548=0/30 paper_632=0/30 booked_this_run=0")

    # --- bps <-> pct conversion + threshold (adverse-positive both directions) ---
    cases = [(-5,"-0.0500",0),(0,"0.0000",0),(10,"0.1000",0),(15,"0.1500",0),
             (15.0001,"0.1500",1),(16,"0.1600",1),(20,"0.2000",1)]
    for bps, exp_fmt, exp_mark in cases:
        pct = bps_to_pct(bps)
        assert fmt_pct(pct) == exp_fmt and downgrade(pct) == exp_mark, (bps, pct)
        assert pct_to_bps(pct) == Decimal(str(bps))
        print(f"bps_case bps={bps} slippage_pct={fmt_pct(pct)} downgrade_mark={exp_mark}")
    print("threshold_rule: >0.15% i.e. >15bp strict; exactly 15bp/0.1500% mark=0; judgement on unrounded value")
    assert fmt_pct(Decimal("0.12345")) == "0.1235"  # half-up, not banker's
    print("rounding: slippage_pct percent-points (0.15 means 0.15%), 4dp ROUND_HALF_UP; bps 2dp max; prices 2dp as sourced")

    # --- price-derived slippage, sign both directions ---
    checks = [("buy",10.00,10.02,"0.2000",1),("buy",10.00,9.99,"-0.1000",0),
              ("sell",10.00,9.98,"0.2000",1),("sell",10.00,10.02,"-0.2000",0)]
    for d,p,f,exp,mark in checks:
        s = slippage(d,p,f); assert fmt_pct(s)==exp and downgrade(s)==mark
        print(f"price_case {d} p0927={p:.2f} fill={f:.2f} slippage_pct={exp} bps={pct_to_bps(s)} downgrade_mark={mark}")

    # --- sealed: NA, not booked, excluded from leg count & median ---
    sealed = dict(fill_price=None, slippage_pct="NA", sealed_deferred=1, downgrade_mark=0, booked=0)
    legs = [Decimal("0.1000"), Decimal("0.2000"), Decimal("0.1600")]  # booked only
    med = statistics.median(legs)
    assert sealed["booked"]==0 and slippage("buy",11.00,None) is None
    print(f"sealed_case fill_price=None(empty in CSV) slippage_pct=NA sealed_deferred=1 downgrade_mark=0 booked=0 leg_count_excludes_sealed=1")
    print(f"median_drill booked_legs={len(legs)} median_slippage_pct={fmt_pct(med)} (drill only; real adjudication needs >=30 legs, buy>=10 and sell>=10, median>0.15 downgrades)")
    print("empty_vs_na: only sealed slippage_pct=NA; other missing ext=empty; fill_price sealed=empty, never 0")
    print("row_granularity: one row per leg (buy/sell separate); round-trip key=candidate+code+buy_date; net_ret sell leg only")
    print("legacy_bps_semantics=unverified (old ledger 0 rows, denominator/sign undocumented; conversion arithmetic frozen, equivalence must be declared at first entry vs p0927)")

    # --- write spec csv (deterministic) ---
    spec = HERE / "ledger_header_spec.csv"
    defs = {
     "date":("event leg date YYYY-MM-DD","548 buy=buy_date sell=exit_date_paper","632 leg date"),
     "code":("6-digit string","548 code","632 code"), "direction":("buy|sell","derived leg split","leg"),
     "signal_price":("price 2dp audit only","buy=prev_close sell=exit_close_paper","signal reference"),
     "p0927":("price 2dp slippage denominator","new collect","new collect"),
     "p0932":("price 2dp audit","new collect","new collect"),
     "fill_price":("price 2dp; empty if sealed","buy=open_paper sell=exit_close_paper","paper fill"),
     "slippage_pct":("percent-points 4dp half-up adverse+; NA if sealed","bps/100 if adverse+ vs p0927 else price formula","price formula; bps ext if used"),
     "sealed_deferred":("0|1 explicit","new","new"), "downgrade_mark":("0|1 derived >0.15 strict","derived","derived"),
    }
    with spec.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["order","column","layer","definition_format","source_548","source_632"])
        for i, c in enumerate(UNIFIED, 1):
            layer = "core" if i <= 10 else "ext"
            if c in defs: d, s548, s632 = defs[c]
            elif c == "candidate": d, s548, s632 = "548|632", "548", "632"
            elif c in MAPPING_548: d, s548, s632 = MAPPING_548[c][2], f"legacy {c} retained", "empty (548-specific) unless reused"
            else: d, s548, s632 = "", "", ""
            w.writerow([i, c, layer, d, s548, s632])
    print(f"spec_csv={spec.name} rows={len(UNIFIED)}")

    if LEDGER_548.exists():
        assert hashlib.sha256(LEDGER_548.read_bytes()).hexdigest() == sha_before
        print("assert_548_ledger_unchanged=PASS paper_548=0/30 paper_632=0/30 formal_pass=0")
    print("ALL_ASSERTIONS=PASS")

if __name__ == "__main__":
    main()
