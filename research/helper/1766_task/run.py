#!/usr/bin/env python3
"""1756: binding composition of the 13 days in 1751 (amt 8 / off60 4 / r20 1).

Description only. No new parameters, no threshold sweep, no passing verdict.
Input: ~/workspace/1751_task/output.txt PRE13PCT1751 lines (parsed and
checked when present); the 13 rows are also embedded below exactly as
printed by 1751 (pct/slack at 4dp) so the script reruns standalone.
Slack definitions inherited verbatim from 1751: slack_r20=pct_r20-0.6,
slack_amt=0.2-pct_amt, slack_off60=0.2-pct_off60; binding = argmin slack.
"""
import os
import re
import statistics as st
from collections import Counter

# seq, date, signal, gate, run_idx, pct_r20, pct_amt, pct_off60, binding(1751)
ROWS = [
    (629, "2024-03-28", "2024-03-27", "off", 0, 0.8366, 0.1035, 0.1251, "off60"),
    (630, "2024-03-29", "2024-03-28", "off", 0, 0.7437, 0.1122, 0.0925, "amt"),
    (632, "2024-04-02", "2024-04-01", "on", 1, 0.7607, 0.1199, 0.0692, "amt"),
    (633, "2024-04-03", "2024-04-02", "on", 1, 0.7676, 0.1133, 0.0644, "amt"),
    (634, "2024-04-08", "2024-04-03", "on", 1, 0.7776, 0.1071, 0.0669, "amt"),
    (635, "2024-04-09", "2024-04-08", "off", 1, 0.6472, 0.1017, 0.0483, "r20"),
    (688, "2024-07-04", "2024-07-03", "off", 2, 0.8024, 0.0660, 0.1293, "off60"),
    (689, "2024-07-05", "2024-07-04", "off", 2, 0.8406, 0.0623, 0.1318, "off60"),
    (690, "2024-07-08", "2024-07-05", "off", 2, 0.9544, 0.0764, 0.1794, "off60"),
    (692, "2024-07-10", "2024-07-09", "off", 3, 0.8061, 0.1673, 0.0847, "amt"),
    (838, "2025-03-04", "2025-03-03", "on", 4, 0.8771, 0.1891, 0.0012, "amt"),
    (839, "2025-03-05", "2025-03-04", "on", 4, 0.8511, 0.1792, 0.0012, "amt"),
    (849, "2025-03-19", "2025-03-18", "on", 5, 0.9060, 0.1831, 0.0094, "amt"),
]
ITEMS = ["r20", "amt", "off60"]


def slacks(r):
    return {"r20": round(r[5] - 0.6, 4), "amt": round(0.2 - r[6], 4),
            "off60": round(0.2 - r[7], 4)}


def pcts(r):
    return {"r20": r[5], "amt": r[6], "off60": r[7]}


# --- anchor check against local 1751 output when present ---
src = os.path.expanduser("~/workspace/1751_task/output.txt")
src_status = "absent_embedded_only"
if os.path.exists(src):
    txt = open(src, encoding="utf-8").read()
    assert "ANCHOR1751" in txt and "IDENTITY1751" in txt
    assert txt.count("match=False") == 0, "1751 output has match=False"
    assert "binding_counts13={'amt': 8, 'off60': 4, 'r20': 1}" in txt
    parsed = {}
    for line in txt.splitlines():
        if line.startswith("PRE13PCT1751"):
            d = dict(re.findall(r"(\w+)=([^\s]+)", line))
            parsed[int(re.search(r" seq(\d+) ", line).group(1))] = d
    assert len(parsed) == 13, len(parsed)
    for r in ROWS:
        d = parsed[r[0]]
        assert d["date"] == r[1] and d["signal"] == r[2] and d["gate"] == r[3]
        assert int(d["run_idx"]) == r[4] and d["binding"] == r[8]
        assert abs(float(d["pct_r20"]) - r[5]) < 1e-9
        assert abs(float(d["pct_amt"]) - r[6]) < 1e-9
        assert abs(float(d["pct_off60"]) - r[7]) < 1e-9
        s = slacks(r)
        for it in ITEMS:
            assert abs(float(d["slack_" + it]) - s[it]) < 5e-5, (r[0], it)
        assert abs(float(d["min_slack"]) - min(s.values())) < 5e-5
    src_status = "parsed_13_PRE13PCT1751_lines_all_match"
print(f"SOURCE1756 input=~/workspace/1751_task/output.txt status={src_status} "
      f"rows=13 precision=pct/slack_4dp_as_printed_by_1751")

