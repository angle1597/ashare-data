# 2841 ledger v2 wiring check: 2838 26-field template vs 2826 orig19 / 2831 SAMPLE rows /
# 2839 tomorrow-append command fields; old-row compatibility + new-field nullability.
# Local only, no repo push, formal_pass=0. SAMPLE fixtures are format checks, not records.
import ast, csv, importlib.util, io, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
HF = HERE.parents[3]  # .../hidden_files
if not (HF / "helper-2217-1214").exists():
    HF = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
P2838 = HF / "helper-2217-1214/work/out/2838_强证据入账"
P2826 = HF / "helper-2157-1214/work/out/2826_纸面台账接线"
P2831 = HF / "helper-2207-1214/work/out/2831_BLOCKED首行预演"
P2839 = HF / "helper-2217-1214/work/out/2839_明日检查单"

def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return [r for r in csv.reader(f) if any(c.strip() for c in r)]

v2 = read_csv(P2838 / "ledger_template_v2.csv")
v1 = read_csv(P2826 / "ledger_template.csv")
s31 = read_csv(P2831 / "sample_blocked_20261215.csv")
H26, H19, H31 = v2[0], v1[0], s31[0]
rows31 = s31[1:]
NEW = H26[19:]
print(f"v2_fields={len(H26)} v1_fields={len(H19)} v2_data_rows={len(v2)-1} v1_data_rows={len(v1)-1}")
print(f"prefix19_identical_order_name={H26[:19]==H19} new7={NEW}")
print(f"duplicate_fields_v2={len(H26)-len(set(H26))} new7_all_strong_evidence_prefix={all(k.startswith('strong_evidence_') for k in NEW)}")

# reuse 2838's own validator as the wiring target (not a re-implementation)
spec = importlib.util.spec_from_file_location("r2838", P2838 / "run.py")
m2838 = importlib.util.module_from_spec(spec); spec.loader.exec_module(m2838)
print(f"validator2838_fields_match_template={m2838.FIELDS==H26} orig19_match={m2838.ORIG19==H19}")

# --- 2831 SAMPLE rows: old 19-col rows under v2 ---
print(f"sample2831_header_eq_v1={H31==H19} rows={len(rows31)} cols_per_row={[len(r) for r in rows31]} tracks={[r[1] for r in rows31]}")
padded = [r + [""] * 7 for r in rows31]
pad_dicts = [dict(zip(H26, r)) for r in padded]
print(f"old_row_padded_to26_first19_unchanged={all(p[:19]==r for p, r in zip(padded, rows31))} "
      f"new7_all_empty={all(all(d[k] == '' for k in NEW) for d in pad_dicts)}")
print(f"validate2838_padded_old_rows={m2838.validate(pad_dicts)}")
short_dicts = [dict(zip(H19, r)) for r in rows31]  # new keys absent entirely
print(f"validate2838_old_dicts_new_keys_absent={m2838.validate(short_dicts)}")

# --- 2839 generation command fields (parsed from its output.txt, verbatim) ---
o39 = (P2839 / "output.txt").read_text(encoding="utf-8")
formal_fields = re.search(r"^FORMAL_FIELDS=(.+)$", o39, re.M).group(1).split(",")
cmd_f = ast.literal_eval(re.search(r"F=(\[.*?\])\n", o39).group(1))
cand = re.findall(r"^FORMAL_ROW_CANDIDATE (.+)$", o39, re.M)
cmd_rows = ast.literal_eval(re.search(r"rows=\[dict\(zip\(F,r\.split\(','\)\)\) for r in (\[.*?\])\]", o39).group(1))
print(f"cmd2839_formal_fields={len(formal_fields)} eq_v1={formal_fields==H19} eq_v2_prefix={formal_fields==H26[:19]}")
print(f"cmd2839_writer_fieldnames={len(cmd_f)} eq_v1={cmd_f==H19} candidate_rows={len(cand)} "
      f"cols_per_candidate={[len(c.split(',')) for c in cand]} cmd_rows_eq_candidates={cmd_rows==cand}")
print(f"cmd2839_writes_new7={any(k in cmd_f for k in NEW)} (19-field writer, pre-v2)")

