#!/usr/bin/env python3
"""5188 audit: LOO of remaining 6 after removing sz002809 (cont. 5183).
5183 code/assertions reused verbatim below; 5188 section appended at end:
each of remaining 6 removed once, rest-5 tc* re-ranked vs tc6*=0.0933%.
Audit only, NO filter. formal_pass=0.
--- original 5183 docstring follows ---
5183 audit: POS_POS tc* after removing sz002809 (cont. 5178).
5178 code/assertions reused verbatim (same 7 trades, S_gross=0.0416,
tc*=0.5941%, 21 double-removal pairs, POS_POS 10 pairs of which the
4 with tc*<0 all contain the biggest positive sz002809 and the other
6 do not). This item only adds: first remove sz002809 -> remaining
6 trades (4 pos + 2 neg, S6, tc6*=S6/6); then POS_POS pairs among the
remaining 4 positives, C(4,2)=6 pairs, each double-removed from the
6 leaving rest-4 tc*=(S6-ga-gb)/4 -- distribution / re-ranking of
these 6, contrasted with the original 10 POS_POS pairs and in
particular with the same 6 pairs not containing sz002809 (original
rest-5 tc*). Audit only, NO filter proposed, no threshold scan.
formal_pass=0. Quantiles: numpy percentile, linear interpolation."""
import csv, glob, json, os
from collections import defaultdict
from itertools import combinations
import numpy as np

WS = os.path.expanduser("~/workspace")
LEDGER = f"{WS}/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"
SEVEN = [("sz002809", "2026-08-10"), ("sh603006", "2025-07-17"),
         ("sz001256", "2025-07-02"), ("sz001282", "2025-12-31"),
         ("sz002830", "2026-05-13"), ("sh605155", "2024-12-09"),
         ("sh603163", "2024-01-16")]  # 5163 ex_gross desc order

def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]

sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sources.append([{"code": c, "VARYDATE": r.get("VARYDATE", ""), "F004V": r.get("F004V", "")}
                for c, v in sorted(_cache.items()) for r in v.get("sw_rows") or []])