days = []
for r in ROWS:
    s = slacks(r)
    order = sorted(ITEMS, key=lambda it: s[it])
    assert order[0] == r[8], (r, order)
    assert all(v > 0 for v in s.values())
    days.append(dict(seq=r[0], date=r[1], signal=r[2], gate=r[3], run=r[4],
                     pct=pcts(r), slack=s, order=order, binding=order[0],
                     s1=s[order[0]], s2=s[order[1]], s3=s[order[2]],
                     gap21=round(s[order[1]] - s[order[0]], 4),
                     gap32=round(s[order[2]] - s[order[1]], 4),
                     ratio12=s[order[0]] / s[order[1]]))

counts = Counter(d["binding"] for d in days)
assert counts == {"amt": 8, "off60": 4, "r20": 1}, counts
mins = [d["s1"] for d in days]
assert abs(st.mean(mins) - 0.0546) < 5e-5 and abs(st.median(mins) - 0.0682) < 5e-5
assert min(days, key=lambda d: d["s1"])["seq"] == 838
assert max(days, key=lambda d: d["s1"])["seq"] == 634
print(f"ANCHOR1756 binding_counts={dict(counts)} must=amt8/off60_4/r20_1 "
      f"min_slack_mean={st.mean(mins):+.4f} must=+0.0546 "
      f"min_slack_median={st.median(mins):+.4f} must=+0.0682 "
      f"min_seq838_max_seq634=True all_slack_positive=True match=True")

for i, d in enumerate(days, 1):
    print(f"DAY1756 k={i}/13 seq{d['seq']} date={d['date']} signal={d['signal']} "
          f"gate={d['gate']} run_idx={d['run']} binding={d['binding']} "
          f"order={'<'.join(d['order'])} "
          + " ".join(f"pct_{it}={d['pct'][it]:.4f},slack_{it}={d['slack'][it]:+.4f}"
                     for it in ITEMS)
          + f" s1={d['s1']:+.4f} s2={d['s2']:+.4f} s3={d['s3']:+.4f} "
            f"gap21={d['gap21']:+.4f} gap32={d['gap32']:+.4f} "
            f"s1_over_s2={d['ratio12']:.4f} second={d['order'][1]}")

total_min = sum(mins)
for b in ["amt", "off60", "r20"]:
    g = [d for d in days if d["binding"] == b]
    others = [it for it in ITEMS if it != b]
    line = (f"GROUP1756 binding={b} k={len(g)} share13={len(g)/13:.4f} "
            f"seqs={[d['seq'] for d in g]} dates={[d['date'] for d in g]} "
            f"gate_on={sum(d['gate']=='on' for d in g)} "
            f"gate_off={sum(d['gate']=='off' for d in g)} "
            f"year2024={sum(d['date'][:4]=='2024' for d in g)} "
            f"year2025={sum(d['date'][:4]=='2025' for d in g)} "
            f"run_idx={sorted(Counter(d['run'] for d in g).items())} "
            f"bind_pct_mean={st.mean([d['pct'][b] for d in g]):.4f} "
            f"bind_pct_median={st.median([d['pct'][b] for d in g]):.4f} "
            f"bind_pct_min={min(d['pct'][b] for d in g):.4f} "
            f"bind_pct_max={max(d['pct'][b] for d in g):.4f} "
            f"s1_mean={st.mean([d['s1'] for d in g]):+.4f} "
            f"s1_median={st.median([d['s1'] for d in g]):+.4f} "
            f"s1_min={min(d['s1'] for d in g):+.4f} "
            f"s1_max={max(d['s1'] for d in g):+.4f} "
            f"s1_sum={sum(d['s1'] for d in g):+.4f} "
            f"s1_sum_share_of13={sum(d['s1'] for d in g)/total_min:.4f} "
            f"second_counts={dict(Counter(d['order'][1] for d in g))} "
            f"gap21_mean={st.mean([d['gap21'] for d in g]):+.4f} "
            f"gap21_median={st.median([d['gap21'] for d in g]):+.4f} "
            f"gap21_min={min(d['gap21'] for d in g):+.4f} "
            f"gap21_max={max(d['gap21'] for d in g):+.4f} "
            f"s1_over_s2_mean={st.mean([d['ratio12'] for d in g]):.4f} "
            f"s1_over_s2_median={st.median([d['ratio12'] for d in g]):.4f}")
    for it in others:
        v = [d["slack"][it] for d in g]
        line += (f" slack_{it}_mean={st.mean(v):+.4f} "
                 f"slack_{it}_median={st.median(v):+.4f} "
                 f"slack_{it}_min={min(v):+.4f} slack_{it}_max={max(v):+.4f}")
    print(line)

