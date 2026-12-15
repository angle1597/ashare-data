#!/usr/bin/env python3
"""4851: 62 ledger v2 field spec (continuation of 4845). Spec only, no booking."""
import csv, hashlib, io, re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).parent

# 4825 core 10, order frozen; v2 appends 10 tail fields for 4845 gaps:
# candidate(incl.62) / point_in_time_isST / time+source x3 / fill proxy flag
CORE10 = ["date","code","direction","signal_price","p0927","p0932","fill_price",
          "slippage_pct","sealed_deferred","downgrade_mark"]
APPEND10 = ["candidate","point_in_time_isST","p0927_time","p0927_source",
            "p0932_time","p0932_source","fill_time","fill_source","fill_is_proxy",
            "ledger_header_version"]
V2 = CORE10 + APPEND10
VERSION = "4851-62v2-20col"
# candidate enum for this ledger: must contain 62 (4845 gap: 4840 enum 548|632 excluded 62)
CANDIDATE_ALLOWED = {"62"}
MAIN_BOARD = re.compile(r"^(600|601|603|605|000|001|002|003)\d{3}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def q4(x): return float(Decimal(str(x)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))

def validate(r):
    """Return (verdict, slippage_pct_or_'NA', downgrade_mark, reasons). booked_real always 0 here."""
    reasons = []
    # header completeness: no silent defaults for appended governance fields
    for f in V2:
        if f not in r:
            reasons.append(f"missing_field:{f}")
    if reasons:
        return "REJECT_FAIL_CLOSED", "NA", 0, reasons
    if r["ledger_header_version"] != VERSION:
        reasons.append("header_version_mismatch")
    if str(r["candidate"]) not in CANDIDATE_ALLOWED:
        reasons.append("candidate_not_62")
    # point-in-time isST: explicit 0/1, missing/blank fail-closed, 1 = universe reject
    if r["point_in_time_isST"] in ("", None):
        reasons.append("missing_point_in_time_isST_fail_closed")
    elif str(r["point_in_time_isST"]) not in ("0","1"):
        reasons.append("isST_not_0_1")
    elif str(r["point_in_time_isST"]) == "1":
        reasons.append("isST_1_universe_reject")
    if not DATE_RE.match(str(r["date"])): reasons.append("bad_date")
    if not MAIN_BOARD.match(str(r["code"])): reasons.append("not_main_board_6digit")
    if r["direction"] not in ("buy","sell"): reasons.append("bad_direction")
    # time/source provenance (4845 gap 2): all required, fixed clock labels
    if r["p0927_time"] != "09:27 Asia/Shanghai": reasons.append("bad_p0927_time")
    if r["p0932_time"] != "09:32 Asia/Shanghai": reasons.append("bad_p0932_time")
    for f in ("p0927_source","p0932_source","fill_source","fill_time"):
        if not str(r[f]).strip(): reasons.append(f"missing_{f}")
    # fill proxy nature (4845 gap 2/3): explicit flag must agree with source text
    if str(r["fill_is_proxy"]) not in ("0","1"):
        reasons.append("fill_is_proxy_not_0_1")
    else:
        src = str(r["fill_source"]).lower()
        if str(r["fill_is_proxy"]) == "1" and "proxy" not in src:
            reasons.append("proxy_flag_source_mismatch")
        if str(r["fill_is_proxy"]) == "0" and "proxy" in src:
            reasons.append("proxy_flag_source_mismatch")
        # proxy fill must equal its stated proxy price (p0932 in 4825 drill)
        if str(r["fill_is_proxy"]) == "1" and r["fill_price"] not in ("", None) \
           and "p0932" in src and abs(float(r["fill_price"]) - float(r["p0932"])) > 1e-9:
            reasons.append("proxy_fill_ne_p0932")
    sealed = str(r["sealed_deferred"])
    if sealed not in ("0","1"): reasons.append("sealed_not_0_1")
    if reasons:
        return "REJECT_FAIL_CLOSED", "NA", 0, reasons
    if sealed == "1":
        if r["fill_price"] not in ("", None):
            return "REJECT_CONFLICT", "NA", 0, ["sealed_but_fill_present"]
        # sealed: fill empty (never 0), slippage NA, not booked, not counted
        return "DEFERRED_SEALED_NOT_BOOKED", "NA", 0, []
    # normal leg: recompute slippage (adverse positive, pct points, denom p0927)
    p, fill = Decimal(str(r["p0927"])), Decimal(str(r["fill_price"]))
    raw = (fill - p) / p * 100 if r["direction"] == "buy" else (p - fill) / p * 100
    slip = q4(raw)
    if r["slippage_pct"] not in ("", None) and abs(float(r["slippage_pct"]) - slip) > 0.00005:
        return "REJECT_CONFLICT", "NA", 0, ["slippage_pct_mismatch_recomputed"]
    mark = 1 if raw > Decimal("0.15") else 0  # unrounded, strict >0.15; derived, not self-declared
    if str(r["downgrade_mark"]) not in ("", str(mark)):
        return "REJECT_CONFLICT", "NA", 0, ["downgrade_mark_not_derived_value"]
    return "ACCEPT_SPEC_ONLY", slip, mark, []

def base(**kw):
    r = dict(date="2026-12-16", code="600000", direction="buy", signal_price="10.00",
             p0927="10.00", p0932="10.01", fill_price="10.01", slippage_pct="0.1000",
             sealed_deferred="0", downgrade_mark="0", candidate="62",
             point_in_time_isST="0", p0927_time="09:27 Asia/Shanghai",
             p0927_source="synthetic_feed", p0932_time="09:32 Asia/Shanghai",
             p0932_source="synthetic_feed", fill_time="09:32 Asia/Shanghai",
             fill_source="proxy_p0932", fill_is_proxy="1", ledger_header_version=VERSION)
    r.update(kw); return r

CASES = [
    ("A_legal_proxy_buy",      base(), "ACCEPT_SPEC_ONLY", 0.1000, 0),
    ("B_slip_gt_015_mark",     base(p0932="10.02", fill_price="10.02", slippage_pct="0.2000", downgrade_mark="1"), "ACCEPT_SPEC_ONLY", 0.2000, 1),
    ("B2_exact_015_no_mark",   base(p0927="20.00", p0932="20.03", fill_price="20.03", slippage_pct="0.1500"), "ACCEPT_SPEC_ONLY", 0.1500, 0),
    ("C_missing_isST",         base(point_in_time_isST=""), "REJECT_FAIL_CLOSED", "NA", 0),
    ("C2_isST_1_reject",       base(point_in_time_isST="1"), "REJECT_FAIL_CLOSED", "NA", 0),
    ("D_candidate_548_reject", base(candidate="548"), "REJECT_FAIL_CLOSED", "NA", 0),
    ("E_missing_source",       base(p0927_source=""), "REJECT_FAIL_CLOSED", "NA", 0),
    ("E2_proxy_mismatch",      base(fill_source="real_fill"), "REJECT_FAIL_CLOSED", "NA", 0),
    ("F_sealed_NA",            base(sealed_deferred="1", fill_price="", slippage_pct="NA"), "DEFERRED_SEALED_NOT_BOOKED", "NA", 0),
    ("G_sealed_with_fill",     base(sealed_deferred="1"), "REJECT_FAIL_CLOSED", "NA", 0),  # proxy check passes, sealed conflict -> see below
    ("H_sell_adverse",         base(direction="sell", p0932="9.98", fill_price="9.98", slippage_pct="0.2000", downgrade_mark="1"), "ACCEPT_SPEC_ONLY", 0.2000, 1),
    ("I_self_filled_mark",     base(downgrade_mark="1"), "REJECT_CONFLICT", "NA", 0),
]
# G actually returns REJECT_CONFLICT from sealed branch; fix expectation
CASES[9] = ("G_sealed_with_fill", base(sealed_deferred="1"), "REJECT_CONFLICT", "NA", 0)

def main():
    assert len(V2) == 20 and len(set(V2)) == 20, "v2 must be 20 unique cols"
    assert V2[:10] == CORE10, "core10 order frozen"
    assert "62" in CANDIDATE_ALLOWED
    # write header csv
    buf = io.StringIO(); w = csv.writer(buf); w.writerow(V2)
    (HERE / "ledger_header_v2.csv").write_text(buf.getvalue())
    sha = hashlib.sha256(buf.getvalue().encode()).hexdigest()
    counts = {}
    print(f"version={VERSION} fields={len(V2)} core10={len(CORE10)} appended={len(APPEND10)}")
    print("header=" + ",".join(V2))
    print(f"header_csv_sha256={sha}")
    print(f"candidate_allowed={'|'.join(sorted(CANDIDATE_ALLOWED))} contains_62=1")
    for name, row, exp_v, exp_s, exp_m in CASES:
        v, s, m, reasons = validate(row)
        counts[v] = counts.get(v, 0) + 1
        print(f"case={name} verdict={v} slippage_pct={s} downgrade_mark={m} reasons={';'.join(reasons) or '-'}")
        assert v == exp_v, (name, v, exp_v, reasons)
        assert s == exp_s, (name, s, exp_s)
        assert m == exp_m, (name, m, exp_m)
    print(f"cases={len(CASES)} accept_spec_only={counts.get('ACCEPT_SPEC_ONLY',0)} "
          f"reject_fail_closed={counts.get('REJECT_FAIL_CLOSED',0)} "
          f"reject_conflict={counts.get('REJECT_CONFLICT',0)} "
          f"deferred_sealed={counts.get('DEFERRED_SEALED_NOT_BOOKED',0)}")
    print("booked_real=0 paper_62=0/30 spec_only=1 formal_pass=0")
    print("ALL_ASSERTIONS=PASS")

if __name__ == "__main__":
    main()
