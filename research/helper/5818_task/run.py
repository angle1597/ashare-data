#!/usr/bin/env python3
"""5818 三候选脆弱性统一总表3: parse 5810/5811/5812/5808/5813 reports+outputs,
assert known anchors, print one summary table. Summary only, formal_pass=0."""
import re, pathlib, sys
WS = pathlib.Path.home() / "workspace"
def read(p):
    f = WS / p
    return f.read_text(encoding="utf-8") if f.exists() else ""
r5810, o5810 = read("5810_task/report.md"), read("5810_task/output.txt")
r5811, o5811 = read("5811_task/report.md"), read("5811_task/output.txt")
r5812, o5812 = read("5812_task/report.md"), read("5812_task/output.txt")
r5808 = read("5808_task/report.md")
r5813 = read("5813_task/report.md")
for name, t in [("5810",r5810),("5811",r5811),("5812",r5812),("5808",r5808),("5813",r5813)]:
    print(f"SOURCE {name}_task/report.md present={bool(t)} chars={len(t)}")

def grab(pat, text, label):
    m = re.search(pat, text)
    if not m:
        print(f"UNVERIFIED {label}: pattern not found -> 未核实"); return None
    return m.groups() if len(m.groups()) > 1 else m.group(1)

# 62 (5812 joint original pool + pool-delete cross anchor; 5808 concentration)
j62  = grab(r"原池 \*\*(\d\.\d{4})/(\d\.\d{4})/(\d\.\d{4})\*\*", r5812, "62 joint triple")
d62  = grab(r"池删交叉锚 (\d\.\d{4})/(\d\.\d{4})/(\d\.\d{4})", r5812, "62 delete triple")
p62b = grab(r"B broad（主臂，30 表混合）(\d\d\.\d\d) 分位", r5812, "62 pct broad")
p62j = grab(r"joint_elig 池：B \*\*(\d\d\.\d\d) 分位\*\*", r5812, "62 pct joint_elig")
# 548 (5810 output anchors; 5808 joint pct; 5810 paired pct)
j548 = grab(r"ASSERT joint anchors (\d\.\d{4})/(\d\.\d{4})/(\d\.\d{4})", o5810, "548 joint triple")
d548 = grab(r"DelA_delOcc_cluster8 anchors (\d\.\d{4})/(\d\.\d{4})/(\d\.\d{4})", o5810, "548 delA triple")
p548 = grab(r"B broad (\d\d\.\d\d)分位\(2/1000\)", r5808, "548 joint pct")
p548pair = grab(r"配对 (\d\d\.\d\d) 与对中位 (\d\d\.\d\d)", r5810, "548 delA paired/vs-med pct")
# 632 (5811 joint + delete-month triples; 5808 joint pct; 5811 del-month pct range)
j632 = grab(r"联合 26 笔 (\d\.\d{4})/(\d\.\d{4})/(\d\.\d{4})", r5811, "632 joint triple")
d632 = grab(r"删整月 22 笔 (\d\.\d{4})/(\d\.\d{4})/(\d\.\d{4})", r5811, "632 del-month triple")
p632 = grab(r"B broad (\d\d\.\d\d)分位\(188/1000\)", r5808, "632 joint pct")
p632del = grab(r"分位 (\d\d\.\d\d)–(\d\d\.\d\d)", r5811, "632 del-month pct range")
top632 = grab(r"删 top1（不替补、容量重算）终值=[\d.]+/[\d.]+/\*\*(\d\.\d{4})\*\*", r5811, "632 del-top1 after del-month")
# paper legs (5813)
paper = grab(r"三账纸面各 (\d+/\d+)", r5813, "paper legs")
# concentration substrings
conc = {
 "62_sh605058_sumnet337.52": "337.52%" in r5808,
 "548_2022log0.7711": "0.7711" in r5808,
 "548_delA_top3tables73.08": "73.08%" in r5810,
 "632_top3poslog0.6565": "0.6565" in r5811,
 "632_backseg0.9279": "0.9279" in r5811,
}
for k, v in conc.items(): print(f"CONC {k} found={v}")

# --- anchor asserts (known anchors from task) ---
assert j62 and j62[2] == "1.0177", j62
assert p62b == "67.80" and p62j == "70.30", (p62b, p62j)
assert j548 and j548[2] == "2.1157", j548
assert d548 and d548[2] == "1.7724", d548
assert p548pair and p548pair[0] == "94.40" and p548pair[1] == "97.00", p548pair
assert j632 and j632[2] == "1.2482", j632
assert d632 and d632[2] == "1.0381", d632
assert p632del and p632del[0] == "76.30", p632del
assert paper == "0/30", paper
assert all(conc.values()), conc
print("ASSERT anchors OK: 62 joint@1%=1.0177 pct 67.80/70.30; 548 joint=2.1157 delA=1.7724 paired=94.40; "
      "632 joint=1.2482 del-month=1.0381 pct-del-lo=76.30; paper each 0/30")

def tri(t): return "/".join(t) if t else "未核实"
print("\nTABLE 5818 (costs 0.25%/0.5%/1%; pct @1% unless noted)")
print(f"62  | joint {tri(j62)} | del-sh605058(pool) {tri(d62)} | pct B-broad {p62b} joint_elig {p62j} (5812, orig pool) "
      f"| conc sh605058 4 trades sum_net 337.52%, 322 trades all 2024-2026 (5808) | paper {paper} | HOLD")
print(f"548 | joint {tri(j548)} | del-clusterA {tri(d548)} | pct joint B-broad {p548} (5808); delA paired {p548pair[0]} vs-med {p548pair[1]} (5810) "
      f"| conc 2022 log share 0.7711 (5808); delA pct-gap top3 tables 73.08% (5810); Bonferroni p capped 1 | paper {paper} | HOLD")
print(f"632 | joint {tri(j632)} | del-2024-02-month {tri(d632)} | pct joint B-broad {p632} (5808); del-month range {p632del[0]}-{p632del[1]} (5811/5806, A_broad@1%={p632del[0]}) "
      f"| conc del-month top3 pos-log 0.6565, del-top1@1% {top632}, back-seg@1% 0.9279 (5811) | paper {paper} | HOLD")
print("formal_pass=0 (summary only, no new pass claim)")
sys.exit(0)