# cross-tabs and overall margin ordering (description only)
for key, lab in [("gate", "gate"), ("run", "run_idx")]:
    tab = {}
    for d in days:
        tab.setdefault(d[key], Counter())[d["binding"]] += 1
    print(f"CROSSTAB1756 binding_x_{lab} " +
          " ".join(f"{k}:{dict(sorted(v.items()))}" for k, v in sorted(tab.items(), key=lambda x: str(x[0]))))
tab = {}
for d in days:
    tab.setdefault(d["date"][:4], Counter())[d["binding"]] += 1
print("CROSSTAB1756 binding_x_year " +
      " ".join(f"{k}:{dict(sorted(v.items()))}" for k, v in sorted(tab.items())))
print(f"SECOND1756 second_item_counts={dict(Counter(d['order'][1] for d in days))} "
      f"third_item_counts={dict(Counter(d['order'][2] for d in days))} "
      f"order_counts={dict(Counter('<'.join(d['order']) for d in days))}")
srt = sorted(days, key=lambda d: d["s1"])
print("S1_SORTED1756 " + " ".join(
    f"seq{d['seq']}({d['binding']},{d['s1']:+.4f})" for d in srt))
gaps = sorted(days, key=lambda d: d["gap21"])
print("GAP21_SORTED1756 " + " ".join(
    f"seq{d['seq']}({d['binding']}<{d['order'][1]},{d['gap21']:+.4f})" for d in gaps))
print(f"OVERALL1756 s1_sum={total_min:+.4f} s1_mean={st.mean(mins):+.4f} "
      f"s1_median={st.median(mins):+.4f} "
      f"s2_mean={st.mean([d['s2'] for d in days]):+.4f} "
      f"s2_median={st.median([d['s2'] for d in days]):+.4f} "
      f"s3_mean={st.mean([d['s3'] for d in days]):+.4f} "
      f"s3_median={st.median([d['s3'] for d in days]):+.4f} "
      f"gap21_mean={st.mean([d['gap21'] for d in days]):+.4f} "
      f"gap21_median={st.median([d['gap21'] for d in days]):+.4f} "
      f"gap21_min={gaps[0]['gap21']:+.4f}(seq{gaps[0]['seq']}) "
      f"gap21_max={gaps[-1]['gap21']:+.4f}(seq{gaps[-1]['seq']}) "
      f"s1_over_s2_median={st.median([d['ratio12'] for d in days]):.4f}")
all39 = sorted((d["slack"][it], d["seq"], it) for d in days for it in ITEMS)
print("ALL39_SLACK1756 smallest13=" + " ".join(
    f"seq{s}:{it}{v:+.4f}" for v, s, it in all39[:13]) +
    f" binding_slacks_in_smallest13={sum(1 for v,s,it in all39[:13] if it==next(d['binding'] for d in days if d['seq']==s))}/13")
ident = (sum(counts.values()) == 13 and abs(total_min - sum(
    sum(d["s1"] for d in days if d["binding"] == b) for b in counts)) < 1e-9)
print(f"IDENTITY1756 amt8_plus_off60_4_plus_r20_1=13 s1_sum_by_group_equals_total={ident} match={ident}")
print("NOTE1756 description only: 13 appearance signal days of one stock "
      "(sz002789 in 1751), nested/non-independent; binding is the argmin "
      "accounting slack to inherited cutoffs (0.6/0.2/0.2), not a rule; "
      "pct/slack taken at 1751 printed 4dp, unrounded values unverified; "
      "percentiles are within-signal-day elig-universe ranks, cross-day "
      "differences mix stock values with universe composition; industry "
      "unverified; no new parameters, no threshold sweep, no passing verdict")
print("DONE")

# ================= 1761 专拆段：第二紧项 s2 逐日/分组构成（只描述） =================
# 锚点先行：先核对 1756 output.txt（若在位）的 DAY1756/SECOND1756/OVERALL1756
# 与上文重算的 second/s2 逐项一致，并核对已知锚点值；对不上 assert 停机，
# 不产出 1761 统计。不立规则、不扫参、不报过线；新增参数搜索 0。
for d in days:
    d["second"] = d["order"][1]
    d["third"] = d["order"][2]
    assert abs(d["s2"] - d["slack"][d["second"]]) < 1e-9
    assert d["s1"] < d["s2"] < d["s3"], d["seq"]

