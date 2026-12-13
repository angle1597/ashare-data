#!/usr/bin/env python3
"""1768: parse/validate 1763 upstream, output N01-N22 per-cell composition.
Record only, pending freeze before 12-14. No ruling, no pass claim.
Upstream: ../1763.txt and ../1763_out.txt (relative to this script)."""
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
UP_TXT = HERE.parent / "1763.txt"
UP_OUT = HERE.parent / "1763_out.txt"
REPORT = HERE / "report.md"

checks = []
def check(name, ok):
    checks.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'} {name}")

txt = UP_TXT.read_text(encoding="utf-8") if UP_TXT.exists() else ""
out = UP_OUT.read_text(encoding="utf-8") if UP_OUT.exists() else ""
report = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""

print(f"upstream_1763_txt={UP_TXT.name} present={str(UP_TXT.exists()).lower()}")
print(f"upstream_1763_out={UP_OUT.name} present={str(UP_OUT.exists()).lower()}")

# --- parse 1758 matrix reproduced in 1763.txt ---
header_m = re.search(r"\| 共同点 \|(.+)\|", txt)
fields = []
if header_m:
    fields = [c.strip() for c in header_m.group(1).strip().strip("|").split("|")]
    fields = [re.sub(r"^\d+\s+", "", f).strip() for f in fields]

matrix = {}  # C -> list of 9 symbols
for line in txt.splitlines():
    m = re.match(r"\| (C[1-5]) \| (.+) \|$", line.strip())
    if m:
        cells = [c.strip() for c in m.group(2).split("|")]
        if len(cells) == 9 and all(c in "●○◐—" for c in cells):
            matrix[m.group(1)] = cells
commons = [f"C{i}" for i in range(1, 6)]

# --- parse N01-N22 rows in 1763.txt ---
nrows = []
for line in txt.splitlines():
    m = re.match(r"\| (N\d\d) \| (C[1-5]) \| (\d) \| `([^`]+)` \| ([○◐—])([^|]*)\|", line.strip())
    if m:
        nrows.append(dict(nid=m.group(1), common=m.group(2), col=int(m.group(3)),
                          field=m.group(4), symbol=m.group(5), symbol_label=m.group(6).strip(),
                          pending="☐ 待勾选（12-14前冻结）" in line))

# --- parse 1763_out.txt summary lines ---
def out_int(pat):
    m = re.search(pat, out)
    return int(m.group(1)) if m else None

up_checks = re.search(r"checks (\d+)/(\d+) PASS", out)
print(f"upstream_checks={up_checks.group(1)}/{up_checks.group(2)}" if up_checks else "upstream_checks=未核实")
print(f"common={len(matrix)} fields={len(fields)} cells={sum(len(v) for v in matrix.values())}")
print("fields=" + " | ".join(f"{i+1}:{f}" for i, f in enumerate(fields)))

all_cells = [s for c in commons for s in matrix.get(c, [])]
sym_total = Counter(all_cells)
for s in "●○◐—":
    print(f"cell {s}={sym_total[s]}")

row_direct = [matrix[c].count("●") for c in commons]
row_nondirect = [9 - d for d in row_direct]
col_direct = [sum(1 for c in commons if matrix[c][j] == "●") for j in range(9)]
col_nondirect = [5 - d for d in col_direct]
print(f"direct_by_common={row_direct} sum={sum(row_direct)}")
print(f"nondirect_by_common={row_nondirect} sum={sum(row_nondirect)}")
print(f"direct_by_field={col_direct} sum={sum(col_direct)}")
print(f"nondirect_by_field={col_nondirect} sum={sum(col_nondirect)}")
zero_direct = [c for c, d in zip(commons, row_direct) if d == 0]
print(f"zero_direct_common={','.join(zero_direct)} nondirect_zero_rows={sum(row_nondirect[commons.index(c)] for c in zero_direct)}")

# row / column symbol composition
def sym_str(counter):
    return "+".join(f"{s}{counter[s]}" for s in "●○◐—" if counter[s]) or "无"

print("row_composition:")
for c in commons:
    cnt = Counter(matrix[c])
    print(f"  {c} direct={cnt['●']} nondirect={9-cnt['●']} symbols={sym_str(cnt)} nondirect_share={9-cnt['●']}/22")
print("col_composition:")
for j in range(9):
    cnt = Counter(matrix[c][j] for c in commons)
    print(f"  field{j+1} {fields[j]} direct={cnt['●']} nondirect={5-cnt['●']} symbols={sym_str(cnt)} nondirect_share={5-cnt['●']}/22")

