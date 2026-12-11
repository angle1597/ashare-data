#!/usr/bin/env python3
"""467: 462 four base standards vs SW L1 substitutability - LOCAL ONLY.
Sources: 452 sw_signal_map.csv/signals_pit.csv, 462 records_f002v.csv/composition20.csv.
Key audit: 452 csv has NO per-stock rows for other standards on the 204 SW-covered
stocks (only records count + sw_rows + menlei_last). So 204-stock consistency /
mapping ambiguity is NOT computable locally -> marked UNVERIFIED, no fabrication,
no external pull. Computable parts only are computed below.
"""
import csv, collections, hashlib, itertools, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
HF = os.path.abspath(os.path.join(HERE, "..", ".."))
P452 = os.path.join(HF, "helper-20261212-0707/452_sw_signal_map/sw_signal_map.csv")
P452S = os.path.join(HF, "helper-20261212-0707/452_sw_signal_map/signals_pit.csv")
P462 = os.path.join(HF, "helper-0727/462_sw_gap20/records_f002v.csv")
P462C = os.path.join(HF, "helper-0727/462_sw_gap20/composition20.csv")
FOUR = ["中国上市公司协会上市公司行业分类标准", "中证行业分类标准",
        "中证行业分类标准(旧)", "巨潮行业分类标准"]

def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

for p in [P452, P452S, P462, P462C]:
    print(f"SOURCE {os.path.relpath(p, HF)} bytes={os.path.getsize(p)} sha256={sha(p)}")

rows, sigs, rec, comp = read(P452), read(P452S), read(P462), read(P462C)
print(f"452_COLUMNS {list(rows[0].keys())}")
print(f"462_COLUMNS {list(rec[0].keys())}")
# --- field audit: is there any other-standard per-stock field for covered stocks?
other_std_cols = [c for c in rows[0] if any(k in c.lower() for k in
                  ["f002", "zhongzheng", "juchao", "assoc", "other_std", "std_"])]
print(f"FIELD_AUDIT 452_other_standard_columns={other_std_cols}")
print("FIELD_AUDIT 204_covered_other_standard_rows_local=ABSENT "
      "(only records_total_count + sw_rows + menlei_last per stock)")
print("UNVERIFIED consistency_204 / mapping_ambiguity_204 / agreement_rate_204: "
      "NOT_COMPUTABLE_LOCAL, requires per-stock F002V/F004V rows for 204 covered "
      "stocks (external pull of 204 stocks NOT done per instruction; blocker reported)")

cov = [r for r in rows if int(r["sw_rows"]) > 0]
unc = [r for r in rows if int(r["sw_rows"]) == 0]
print(f"COVERAGE stocks {len(cov)}/{len(rows)}={len(cov)/len(rows):.4f} uncovered={len(unc)}")
nsig_cov = sum(int(r["n_signals"]) for r in cov); nsig = sum(int(r["n_signals"]) for r in rows)
print(f"COVERAGE signals {nsig_cov}/{nsig}={nsig_cov/nsig:.4f}")
pit = [s for s in sigs if s["pit_menlei"]]
print(f"COVERAGE strict_PIT_signals {len(pit)}/{len(sigs)}={len(pit)/len(sigs):.4f}")
print("COVERAGE_GATE all<0.90 -> no industry conclusion")

menlei = collections.Counter(r["menlei_last"] for r in cov)
print(f"SW_L1 covered_distinct={len(menlei)} dist={dict(sorted(menlei.items(), key=lambda x:-x[1]))}")
print(f"SW_L1 largest={menlei.most_common(1)} share={menlei.most_common(1)[0][1]/len(cov):.4f}")
sw_rows_dist = collections.Counter(int(r["sw_rows"]) for r in cov)
print(f"SW_ROWS_PER_COVERED dist={dict(sorted(sw_rows_dist.items()))} total={sum(int(r['sw_rows']) for r in cov)}")
recs = [int(r["records"]) for r in cov]
other = [int(r["records"]) - int(r["sw_rows"]) for r in cov]
print(f"RECORDS_COVERED min={min(recs)} median={statistics.median(recs)} max={max(recs)} sum={sum(recs)}")
print(f"OTHER_ROWS_IMPLIED(records-sw_rows)_COVERED min={min(other)} median={statistics.median(other)} "
      f"max={max(other)} sum={sum(other)} dist={dict(sorted(collections.Counter(other).items()))}")
print("NOTE other_rows identity (which standards) UNVERIFIED for 204; count only")

# --- 462 gap-20: four base standards, the ONLY local per-row other-standard data
gap_codes = sorted(set(r["code"] for r in rec))
print(f"GAP20 codes={len(gap_codes)} records_rows={len(rec)} composition_rows={len(comp)}")
print(f"GAP20 overlap_with_204covered={len(set(gap_codes) & set(r['code'] for r in cov))} "
      f"(by construction 0: gap20 have no SW row, so no SW-vs-other pair exists locally)")