src1756 = os.path.expanduser("~/workspace/1756_task/output.txt")
src1756_status = "absent_embedded_only"
if os.path.exists(src1756):
    txt56 = open(src1756, encoding="utf-8").read()
    assert "ANCHOR1756" in txt56 and "match=True" in txt56
    assert txt56.count("match=False") == 0, "1756 output has match=False"
    assert "second_item_counts={'amt': 5, 'off60': 8}" in txt56
    assert "s2_mean=+0.1385" in txt56 and "s2_median=+0.1331" in txt56
    parsed56 = {}
    for line in txt56.splitlines():
        if line.startswith("DAY1756"):
            dd = dict(re.findall(r"(\w+)=([^\s]+)", line))
            parsed56[int(re.search(r" seq(\d+) ", line).group(1))] = dd
    assert len(parsed56) == 13, len(parsed56)
    for d in days:
        dd = parsed56[d["seq"]]
        assert dd["second"] == d["second"], (d["seq"], dd["second"])
        assert abs(float(dd["s2"]) - d["s2"]) < 5e-5, d["seq"]
        assert abs(float(dd["s1"]) - d["s1"]) < 5e-5, d["seq"]
        assert abs(float(dd["s3"]) - d["s3"]) < 5e-5, d["seq"]
        assert abs(float(dd["gap21"]) - d["gap21"]) < 5e-5, d["seq"]
        assert abs(float(dd["gap32"]) - d["gap32"]) < 5e-5, d["seq"]
    src1756_status = "parsed_13_DAY1756_lines_all_match"
print(f"SOURCE1761 input=~/workspace/1756_task/output.txt status={src1756_status} "
      f"rows=13 precision=pct/slack_4dp_as_printed_by_1751_via_1756")

second_counts = Counter(d["second"] for d in days)
assert second_counts == {"off60": 8, "amt": 5}, second_counts
assert second_counts.get("r20", 0) == 0
s2vals = [d["s2"] for d in days]
assert abs(st.mean(s2vals) - 0.1385) < 5e-5, st.mean(s2vals)
assert abs(st.median(s2vals) - 0.1331) < 5e-5, st.median(s2vals)
s2_min_day = min(days, key=lambda d: d["s2"])
s2_max_val = max(s2vals)
s2_max_seqs = [d["seq"] for d in days if d["s2"] == s2_max_val]
assert s2_min_day["seq"] == 629 and abs(s2_min_day["s2"] - 0.0965) < 5e-5
assert s2_max_seqs == [838, 839] and abs(s2_max_val - 0.1988) < 5e-5
print(f"ANCHOR1761 second_counts={{'off60': 8, 'amt': 5, 'r20': 0}} "
      f"must=off60_8/amt5/r20_0 s2_mean={st.mean(s2vals):+.4f} must=+0.1385 "
      f"s2_median={st.median(s2vals):+.4f} must=+0.1331 "
      f"s2_min={s2_min_day['s2']:+.4f}(seq{s2_min_day['seq']}) "
      f"s2_max={s2_max_val:+.4f}(seq{s2_max_seqs}) "
      f"s1_lt_s2_lt_s3_all13=True match=True")

s2_rank = {d["seq"]: i + 1 for i, d in enumerate(sorted(days, key=lambda x: x["s2"]))}
total_s2 = sum(s2vals)
for i, d in enumerate(days, 1):
    day_sum = d["s1"] + d["s2"] + d["s3"]
    print(f"DAY1761 k={i}/13 seq{d['seq']} date={d['date']} signal={d['signal']} "
          f"gate={d['gate']} run_idx={d['run']} binding={d['binding']} "
          f"second={d['second']} third={d['third']} order={'<'.join(d['order'])} "
          f"pct_second={d['pct'][d['second']]:.4f} s2={d['s2']:+.4f} "
          f"s1={d['s1']:+.4f} s3={d['s3']:+.4f} gap21={d['gap21']:+.4f} "
          f"gap32={d['gap32']:+.4f} s1_over_s2={d['ratio12']:.4f} "
          f"s2_over_s3={d['s2']/d['s3']:.4f} "
          f"s2_share_of_day_sum={d['s2']/day_sum:.4f} "
          f"s2_rank13_asc={s2_rank[d['seq']]}")

def _stats(vals):
    return (f"mean={st.mean(vals):+.4f} median={st.median(vals):+.4f} "
            f"min={min(vals):+.4f} max={max(vals):+.4f}")

