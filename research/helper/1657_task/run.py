#!/usr/bin/env python3
"""1657 candidate grading card: extract/verify ONLY existing numbers from
1636/1645/1646 output.txt + report.md. No new backtest, no invented numbers.
Verbatim check: every expected token must appear in its source output.txt;
downgrade phrases must appear in source report.md. Absent item (0/19) is
reported as not found / unverified, never filled in.
"""
import re, sys
from pathlib import Path

HOME = Path.home()
SRC = {n: HOME / "workspace" / f"{n}_task" for n in (1636, 1645, 1646)}
# fallback: sibling dirs relative to this file (repo checkout layout)
for n, p in list(SRC.items()):
    if not (p / "output.txt").exists():
        alt = Path(__file__).resolve().parent.parent / f"{n}_task"
        if (alt / "output.txt").exists():
            SRC[n] = alt

def read(n, name):
    p = SRC[n] / name
    if not p.exists():
        print(f"MISSING {p}"); sys.exit(1)
    return p.read_text(encoding="utf-8", errors="replace")

OUT = {n: read(n, "output.txt") for n in SRC}
REP = {n: read(n, "report.md") for n in SRC}

checks = []
def chk(label, cond, detail=""):
    checks.append(cond)
    print(f"CHECK {'PASS' if cond else 'FAIL'} {label} {detail}".rstrip())

def field(text, pat):
    m = re.search(pat, text, re.M)
    return m.group(1) if m else None

# --- extract headline numbers (0.5% cost) straight from output.txt ---
# variant -> (strategy token in half lines, anchor token)
SPEC = {
    1636: ("62full_half", "ANCHOR 62full FULL"),
    1645: ("62full_half_1slot", "ANCHOR_SINGLE1 62full_1slot FULL"),
    1646: ("62full_elig_tminus1_half", "ANCHOR 62full_elig_tminus1 FULL"),
}
data = {}
for n, (tok, atok) in SPEC.items():
    t = OUT[n]; d = {}
    d["anchor"] = field(t, re.escape(atok) + r" cost0\.005 med=([0-9.]+) must=[0-9.]+ match=True")
    for half in ("ODD", "EVEN"):
        d[half] = {}
        for cost, key in (("0.0025", "c025"), ("0.005", "c05"), ("0.01", "c10")):
            line = field(t, rf"^{half} {re.escape(tok)} cost={cost} (.*)$")
            d[half][key] = {k: field(line or "", rf"{k}=(-?[0-9.]+)")
                            for k in ("med", "p10", "p90", "mdd_med", "trades_med", "wk_t_vsEQW_med")}
        seg = field(t, rf"^SEG {half} {re.escape(tok)} (.*)$")
        d[half]["seg"] = {k: field(seg or "", rf"{re.escape(k)}=([0-9.]+)")
                          for k in ("2021-23", "2024-26", "2025", "2026")}
        d[half]["fiveline"] = field(t, rf"^FIVELINE {half} TOTAL (\S+) ge2_target_med>=2: (\S+)")
        d[half]["incr"] = field(t, rf"^FIVELINE {half} L4_rand_incr>0\.2 PASS incr=([0-9.]+)")
        d[half]["resample_p10"] = field(t, rf"^FIVELINE {half} L5_resample_p10>1 PASS resample_p10=([0-9.]+)")
    d["verdict"] = field(t, r"^(VERDICT .*)$")
    data[n] = d
    print(f"CARD {n} anchor_med={d['anchor']} verdict={d['verdict']}")
    for half in ("ODD", "EVEN"):
        h = d[half]
        print(f"CARD {n} {half} med025/05/10={h['c025']['med']}/{h['c05']['med']}/{h['c10']['med']} "
              f"p10={h['c05']['p10']} p90={h['c05']['p90']} mdd_med={h['c05']['mdd_med']} "
              f"trades_med={h['c05']['trades_med']} wk_t_vsEQW={h['c05']['wk_t_vsEQW_med']} "
              f"seg={h['seg']['2021-23']}/{h['seg']['2024-26']} y2025={h['seg']['2025']} y2026={h['seg']['2026']} "
              f"fiveline={h['fiveline']} rand_incr={h['incr']} resample_p10={h['resample_p10']}")

