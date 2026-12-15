"""4845: 4840 declaration template (23 fields) vs 62 ledger (4825, 10 fields) alignment check.
Check only, no booking, paper 0/30, formal_pass=0. Field lists are parsed from the
source files (4840 declaration_template.csv; 4825 output.txt fields= line), never hand-counted.
Semantic mapping below is the judgement under test; the script validates that every parsed
field is classified exactly once and computes all counts/coverage from the parsed lists.
"""
import csv, hashlib, os, sys
from pathlib import Path

HOME = Path.home()
DECL_CSV = HOME / "workspace/goals/goal-4/hidden_files/helper-0637-1216/4840_item/declaration_template.csv"
LEDGER62_SRC = HOME / "workspace/goals/goal-4/hidden_files/helper-20261216-0607/4825_item/output.txt"
OUT_DIR = Path(__file__).resolve().parent

for p in (DECL_CSV, LEDGER62_SRC):
    if not p.exists():
        print(f"HOLD missing_source={p} formal_pass=0 paper=0/30")
        sys.exit(2)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

# --- parse declaration fields from csv ---
with DECL_CSV.open(newline="", encoding="utf-8") as f:
    decl_rows = list(csv.DictReader(f))
decl_fields = [r["field"].strip() for r in decl_rows]
decl_meta = {r["field"].strip(): r for r in decl_rows}

# --- parse 62 ten fields from 4825 output.txt fields= line ---
ledger_fields = None
for line in LEDGER62_SRC.read_text(encoding="utf-8").splitlines():
    if line.startswith("fields="):
        ledger_fields = [x.strip() for x in line[len("fields="):].split(",") if x.strip()]
        break
assert ledger_fields, "4825 fields= line not found"

# --- semantic mapping (judgement; coverage validated against parsed lists) ---
# category: exact=完全对应, approx=语义近似需声明(复合派生), decl_only=声明独有, ledger_only=62独有
# decl_field -> (category, ledger_counterpart_or_derived_target, note)
DECL_MAP = {
 "declaration_version": ("decl_only", "", "治理版本;62十字段无版本位"),
 "ledger_header_version": ("decl_only", "", "值=4836-28col,与62十字段表头不一致,套用62须新版本声明(未核实)"),
 "candidate": ("decl_only", "", "枚举548|632不含62,62入账会被拒,须扩枚举/升版(缺口冲突)"),
 "date": ("exact", "date", "同义;声明更严YYYY-MM-DD,62演练曾用SYNTHETIC"),
 "code": ("exact", "code", "同义;声明更严6位主板,62演练曾用SYN001合成码"),
 "direction": ("exact", "direction", "buy|sell同义"),
 "point_in_time_isST": ("decl_only", "", "62缺此字段:点时isST无处落,缺失须fail-closed(关键缺口)"),
 "bps_denominator": ("approx", "slippage_pct", "复合派生slippage_pct之一;仅p0927允许bps/100,旧bps分母未核实"),
 "bps_sign_semantics": ("approx", "slippage_pct", "复合派生之一;adverse_positive|raw_signed_return,旧bps符号未核实"),
 "bps_value": ("approx", "slippage_pct", "复合派生之一;bps单位,非百分点,封板可空"),
 "conversion": ("approx", "slippage_pct", "复合派生之一;符号变换后bps/100=百分点"),
 "p0927": ("exact", "p0927", "滑点分母价同义;声明另加时点/来源字段"),
 "p0927_time": ("decl_only", "", "62缺时点字段,09:27口径无处声明(缺口)"),
 "p0927_source": ("decl_only", "", "62缺价格源字段(缺口)"),
 "p0932": ("exact", "p0932", "审计/成交时点价同义;声明另加时点/来源"),
 "p0932_time": ("decl_only", "", "62缺时点字段(缺口)"),
 "p0932_source": ("decl_only", "", "62缺价格源字段(缺口)"),
 "fill_price": ("exact", "fill_price", "同义;封板声明留空/62为None,均非0,slippage=NA"),
 "fill_source": ("decl_only", "", "62缺成交来源:4825以p0932代理fill,代理性质在十字段内丢失(缺口)"),
 "fill_time": ("decl_only", "", "62缺成交时点字段(缺口)"),
 "sealed_deferred": ("exact", "sealed_deferred", "0|1同义;1则NA不入账不计腿"),
 "declarer": ("decl_only", "", "治理:声明人,62无此位"),
 "declared_at": ("decl_only", "", "治理:入账前声明时点,62无此位"),
}
# ledger_field -> (category, decl_counterpart, note)
LEDGER_MAP = {
 "date": ("exact", "date", ""),
 "code": ("exact", "code", ""),
 "direction": ("exact", "direction", ""),
 "signal_price": ("ledger_only", "", "声明无此字段:信号价仅审计、非滑点分母;若需审计留痕为声明侧缺口"),
 "p0927": ("exact", "p0927", ""),
 "p0932": ("exact", "p0932", ""),
 "fill_price": ("exact", "fill_price", ""),
 "slippage_pct": ("approx", "bps_denominator+bps_sign_semantics+bps_value+conversion",
                  "声明无同名字段,由4个bps字段复合派生;百分点单位(0.10=0.10%),非小数0.0010,勿与bps混(100倍风险)"),
 "sealed_deferred": ("exact", "sealed_deferred", ""),
 "downgrade_mark": ("ledger_only", "", "声明无此字段:派生量,未舍入slippage_pct严格>0.15才记1,不得由声明人自填"),
}

