#!/usr/bin/env python3
"""4840: 548/632 first-entry declaration template drill (continuing 4836).
Drill only: synthetic declarations validated fail-closed; books nothing,
paper stays 0/30. Legacy bps denominator/sign semantics remain unverified
until a real first entry declares them per this template and passes checks.
"""
import csv, hashlib
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER_548 = Path.home() / "workspace/goals/goal-4/hidden_files/paper-548/ledger.csv"
DIR_632 = Path.home() / "workspace/goals/goal-4/hidden_files/paper-632"
TOL_BPS = Decimal("1.0")  # declared bps vs price-derived bps, 2dp price rounding

# Frozen declaration template v1: every field required, no silent default.
# (field, allowed_or_format, meaning)
TEMPLATE = [
 ("declaration_version", "4840-v1", "template version; other values rejected"),
 ("ledger_header_version", "4836-28col", "28-col unified header from 4836; mismatch rejected"),
 ("candidate", "548|632", "paper candidate"),
 ("date", "YYYY-MM-DD", "leg event date"),
 ("code", "6-digit main-board (600/601/603/605/000/001/002/003*)", "synthetic in drill"),
 ("direction", "buy|sell", "one row per leg"),
 ("point_in_time_isST", "0|1 explicit (missing=fail-closed; 1=reject universe)", "point-in-time, never current-name"),
 ("bps_denominator", "p0927 (only value allowing direct bps/100)", "prev_close/signal_price/open/etc = conflict, must recompute from prices"),
 ("bps_sign_semantics", "adverse_positive|raw_signed_return", "adverse+: buy (fill-p0927)/p0927, sell (p0927-fill)/p0927; raw: (fill-p0927)/p0927 both legs, sell negated before /100"),
 ("bps_value", "number, <=2dp (empty only if sealed)", "declared slippage bps under above denominator+sign"),
 ("conversion", "bps_div_100_after_sign_transform", "slippage_pct(percent-points)=adverse_bps/100"),
 ("p0927", "price>0, 2dp", "slippage denominator price"),
 ("p0927_time", "09:27 Asia/Shanghai", "capture time of p0927"),
 ("p0927_source", "named source string (non-empty, not unverified)", "price source declaration"),
 ("p0932", "price>0, 2dp", "audit price; does not replace p0927/fill"),
 ("p0932_time", "09:32 Asia/Shanghai", "capture time of p0932"),
 ("p0932_source", "named source string (non-empty, not unverified)", "price source declaration"),
 ("fill_price", "price>0 2dp; empty iff sealed_deferred=1", "paper fill; never 0 for sealed"),
 ("fill_source", "named source string; proxy must say proxy (e.g. p0932_proxy)", "fill provenance"),
 ("fill_time", "HH:MM Asia/Shanghai, >=09:27", "paper fill time"),
 ("sealed_deferred", "0|1 explicit", "1 => slippage_pct=NA, not booked, not counted"),
 ("declarer", "non-empty string", "who declares semantics at first entry"),
 ("declared_at", "YYYY-MM-DD HH:MM Asia/Shanghai", "declaration timestamp, before booking"),
]
REQUIRED = [f for f, _, _ in TEMPLATE]
MAIN_PREFIX = ("600","601","603","605","000","001","002","003")
MISSING = {"", "NA", "N/A", "unverified", "未核实", "None", "null"}

def fmt_pct(x):
    return str(Decimal(str(x)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))

