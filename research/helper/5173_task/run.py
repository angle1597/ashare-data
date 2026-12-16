#!/usr/bin/env python3
"""5173 audit: 21-pair double-removal tc* distribution composition audit
(cont. 5168). Same 7 trades / double-removal口径 as 5168 (S_gross=0.0416,
tc*=0.5941%, rest-5 tc* per pair). This item only audits the full
distribution of the 21 pair tc* values: quantiles, sign-group composition
(pos-pos / pos-neg / neg-neg of the two removed trades), bin composition
(<0 / 0-0.5% / 0.5-1% / >1%), and extreme-pair composition. Audit only,
NO filter proposed, no threshold scan. formal_pass=0. Assertions reconcile
5168 headline numbers. Quantiles: numpy percentile, linear interpolation."""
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
print("ASSERT_OK_5173_BASE vs 5163/5168: S_gross=0.0416 tc_star_pct=0.5941 sums=0.0241/0.0066/-0.0284 "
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
    print(f"PAIR5173 grp={p['g']} removed={a['code']}@{a['entry']}+{b['code']}@{b['entry']} "
          f"removed_gross={p['removed_g']:.4f} removed_share_S={p['removed_g']/S:.4f} "
          f"rest5_gross={rg:.4f} tc_star_rest5_pct={tc*100:.4f} delta_pp={p['delta']:.4f} "
          f"rest025={p['s025']:.4f} rest05={p['s05']:.4f} rest10={p['s10']:.4f} "
          f"wins025={p['w025']}/5 wins05={p['w05']}/5 wins10={p['w10']}/5 rest_pos={p['rest_pos']}/5")

# ---- 5173: sign groups of the two removed trades ----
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
print("ASSERT_OK_5173 vs 5168: pairs=21 double_neg2_tc=1.6350% double_top2pos_tc=-0.3125% "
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
    print(f"GROUP5173 grp={g} n_pairs={len(w)}/21 share={len(w)/21:.4f} "
          f"mean_pct={float(np.mean(x)):.4f} min_pct={gq[0]:.4f} p25_pct={gq[25]:.4f} "
          f"median_pct={gq[50]:.4f} p75_pct={gq[75]:.4f} max_pct={gq[100]:.4f} "
          f"range_pp={gq[100]-gq[0]:.4f} bins_LT0={bins['LT0']} bins_0_05={bins['B0_05']} "
          f"bins_05_10={bins['B05_10']} bins_GT10={bins['GT10']} "
          f"rest05_min={min(p['s05'] for p in w):.4f} rest05_max={max(p['s05'] for p in w):.4f}")

# ---- bin composition (boundaries: <0, [0,0.5), [0.5,1.0], >1.0; % units) ----
for b, lab in [("LT0", "<0"), ("B0_05", "0-0.5"), ("B05_10", "0.5-1"), ("GT10", ">1")]:
    w = sorted([p for p in pairs if p["bin"] == b], key=lambda p: p["tc"])
    comp = {g: sum(p["sg"] == g for p in w) for g in ("POS_POS", "POS_NEG", "NEG_NEG")}
    print(f"BIN5173 bin={lab}% n={len(w)}/21 share={len(w)/21:.4f} "
          f"pos_pos={comp['POS_POS']} pos_neg={comp['POS_NEG']} neg_neg={comp['NEG_NEG']} "
          f"tc_range_pct=[{w[0]['tc_pct']:.4f},{w[-1]['tc_pct']:.4f}] "
          f"pairs=" + ",".join(f"{p['a']['code']}+{p['b']['code']}[{p['sg']}]:{p['tc_pct']:.4f}%"
                                for p in w))

# ---- extreme pairs ----
for lab, sel in [("BOTTOM3", alltc[:3]), ("TOP3", alltc[-3:][::-1])]:
    for i, p in enumerate(sel, 1):
        print(f"EXTREME5173 {lab} rank={i} removed={p['a']['code']}+{p['b']['code']} "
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
print("formal_pass=0 (5173 double-removal 21-pair tc* distribution composition "
      "audit cont. 5168, quantiles/sign-groups/bins/extremes only, no filter "
      "proposed, no threshold scan, no five-line claim)")