for sec in ["off60", "amt", "r20"]:
    g = [d for d in days if d["second"] == sec]
    if not g:
        print(f"GROUP1761 second={sec} k=0 share13=0.0000 seqs=[]")
        continue
    print(f"GROUP1761 second={sec} k={len(g)} share13={len(g)/13:.4f} "
          f"seqs={[d['seq'] for d in g]} dates={[d['date'] for d in g]} "
          f"binding_counts={dict(sorted(Counter(d['binding'] for d in g).items()))} "
          f"third_counts={dict(sorted(Counter(d['third'] for d in g).items()))} "
          f"gate_on={sum(d['gate']=='on' for d in g)} "
          f"gate_off={sum(d['gate']=='off' for d in g)} "
          f"year2024={sum(d['date'][:4]=='2024' for d in g)} "
          f"year2025={sum(d['date'][:4]=='2025' for d in g)} "
          f"run_idx={sorted(Counter(d['run'] for d in g).items())} "
          f"pct_second_mean={st.mean([d['pct'][sec] for d in g]):.4f} "
          f"pct_second_median={st.median([d['pct'][sec] for d in g]):.4f} "
          f"pct_second_min={min(d['pct'][sec] for d in g):.4f} "
          f"pct_second_max={max(d['pct'][sec] for d in g):.4f} "
          f"s2_{_stats([d['s2'] for d in g])} "
          f"s2_sum={sum(d['s2'] for d in g):+.4f} "
          f"s2_sum_share_of13={sum(d['s2'] for d in g)/total_s2:.4f} "
          f"s1_{_stats([d['s1'] for d in g])} "
          f"s3_{_stats([d['s3'] for d in g])} "
          f"gap21_{_stats([d['gap21'] for d in g])} "
          f"gap32_{_stats([d['gap32'] for d in g])} "
          f"s1_over_s2_median={st.median([d['ratio12'] for d in g]):.4f} "
          f"s2_over_s3_median={st.median([d['s2']/d['s3'] for d in g]):.4f}")

# second=amt 组再按 binding 拆（off60-binding 4 日 / r20-binding 1 日），只描述
for b in ["off60", "r20"]:
    g = [d for d in days if d["second"] == "amt" and d["binding"] == b]
    print(f"SUBGROUP1761 second=amt binding={b} k={len(g)} "
          f"seqs={[d['seq'] for d in g]} "
          f"s2_{_stats([d['s2'] for d in g])} s2_sum={sum(d['s2'] for d in g):+.4f} "
          f"gap21_{_stats([d['gap21'] for d in g])} "
          f"gap32_{_stats([d['gap32'] for d in g])}")

for key, lab in [("binding", "binding"), ("gate", "gate"), ("run", "run_idx")]:
    tab = {}
    for d in days:
        tab.setdefault(d[key], Counter())[d["second"]] += 1
    print(f"CROSSTAB1761 second_x_{lab} " +
          " ".join(f"{k}:{dict(sorted(v.items()))}"
                   for k, v in sorted(tab.items(), key=lambda x: str(x[0]))))
tab = {}
for d in days:
    tab.setdefault(d["date"][:4], Counter())[d["second"]] += 1
print("CROSSTAB1761 second_x_year " +
      " ".join(f"{k}:{dict(sorted(v.items()))}" for k, v in sorted(tab.items())))

s2srt = sorted(days, key=lambda d: d["s2"])
print("S2_SORTED1761 " + " ".join(
    f"seq{d['seq']}({d['binding']}<{d['second']},{d['s2']:+.4f})" for d in s2srt))
gap32srt = sorted(days, key=lambda d: d["gap32"])
print("GAP32_SORTED1761 " + " ".join(
    f"seq{d['seq']}({d['second']}<{d['third']},{d['gap32']:+.4f})" for d in gap32srt))
print(f"OVERALL1761 s2_sum={total_s2:+.4f} s2_mean={st.mean(s2vals):+.4f} "
      f"s2_median={st.median(s2vals):+.4f} s2_min={min(s2vals):+.4f}(seq{s2_min_day['seq']}) "
      f"s2_max={s2_max_val:+.4f}(seq{s2_max_seqs}) "
      f"s1_max={max(d['s1'] for d in days):+.4f} s3_min={min(d['s3'] for d in days):+.4f} "
      f"s2_min_minus_s1_max={min(s2vals)-max(d['s1'] for d in days):+.4f} "
      f"s2_max_minus_s3_min={s2_max_val-min(d['s3'] for d in days):+.4f} "
      f"gap32_mean={st.mean([d['gap32'] for d in days]):+.4f} "
      f"gap32_median={st.median([d['gap32'] for d in days]):+.4f} "
      f"s2_over_s3_median={st.median([d['s2']/d['s3'] for d in days]):.4f}")