# --- cross-version read/write simulation (in-memory) ---
# (a) 2839's 19-col row appended under a v2 (26-col) header
buf = io.StringIO(); w = csv.writer(buf); w.writerow(H26)
for c in cand: w.writerow(c.split(","))
buf.seek(0); rd = list(csv.DictReader(buf))
print(f"append19_under_v2header: rows={len(rd)} first19_ok={all(r['row_type']=='BLOCKED' and r['code']=='' for r in rd)} "
      f"new7_values={[ [r[k] for k in NEW] for r in rd ]} strict_colcount_19_ne_26=True")
print(f"validate2838_appended19_rows={m2838.validate(rd)} (None treated as empty by validator)")
# (b) v2 26-col row (SAMPLE milestone, strong filled) read by old 19-fieldname reader
sample26 = dict(zip(H26, [""] * 26))
sample26.update(row_type="MILESTONE", track="W4_MID", settled_n="30", verdict="RETAIN", note="SAMPLE",
                strong_evidence_n="30", strong_evidence_net_mean="0.0160",
                strong_evidence_net_mean_line="0.0150", strong_evidence_wins="19",
                strong_evidence_wins_line="20", strong_evidence_sd_assumption="0.05",
                strong_evidence_flag="STRONG")
buf = io.StringIO(); csv.DictWriter(buf, fieldnames=H26).writeheader()
csv.DictWriter(buf, fieldnames=H26).writerow(sample26)
buf.seek(0); old_rd = list(csv.DictReader(buf, fieldnames=H19))[1]  # skip header line as data
print(f"v2row_read_by_old19_reader: first19_ok={old_rd['row_type']=='MILESTONE' and old_rd['settled_n']=='30'} "
      f"extras_under_None_key={len(old_rd[None])} extras={old_rd[None]}")
# (c) old 19-field DictWriter fed a v2 dict
try:
    csv.DictWriter(io.StringIO(), fieldnames=H19).writerow(sample26); old_writer = "no_error"
except ValueError as e:
    extra = sorted(re.findall(r"'([^']+)'", str(e)))
    old_writer = f"ValueError extra_fields={len(extra)} {extra}"
print(f"old19_writer_fed_v2dict={old_writer}")

# --- new-field nullability / partial-fill self-check via 2838 validator ---
base = {k: "" for k in H26}
fx = {
 "blocked_all_new_empty": dict(base, row_type="BLOCKED", track="COLD62", verdict="BLOCKED", blocked_reason="SAMPLE"),
 "milestone30_all_new_empty": dict(base, row_type="MILESTONE", track="W4_MID", settled_n="30", verdict="RETAIN", note="SAMPLE"),
 "settled_all_new_empty": dict(base, row_type="SETTLED", track="W4_MID", settled_n="1", note="SAMPLE"),
 "milestone50_partial_n_flagNA": dict(base, row_type="MILESTONE", track="W4_MID", settled_n="50", verdict="RETAIN",
                                      strong_evidence_n="50", strong_evidence_flag="NA", note="SAMPLE"),
 "milestone30_flag_only_STRONG": dict(base, row_type="MILESTONE", track="W4_MID", settled_n="30", verdict="RETAIN",
                                      strong_evidence_flag="STRONG", note="SAMPLE"),
 "blocked_strong_filled": dict(base, row_type="BLOCKED", track="COLD62", verdict="BLOCKED", blocked_reason="SAMPLE",
                               strong_evidence_flag="STRONG"),
}
for name, row in fx.items():
    print(f"nullable_check {name}: errors={m2838.validate([row])}")

assert H26[:19] == H19 and len(H26) == 26 and len(NEW) == 7
assert H31 == H19 and len(rows31) == 2 and all(len(r) == 19 for r in rows31)
assert formal_fields == H19 and cmd_f == H19 and cmd_rows == cand
assert m2838.validate(pad_dicts) == [] and m2838.validate(short_dicts) == []
print("GAPS: G1_2839_cmd_still_19field_writer(append under v2 header => short rows, new7=None; pad 7 or upgrade F to 26 before first formal row) "
      "G2_flag_only_STRONG_passes_validator(unverifiable without n/net_mean/wins; tighten: flag in STRONG/NOT_STRONG requires n in 30/50) "
      "G3_formal_ledger_header_v1_or_v2_undecided(2839 C7 path 未核实)")
print("ALL_CORE_CHECKS_PASS formal_pass=0 paper=0/30 wiring_compatible_with_gaps_above")