summary = []
for std in FOUR:
    sub = [r for r in rec if r["F002V"] == std]
    # latest row per stock (max VARYDATE) for mapping
    latest = {}
    for r in sub:
        if r["code"] not in latest or r["VARYDATE"] > latest[r["code"]]["VARYDATE"]:
            latest[r["code"]] = r
    f004 = collections.Counter(r["F004V"] for r in latest.values())
    codes_fmt = sorted(set((len(r["F003V"]), r["F003V"][:1]) for r in sub))
    vd = sorted(set(r["VARYDATE"] for r in sub))
    print(f"STD {std} rows={len(sub)} stocks={len(latest)}/20 F004V_distinct_latest={len(f004)} "
          f"F004V_dist={dict(sorted(f004.items(), key=lambda x:-x[1]))} "
          f"F003V_len_firstchar={codes_fmt} VARYDATE_distinct={len(vd)} range={vd[0]}..{vd[-1]}")
    summary.append((std, len(sub), len(latest), len(f004), vd[0], vd[-1]))
    globals()[f"latest_{FOUR.index(std)}"] = latest

# name overlap SW L1 (31 names, 452) vs each base standard F004V names (gap20)
sw_names = set(menlei)
for i, std in enumerate(FOUR):
    names = set(r["F004V"] for r in globals()[f"latest_{i}"].values())
    print(f"NAME_OVERLAP {std} F004V_names={sorted(names)} exact_overlap_with_SW31={sorted(names & sw_names)} "
          f"overlap={len(names & sw_names)}/{len(names)}={len(names & sw_names)/len(names):.4f}")

# cross-standard mapping ambiguity ON GAP20 ONLY (not 204, not SW): many-to-many check
for i, j in itertools.combinations(range(4), 2):
    a, b = globals()[f"latest_{i}"], globals()[f"latest_{j}"]
    common = sorted(set(a) & set(b))
    fwd = collections.defaultdict(set); bwd = collections.defaultdict(set); agree = 0
    for c in common:
        fwd[a[c]["F004V"]].add(b[c]["F004V"]); bwd[b[c]["F004V"]].add(a[c]["F004V"])
        agree += a[c]["F004V"] == b[c]["F004V"]
    print(f"MAP_GAP20 {FOUR[i]} -> {FOUR[j]} n={len(common)} exact_name_agree={agree}/{len(common)}={agree/len(common):.4f} "
          f"fwd_max_targets={max(len(v) for v in fwd.values())} fwd_ambiguous_cats={sum(1 for v in fwd.values() if len(v)>1)}/{len(fwd)} "
          f"bwd_max_sources={max(len(v) for v in bwd.values())} bwd_ambiguous_cats={sum(1 for v in bwd.values() if len(v)>1)}/{len(bwd)}")
    for k in sorted(fwd):
        if len(fwd[k]) > 1:
            print(f"  AMBIG fwd {k} -> {sorted(fwd[k])}")

# granularity arithmetic: even perfect name mapping cannot recover 31 SW L1 from <=7 F004V cats (gap20 observed)
print(f"GRANULARITY SW_L1_distinct_covered={len(menlei)} vs base_F004V_distinct_gap20="
      f"{[s[3] for s in summary]} (gap20-observed only; full-universe distinct UNVERIFIED)")
print("STRUCTURAL_NON_SUBSTITUTE F004V is top-level menlei of each standard; "
      "SW menlei_last likewise top level but 31-way vs observed 5-7-way on gap20; "
      "code systems disjoint (SW S+6digit vs assoc letter+2digit / CSI 8digit / cninfo Z+8digit, gap20 sample)")
print("CONCLUSION_LOCAL 204-stock consistency UNVERIFIED (rows absent); substitutability "
      "cannot be quantified on 204 from local files; gap20 shows coarse many-to-one "
      "granularity + near-zero exact-name overlap for assoc standard; coverage<90% no industry conclusion")

with open(os.path.join(HERE, "std_summary.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["standard", "rows_gap20", "stocks_gap20", "f004v_distinct_latest_gap20",
                "varydate_min", "varydate_max", "consistency_vs_sw_204"])
    for s in summary:
        w.writerow([*s, "UNVERIFIED_rows_absent_local"])
    w.writerow(["申银万国行业分类标准(SW)", sum(int(r["sw_rows"]) for r in cov), len(cov),
                len(menlei), min(r["sw_first"] for r in cov), max(r["sw_last"] for r in cov),
                "reference"])
print("WROTE std_summary.csv")