all39_1761 = sorted((d["slack"][it], d["seq"], it) for d in days for it in ITEMS)
s2_ranks39 = [i + 1 for i, (v, s, it) in enumerate(all39_1761)
              if it == next(d["second"] for d in days if d["seq"] == s)]
print(f"ALL39_S2_1761 s2_ranks_in_39_asc={s2_ranks39} "
      f"middle13_ranks14_26_count={sum(14 <= r <= 26 for r in s2_ranks39)}/13")
ident1761 = (sum(second_counts.values()) == 13
             and abs(total_s2 - sum(sum(d["s2"] for d in days if d["second"] == sec)
                                    for sec in second_counts)) < 1e-9)
print(f"IDENTITY1761 off60_8_plus_amt5_plus_r20_0=13 "
      f"s2_sum_by_group_equals_total={ident1761} match={ident1761}")
print("NOTE1761 description only: second-tightest item s2 of the same 13 "
      "appearance signal days of one stock (sz002789 in 1751 via 1756), "
      "nested/non-independent; s2 is the middle accounting slack to inherited "
      "cutoffs (0.6/0.2/0.2), not a rule; pct/slack at 1751 printed 4dp, "
      "unrounded values unverified; percentiles are within-signal-day "
      "elig-universe ranks, cross-day differences mix stock values with "
      "universe composition; industry unverified; no new parameters, "
      "no threshold sweep, no passing verdict")
print("DONE1761")

# ================= 1766 专拆段：s2 分组余量构成（只描述） =================
# 对象：1761 的 off60 组（8 日）与 amt 组（5 日）内部，s2 逐日余量构成。
# 锚点先行：解析 1761 output.txt（本地 ~/workspace/1761_task/output.txt，
# 或本目录上层 1761_out.txt）在位时逐项核对 GROUP1761/DAY1761 与重算一致，
# 并核对已知锚点值；对不上 assert 停机，不产出 1766 统计。
# 组内份额/累计/集中度/偏离均为固定 13 日的会计构成：不立规则、不扫阈值、
# 不报过线；新增参数搜索 0。等份额（1/k）仅作会计对照基准，非判定线。
_cands1766 = [os.path.expanduser("~/workspace/1761_task/output.txt"),
              os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "..", "1761_out.txt")]
_src1766 = next((p for p in _cands1766 if os.path.exists(p)), None)
_src1766_status = "absent_embedded_only"
if _src1766 is not None:
    _txt61 = open(_src1766, encoding="utf-8").read()
    assert "ANCHOR1761" in _txt61 and "IDENTITY1761" in _txt61
    assert _txt61.count("match=False") == 0, "1761 output has match=False"
    assert "second_counts={'off60': 8, 'amt': 5, 'r20': 0}" in _txt61
    _day61, _grp61 = {}, {}
    for _line in _txt61.splitlines():
        if _line.startswith("DAY1761"):
            _dd = dict(re.findall(r"(\w+)=([^\s]+)", _line))
            _day61[int(re.search(r" seq(\d+) ", _line).group(1))] = _dd
        elif _line.startswith("GROUP1761"):
            _dd = dict(re.findall(r"(\w+)=([^\s]+)", _line))
            _grp61[_dd["second"]] = _dd
    assert len(_day61) == 13, len(_day61)
    for d in days:
        _dd = _day61[d["seq"]]
        assert _dd["second"] == d["second"], d["seq"]
        assert abs(float(_dd["s2"]) - d["s2"]) < 5e-5, d["seq"]
        assert abs(float(_dd["pct_second"]) - d["pct"][d["second"]]) < 5e-5, d["seq"]
    for _sec, _k, _sum, _share in [("off60", 8, 1.2105, 0.6723),
                                   ("amt", 5, 0.5901, 0.3277)]:
        _g = _grp61[_sec]
        assert int(_g["k"]) == _k and abs(float(_g["s2_sum"]) - _sum) < 5e-5
        assert abs(float(_g["s2_sum_share_of13"]) - _share) < 5e-5
    assert int(_grp61["r20"]["k"]) == 0
    _src1766_status = "parsed_13_DAY1761_and_3_GROUP1761_lines_all_match"
print(f"SOURCE1766 input=1761_output.txt status={_src1766_status} rows=13 "
      f"precision=pct/slack_4dp_as_printed_by_1751_via_1756_1761")

_groups1766 = {sec: [d for d in days if d["second"] == sec]
               for sec in ["off60", "amt"]}
_anchor1766 = {"off60": (8, 1.2105, 0.6723, 0.1513, 0.1343),
               "amt": (5, 0.5901, 0.3277, 0.1180, 0.1236)}