# --- verbatim expected values (copied from source output.txt; must match extraction) ---
EXP = {
    1636: ("2.1868", "1.8486", "2.1979", "1.018", "1.040", "1.0693", "1.2332", "1.5550", "2.0214"),
    1645: ("2.3442", "2.0377", "1.5890", "1.083", "0.671", "1.2126", "0.6091", "1.4951", "1.1867"),
    1646: ("2.1970", "1.8486", "2.1900", "1.018", "1.019", "0.9420", "1.2834", "1.5550", "1.9962"),
}
for n, (anchor, odd, even, wko, wke, inco, ince, rpo, rpe) in EXP.items():
    d = data[n]
    chk(f"{n}_anchor", d["anchor"] == anchor, f"{d['anchor']}=={anchor}")
    chk(f"{n}_odd_med", d["ODD"]["c05"]["med"] == odd)
    chk(f"{n}_even_med", d["EVEN"]["c05"]["med"] == even)
    chk(f"{n}_wk_t", (d["ODD"]["c05"]["wk_t_vsEQW_med"], d["EVEN"]["c05"]["wk_t_vsEQW_med"]) == (wko, wke))
    chk(f"{n}_rand_incr", (d["ODD"]["incr"], d["EVEN"]["incr"]) == (inco, ince))
    chk(f"{n}_resample_p10", (d["ODD"]["resample_p10"], d["EVEN"]["resample_p10"]) == (rpo, rpe))
    chk(f"{n}_fiveline_5of5_both", d["ODD"]["fiveline"] == d["EVEN"]["fiveline"] == "5/5")
    chk(f"{n}_verdict_passing", "PASSING_CANDIDATE" in (d["verdict"] or ""))

# --- same-family evidence (not three independent strategies) ---
chk("same_family_1636_1646_odd_identical",
    data[1636]["ODD"]["c05"]["med"] == data[1646]["ODD"]["c05"]["med"] == "1.8486",
    "elig[t]->elig[t-1] odd half unchanged per 1646 report")
for phrase in ("mask/gate/elig/随机对照与1636一致", "唯一组合：1641的K=1单票引擎 + 1636的奇偶分半"):
    chk("1645_same_family_phrase", phrase in REP[1645], phrase)
chk("1646_same_family_phrase", "唯一口径差对1636：cold_cands入场复核elig[t]→elig[t-1]" in REP[1646])
chk("shared_anchor_1636_1645", "ANCHOR 62full FULL cost0.005 med=2.1868" in OUT[1636]
    and "ANCHOR 62full FULL cost0.005 med=2.1868" in OUT[1645])

# --- downgrade labels, phrase-verbatim from source reports ---
LABELS = [
    (1636, "奇半中位1.8486未达≥2目标"), (1636, "8槽非单票"), (1636, "elig[t]残余未修"),
    (1636, "2025=1.5609独撑近端"), (1636, "未校正多重检验"), (1636, "真实滑点/冲击成本未核实"),
    (1636, "2026奇半0.9487"),
    (1645, "偶半中位1.5890未达≥2"), (1645, "奇半前段仅1.0176"), (1645, "回撤-50.99%/-44.63%"),
    (1645, "1%成本偶半0.9998"), (1645, "未校正多重检验"), (1645, "真实滑点/全仓冲击成本"),
    (1645, "靠2025=1.6471"),
    (1646, "奇半中位1.8486未达≥2目标"), (1646, "8槽非单票"), (1646, "2025=1.5609独撑近端"),
    (1646, "未校正多重检验与种子间相关"), (1646, "真实滑点/冲击成本未核实"),
]
for n, phrase in LABELS:
    chk(f"{n}_label", phrase in REP[n], phrase)

# ge2 asymmetry + cost fragility, from extracted numbers only
chk("ge2_only_one_half_each_variant",
    float(data[1636]["ODD"]["c05"]["med"]) < 2 <= float(data[1636]["EVEN"]["c05"]["med"])
    and float(data[1645]["EVEN"]["c05"]["med"]) < 2 <= float(data[1645]["ODD"]["c05"]["med"])
    and float(data[1646]["ODD"]["c05"]["med"]) < 2 <= float(data[1646]["EVEN"]["c05"]["med"]),
    "1636/1646 odd<2 even>=2; 1645 reversed")
chk("cost1pct_fragile", float(data[1636]["ODD"]["c10"]["med"]) < 1.44
    and float(data[1646]["ODD"]["c10"]["med"]) < 1.44
    and float(data[1645]["EVEN"]["c10"]["med"]) < 1.0,
    f"1636odd={data[1636]['ODD']['c10']['med']} 1646odd={data[1646]['ODD']['c10']['med']} 1645even={data[1645]['EVEN']['c10']['med']}")

# requested 'multiple-testing 0/19': NOT present in the three source files
found = [n for n in SRC if "0/19" in OUT[n] or "0/19" in REP[n]]
print(f"NOTE multiple_testing_0of19_in_sources={found if found else 'NOT_FOUND'} "
      f"-> report as 未核实, do not invent; sources only say 未校正多重检验")
chk("0of19_absent_not_invented", not found)

print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
print("VERDICT one_62family_three_variants_all_both_halves_5of5_but_each_one_half_below2_"
      "grading=PASSING_CANDIDATE_WITH_DOWNGRADE_LABELS not_three_independent_strategies")
print("DONE")
sys.exit(0 if all(checks) else 1)