def validate(d):
    """Return (decision, reasons, slippage_pct_str_or_NA, downgrade_mark).
    decision: ACCEPT_DRILL_ONLY | REJECT_FAIL_CLOSED | REJECT_CONFLICT | DEFERRED_SEALED_NOT_BOOKED
    Real booking is never performed here (booked_real=0 always)."""
    reasons = []
    # 1) missing / unverified declaration -> fail-closed (checked first)
    missing = [f for f in REQUIRED
               if f not in d or (isinstance(d.get(f), str) and d[f].strip() in MISSING)
               or d.get(f) is None and f != "fill_price"]
    # fill_price empty is legal only for sealed; handled below, so drop it here if sealed=1
    if str(d.get("sealed_deferred")) == "1":
        missing = [f for f in missing if f not in ("fill_price", "bps_value")]
    if missing:
        return "REJECT_FAIL_CLOSED", [f"missing_or_unverified:{','.join(missing)}"], "NA", 0
    # 2) enum / format conflicts
    if d["declaration_version"] != "4840-v1": reasons.append("declaration_version_mismatch")
    if d["ledger_header_version"] != "4836-28col": reasons.append("ledger_header_version_mismatch")
    if str(d["candidate"]) not in ("548", "632"): reasons.append("candidate_invalid")
    if d["direction"] not in ("buy", "sell"): reasons.append("direction_invalid")
    if not (len(str(d["code"])) == 6 and str(d["code"]).isdigit()
            and str(d["code"]).startswith(MAIN_PREFIX)): reasons.append("code_not_mainboard_6digit")
    if str(d["point_in_time_isST"]) not in ("0", "1"): reasons.append("isST_not_explicit_0_1")
    elif str(d["point_in_time_isST"]) == "1": reasons.append("isST_1_universe_reject")
    if d["bps_sign_semantics"] not in ("adverse_positive", "raw_signed_return"):
        reasons.append("bps_sign_semantics_invalid")
    if d["conversion"] != "bps_div_100_after_sign_transform": reasons.append("conversion_invalid")
    if d["p0927_time"] != "09:27 Asia/Shanghai": reasons.append("p0927_time_invalid")
    if d["p0932_time"] != "09:32 Asia/Shanghai": reasons.append("p0932_time_invalid")
    if str(d["sealed_deferred"]) not in ("0", "1"): reasons.append("sealed_deferred_not_explicit_0_1")
    if reasons:
        return "REJECT_CONFLICT", reasons, "NA", 0
    # 3) denominator conflict: direct bps/100 is only defined vs p0927 (4836)
    if d["bps_denominator"] != "p0927":
        return ("REJECT_CONFLICT",
                [f"bps_denominator={d['bps_denominator']}!=p0927:direct_bps_div_100_forbidden_recompute_from_prices"],
                "NA", 0)
    # 4) sealed: complete declaration but deferred, never booked/counted
    if str(d["sealed_deferred"]) == "1":
        if d.get("fill_price") not in (None, ""):
            return "REJECT_CONFLICT", ["sealed_but_fill_price_present"], "NA", 0
        return "DEFERRED_SEALED_NOT_BOOKED", ["sealed:slippage_pct=NA,booked=0,leg_not_counted"], "NA", 0
    # 5) prices + bps cross-check against declared sign semantics
    try:
        p, f = Decimal(str(d["p0927"])), Decimal(str(d["fill_price"]))
        Decimal(str(d["p0932"])); bps_decl = Decimal(str(d["bps_value"]))
    except Exception:
        return "REJECT_FAIL_CLOSED", ["non_numeric_price_or_bps"], "NA", 0
    if p <= 0 or f <= 0:
        return "REJECT_CONFLICT", ["price_not_positive"], "NA", 0
    raw_bps = (f - p) / p * Decimal(10000)
    adverse_bps = raw_bps if d["direction"] == "buy" else -raw_bps
    expected_decl = adverse_bps if d["bps_sign_semantics"] == "adverse_positive" else raw_bps
    if abs(bps_decl - expected_decl) > TOL_BPS:
        return ("REJECT_CONFLICT",
                [f"bps_sign_conflict:declared={bps_decl} expected_under_{d['bps_sign_semantics']}={expected_decl:.2f} diff_bps={abs(bps_decl-expected_decl):.2f}>tol{TOL_BPS}"],
                "NA", 0)
    slippage_pct = adverse_bps / Decimal(100)  # = transformed bps/100, unrounded for judgement
    mark = 1 if slippage_pct > Decimal("0.15") else 0  # >15bp strict (4836)
    return "ACCEPT_DRILL_ONLY", [f"adverse_bps={adverse_bps:.2f}"], fmt_pct(slippage_pct), mark

def base(**kw):
    d = dict(declaration_version="4840-v1", ledger_header_version="4836-28col",
             candidate="548", date="2026-12-16", code="600000", direction="buy",
             point_in_time_isST="0", bps_denominator="p0927",
             bps_sign_semantics="adverse_positive", bps_value="20",
             conversion="bps_div_100_after_sign_transform",
             p0927="10.00", p0927_time="09:27 Asia/Shanghai", p0927_source="synthetic_quote_snapshot",
             p0932="10.01", p0932_time="09:32 Asia/Shanghai", p0932_source="synthetic_quote_snapshot",
             fill_price="10.02", fill_source="synthetic_paper_fill", fill_time="09:32 Asia/Shanghai",
             sealed_deferred="0", declarer="drill_synthetic", declared_at="2026-12-16 09:35 Asia/Shanghai")
    d.update(kw); return d

