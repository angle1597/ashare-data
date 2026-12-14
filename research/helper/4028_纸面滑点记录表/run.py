#!/usr/bin/env python3
"""4028 3071纸面滑点记录表首跑: template + validation + judge logic, synthetic dry-run only.

Criteria (4023 ledger S group, source 4016):
  S1 judge only after >=30 valid legs AND buy>=10 AND sell>=10
  S2 downgrade if one-sided slippage median > 0.0015 (0.15%)
  S3 unmeasured leg: write 未核实, fill no number, does not count as valid leg
Real paper legs as of 4021 first row / 4023 ledger: 0. All legs below are
SYNTHETIC dry-run cases, explicitly flagged, never counted in real 0/30.
No backtest, no tuning, no real orders.
"""
import re
import statistics
from dataclasses import dataclass

MEDIAN_LINE = 0.0015
MIN_LEGS, MIN_BUY, MIN_SELL = 30, 10, 10

# ---- record template: one row per leg ----
FIELDS = [
    ("leg_id", "唯一腿号, 全表不得重复"),
    ("date", "成交记账日 YYYY-MM-DD"),
    ("signal_date", "信号日 YYYY-MM-DD (卖腿填入场信号日)"),
    ("code", "6位代码 (主板, 不带前缀亦可, 全表口径一致)"),
    ("side", "BUY 或 SELL"),
    ("slot", "槽号 1-8 (3079冻结8槽)"),
    ("ref_price", "参考价: 买=T+1收盘价, 卖=离场日收盘价 (冻结口径价)"),
    ("fill_price", "纸面实际成交价 (实测/模拟撮合价); 未测填空"),
    ("slippage_one_side", "单边滑点(不利为正): 买=fill/ref-1, 卖=1-fill/ref; 未测写未核实不填数(S3)"),
    ("measured", "1=已实测(ref与fill均有据)才计有效腿; 0=未测, 滑点未核实"),
    ("synthetic", "1=合成干跑用例, 永不计入真实腿数; 真实腿填0"),
    ("evidence", "价格出处 (行情文件/日报行); 无出处不得标measured=1"),
    ("note", "备注 (顺延/stale/作废等)"),
]

@dataclass
class Leg:
    leg_id: str
    date: str
    signal_date: str
    code: str
    side: str
    slot: int
    ref_price: float | None
    fill_price: float | None
    slippage_one_side: float | str  # float if measured else "未核实"
    measured: int
    synthetic: int
    evidence: str
    note: str = ""

def compute_slippage(side, ref, fill):
    """Adverse-positive one-sided slippage."""
    if side == "BUY":
        return fill / ref - 1.0
    return 1.0 - fill / ref

def validate(legs):
    """Return list of error strings; empty = pass. Rules are fail-closed."""
    errs, seen = [], set()
    for lg in legs:
        p = f"{lg.leg_id}:"
        if lg.leg_id in seen:
            errs.append(p + "duplicate_leg_id")
        seen.add(lg.leg_id)
        if lg.side not in ("BUY", "SELL"):
            errs.append(p + "bad_side")
        if not re.fullmatch(r"\d{6}", str(lg.code)):
            errs.append(p + "bad_code")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(lg.date)):
            errs.append(p + "bad_date")
        if not (isinstance(lg.slot, int) and 1 <= lg.slot <= 8):
            errs.append(p + "bad_slot")
        if lg.measured == 1:
            if lg.ref_price is None or lg.fill_price is None:
                errs.append(p + "measured_but_price_missing")
            elif lg.ref_price <= 0 or lg.fill_price <= 0:
                errs.append(p + "nonpositive_price")
            elif not isinstance(lg.slippage_one_side, float):
                errs.append(p + "measured_but_slippage_not_number")
            elif abs(lg.slippage_one_side - compute_slippage(lg.side, lg.ref_price, lg.fill_price)) > 1e-9:
                errs.append(p + "slippage_mismatch_recompute")
            if not lg.evidence:
                errs.append(p + "measured_but_no_evidence")
        elif lg.measured == 0:
            if lg.slippage_one_side != "未核实":
                errs.append(p + "unmeasured_must_write_未核实(S3)")
        else:
            errs.append(p + "bad_measured_flag")
        if lg.synthetic not in (0, 1):
            errs.append(p + "bad_synthetic_flag")
    return errs

def judge(legs, include_synthetic=False):
    """S1 gate then S2 median line. Synthetic excluded unless dry-run asks."""
    pool = [l for l in legs if l.measured == 1 and (include_synthetic or l.synthetic == 0)]
    n = len(pool)
    nb = sum(1 for l in pool if l.side == "BUY")
    ns = n - nb
    if n < MIN_LEGS or nb < MIN_BUY or ns < MIN_SELL:
        return dict(n=n, buy=nb, sell=ns, median=None, verdict="NOT_JUDGEABLE")
    med = statistics.median([l.slippage_one_side for l in pool])
    return dict(n=n, buy=nb, sell=ns, median=med,
                verdict="DOWNGRADE" if med > MEDIAN_LINE else "NO_DOWNGRADE")

