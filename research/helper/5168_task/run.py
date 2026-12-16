#!/usr/bin/env python3
"""5168 audit: 7-trade double-removal (leave-two-out) critical-cost composition
audit (cont. 5163). Object: same 7 trades as 5158/5163 (double-band ex-top3,
ex-sh603739, ex-2025-neg2), S(tc)=0.0416-7tc, tc*=0.5941%. This item:
double-remove neg2 / top2-pos / one-pos-one-neg (all C(7,2)=21 pairs grouped),
rest-5 tc* and net sums at 0.25%/0.5%/1%. Audit only, NO filter, no threshold
scan. formal_pass=0. Peer EW recomputed only for the 7 trades, same frozen
口径 as 5163 front section (SW F004V static map 19 sources, panel
cache_full5_v2, ledger_62_seed0); assertions reconcile 5163 key numbers."""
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
print("ASSERT_OK_5168 vs 5163: S_gross=0.0416 tc_star_pct=0.5941 sums=0.0241/0.0066/-0.0284 "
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
    print(f"PAIR5168 grp={p['g']} removed={a['code']}@{a['entry']}+{b['code']}@{b['entry']} "
          f"removed_gross={p['removed_g']:.4f} removed_share_S={p['removed_g']/S:.4f} "
          f"rest5_gross={rg:.4f} tc_star_rest5_pct={tc*100:.4f} delta_pp={p['delta']:.4f} "
          f"rest025={p['s025']:.4f} rest05={p['s05']:.4f} rest10={p['s10']:.4f} "
          f"wins025={p['w025']}/5 wins05={p['w05']}/5 wins10={p['w10']}/5 rest_pos={p['rest_pos']}/5")

for g in ("NEG_NEG", "TOP2_POS", "POS_POS_OTHER", "POS_NEG"):
    v = [p for p in pairs if p["g"] == g]
    tcs = sorted(p["tc"] * 100 for p in v)
    print(f"GROUP5168 grp={g} n_pairs={len(v)} tc_rest5_min_pct={tcs[0]:.4f} "
          f"tc_rest5_median_pct={float(np.median(tcs)):.4f} tc_rest5_max_pct={tcs[-1]:.4f} "
          f"rest05_min={min(p['s05'] for p in v):.4f} rest05_max={max(p['s05'] for p in v):.4f} "
          f"n_tc_below_025={sum(p['tc'] < 0.0025 for p in v)}/{len(v)} "
          f"n_tc_below_05={sum(p['tc'] < 0.005 for p in v)}/{len(v)} "
          f"n_tc_above_10={sum(p['tc'] > 0.01 for p in v)}/{len(v)} "
          f"n_rest05_neg={sum(p['s05'] < 0 for p in v)}/{len(v)} "
          f"n_rest10_pos={sum(p['s10'] > 0 for p in v)}/{len(v)}")

alltc = sorted(pairs, key=lambda p: p["tc"])
print(f"ALL21 tc_rest5_min={alltc[0]['a']['code']}+{alltc[0]['b']['code']}:{alltc[0]['tc']*100:.4f}% "
      f"max={alltc[-1]['a']['code']}+{alltc[-1]['b']['code']}:{alltc[-1]['tc']*100:.4f}% "
      f"median_pct={float(np.median([p['tc']*100 for p in pairs])):.4f} "
      f"range_pp={(alltc[-1]['tc']-alltc[0]['tc'])*100:.4f} "
      f"n_below_025={sum(p['tc']<0.0025 for p in pairs)}/21 "
      f"n_below_05={sum(p['tc']<0.005 for p in pairs)}/21 "
      f"n_between_05_10={sum(0.005<=p['tc']<=0.01 for p in pairs)}/21 "
      f"n_above_10={sum(p['tc']>0.01 for p in pairs)}/21")
print("ORDER21_ASC " + " < ".join(
    f"{p['a']['code']}+{p['b']['code']}[{p['g']}]:{p['tc']*100:.4f}%" for p in alltc))

# headline contrasts + non-additivity vs single LOO deltas
def find(c1, c2):
    return next(p for p in pairs if {p["a"]["code"], p["b"]["code"]} == {c1, c2})
for label, c1, c2 in [("DOUBLE_NEG2", "sh605155", "sh603163"),
                      ("DOUBLE_TOP2POS", "sz002809", "sh603006")]:
    p = find(c1, c2)
    d1 = (loo[c1] - tc_full) * 100; d2 = (loo[c2] - tc_full) * 100
    print(f"{label} removed={c1}+{c2} removed_gross={p['removed_g']:.4f} "
          f"removed_share_S={p['removed_g']/S:.4f} rest5_gross={p['rg']:.4f} "
          f"tc_star_rest5_pct={p['tc']*100:.4f} delta_pp={p['delta']:.4f} "
          f"rest025={p['s025']:.4f} rest05={p['s05']:.4f} rest10={p['s10']:.4f} "
          f"wins025={p['w025']}/5 wins05={p['w05']}/5 wins10={p['w10']}/5 "
          f"loo1_delta_pp={d1:.4f},{d2:.4f} loo1_delta_sum_pp={d1+d2:.4f} "
          f"double_minus_loo1sum_pp={p['delta']-(d1+d2):.4f} "
          f"rest_codes={','.join(t['code'] for t in trades if t['code'] not in (c1, c2))}")
pn = [p for p in pairs if p["g"] == "POS_NEG"]
pn_sorted = sorted(pn, key=lambda p: p["tc"])
print(f"POS_NEG_DETAIL min={pn_sorted[0]['a']['code']}+{pn_sorted[0]['b']['code']}:"
      f"{pn_sorted[0]['tc']*100:.4f}% rest05={pn_sorted[0]['s05']:.4f} "
      f"max={pn_sorted[-1]['a']['code']}+{pn_sorted[-1]['b']['code']}:"
      f"{pn_sorted[-1]['tc']*100:.4f}% rest05={pn_sorted[-1]['s05']:.4f}")
print("formal_pass=0 (5168 7笔双剔临界成本构成审计 cont. 5163, double-removal "
      "neg2/top2-pos/pos-neg rest5 tc*/net sums only, no filter proposed, "
      "no threshold scan, no five-line claim)")