# --- validate coverage: every parsed field classified exactly once, no extras ---
assert set(DECL_MAP) == set(decl_fields), (set(decl_fields) ^ set(DECL_MAP))
assert set(LEDGER_MAP) == set(ledger_fields), (set(ledger_fields) ^ set(LEDGER_MAP))
assert len(decl_fields) == len(set(decl_fields)) and len(ledger_fields) == len(set(ledger_fields))
# exact pairs must be mutual and same-name
for d, (cat, tgt, _) in DECL_MAP.items():
    if cat == "exact":
        assert tgt == d and LEDGER_MAP[tgt][0] == "exact" and LEDGER_MAP[tgt][1] == d, d
# approx decl fields must all target a ledger approx field
for d, (cat, tgt, _) in DECL_MAP.items():
    if cat == "approx":
        assert LEDGER_MAP[tgt][0] == "approx", d

from collections import Counter
dc, lc = Counter(v[0] for v in DECL_MAP.values()), Counter(v[0] for v in LEDGER_MAP.values())
n_decl, n_led = len(decl_fields), len(ledger_fields)
assert sum(dc.values()) == n_decl and sum(lc.values()) == n_led
assert dc["exact"] == lc["exact"]

# --- source-derived conflict checks (parsed, not assumed) ---
cand_allowed = decl_meta["candidate"]["allowed_or_format"]
cand_excludes_62 = "62" not in [x.strip() for x in cand_allowed.split("|")]
header_val = decl_meta["ledger_header_version"]["allowed_or_format"]
assert cand_excludes_62, cand_allowed
assert "signal_price" not in decl_fields and "downgrade_mark" not in decl_fields
assert "slippage_pct" not in decl_fields and "point_in_time_isST" not in ledger_fields
assert all(decl_meta[f]["required"].strip() == "1" for f in decl_fields)

unmapped_decl = [f for f in decl_fields if DECL_MAP[f][0] == "decl_only"]
unmapped_led = [f for f in ledger_fields if LEDGER_MAP[f][0] == "ledger_only"]
mapped_decl = n_decl - len(unmapped_decl)   # exact + approx
mapped_led = n_led - len(unmapped_led)

# --- write mapping.csv ---
with (OUT_DIR / "mapping.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["side", "field", "category", "counterpart", "note"])
    for fld in decl_fields:
        cat, tgt, note = DECL_MAP[fld]
        w.writerow(["declaration_4840", fld, cat, tgt, note])
    for fld in ledger_fields:
        cat, tgt, note = LEDGER_MAP[fld]
        w.writerow(["ledger62_4825", fld, cat, tgt, note])

print("HELPER 4845 declaration-template(4840) vs 62-ledger(4825) field alignment, check-only no booking")
print(f"source_decl={DECL_CSV} sha256={sha(DECL_CSV)}")
print(f"source_ledger62={LEDGER62_SRC} sha256={sha(LEDGER62_SRC)}")
print(f"decl_fields={n_decl} ledger62_fields={n_led} decl_required={sum(1 for f in decl_fields if decl_meta[f]['required'].strip()=='1')}")
for fld in decl_fields:
    cat, tgt, note = DECL_MAP[fld]
    print(f"decl {fld} category={cat} counterpart={tgt or '-'} note={note}")
for fld in ledger_fields:
    cat, tgt, note = LEDGER_MAP[fld]
    print(f"ledger62 {fld} category={cat} counterpart={tgt or '-'} note={note}")
print(f"counts decl exact={dc['exact']} approx={dc['approx']} decl_only={dc['decl_only']}")
print(f"counts ledger62 exact={lc['exact']} approx={lc['approx']} ledger_only={lc['ledger_only']}")
print(f"coverage decl_mapped={mapped_decl}/{n_decl}={mapped_decl/n_decl:.4f} ledger62_mapped={mapped_led}/{n_led}={mapped_led/n_led:.4f}")
print(f"unmapped_decl_only={','.join(unmapped_decl)}")
print(f"unmapped_ledger62_only={','.join(unmapped_led)}")
print(f"conflict candidate_allowed={cand_allowed} excludes_62={int(cand_excludes_62)} ledger_header_version={header_val} vs ledger62_cols={n_led}")
print("units slippage_pct=percent_points(0.10 means 0.10%) bps_value=bps adverse_bps/100=slippage_pct only if denominator=p0927 after sign transform; legacy_bps_denominator=unverified legacy_bps_sign=unverified")
print("gaps_62_missing=point_in_time_isST,p0927_time,p0927_source,p0932_time,p0932_source,fill_source,fill_time,declaration_version,ledger_header_version,candidate,declarer,declared_at,bps_declaration(4 fields)")
print("gaps_declaration_missing=signal_price(audit-only),downgrade_mark(derived,strict>0.15 unrounded),slippage_pct(derived via bps composite)")
print("paper_62=0/30 booked=0 check_only=1 formal_pass=0 strategy_return_tested=0")
print("ALL_ASSERTIONS=PASS")