def synth_legs(prefix, buy_slips, sell_slips):
    """Build synthetic measured legs from target slippages, ref=10.00."""
    legs = []
    for i, s in enumerate(buy_slips):
        legs.append(Leg(f"{prefix}-B{i+1:02d}", "2099-01-01", "2098-12-31", "600000",
                        "BUY", i % 8 + 1, 10.0, 10.0 * (1 + s), float(s), 1, 1,
                        "SYNTHETIC dry-run, not a real fill", "合成干跑"))
    for i, s in enumerate(sell_slips):
        legs.append(Leg(f"{prefix}-S{i+1:02d}", "2099-01-01", "2098-12-31", "600000",
                        "SELL", i % 8 + 1, 10.0, 10.0 * (1 - s), float(s), 1, 1,
                        "SYNTHETIC dry-run, not a real fill", "合成干跑"))
    return legs

def main():
    print("ITEM=4028 3071纸面滑点记录表首跑 (模板+校验+判据干跑)")
    print("CRITERIA S1 >=30有效腿且买>=10且卖>=10才判; S2 单边滑点中位>0.0015降级; S3 未测写未核实不填数不计有效腿 [4023台账S组/4016]")
    print(f"FIELDS_N={len(FIELDS)}")
    for name, desc in FIELDS:
        print(f"FIELD {name}: {desc}")
    print("SLIPPAGE_FORMULA BUY=fill/ref-1 SELL=1-fill/ref (不利为正, 有利为负不截断)")
    print(f"FORMULA_CHECK buy_ref10_fill10.02={compute_slippage('BUY',10.0,10.02):.6f} sell_ref10_fill9.98={compute_slippage('SELL',10.0,9.98):.6f}")
    assert abs(compute_slippage("BUY", 10.0, 10.02) - 0.002) < 1e-12
    assert abs(compute_slippage("SELL", 10.0, 9.98) - 0.002) < 1e-12

    # --- real ledger: 0 legs (4021首行0腿 / 4023 PAPER_LEGS=0/30) ---
    real = []
    r = judge(real)
    print(f"REAL legs={r['n']}/30 buy={r['buy']}/10 sell={r['sell']}/10 median=未核实 verdict={r['verdict']}")
    assert r == dict(n=0, buy=0, sell=0, median=None, verdict="NOT_JUDGEABLE")
    print("REAL_PROGRESS=0/30 (合成用例不计入)")

    # --- synthetic dry-run cases (all flagged synthetic=1) ---
    cases = [
        # name, buy slippages, sell slippages, expected verdict
        ("A_29legs_high_median", [0.005]*15, [0.005]*14, "NOT_JUDGEABLE"),   # S1 total gate
        ("B_30legs_buy9",        [0.0]*9,    [0.0]*21,   "NOT_JUDGEABLE"),   # S1 side gate
        ("C_30legs_median_eq_line", [0.0015]*15, [0.0015]*15, "NO_DOWNGRADE"),  # =0.15% not > line
        ("D_30legs_median_above",   [0.0016]*15, [0.0016]*15, "DOWNGRADE"),
        ("E_30legs_median_below",   [0.0010]*15, [0.0010]*15, "NO_DOWNGRADE"),
        ("F_31legs_mixed", [0.003]*10 + [0.0005]*6, [0.0005]*15, "NO_DOWNGRADE"),  # median=0.0005
    ]
    for name, b, s, exp in cases:
        legs = synth_legs(name, b, s)
        errs = validate(legs)
        j = judge(legs, include_synthetic=True)
        med = "未核实" if j["median"] is None else f"{j['median']:.6f}"
        print(f"SYNTHETIC_CASE {name} n={j['n']} buy={j['buy']} sell={j['sell']} median={med} verdict={j['verdict']} expected={exp} validate_errs={len(errs)}")
        assert not errs and j["verdict"] == exp, (name, errs, j)
        # synthetic must not leak into real count
        assert judge(legs)["n"] == 0

    # --- validation must reject bad rows (fail-closed) ---
    good = synth_legs("V", [0.001], [0.001])
    bad_sets = {
        "duplicate_leg_id": good + [good[0]],
        "measured_but_price_missing": [Leg("V-X1","2099-01-01","2098-12-31","600000","BUY",1,10.0,None,0.001,1,1,"synthetic")],
        "slippage_mismatch_recompute": [Leg("V-X2","2099-01-01","2098-12-31","600000","BUY",1,10.0,10.01,0.005,1,1,"synthetic")],
        "unmeasured_must_write_未核实(S3)": [Leg("V-X3","2099-01-01","2098-12-31","600000","BUY",1,10.0,None,0.0,0,1,"")],
        "bad_side": [Leg("V-X4","2099-01-01","2098-12-31","600000","HOLD",1,10.0,10.01,0.001,1,1,"synthetic")],
        "measured_but_no_evidence": [Leg("V-X5","2099-01-01","2098-12-31","600000","SELL",1,10.0,9.99,0.001,1,1,"")],
    }
    for expect_err, legs in bad_sets.items():
        errs = validate(legs)
        hit = any(expect_err in e for e in errs)
        print(f"VALIDATE_REJECT {expect_err} errs={errs} caught={int(hit)}")
        assert hit
    # unmeasured leg written correctly: valid row, but not a valid leg for S1
    unmeas = [Leg("V-U1","2099-01-01","2098-12-31","600000","BUY",1,10.0,None,"未核实",0,1,"","未测")]
    assert validate(unmeas) == [] and judge(unmeas, include_synthetic=True)["n"] == 0
    print("VALIDATE_UNMEASURED_OK row_valid=1 counts_as_leg=0 slippage=未核实")

    print("SYNTHETIC_CASES_N=6 VALIDATE_REJECT_N=6 ALL_ASSERT_PASS=1")
    print("PARAM_CHANGES=0 NEW_TRIALS=0")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