# --- per-cell composition N01-N22 ---
# ranks within row-nondirect sequence and column-nondirect sequence
row_seen, col_seen = Counter(), Counter()
print("per_cell_N01_N22:")
per_cell_ok = []
for r in nrows:
    c, j, s = r["common"], r["col"] - 1, r["symbol"]
    row_seen[c] += 1
    col_seen[j] += 1
    rcnt = Counter(matrix[c])
    ccnt = Counter(matrix[x][j] for x in commons)
    r["row_rank"], r["col_rank"] = row_seen[c], col_seen[j]
    ok = (matrix[c][j] == s and s != "●" and r["field"] == fields[j]
          and 1 <= r["row_rank"] <= row_nondirect[commons.index(c)]
          and 1 <= r["col_rank"] <= col_nondirect[j] and r["pending"])
    per_cell_ok.append(ok)
    print(f"  {r['nid']} {c}x{r['col']} {r['field']} {s}{r['symbol_label']} "
          f"row[direct={rcnt['●']} nondirect={9-rcnt['●']} symbols={sym_str(rcnt)} rank={r['row_rank']}/{9-rcnt['●']} share={(9-rcnt['●'])}/22] "
          f"col[direct={ccnt['●']} nondirect={5-ccnt['●']} symbols={sym_str(ccnt)} rank={r['col_rank']}/{5-ccnt['●']} share={(5-ccnt['●'])}/22] "
          f"cell_share=1/22_of_nondirect 1/45_of_matrix 1/{sym_total[s]}_of_symbol_{s} "
          f"zero_direct_row={str(rcnt['●']==0).lower()} pending_tick=yes")

share_sum = sum(Fraction(1, 22) for _ in nrows)
sym_share_sum = sum(Fraction(sym_total[s], 22) for s in "○◐—")
print(f"per_cell_share_sum={share_sum} symbol_share_sum={sym_share_sum}")
print(f"pending_tick_count={sum(1 for r in nrows if r['pending'])}/{len(nrows)}")

# --- checks ---
check("upstream_1763_txt_present", UP_TXT.exists() and len(txt) > 0)
check("upstream_1763_out_present", UP_OUT.exists() and len(out) > 0)
check("upstream_checks_49_49", bool(up_checks) and up_checks.group(1) == up_checks.group(2) == "49")
check("upstream_out_counts_match",
      out_int(r"cell ●=(\d+)") == sym_total["●"] and out_int(r"cell ○=(\d+)") == sym_total["○"]
      and out_int(r"cell ◐=(\d+)") == sym_total["◐"] and out_int(r"cell —=(\d+)") == sym_total["—"])
check("matrix_5x9_45", len(matrix) == 5 and len(fields) == 9 and len(all_cells) == 45)
check("nondirect_22_sequential_unique",
      [r["nid"] for r in nrows] == [f"N{i:02d}" for i in range(1, 23)])
check("symbol_split_4_2_16", (sym_total["○"], sym_total["◐"], sym_total["—"]) == (4, 2, 16))
check("direct_23_nondirect_22_total45",
      sym_total["●"] == 23 and len(nrows) == 22 and sym_total["●"] + len(nrows) == 45)
check("row_nondirect_4_0_0_9_9", row_nondirect == [4, 0, 0, 9, 9] and sum(row_nondirect) == 22)
check("col_nondirect_2_2_2_2_3_3_3_3_2", col_nondirect == [2, 2, 2, 2, 3, 3, 3, 3, 2] and sum(col_nondirect) == 22)
check("row_direct_complement_9", all(d + n == 9 for d, n in zip(row_direct, row_nondirect)))
check("col_direct_complement_5", all(d + n == 5 for d, n in zip(col_direct, col_nondirect)))
check("zero_direct_C4_C5_18_of_22", zero_direct == ["C4", "C5"] and sum(row_nondirect[3:]) == 18)
check("half_pending_only_C4_8_9",
      [(r["common"], r["col"]) for r in nrows if r["symbol"] == "◐"] == [("C4", 8), ("C4", 9)])
check("per_cell_shares_sum_1", share_sum == 1 and sym_share_sum == 1)
check("all_pending_tick_22", len(nrows) == 22 and all(r["pending"] for r in nrows))
for r, ok in zip(nrows, per_cell_ok):
    check(f"per_cell:{r['nid']}", ok)
check("report_present", bool(report))
check("report_p2_na_unverified", "P2固定表" in report and "N/A" in report and "未核实" in report)
check("report_all_N01_N22", all(f"N{i:02d}" in report for i in range(1, 23)))
check("report_counts_match_output",
      all(s in report for s in ["4/0/0/9/9", "2/2/2/2/3/3/3/3/2", "○4", "◐2", "—16", "18/22", "23", "45"]))
check("report_only_record_pending_freeze",
      "只记录待12-14前冻结" in report and "不替裁定" in report and "不判定就绪" in report)
check("report_no_pass_claim", "不报过线" in report and "过线候选" not in report.replace("不报过线", ""))
check("report_pending_tick_22", report.count("☐ 待勾选（12-14前冻结）") >= 22)

passed = sum(1 for _, ok in checks if ok)
print(f"checks {passed}/{len(checks)} PASS")
raise SystemExit(0 if passed == len(checks) else 1)
