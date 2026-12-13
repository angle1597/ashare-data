#!/usr/bin/env python3
"""2174 terminal枚举与leg码值域溯源:二选一落表干跑。
Decision rule (pre-declared): adopt a first-day recordable value domain ONLY if a
predecessor report declares it定版 for the formal/panic probe-v0 rows.
Otherwise keep 未核实, record existence only. No new enum is invented here.
Sources pulled via PAT 2026-12-14 (status 200): 2169/2164 + predecessors
2142/2144/2145/2149/2150/2154/2158/2159/2160/2162/2163/2165/2166/2167/2168.
"""
# --- sourced terminal spellings (verbatim from predecessor report/output/run) ---
TERMINAL_SOURCES = {
 "2144_classify_2149_ring1_2158_signal": {"FILLED","PRECHECK_FAIL","ATTEMPT_UNFILLED","NOT_ISSUED"},
 "2158_panic_daykind": {"A(day)"},                      # day-kind, not signal terminal
 "2160_2169_probe_dryrun": {"FILLED","WHATEVER"},       # WHATEVER = blind-spot probe
 "2164_probe_rows_bool": {True},                        # terminal: True (presence only)
 "2166_rehearsal": {"precheck_fail","not_issued","attempt_filled","attempt_unfilled","zero_day"},
 "2167_rehearsal": {"pre_fail","not_issued","filled_downgraded","unfilled","zero_downgraded",
                    "filled_verified","zero_verified"},
}
# --- sourced leg labels ---
LEG_SOURCES = {
 "2150_48enum": {"62","W4","PANIC"},                    # no formal code; PANIC aligned per 2163
 "formal_labels": {"正式09:32","FORMAL0932","FORMAL","formal"},  # 2149/2158,2154/2160,2169dry,2164key
 "panic_labels": {"PANIC","恐慌","panic"},
 "cold_labels": {"62","62冷门"},
}
PROBE = ["signal_id","date","code","leg","terminal"]
# 定版 declarations for probe-v0 terminal/leg domain found in sources: none.
# 2169 explicitly: terminal枚举取值域=未核实, leg码FORMAL/PANIC干跑标签未核实.
SPEC_DECLARED = {"terminal_probe_domain": None, "leg_formal_code": None}
DECISION = "B_维持未核实只记存在性" if not any(SPEC_DECLARED.values()) else "A_定首日可记值域"

def validate(row, ledger_label):
    """Existence-only: exactly probe5, leg/terminal present non-empty, leg matches
    ledger's declared dry label. Value legality NOT checked (unverified)."""
    if set(row) != set(PROBE): return "EXTRA_OR_MISSING_FIELD"
    for f in ("signal_id","date","code","leg","terminal"):
        v = row[f]
        if v is None or (isinstance(v,str) and v.strip()==""): return f"MISSING:{f}"
    if row["leg"] != ledger_label: return "LEG_MISMATCH"
    return "RECORDABLE_EXISTENCE_ONLY+UNVERIFIED_VALUE"

checks=[]
def ck(name, cond, extra=""):
    checks.append(cond); print(("PASS " if cond else "FAIL ")+name, extra)

all_term = set().union(*TERMINAL_SOURCES.values())
str_term = {v for v in all_term if isinstance(v,str)}
for k,v in TERMINAL_SOURCES.items(): print(f"SRC terminal {k}={sorted(map(str,v))}")
for k,v in LEG_SOURCES.items(): print(f"SRC leg {k}={sorted(v)}")
print(f"terminal distinct sourced values={len(all_term)} (str={len(str_term)} bool={len(all_term)-len(str_term)})")
# counterfactual: freezing 2144 4-set as closed domain rejects later sourced spellings
four = TERMINAL_SOURCES["2144_classify_2149_ring1_2158_signal"]
rejected = sorted(str(v) for v in all_term if v not in four)
print(f"COUNTERFACTUAL closed2144set rejects sourced variants n={len(rejected)} {rejected}")
ck("no定版 declaration for probe terminal/leg domain", not any(SPEC_DECLARED.values()))
ck("decision B existence-only", DECISION.startswith("B_"), DECISION)
ck("terminal spellings conflict (>1 source set, pairwise unequal)",
   len({frozenset(v) for v in TERMINAL_SOURCES.values()}) == len(TERMINAL_SOURCES))
ck("closed 2144 set would reject sourced variants", len(rejected) >= 10, f"n={len(rejected)}")
ck("48 leg enum has no formal code", not (LEG_SOURCES["2150_48enum"] & LEG_SOURCES["formal_labels"]))
ck("formal leg has >=4 competing labels", len(LEG_SOURCES["formal_labels"]) >= 4)
ck("panic leg has >=3 competing labels", len(LEG_SOURCES["panic_labels"]) >= 3)

base={"signal_id":"s1","date":"2026-12-14","code":"000001","leg":"FORMAL","terminal":"FILLED"}
cases=[
 ("formal FILLED existence", validate(base,"FORMAL"), "RECORDABLE_EXISTENCE_ONLY+UNVERIFIED_VALUE"),
 ("panic lowercase rehearsal spelling recorded unverified",
  validate({**base,"leg":"PANIC","terminal":"zero_day"},"PANIC"), "RECORDABLE_EXISTENCE_ONLY+UNVERIFIED_VALUE"),
 ("2167 downgraded spelling recorded unverified",
  validate({**base,"terminal":"filled_downgraded"},"FORMAL"), "RECORDABLE_EXISTENCE_ONLY+UNVERIFIED_VALUE"),
 ("2164 bool True presence recorded unverified",
  validate({**base,"terminal":True},"FORMAL"), "RECORDABLE_EXISTENCE_ONLY+UNVERIFIED_VALUE"),
 ("unknown WHATEVER recorded unverified(not legalised)",
  validate({**base,"terminal":"WHATEVER"},"FORMAL"), "RECORDABLE_EXISTENCE_ONLY+UNVERIFIED_VALUE"),
 ("missing terminal rejected", validate({**base,"terminal":None},"FORMAL"), "MISSING:terminal"),
 ("empty terminal rejected", validate({**base,"terminal":"  "},"FORMAL"), "MISSING:terminal"),
 ("missing leg rejected", validate({**base,"leg":None},"FORMAL"), "MISSING:leg"),
 ("leg mismatch rejected", validate(base,"PANIC"), "LEG_MISMATCH"),
 ("extra counted field rejected", validate({**base,"counted":1},"FORMAL"), "EXTRA_OR_MISSING_FIELD"),
]
for name, got, want in cases: ck(name, got==want, got)
print("TABLE first-day: record probe5 identity + terminal/leg presence + verbatim value flagged UNVERIFIED; "
      "do NOT validate enum legality, do NOT enter judging denominator, do NOT normalise spellings "
      "(normalisation map itself unverified); upgrade only when upstream定版升v1")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