def main():
    sha_before = "NA"; data548 = "NA"
    if LEDGER_548.exists():
        raw = LEDGER_548.read_bytes(); sha_before = hashlib.sha256(raw).hexdigest()
        rows = list(csv.reader(raw.decode("utf-8-sig").splitlines()))
        data548 = len([r for r in rows[1:] if any(c.strip() for c in r)])
    print(f"ledger548_data_rows={data548} sha256={sha_before}")
    print(f"paper632_dir_exists={int(DIR_632.exists())} paper_548=0/30 paper_632=0/30 booked_real=0 drill_only=1")
    print(f"template_fields={len(TEMPLATE)} required={len(REQUIRED)} version=4840-v1 header=4836-28col tol_bps={TOL_BPS}")
    for f, allowed, meaning in TEMPLATE:
        print(f"template {f} :: {allowed} :: {meaning}")

    cases = [
      # A complete declaration, adverse-positive buy: 20bp -> 0.2000%, mark1
      ("A_complete_buy_adverse", base(), "ACCEPT_DRILL_ONLY", "0.2000", 1),
      # B complete sell, raw-signed bps=-20 must be negated -> adverse +20bp
      ("B_complete_sell_raw_signed", base(candidate="632", direction="sell",
          bps_sign_semantics="raw_signed_return", bps_value="-20", fill_price="9.98"),
       "ACCEPT_DRILL_ONLY", "0.2000", 1),
      # B2 boundary: exactly 15bp adverse -> 0.1500%, mark0 (strict >15bp)
      ("B2_boundary_15bp", base(bps_value="15", p0927="20.00", p0932="20.02", fill_price="20.03"), "ACCEPT_DRILL_ONLY", "0.1500", 0),
      # C missing declaration fields -> fail-closed
      ("C_missing_declaration", base(bps_denominator="", bps_sign_semantics="unverified",
          p0927_source="", declared_at=""), "REJECT_FAIL_CLOSED", "NA", 0),
      # C2 missing point-in-time isST -> fail-closed (never default non-ST)
      ("C2_missing_isST", base(point_in_time_isST=""), "REJECT_FAIL_CLOSED", "NA", 0),
      # D sign conflict: sell fill below p0927 is adverse +20bp, declaring -20 as adverse is raw semantics mislabelled
      ("D_sign_conflict_sell", base(direction="sell", bps_value="-20", fill_price="9.98"),
       "REJECT_CONFLICT", "NA", 0),
      # E denominator conflict: bps vs prev_close cannot use direct bps/100
      ("E_denominator_conflict", base(bps_denominator="prev_close"), "REJECT_CONFLICT", "NA", 0),
      # F sealed with complete declaration: NA, deferred, not booked/counted
      ("F_sealed_complete", base(sealed_deferred="1", fill_price=None, bps_value=""),
       "DEFERRED_SEALED_NOT_BOOKED", "NA", 0),
      # G sealed but fill present -> conflict
      ("G_sealed_with_fill", base(sealed_deferred="1"), "REJECT_CONFLICT", "NA", 0),
    ]
    n_accept = n_reject = n_deferred = 0
    for name, decl, exp_decision, exp_pct, exp_mark in cases:
        decision, reasons, pct, mark = validate(decl)
        assert decision == exp_decision and pct == exp_pct and mark == exp_mark, (name, decision, reasons, pct, mark)
        n_accept += decision == "ACCEPT_DRILL_ONLY"
        n_reject += decision.startswith("REJECT")
        n_deferred += decision == "DEFERRED_SEALED_NOT_BOOKED"
        print(f"case {name} candidate={decl['candidate']} direction={decl['direction']} "
              f"decision={decision} slippage_pct={pct} downgrade_mark={mark} booked_real=0 reasons={';'.join(reasons)}")
    print(f"drill_summary cases={len(cases)} accept_drill_only={n_accept} reject={n_reject} deferred_sealed={n_deferred} booked_real=0")
    print("rules: missing/unverified declaration=fail-closed reject; denominator!=p0927=conflict reject (recompute from prices, no direct bps/100); "
          "raw_signed sell bps negated before /100; declared bps cross-checked vs price-derived within tol; >15bp strict downgrade_mark; sealed=NA not booked/not counted")
    print("legacy_bps_semantics=still_unverified (drill freezes how first real entry must declare; no real declaration received, paper 0/30)")

    with (HERE / "declaration_template.csv").open("w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["order", "field", "required", "allowed_or_format", "meaning"])
        for i, (f, allowed, meaning) in enumerate(TEMPLATE, 1):
            w.writerow([i, f, 1, allowed, meaning])
    print(f"template_csv=declaration_template.csv rows={len(TEMPLATE)}")
    if LEDGER_548.exists():
        assert hashlib.sha256(LEDGER_548.read_bytes()).hexdigest() == sha_before
        print("assert_548_ledger_unchanged=PASS paper_548=0/30 paper_632=0/30 formal_pass=0")
    print("ALL_ASSERTIONS=PASS")

if __name__ == "__main__":
    main()