sources.append(load_sw(f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv"))
for _f in sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") + glob.glob(f"{WS}/helper*/out/sw_rows_*.csv")):
    sources.append(load_sw(_f))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sources.append(load_sw(f"{WS}/{_rel}", "F004V_menlei"))
by_code = defaultdict(list)
for rows_ in sources:
    for r in rows_:
        if r["F004V"]:
            by_code[r["code"]].append(r)
static = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"] for c, rs in by_code.items()}
print(f"SW sources={len(sources)} codes_with_F004V={len(by_code)} industries={len(set(static.values()))}")

d = np.load(f"{WS}/18w-work/data/cache_full5_v2.npz")
days = [str(x)[:10] for x in d["days"]]; syms = [str(x) for x in d["syms"]]; C = d["C"]
di = {x: i for i, x in enumerate(days)}; si = {x: i for i, x in enumerate(syms)}
ind_of_sym = {s: static.get(s[-6:]) for s in syms}
peers_by_ind = defaultdict(list)
for s in syms:
    if ind_of_sym[s]:
        peers_by_ind[ind_of_sym[s]].append(si[s])
print(f"PANEL days={days[0]}..{days[-1]} n_days={len(days)} n_syms={len(syms)}")

led = {(r["code"], r["entry_date"]): r for r in csv.DictReader(open(LEDGER))}
trades = []
for code, entry in SEVEN:
    r = led[(code, entry)]
    assert r["status"] == "closed"
    ind = static.get(code[-6:])
    en, ex, j = di[entry], di[r["exit_date"]], si[code]
    idx = np.array([k for k in peers_by_ind[ind] if k != j])
    a, b = C[en, idx], C[ex, idx]
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    peer = float(np.mean(b[ok] / a[ok] - 1))
    gross, net = float(r["gross_r"]), float(r["net_r_05"])
    assert abs((C[ex, j] / C[en, j] - 1) - gross) < 1e-5
    trades.append(dict(code=code, entry=entry, exit=r["exit_date"], ind=ind,
                       peer_n=int(ok.sum()), peer=peer, gross=gross,
                       ex_gross=gross - peer, ex_net05=net - peer))
    t = trades[-1]
    print(f"TRADE7 code={code} entry={entry} exit={t['exit']} ind={ind} peer_n={t['peer_n']} "
          f"gross_pct={gross*100:.3f} peer_ew_pct={peer*100:.4f} ex_gross={t['ex_gross']:.6f} "
          f"ex_gross_pct={t['ex_gross']*100:.4f} ex_net05={t['ex_net05']:.6f}")

S = sum(t["ex_gross"] for t in trades); tc_full = S / 7
pos = [t for t in trades if t["ex_net05"] > 0]; neg = [t for t in trades if t["ex_net05"] < 0]
assert len(pos) == 5 and len(neg) == 2
assert all((t["ex_gross"] > 0) == (t["ex_net05"] > 0) for t in trades)
sums = {c: S - 7 * c for c in (0.0025, 0.005, 0.01)}
wins = {c: sum(t["ex_gross"] - c > 0 for t in trades) for c in (0.0025, 0.005, 0.01)}
pos_g = sum(t["ex_gross"] for t in pos); neg_g = sum(t["ex_gross"] for t in neg)
print(f"FULL7 n=7 S_gross={S:.4f} S(tc)={S:.4f}-7tc tc_star_pct={tc_full*100:.4f} "
      f"sum025={sums[0.0025]:.4f} sum05={sums[0.005]:.4f} sum10={sums[0.01]:.4f} "
      f"wins025={wins[0.0025]}/7 wins05={wins[0.005]}/7 wins10={wins[0.01]}/7 "
      f"pos5_gross={pos_g:.4f} pos_share_S={pos_g/S:.4f} neg2_gross={neg_g:.4f} neg_share_S={neg_g/S:.4f}")

# ---- assert vs 5163 ----
def close(a, b, tol=5e-5): return abs(a - b) <= tol
assert close(S, 0.0416) and close(tc_full * 100, 0.5941, 5e-5)
assert close(sums[0.0025], 0.0241) and close(sums[0.005], 0.0066) and close(sums[0.01], -0.0284)
assert (wins[0.0025], wins[0.005], wins[0.01]) == (5, 5, 2)
assert close(pos_g, 0.0817) and close(pos_g / S, 1.9659, 5e-5) and close(neg_g, -0.0402)
loo = {}
for t in trades:
    rest = S - t["ex_gross"]; loo[t["code"]] = rest / 6
    print(f"LOO1 removed={t['code']}@{t['entry']} ex_gross_pct={t['ex_gross']*100:.3f} "
          f"rest6_gross={rest:.4f} tc_star_loo_pct={rest/6*100:.4f} rest05={rest-6*0.005:.4f}")
assert close(loo["sz002809"] * 100, 0.0933, 5e-5) and close(loo["sh603006"] * 100, 0.3393, 5e-5)
assert close(loo["sh605155"] * 100, 1.0044, 5e-5) and close(loo["sh603163"] * 100, 1.0512, 5e-5)
print("ASSERT_OK_5178_BASE vs 5163/5168: S_gross=0.0416 tc_star_pct=0.5941 sums=0.0241/0.0066/-0.0284 "
      "wins=5/7,5/7,2/7 pos5=0.0817 share=1.9659 neg2=-0.0402 "
      "loo_top2pos=0.0933/0.3393 loo_neg=1.0044/1.0512")

# ---- double removal: all 21 pairs, grouped ----
top2 = trades[:2]
def grp(a, b):
    if a in neg and b in neg: return "NEG_NEG"
    if (a, b) == (top2[0], top2[1]): return "TOP2_POS"
    if a in pos and b in pos: return "POS_POS_OTHER"
    return "POS_NEG"

pairs = []
for a, b in combinations(trades, 2):
    rest = [t for t in trades if t not in (a, b)]
    rg = sum(t["ex_gross"] for t in rest); tc = rg / 5
    # identity: tc_rest5 = (7*tc_full - ga - gb)/5 ; delta vs full
    assert abs(tc - (7 * tc_full - a["ex_gross"] - b["ex_gross"]) / 5) < 1e-12
    p = dict(a=a, b=b, g=grp(a, b), rg=rg, tc=tc, delta=(tc - tc_full) * 100,
             removed_g=a["ex_gross"] + b["ex_gross"],
             s025=rg - 5 * 0.0025, s05=rg - 5 * 0.005, s10=rg - 5 * 0.01,
             w025=sum(t["ex_gross"] > 0.0025 for t in rest),
             w05=sum(t["ex_gross"] > 0.005 for t in rest),
             w10=sum(t["ex_gross"] > 0.01 for t in rest),
             rest_pos=sum(t["ex_gross"] > 0 for t in rest))
    pairs.append(p)
    print(f"PAIR5178 grp={p['g']} removed={a['code']}@{a['entry']}+{b['code']}@{b['entry']} "
          f"removed_gross={p['removed_g']:.4f} removed_share_S={p['removed_g']/S:.4f} "
          f"rest5_gross={rg:.4f} tc_star_rest5_pct={tc*100:.4f} delta_pp={p['delta']:.4f} "
          f"rest025={p['s025']:.4f} rest05={p['s05']:.4f} rest10={p['s10']:.4f} "
          f"wins025={p['w025']}/5 wins05={p['w05']}/5 wins10={p['w10']}/5 rest_pos={p['rest_pos']}/5")

# ---- 5178: sign groups of the two removed trades ----
def sgrp(a, b):
    na, nb = a in pos, b in pos
    return "POS_POS" if na and nb else ("NEG_NEG" if not na and not nb else "POS_NEG")
for p in pairs:
    p["sg"] = sgrp(p["a"], p["b"])

def find(c1, c2):
    return next(p for p in pairs if {p["a"]["code"], p["b"]["code"]} == {c1, c2})
def quant(v, qs=(0, 10, 25, 50, 75, 90, 100)):
    return {q: float(np.percentile(v, q)) for q in qs}  # linear interpolation
def binof(tc_pct):
    return "LT0" if tc_pct < 0 else ("B0_05" if tc_pct < 0.5 else
           ("B05_10" if tc_pct <= 1.0 else "GT10"))
for p in pairs:
    p["tc_pct"] = p["tc"] * 100
    p["bin"] = binof(p["tc_pct"])

# ---- assertions vs 5168 output ----
assert len(pairs) == 21
assert close(find("sh605155", "sh603163")["tc_pct"], 1.6350, 5e-5)   # double neg2
assert close(find("sz002809", "sh603006")["tc_pct"], -0.3125, 5e-5)  # double top2-pos
assert sum(p["bin"] == "B05_10" for p in pairs) == 4                 # only 4/21 in 0.5-1%
assert sum(p["tc"] < 0.0025 for p in pairs) == 5
assert sum(p["tc"] < 0.005 for p in pairs) == 10
assert sum(p["tc"] > 0.01 for p in pairs) == 7
alltc = sorted(pairs, key=lambda p: p["tc"])
assert close(float(np.median([p["tc_pct"] for p in pairs])), 0.5405, 5e-5)
assert close((alltc[-1]["tc"] - alltc[0]["tc"]) * 100, 1.9475, 5e-5)
assert (alltc[0]["a"]["code"], alltc[0]["b"]["code"]) == ("sz002809", "sh603006")
assert (alltc[-1]["a"]["code"], alltc[-1]["b"]["code"]) == ("sh605155", "sh603163")
pn = [p for p in pairs if p["sg"] == "POS_NEG"]
assert len(pn) == 10 and close(float(np.median([p["tc_pct"] for p in pn])), 1.0323, 5e-5)
assert close(min(p["tc_pct"] for p in pn), 0.4856, 5e-5)
assert close(max(p["tc_pct"] for p in pn), 1.1165, 5e-5)
print("ASSERT_OK_5178 vs 5168: pairs=21 double_neg2_tc=1.6350% double_top2pos_tc=-0.3125% "
      "n_05_10=4/21 n_below025=5/21 n_below05=10/21 n_above10=7/21 median=0.5405% "
      "range_pp=1.9475 pos_neg_median=1.0323% pos_neg_range=[0.4856,1.1165]")

# ---- full 21-pair distribution ----
v = [p["tc_pct"] for p in pairs]; q = quant(v)
print(f"DIST21 n=21 mean_pct={float(np.mean(v)):.4f} sd_sample_pct={float(np.std(v, ddof=1)):.4f} "
      f"min_pct={q[0]:.4f} p10_pct={q[10]:.4f} p25_pct={q[25]:.4f} median_pct={q[50]:.4f} "
      f"p75_pct={q[75]:.4f} p90_pct={q[90]:.4f} max_pct={q[100]:.4f} "
      f"iqr_pp={q[75]-q[25]:.4f} range_pp={q[100]-q[0]:.4f} "
      f"full7_tc_pct={tc_full*100:.4f} median_minus_full_pp={q[50]-tc_full*100:.4f} "
      f"mean_minus_full_pp={float(np.mean(v))-tc_full*100:.4f} "
      f"n_below_full={sum(x < tc_full*100 for x in v)}/21 n_above_full={sum(x > tc_full*100 for x in v)}/21")
print("ORDER21_ASC " + " < ".join(
    f"{p['a']['code']}+{p['b']['code']}[{p['sg']}/{p['bin']}]:{p['tc_pct']:.4f}%" for p in alltc))

# ---- sign-group composition ----
for g in ("POS_POS", "POS_NEG", "NEG_NEG"):
    w = [p for p in pairs if p["sg"] == g]; x = [p["tc_pct"] for p in w]; gq = quant(x)
    bins = {b: sum(p["bin"] == b for p in w) for b in ("LT0", "B0_05", "B05_10", "GT10")}
    print(f"GROUP5178 grp={g} n_pairs={len(w)}/21 share={len(w)/21:.4f} "
          f"mean_pct={float(np.mean(x)):.4f} min_pct={gq[0]:.4f} p25_pct={gq[25]:.4f} "
          f"median_pct={gq[50]:.4f} p75_pct={gq[75]:.4f} max_pct={gq[100]:.4f} "
          f"range_pp={gq[100]-gq[0]:.4f} bins_LT0={bins['LT0']} bins_0_05={bins['B0_05']} "
          f"bins_05_10={bins['B05_10']} bins_GT10={bins['GT10']} "
          f"rest05_min={min(p['s05'] for p in w):.4f} rest05_max={max(p['s05'] for p in w):.4f}")

# ---- bin composition (boundaries: <0, [0,0.5), [0.5,1.0], >1.0; % units) ----
for b, lab in [("LT0", "<0"), ("B0_05", "0-0.5"), ("B05_10", "0.5-1"), ("GT10", ">1")]:
    w = sorted([p for p in pairs if p["bin"] == b], key=lambda p: p["tc"])
    comp = {g: sum(p["sg"] == g for p in w) for g in ("POS_POS", "POS_NEG", "NEG_NEG")}
    print(f"BIN5178 bin={lab}% n={len(w)}/21 share={len(w)/21:.4f} "
          f"pos_pos={comp['POS_POS']} pos_neg={comp['POS_NEG']} neg_neg={comp['NEG_NEG']} "
          f"tc_range_pct=[{w[0]['tc_pct']:.4f},{w[-1]['tc_pct']:.4f}] "
          f"pairs=" + ",".join(f"{p['a']['code']}+{p['b']['code']}[{p['sg']}]:{p['tc_pct']:.4f}%"
                                for p in w))

# ---- extreme pairs ----
for lab, sel in [("BOTTOM3", alltc[:3]), ("TOP3", alltc[-3:][::-1])]:
    for i, p in enumerate(sel, 1):
        print(f"EXTREME5178 {lab} rank={i} removed={p['a']['code']}+{p['b']['code']} "
              f"sg={p['sg']} grp5168={p['g']} tc_pct={p['tc_pct']:.4f} "
              f"delta_vs_full_pp={p['delta']:.4f} removed_gross={p['removed_g']:.4f} "
              f"removed_share_S={p['removed_g']/S:.4f} rest05={p['s05']:.4f} bin={p['bin']}")
print(f"EXTREME_GAP bottom_gap_pp={alltc[1]['tc_pct']-alltc[0]['tc_pct']:.4f} "
      f"top_gap_pp={alltc[-1]['tc_pct']-alltc[-2]['tc_pct']:.4f} "
      f"bottom3_all_pos_pos={all(p['sg']=='POS_POS' for p in alltc[:3])} "
      f"top3_sg={','.join(p['sg'] for p in alltc[-3:])} "
      f"n_neg_tc={sum(p['tc_pct']<0 for p in pairs)}/21 "
      f"neg_tc_all_pos_pos={all(p['sg']=='POS_POS' for p in pairs if p['tc_pct']<0)} "
      f"gt10_sg_pos_neg={sum(p['sg']=='POS_NEG' for p in pairs if p['bin']=='GT10')} "
      f"gt10_sg_neg_neg={sum(p['sg']=='NEG_NEG' for p in pairs if p['bin']=='GT10')} "
      f"gt10_sg_pos_pos={sum(p['sg']=='POS_POS' for p in pairs if p['bin']=='GT10')}")
# ---- 5178: POS_POS 10 pairs, 4 with tc*<0 vs other 6 (tc*>=0) ----
pp = sorted([p for p in pairs if p["sg"] == "POS_POS"], key=lambda p: p["tc"])
pp_neg = [p for p in pp if p["tc_pct"] < 0]
pp_non = [p for p in pp if p["tc_pct"] >= 0]
for p in pp:
    rest = [t for t in trades if t not in (p["a"], p["b"])]
    p["rest_pos_g"] = sum(t["ex_gross"] for t in rest if t["ex_gross"] > 0)
    p["rest_neg_g"] = sum(t["ex_gross"] for t in rest if t["ex_gross"] < 0)
    # identities: rest = 3 pos + both neg trades, for every POS_POS pair
    assert p["rest_pos"] == 3 and close(p["rest_neg_g"], neg_g, 1e-9)
    assert close(p["rest_pos_g"], pos_g - p["removed_g"], 1e-9)
    assert close(p["rg"], p["rest_pos_g"] + p["rest_neg_g"], 1e-9)
    # tc*<0  <=>  removed_gross > S_gross (accounting identity, not a rule)
    assert (p["tc_pct"] < 0) == (p["removed_g"] > S)

# ---- assertions vs 5173 output (POS_POS group) ----
pp_tc = [p["tc_pct"] for p in pp]; pp_q = quant(pp_tc)
assert len(pp) == 10 and len(pp_neg) == 4 and len(pp_non) == 6
assert close(pp_q[50], 0.2342, 5e-5) and close(float(np.mean(pp_tc)), 0.1777, 5e-5)
assert close(pp_q[25], -0.0339, 5e-5) and close(pp_q[75], 0.4299, 5e-5)
assert close(pp_q[0], -0.3125, 5e-5) and close(pp_q[100], 0.5405, 5e-5)
assert [round(p["tc_pct"], 4) for p in pp_neg] == [-0.3125, -0.0876, -0.0343, -0.0329]
assert sum(p["bin"] == "LT0" for p in pp) == 4
assert sum(p["bin"] == "B0_05" for p in pp) == 5
assert sum(p["bin"] == "B05_10" for p in pp) == 1   # only 1/10 in 0.5-1%
assert sum(p["bin"] == "GT10" for p in pp) == 0
only0510 = [p for p in pp if p["bin"] == "B05_10"][0]
assert {only0510["a"]["code"], only0510["b"]["code"]} == {"sz001282", "sz002830"}
assert close(min(p["s05"] for p in pp), -0.0406, 5e-5)
assert close(max(p["s05"] for p in pp), 0.0020, 5e-5)
# composition facts to be audited (asserted, then printed below)
assert all("sz002809" in (p["a"]["code"], p["b"]["code"]) for p in pp_neg)
assert all("sz002809" not in (p["a"]["code"], p["b"]["code"]) for p in pp_non)
assert {p["b"]["code"] if p["a"]["code"] == "sz002809" else p["a"]["code"]
        for p in pp_neg} == {"sh603006", "sz001256", "sz001282", "sz002830"}
print("ASSERT_OK_5178 vs 5173: pos_pos_n=10/21 median_pct=0.2342 mean_pct=0.1777 "
      "p25_pct=-0.0339 p75_pct=0.4299 range_pct=[-0.3125,0.5405] "
      "bins_LT0=4 bins_0_05=5 bins_05_10=1 bins_GT10=0 "
      "neg_tc=[-0.3125,-0.0876,-0.0343,-0.0329] rest05_range=[-0.0406,0.0020] "
      "only_05_10=sz001282+sz002830:0.5405%")

for i, p in enumerate(pp, 1):
    a, b = p["a"], p["b"]
    print(f"PP5178_DETAIL rank={i}/10 grp={'NEG_TC' if p['tc_pct'] < 0 else 'NONNEG'} "
          f"removed={a['code']}@{a['entry']}+{b['code']}@{b['entry']} "
          f"ex_gross_a_pct={a['ex_gross']*100:.4f} ex_gross_b_pct={b['ex_gross']*100:.4f} "
          f"a_share_removed={a['ex_gross']/p['removed_g']:.4f} "
          f"removed_gross={p['removed_g']:.4f} removed_share_S={p['removed_g']/S:.4f} "
          f"removed_share_pos5={p['removed_g']/pos_g:.4f} "
          f"tc_star_pct={p['tc_pct']:.4f} delta_vs_full_pp={p['delta']:.4f} bin={p['bin']} "
          f"rest5_gross={p['rg']:.4f} rest_pos3_gross={p['rest_pos_g']:.4f} "
          f"rest_neg2_gross={p['rest_neg_g']:.4f} "
          f"rest025={p['s025']:.4f} rest05={p['s05']:.4f} rest10={p['s10']:.4f} "
          f"wins025={p['w025']}/5 wins05={p['w05']}/5 wins10={p['w10']}/5 rest_pos={p['rest_pos']}/5")

def pp_group(lab, w):
    x = [p["tc_pct"] for p in w]; gq = quant(x)
    print(f"PP5178_GROUP grp={lab} n_pairs={len(w)}/10 share_pp={len(w)/10:.4f} "
          f"tc_mean_pct={float(np.mean(x)):.4f} tc_median_pct={gq[50]:.4f} "
          f"tc_range_pct=[{gq[0]:.4f},{gq[100]:.4f}] "
          f"removed_gross_mean={float(np.mean([p['removed_g'] for p in w])):.4f} "
          f"removed_gross_range=[{min(p['removed_g'] for p in w):.4f},"
          f"{max(p['removed_g'] for p in w):.4f}] "
          f"removed_share_S_range=[{min(p['removed_g']/S for p in w):.4f},"
          f"{max(p['removed_g']/S for p in w):.4f}] "
          f"removed_share_pos5_range=[{min(p['removed_g']/pos_g for p in w):.4f},"
          f"{max(p['removed_g']/pos_g for p in w):.4f}] "
          f"rest5_gross_mean={float(np.mean([p['rg'] for p in w])):.4f} "
          f"rest5_gross_range=[{min(p['rg'] for p in w):.4f},{max(p['rg'] for p in w):.4f}] "
          f"rest_pos3_gross_range=[{min(p['rest_pos_g'] for p in w):.4f},"
          f"{max(p['rest_pos_g'] for p in w):.4f}] rest_neg2_gross={neg_g:.4f} "
          f"rest025_range=[{min(p['s025'] for p in w):.4f},{max(p['s025'] for p in w):.4f}] "
          f"rest05_range=[{min(p['s05'] for p in w):.4f},{max(p['s05'] for p in w):.4f}] "
          f"rest10_range=[{min(p['s10'] for p in w):.4f},{max(p['s10'] for p in w):.4f}] "
          f"wins05_set={sorted(set(p['w05'] for p in w))} wins10_set={sorted(set(p['w10'] for p in w))} "
          f"bins_LT0={sum(p['bin']=='LT0' for p in w)} bins_0_05={sum(p['bin']=='B0_05' for p in w)} "
          f"bins_05_10={sum(p['bin']=='B05_10' for p in w)} bins_GT10={sum(p['bin']=='GT10' for p in w)}")
pp_group("NEG_TC4", pp_neg)
pp_group("NONNEG6", pp_non)

for t in pos:
    print(f"PP5178_APPEAR code={t['code']}@{t['entry']} ex_gross_pct={t['ex_gross']*100:.4f} "
          f"share_pos5={t['ex_gross']/pos_g:.4f} "
          f"n_in_neg_tc4={sum(t['code'] in (p['a']['code'], p['b']['code']) for p in pp_neg)}/4 "
          f"n_in_nonneg6={sum(t['code'] in (p['a']['code'], p['b']['code']) for p in pp_non)}/6")

big = max(pos, key=lambda t: t["ex_gross"]); others = [t for t in pos if t is not big]
print(f"PP5178_GAP tc_gap_pp={pp_non[0]['tc_pct']-pp_neg[-1]['tc_pct']:.4f} "
      f"neg_max_tc_pct={pp_neg[-1]['tc_pct']:.4f} nonneg_min_tc_pct={pp_non[0]['tc_pct']:.4f} "
      f"removed_gross_gap={min(p['removed_g'] for p in pp_neg)-max(p['removed_g'] for p in pp_non):.4f} "
      f"neg_min_removed_gross={min(p['removed_g'] for p in pp_neg):.4f} "
      f"nonneg_max_removed_gross={max(p['removed_g'] for p in pp_non):.4f} "
      f"S_gross={S:.4f} biggest_pos={big['code']} ex_gross={big['ex_gross']:.4f} "
      f"biggest_plus_smallest_other={big['ex_gross']+min(t['ex_gross'] for t in others):.4f} "
      f"two_biggest_others={sum(sorted((t['ex_gross'] for t in others), reverse=True)[:2]):.4f} "
      f"neg_tc_mean_pct={float(np.mean([p['tc_pct'] for p in pp_neg])):.4f} "
      f"nonneg_tc_mean_pct={float(np.mean([p['tc_pct'] for p in pp_non])):.4f} "
      f"mean_diff_pp={float(np.mean([p['tc_pct'] for p in pp_non]))-float(np.mean([p['tc_pct'] for p in pp_neg])):.4f} "
      f"neg_tc_median_pct={float(np.median([p['tc_pct'] for p in pp_neg])):.4f} "
      f"nonneg_tc_median_pct={float(np.median([p['tc_pct'] for p in pp_non])):.4f} "
      f"median_diff_pp={float(np.median([p['tc_pct'] for p in pp_non]))-float(np.median([p['tc_pct'] for p in pp_neg])):.4f}")
# ---- 5183: remove sz002809 first, then POS_POS pairs among remaining 4 pos ----
big809 = next(t for t in trades if t["code"] == "sz002809")
assert big809 is big and big809 in pos
trades6 = [t for t in trades if t is not big809]
pos4 = [t for t in pos if t is not big809]
assert len(trades6) == 6 and len(pos4) == 4 and len(neg) == 2
assert all(t in trades6 for t in neg)
S6 = sum(t["ex_gross"] for t in trades6); tc6 = S6 / 6
pos4_g = sum(t["ex_gross"] for t in pos4)
assert close(S6, S - big809["ex_gross"], 1e-12) and close(pos4_g, pos_g - big809["ex_gross"], 1e-12)
assert close(S6, 0.0056) and close(tc6 * 100, 0.0933, 5e-5)  # = 5178 LOO1 sz002809
sums6 = {c: S6 - 6 * c for c in (0.0025, 0.005, 0.01)}
wins6 = {c: sum(t["ex_gross"] - c > 0 for t in trades6) for c in (0.0025, 0.005, 0.01)}
print(f"EX809_BASE removed_first=sz002809@{big809['entry']} ex_gross={big809['ex_gross']:.4f} "
      f"ex_gross_pct={big809['ex_gross']*100:.4f} share_pos5={big809['ex_gross']/pos_g:.4f} "
      f"share_S={big809['ex_gross']/S:.4f} rest6_n=6 rest6_pos=4 rest6_neg=2 "
      f"S6_gross={S6:.4f} tc6_star_pct={tc6*100:.4f} delta_tc6_vs_full7_pp={(tc6-tc_full)*100:.4f} "
      f"pos4_gross={pos4_g:.4f} neg2_gross={neg_g:.4f} "
      f"sum6_025={sums6[0.0025]:.4f} sum6_05={sums6[0.005]:.4f} sum6_10={sums6[0.01]:.4f} "
      f"wins6_025={wins6[0.0025]}/6 wins6_05={wins6[0.005]}/6 wins6_10={wins6[0.01]}/6")

pp_rank10 = {id(p): i + 1 for i, p in enumerate(pp)}
pp_rank6 = {id(p): i + 1 for i, p in enumerate(pp_non)}
new6 = []
for a, b in combinations(pos4, 2):
    rest4 = [t for t in trades6 if t not in (a, b)]
    rg4 = sum(t["ex_gross"] for t in rest4); tc4 = rg4 / 4
    assert abs(tc4 - (6 * tc6 - a["ex_gross"] - b["ex_gross"]) / 4) < 1e-12
    orig = find(a["code"], b["code"])
    assert orig in pp_non  # same 6 pairs as original non-negative group
    q = dict(a=a, b=b, rg4=rg4, tc4=tc4, tc4_pct=tc4 * 100,
             removed_g=a["ex_gross"] + b["ex_gross"], orig=orig,
             delta_vs_orig_pp=tc4 * 100 - orig["tc_pct"],
             delta_vs_tc6_pp=tc4 * 100 - tc6 * 100,
             rest_pos2_g=sum(t["ex_gross"] for t in rest4 if t["ex_gross"] > 0),
             rest_neg2_g=sum(t["ex_gross"] for t in rest4 if t["ex_gross"] < 0),
             s025=rg4 - 4 * 0.0025, s05=rg4 - 4 * 0.005, s10=rg4 - 4 * 0.01,
             w025=sum(t["ex_gross"] > 0.0025 for t in rest4),
             w05=sum(t["ex_gross"] > 0.005 for t in rest4),
             w10=sum(t["ex_gross"] > 0.01 for t in rest4),
             rest_pos=sum(t["ex_gross"] > 0 for t in rest4))
    q["bin4"] = binof(q["tc4_pct"])
    # rest4 is always the other 2 positives + both negatives
    assert q["rest_pos"] == 2 and close(q["rest_neg2_g"], neg_g, 1e-9)
    assert close(q["rest_pos2_g"], pos4_g - q["removed_g"], 1e-9)
    assert close(rg4, q["rest_pos2_g"] + q["rest_neg2_g"], 1e-9)
    # tc4*<0 <=> removed pair gross > S6 (accounting identity, not a rule)
    assert (q["tc4_pct"] < 0) == (q["removed_g"] > S6)
    # delta identity vs original rest-5 tc*: (S - 5*g_big809 - removed_g)/20 in pp
    assert abs(q["delta_vs_orig_pp"] - (S - 5 * big809["ex_gross"] - q["removed_g"]) / 20 * 100) < 1e-9
    new6.append(q)
new6.sort(key=lambda q: q["tc4"])
assert len(new6) == 6
# re-ranking: order of the 6 pairs is identical to their original order
assert [(q["a"]["code"], q["b"]["code"]) for q in new6] == \
       [(p["a"]["code"], p["b"]["code"]) for p in pp_non]
assert all(q["tc4_pct"] < 0 for q in new6) and all(q["bin4"] == "LT0" for q in new6)
assert all(q["removed_g"] > S6 for q in new6)

for i, q in enumerate(new6, 1):
    a, b, o = q["a"], q["b"], q["orig"]
    print(f"PP5183_DETAIL rank_new={i}/6 removed={a['code']}@{a['entry']}+{b['code']}@{b['entry']} "
          f"ex_gross_a_pct={a['ex_gross']*100:.4f} ex_gross_b_pct={b['ex_gross']*100:.4f} "
          f"removed_gross={q['removed_g']:.4f} removed_share_S6={q['removed_g']/S6:.4f} "
          f"removed_share_pos4={q['removed_g']/pos4_g:.4f} removed_share_S_orig={q['removed_g']/S:.4f} "
          f"tc4_star_pct={q['tc4_pct']:.4f} delta_vs_tc6_pp={q['delta_vs_tc6_pp']:.4f} bin_new={q['bin4']} "
          f"orig_tc5_pct={o['tc_pct']:.4f} delta_vs_orig_pp={q['delta_vs_orig_pp']:.4f} "
          f"orig_rank10={pp_rank10[id(o)]}/10 orig_rank_nonneg6={pp_rank6[id(o)]}/6 bin_orig={o['bin']} "
          f"rest4_gross={q['rg4']:.4f} rest_pos2_gross={q['rest_pos2_g']:.4f} "
          f"rest_neg2_gross={q['rest_neg2_g']:.4f} "
          f"rest4_025={q['s025']:.4f} rest4_05={q['s05']:.4f} rest4_10={q['s10']:.4f} "
          f"wins025={q['w025']}/4 wins05={q['w05']}/4 wins10={q['w10']}/4 rest_pos={q['rest_pos']}/4")

def dist5183(lab, vals_pct, rest05_vals, rest_n):
    x = list(vals_pct); dq = quant(x)
    bins = {bb: sum(binof(v) == bb for v in x) for bb in ("LT0", "B0_05", "B05_10", "GT10")}
    print(f"CONTRAST5183 grp={lab} n_pairs={len(x)} tc_mean_pct={float(np.mean(x)):.4f} "
          f"tc_sd_sample_pct={float(np.std(x, ddof=1)):.4f} tc_min_pct={dq[0]:.4f} "
          f"tc_p25_pct={dq[25]:.4f} tc_median_pct={dq[50]:.4f} tc_p75_pct={dq[75]:.4f} "
          f"tc_max_pct={dq[100]:.4f} tc_iqr_pp={dq[75]-dq[25]:.4f} tc_range_pp={dq[100]-dq[0]:.4f} "
          f"bins_LT0={bins['LT0']} bins_0_05={bins['B0_05']} bins_05_10={bins['B05_10']} "
          f"bins_GT10={bins['GT10']} n_neg_tc={sum(v < 0 for v in x)}/{len(x)} "
          f"rest{rest_n}_05_range=[{min(rest05_vals):.4f},{max(rest05_vals):.4f}]")
    return dq

q_new = dist5183("NEW6_AFTER_EX809", [q["tc4_pct"] for q in new6], [q["s05"] for q in new6], 4)
q_o10 = dist5183("ORIG10", pp_tc, [p["s05"] for p in pp], 5)
q_o6 = dist5183("ORIG_SAME6_NONNEG", [p["tc_pct"] for p in pp_non], [p["s05"] for p in pp_non], 5)
deltas = [q["delta_vs_orig_pp"] for q in new6]
print(f"PAIRED5183 same6_pairs n=6 delta_tc_mean_pp={float(np.mean(deltas)):.4f} "
      f"delta_tc_median_pp={float(np.median(deltas)):.4f} "
      f"delta_tc_range_pp=[{min(deltas):.4f},{max(deltas):.4f}] "
      f"all_delta_negative={all(v < 0 for v in deltas)} "
      f"new_median_minus_orig10_median_pp={q_new[50]-q_o10[50]:.4f} "
      f"new_mean_minus_orig10_mean_pp={float(np.mean([q['tc4_pct'] for q in new6]))-float(np.mean(pp_tc)):.4f} "
      f"new_median_minus_orig6_median_pp={q_new[50]-q_o6[50]:.4f} "
      f"new_range_pp={q_new[100]-q_new[0]:.4f} orig10_range_pp={q_o10[100]-q_o10[0]:.4f} "
      f"orig6_range_pp={q_o6[100]-q_o6[0]:.4f} "
      f"range_ratio_new_vs_orig6={(q_new[100]-q_new[0])/(q_o6[100]-q_o6[0]):.4f} "
      f"new_max_tc_pct={q_new[100]:.4f} orig10_min_tc_pct={q_o10[0]:.4f} "
      f"new_all_below_orig10_min={q_new[100] < q_o10[0]} "
      f"gap_new_max_to_orig10_min_pp={q_o10[0]-q_new[100]:.4f} "
      f"tc6_star_pct={tc6*100:.4f} new_median_minus_tc6_pp={q_new[50]-tc6*100:.4f} "
      f"order_same_as_orig6=True")
print("ORDER5183_NEW6_ASC " + " < ".join(
    f"{q['a']['code']}+{q['b']['code']}[{q['bin4']}]:{q['tc4_pct']:.4f}%" for q in new6))
print("ORDER5183_ORIG10_ASC " + " < ".join(
    f"{p['a']['code']}+{p['b']['code']}[{p['bin']}]:{p['tc_pct']:.4f}%" for p in pp))

# within new6: pairs containing next-biggest positive sh603006 vs not (descriptive)
next_big = max(pos4, key=lambda t: t["ex_gross"])
with_nb = [q for q in new6 if next_big["code"] in (q["a"]["code"], q["b"]["code"])]
without_nb = [q for q in new6 if next_big["code"] not in (q["a"]["code"], q["b"]["code"])]
assert len(with_nb) == 3 and len(without_nb) == 3
for lab, w in [(f"WITH_{next_big['code']}", with_nb), (f"WITHOUT_{next_big['code']}", without_nb)]:
    x = [q["tc4_pct"] for q in w]
    print(f"SUB5183 grp={lab} n_pairs={len(w)}/6 tc_mean_pct={float(np.mean(x)):.4f} "
          f"tc_median_pct={float(np.median(x)):.4f} tc_range_pct=[{min(x):.4f},{max(x):.4f}] "
          f"removed_gross_range=[{min(q['removed_g'] for q in w):.4f},"
          f"{max(q['removed_g'] for q in w):.4f}] "
          f"rest4_05_range=[{min(q['s05'] for q in w):.4f},{max(q['s05'] for q in w):.4f}] "
          f"wins05_set={sorted(set(q['w05'] for q in w))} wins10_set={sorted(set(q['w10'] for q in w))}")
gaps = [(new6[i + 1]["tc4_pct"] - new6[i]["tc4_pct"], i + 1) for i in range(5)]
print(f"GAP5183 adjacent_gaps_pp=" + ",".join(f"r{i}->r{i+1}:{g:.4f}" for g, i in gaps) +
      f" max_gap_pp={max(gaps)[0]:.4f} max_gap_after_rank={max(gaps)[1]} "
      f"with_nextbig_max_tc_pct={max(q['tc4_pct'] for q in with_nb):.4f} "
      f"without_nextbig_min_tc_pct={min(q['tc4_pct'] for q in without_nb):.4f} "
      f"sub_gap_pp={min(q['tc4_pct'] for q in without_nb)-max(q['tc4_pct'] for q in with_nb):.4f} "
      f"next_biggest={next_big['code']} ex_gross_pct={next_big['ex_gross']*100:.4f} "
      f"share_pos4={next_big['ex_gross']/pos4_g:.4f} S6_gross={S6:.4f} "
      f"smallest_removed_pair_gross={min(q['removed_g'] for q in new6):.4f} "
      f"smallest_removed_minus_S6={min(q['removed_g'] for q in new6)-S6:.4f}")
for t in pos4:
    print(f"APPEAR5183 code={t['code']}@{t['entry']} ex_gross_pct={t['ex_gross']*100:.4f} "
          f"share_pos4={t['ex_gross']/pos4_g:.4f} "
          f"n_in_new6={sum(t['code'] in (q['a']['code'], q['b']['code']) for q in new6)}/6 "
          f"n_in_new_bottom3={sum(t['code'] in (q['a']['code'], q['b']['code']) for q in new6[:3])}/3 "
          f"n_in_new_top3={sum(t['code'] in (q['a']['code'], q['b']['code']) for q in new6[3:])}/3 "
          f"n_in_orig_neg4={sum(t['code'] in (p['a']['code'], p['b']['code']) for p in pp_neg)}/4")
# ---- assertions on 5183 headline numbers (from first run, re-verified) ----
assert [round(q["tc4_pct"], 4) for q in new6] == \
    [-0.6402, -0.5735, -0.5718, -0.2924, -0.2906, -0.2240]
assert close(q_new[50], -0.4321, 5e-5)
assert close(float(np.mean([q["tc4_pct"] for q in new6])), -0.4321, 5e-5)
assert close(q_new[100] - q_new[0], 0.4162, 5e-5)
assert close(float(np.median(deltas)), -0.8061, 5e-5)
assert close(min(deltas), -0.8477, 5e-5) and close(max(deltas), -0.7645, 5e-5)
assert close(sums6[0.0025], -0.0094) and close(sums6[0.005], -0.0244) and close(sums6[0.01], -0.0544)
assert (wins6[0.0025], wins6[0.005], wins6[0.01]) == (4, 4, 1)
assert close(max(gaps)[0], 0.2794, 5e-5) and max(gaps)[1] == 3
print("ASSERT_OK_5183: S6=0.0056 tc6_pct=0.0933 new6_tc_pct=[-0.6402,-0.5735,-0.5718,"
      "-0.2924,-0.2906,-0.2240] median_pct=-0.4321 mean_pct=-0.4321 range_pp=0.4162 "
      "bins_LT0=6/6 delta_vs_orig_median_pp=-0.8061 delta_range_pp=[-0.8477,-0.7645] "
      "order_same_as_orig6=True max_gap_pp=0.2794_after_rank3")
print("formal_pass=0 (5183 POS_POS tc* audit after removing sz002809 cont. 5178, "
      "remaining-4-pos 6 pairs rest-4 tc* vs original 10 / same 6 pairs only, "
      "no filter proposed, no threshold scan, no five-line claim)")

# ---- 5188: LOO audit of remaining 6 (after removing sz002809) ----
# rest-5 tc*_loo = (S6-g)/5 ; delta vs tc6 = (tc6-g)/5 (identity, asserted)
# tc*_loo<0 <=> g>S6 ; mean of 6 LOO tc* == tc6 exactly (identity)
# NOTE identity: rest-5 here = original 7 minus {sz002809, X}, so each LOO
# tc* equals the original 5178 pair tc* of (sz002809+X); asserted vs find().
loo6 = []
for t in trades6:
    rest5 = [u for u in trades6 if u is not t]
    rg5 = sum(u["ex_gross"] for u in rest5); tc5 = rg5 / 5
    assert abs(tc5 - (S6 - t["ex_gross"]) / 5) < 1e-12
    assert abs((tc5 - tc6) - (tc6 - t["ex_gross"]) / 5) < 1e-12
    assert (tc5 < 0) == (t["ex_gross"] > S6)
    orig_pair = find("sz002809", t["code"])
    assert abs(tc5 * 100 - orig_pair["tc_pct"]) < 1e-9
    q = dict(t=t, rg5=rg5, tc5=tc5, tc5_pct=tc5 * 100,
             delta_pp=tc5 * 100 - tc6 * 100, orig_pair=orig_pair,
             rest_pos=sum(u["ex_gross"] > 0 for u in rest5),
             rest_neg=sum(u["ex_gross"] < 0 for u in rest5),
             rest_pos_g=sum(u["ex_gross"] for u in rest5 if u["ex_gross"] > 0),
             rest_neg_g=sum(u["ex_gross"] for u in rest5 if u["ex_gross"] < 0),
             s025=rg5 - 5 * 0.0025, s05=rg5 - 5 * 0.005, s10=rg5 - 5 * 0.01,
             w025=sum(u["ex_gross"] > 0.0025 for u in rest5),
             w05=sum(u["ex_gross"] > 0.005 for u in rest5),
             w10=sum(u["ex_gross"] > 0.01 for u in rest5))
    q["bin"] = binof(q["tc5_pct"])
    loo6.append(q)
loo6.sort(key=lambda q: q["tc5"])  # ascending tc* = descending removed ex_gross
assert len(loo6) == 6
assert [q["t"]["code"] for q in loo6] == [t["code"] for t in sorted(trades6, key=lambda u: -u["ex_gross"])]
assert abs(float(np.mean([q["tc5"] for q in loo6])) - tc6) < 1e-12  # mean LOO == tc6
for i, q in enumerate(loo6, 1):
    t = q["t"]
    print(f"LOO5188_DETAIL rank_loo={i}/6 removed={t['code']}@{t['entry']} sign={'POS' if t['ex_gross']>0 else 'NEG'} "
          f"ex_gross_pct={t['ex_gross']*100:.4f} removed_share_S6={t['ex_gross']/S6:.4f} "
          f"tc5_star_pct={q['tc5_pct']:.4f} delta_vs_tc6_pp={q['delta_pp']:.4f} bin={q['bin']} "
          f"orig_pair_sz002809_plus_tc_pct={q['orig_pair']['tc_pct']:.4f} "
          f"rest5_gross={q['rg5']:.4f} rest_pos={q['rest_pos']}/5 rest_neg={q['rest_neg']}/5 "
          f"rest_pos_gross={q['rest_pos_g']:.4f} rest_neg_gross={q['rest_neg_g']:.4f} "
          f"rest5_025={q['s025']:.4f} rest5_05={q['s05']:.4f} rest5_10={q['s10']:.4f} "
          f"wins025={q['w025']}/5 wins05={q['w05']}/5 wins10={q['w10']}/5")
x6 = [q["tc5_pct"] for q in loo6]; dq6 = quant(x6)
bins6 = {bb: sum(binof(v) == bb for v in x6) for bb in ("LT0", "B0_05", "B05_10", "GT10")}
print(f"DIST5188_LOO6 n=6 tc6_star_pct={tc6*100:.4f} mean_pct={float(np.mean(x6)):.4f} "
      f"mean_minus_tc6_pp={float(np.mean(x6))-tc6*100:.4f} sd_sample_pct={float(np.std(x6, ddof=1)):.4f} "
      f"min_pct={dq6[0]:.4f} p25_pct={dq6[25]:.4f} median_pct={dq6[50]:.4f} p75_pct={dq6[75]:.4f} "
      f"max_pct={dq6[100]:.4f} iqr_pp={dq6[75]-dq6[25]:.4f} range_pp={dq6[100]-dq6[0]:.4f} "
      f"median_minus_tc6_pp={dq6[50]-tc6*100:.4f} bins_LT0={bins6['LT0']} bins_0_05={bins6['B0_05']} "
      f"bins_05_10={bins6['B05_10']} bins_GT10={bins6['GT10']} n_neg_tc={sum(v<0 for v in x6)}/6 "
      f"n_below_tc6={sum(v<tc6*100 for v in x6)}/6 n_above_tc6={sum(v>tc6*100 for v in x6)}/6 "
      f"rest5_025_range=[{min(q['s025'] for q in loo6):.4f},{max(q['s025'] for q in loo6):.4f}] "
      f"rest5_05_range=[{min(q['s05'] for q in loo6):.4f},{max(q['s05'] for q in loo6):.4f}] "
      f"rest5_10_range=[{min(q['s10'] for q in loo6):.4f},{max(q['s10'] for q in loo6):.4f}]")
print("ORDER5188_LOO6_ASC " + " < ".join(
    f"ex_{q['t']['code']}[{q['bin']}]:{q['tc5_pct']:.4f}%" for q in loo6) +
    f" | tc6_star={tc6*100:.4f}%_between_rank4_and_rank5={loo6[3]['tc5_pct']<tc6*100<loo6[4]['tc5_pct']}")
for lab, w in [("REMOVE_POS4", [q for q in loo6 if q["t"]["ex_gross"] > 0]),
               ("REMOVE_NEG2", [q for q in loo6 if q["t"]["ex_gross"] < 0])]:
    x = [q["tc5_pct"] for q in w]
    print(f"SUB5188 grp={lab} n={len(w)}/6 tc_mean_pct={float(np.mean(x)):.4f} "
          f"tc_median_pct={float(np.median(x)):.4f} tc_range_pct=[{min(x):.4f},{max(x):.4f}] "
          f"delta_vs_tc6_range_pp=[{min(q['delta_pp'] for q in w):.4f},{max(q['delta_pp'] for q in w):.4f}] "
          f"rest5_05_range=[{min(q['s05'] for q in w):.4f},{max(q['s05'] for q in w):.4f}] "
          f"wins05_set={sorted(set(q['w05'] for q in w))} wins10_set={sorted(set(q['w10'] for q in w))} "
          f"rest_pos_set={sorted(set(q['rest_pos'] for q in w))}")
gaps6 = [(loo6[i + 1]["tc5_pct"] - loo6[i]["tc5_pct"], i + 1) for i in range(5)]
print(f"GAP5188 adjacent_gaps_pp=" + ",".join(f"r{i}->r{i+1}:{g:.4f}" for g, i in gaps6) +
      f" max_gap_pp={max(gaps6)[0]:.4f} max_gap_after_rank={max(gaps6)[1]} "
      f"sign_boundary_gap_pp={loo6[4]['tc5_pct']-loo6[3]['tc5_pct']:.4f} "
      f"S6_gross={S6:.4f} smallest_pos_ex_gross={min(t['ex_gross'] for t in pos4):.4f} "
      f"smallest_pos_minus_S6={min(t['ex_gross'] for t in pos4)-S6:.4f} "
      f"largest_pos_ex_gross={max(t['ex_gross'] for t in pos4):.4f}")
# contrast vs 5183 new6 (rest-4 pos-pos) and vs full7 tc*
print(f"CONTRAST5188 tc6_pct={tc6*100:.4f} loo6_median_pct={dq6[50]:.4f} loo6_range_pp={dq6[100]-dq6[0]:.4f} "
      f"new6_5183_median_pct={q_new[50]:.4f} new6_5183_range_pp={q_new[100]-q_new[0]:.4f} "
      f"loo6_median_minus_new6_median_pp={dq6[50]-q_new[50]:.4f} "
      f"full7_tc_pct={tc_full*100:.4f} loo6_max_minus_full7_pp={dq6[100]-tc_full*100:.4f} "
      f"n_loo6_above_full7={sum(v>tc_full*100 for v in x6)}/6")
assert [round(q["tc5_pct"], 4) for q in loo6] == [-0.3125, -0.0876, -0.0343, -0.0329, 0.4856, 0.5417]
assert [q["t"]["code"] for q in loo6] == ["sh603006", "sz001256", "sz001282", "sz002830", "sh605155", "sh603163"]
assert bins6 == {"LT0": 4, "B0_05": 1, "B05_10": 1, "GT10": 0}
assert close(dq6[50], -0.0336, 5e-5) and close(dq6[100] - dq6[0], 0.8542, 5e-5)
assert close(float(np.mean(x6)), tc6 * 100, 5e-5)
print("ASSERT_OK_5188: tc6_pct=0.0933 loo6_tc_pct=[-0.3125,-0.0876,-0.0343,-0.0329,0.4856,0.5417] "
      "mean_pct=0.0933(=tc6 identity) median_pct=-0.0336 range_pp=0.8542 bins_LT0=4/6 "
      "order=ex_gross_desc each_equals_orig_pair_sz002809+X")
print("formal_pass=0 (5188 LOO audit of remaining 6 after removing sz002809 cont. 5183, "
      "rest-5 tc* re-ranking vs tc6*=0.0933% only, no filter proposed, "
      "no threshold scan, no five-line claim)")