for _sec, (_k, _sum, _share, _mean, _med) in _anchor1766.items():
    _g = _groups1766[_sec]
    assert len(_g) == _k
    assert abs(sum(d["s2"] for d in _g) - _sum) < 5e-5, _sec
    assert abs(sum(d["s2"] for d in _g) / total_s2 - _share) < 5e-5, _sec
    assert abs(st.mean([d["s2"] for d in _g]) - _mean) < 5e-5, _sec
    assert abs(st.median([d["s2"] for d in _g]) - _med) < 5e-5, _sec
    # s2 恒等式：两组第二项 pct 切点均为 0.2，故 s2 = 0.2 - pct_second
    for d in _g:
        assert abs(d["s2"] - round(0.2 - d["pct"][_sec], 4)) < 1e-9, d["seq"]
assert abs(total_s2 - 1.8006) < 5e-5
print(f"ANCHOR1766 off60_k=8 s2_sum=+1.2105 share13=0.6723 mean=+0.1513 "
      f"median=+0.1343 amt_k=5 s2_sum=+0.5901 share13=0.3277 mean=+0.1180 "
      f"median=+0.1236 total_s2={total_s2:+.4f} must=+1.8006 "
      f"s2_eq_0.2_minus_pct_second_all13=True match=True")

for _sec in ["off60", "amt"]:
    _g = _groups1766[_sec]  # 已按出现日时序（days 原序）
    _k = len(_g)
    _gsum = sum(d["s2"] for d in _g)
    _gmean = st.mean([d["s2"] for d in _g])
    _gmed = st.median([d["s2"] for d in _g])
    _rank_asc = {d["seq"]: i + 1 for i, d in
                 enumerate(sorted(_g, key=lambda x: (x["s2"], x["seq"])))}
    _cum = 0.0
    for _i, d in enumerate(_g, 1):
        _cum += d["s2"]
        print(f"DAY1766 second={_sec} k={_i}/{_k} seq{d['seq']} date={d['date']} "
              f"signal={d['signal']} gate={d['gate']} run_idx={d['run']} "
              f"binding={d['binding']} third={d['third']} "
              f"pct_second={d['pct'][_sec]:.4f} s2={d['s2']:+.4f} "
              f"share_of_group={d['s2']/_gsum:.4f} "
              f"share_of_total13={d['s2']/total_s2:.4f} "
              f"cum_share_of_group_chrono={_cum/_gsum:.4f} "
              f"dev_vs_group_mean={d['s2']-_gmean:+.4f} "
              f"dev_vs_group_median={d['s2']-_gmed:+.4f} "
              f"s2_over_group_median={d['s2']/_gmed:.4f} "
              f"excess_share_vs_equal={d['s2']/_gsum-1/_k:+.4f} "
              f"rank_in_group_asc={_rank_asc[d['seq']]} "
              f"s1={d['s1']:+.4f} s3={d['s3']:+.4f} "
              f"gap21={d['gap21']:+.4f} gap32={d['gap32']:+.4f}")
    _desc = sorted(_g, key=lambda x: (-x["s2"], x["seq"]))
    _asc = sorted(_g, key=lambda x: (x["s2"], x["seq"]))
    print(f"SORTED1766 second={_sec} desc=" + " ".join(
        f"seq{d['seq']}({d['s2']:+.4f},{d['s2']/_gsum:.4f})" for d in _desc))
    print(f"SORTED1766 second={_sec} asc=" + " ".join(
        f"seq{d['seq']}({d['s2']:+.4f},{d['s2']/_gsum:.4f})" for d in _asc))
    _conc = " ".join(
        f"top{n}_share={sum(d['s2'] for d in _desc[:n])/_gsum:.4f}"
        f"(seqs={[d['seq'] for d in _desc[:n]]})"
        for n in range(1, min(3, _k) + 1))
    _conc += " " + " ".join(
        f"bottom{n}_share={sum(d['s2'] for d in _asc[:n])/_gsum:.4f}"
        f"(seqs={[d['seq'] for d in _asc[:n]]})"
        for n in range(1, min(3, _k) + 1))
    _vals = [d["s2"] for d in _g]
    print(f"GROUP1766 second={_sec} k={_k} s2_sum={_gsum:+.4f} "
          f"share13={_gsum/total_s2:.4f} mean={_gmean:+.4f} median={_gmed:+.4f} "
          f"min={min(_vals):+.4f}(seq{_asc[0]['seq']}) "
          f"max={max(_vals):+.4f}(seqs={[d['seq'] for d in _g if d['s2']==max(_vals)]}) "
          f"range={max(_vals)-min(_vals):+.4f} "
          f"max_over_min={max(_vals)/min(_vals):.4f} "
          f"mean_abs_dev_vs_mean={st.mean([abs(v-_gmean) for v in _vals]):.4f} "
          f"median_abs_dev_vs_median={st.median([abs(v-_gmed) for v in _vals]):.4f} "
          f"pstdev={st.pstdev(_vals):.4f} equal_share_each={1/_k:.4f} "
          f"days_above_group_mean={sum(v>_gmean for v in _vals)}/{_k} "
          f"days_above_group_median={sum(v>_gmed for v in _vals)}/{_k} "
          f"days_at_group_median={sum(v==_gmed for v in _vals)}/{_k} {_conc}")

# 组内既有维度拆分（年 / binding / gate 均沿 1761 已有字段，不新增切点）
for _sec in ["off60", "amt"]:
    _g = _groups1766[_sec]
    _gsum = sum(d["s2"] for d in _g)
    for _key, _lab in [("binding", "binding"), ("gate", "gate"), ("run", "run_idx")]:
        for _v in sorted({d[_key] for d in _g}):
            _sub = [d for d in _g if d[_key] == _v]
            print(f"SUB1766 second={_sec} by={_lab} value={_v} k={len(_sub)} "
                  f"seqs={[d['seq'] for d in _sub]} "
                  f"s2_sum={sum(d['s2'] for d in _sub):+.4f} "
                  f"share_of_group={sum(d['s2'] for d in _sub)/_gsum:.4f} "
                  f"share_of_total13={sum(d['s2'] for d in _sub)/total_s2:.4f} "
                  f"s2_mean={st.mean([d['s2'] for d in _sub]):+.4f} "
                  f"s2_median={st.median([d['s2'] for d in _sub]):+.4f} "
                  f"s2_min={min(d['s2'] for d in _sub):+.4f} "
                  f"s2_max={max(d['s2'] for d in _sub):+.4f}")
    for _y in sorted({d["date"][:4] for d in _g}):
        _sub = [d for d in _g if d["date"][:4] == _y]
        print(f"SUB1766 second={_sec} by=year value={_y} k={len(_sub)} "
              f"seqs={[d['seq'] for d in _sub]} "
              f"s2_sum={sum(d['s2'] for d in _sub):+.4f} "
              f"share_of_group={sum(d['s2'] for d in _sub)/_gsum:.4f} "
              f"share_of_total13={sum(d['s2'] for d in _sub)/total_s2:.4f} "
              f"s2_mean={st.mean([d['s2'] for d in _sub]):+.4f} "
              f"s2_median={st.median([d['s2'] for d in _sub]):+.4f} "
              f"s2_min={min(d['s2'] for d in _sub):+.4f} "
              f"s2_max={max(d['s2'] for d in _sub):+.4f}")

# 两组逐日份额对照（会计构成）：组内最大/最小单日份额、份额极差
for _sec in ["off60", "amt"]:
    _g = _groups1766[_sec]
    _gsum = sum(d["s2"] for d in _g)
    _shares = sorted((d["s2"] / _gsum, d["seq"]) for d in _g)
    print(f"SHARES1766 second={_sec} min_share={_shares[0][0]:.4f}"
          f"(seqs={[s for v, s in _shares if v == _shares[0][0]]}) "
          f"max_share={_shares[-1][0]:.4f}"
          f"(seqs={[s for v, s in _shares if v == _shares[-1][0]]}) "
          f"share_range={_shares[-1][0]-_shares[0][0]:.4f} "
          f"median_share={st.median([s for s, _ in _shares]):.4f}")

_ident1766 = (abs(sum(sum(d["s2"] for d in _groups1766[s]) for s in _groups1766)
                  - total_s2) < 1e-9
              and sum(len(_groups1766[s]) for s in _groups1766) == 13)
print(f"IDENTITY1766 off60_8_plus_amt5=13 "
      f"s2_sum_by_group_equals_total={_ident1766} match={_ident1766}")
print("NOTE1766 description only: within-group daily composition of s2 for "
      "the off60 group (8d) and amt group (5d) from 1761, same 13 appearance "
      "signal days of one stock (sz002789 in 1751 via 1756/1761), "
      "nested/non-independent; shares/cumulative/concentration are accounting "
      "composition of a fixed set, equal-share is a bookkeeping benchmark not "
      "a rule; pct/slack at 1751 printed 4dp, unrounded values unverified; "
      "percentiles are within-signal-day elig-universe ranks, cross-day "
      "differences mix stock values with universe composition; industry "
      "unverified; no new parameters, no threshold sweep, no passing verdict")
print("DONE1766")
