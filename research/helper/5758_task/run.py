#!/usr/bin/env python3
"""5758 industry concentration: 62 frozen holdings industry distribution +
single-industry slot-cap (1/2/3 of 8) terminal recalculation.
Engine head verbatim 5755/5616/5601 (SHA gate, v2 window, burst-day skip, 8 slots,
next-close buy hold10 defer, 30 seeds); assert baseline median @0.5% = 2.7307.
Industry: panels have no industry column; SW L1 F004V via 2892 local union recipe
(static latest VARYDATE, semantics unverified, not PIT) as labelled proxy.
Cap arms sequential-permutation pick; cap8 arm isolates rng-method effect.
formal_pass=0 diagnostic only.
"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

cands_base = cand_lists62(mask_base, elig_base)
cands_np = cand_lists62(mask_np, elig_np)

# ================= 5758 industry concentration + single-industry cap =================
# Industry field availability audit (local, checked in-script):
#  - v2 panels cache_full5_v2/bs_aligned_v2 carry NO industry column (keys printed).
#  - SW L1 (F004V) IS locally available via 2892 canonical union recipe
#    (2565 cache + 2582 csv + local helper*/sw_rows_*.csv + 1560/1565 F004V_menlei),
#    static latest-VARYDATE row per code; VARYDATE semantics unverified, NOT strict PIT.
#  - Sina 48-industry snapshot exists (helper-45) but lower coverage in 432 (61% W4 signals);
#    not used here; SW union is the proxy, labelled as such. UNMAPPED kept separate.
# Cap rule (predeclared, no scan-to-revive): at entry, a candidate is admissible only if
# current holdings (incl. same-day picks already made) in its industry < cap_slots,
# cap_slots in {1,2,3} of 8 slots (=12.5%/25%/37.5% slot share). Main arms cap UNMAPPED
# as its own bucket identically; sensitivity cap2_uncap_unmapped leaves UNMAPPED uncapped.
# Pick order within a day: rng.permutation of admissible-order candidate list, greedy fill
# free slots respecting cap (sequential). NOTE rng method differs from frozen run62
# (rng.choice subset); cap8 sequential arm isolates that method effect. Baseline anchor
# is frozen run62 verbatim. formal_pass=0: diagnostic only, no filter adopted.
import csv, glob, json, os
from collections import Counter, defaultdict
print(f"PANEL_KEYS cache={list(d.files)} bs={list(bs.files)} industry_col_in_panel=0", flush=True)
WS = str(W)
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]
sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""),
                                        "F004V": r.get("F004V", "")}
                                       for c, v in sorted(_cache.items())
                                       for r in v.get("sw_rows") or []]))
sw_sources.append(("batch2_2582", load_sw(
    f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
_local = sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") +
                glob.glob(f"{WS}/helper*/out/sw_rows_*.csv"))
for _f in _local:
    sw_sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sw_sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))
sw_rows_by_code = defaultdict(list); _seen = set()
for _label, _rows in sw_sources:
    _codes = set(r["code"] for r in _rows); _seen |= _codes
    for r in _rows:
        if r["F004V"]: sw_rows_by_code[r["code"]].append(r)
ind_of_code = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
               for c, rs in sw_rows_by_code.items()}
multi = sum(1 for rs in sw_rows_by_code.values() if len(set(r["F004V"] for r in rs)) > 1)
code6 = [x[-6:] for x in syms]
ind = np.array([ind_of_code.get(c, "UNMAPPED") for c in code6])
print(f"SW_SOURCES n={len(sw_sources)} local_csv={len(_local)} union_codes={len(_seen)} "
      f"codes_with_F004V={len(sw_rows_by_code)} industries={len(set(ind_of_code.values()))} "
      f"codes_multi_F004V={multi}", flush=True)
print(f"COVERAGE panel mapped={int((ind!='UNMAPPED').sum())}/{N} "
      f"rate={(ind!='UNMAPPED').mean():.4f} unmapped={int((ind=='UNMAPPED').sum())}", flush=True)
assert pool_count(cands_base) == 6258
print(f"62 pool baseline={pool_count(cands_base)} cand_days={len(cands_base)}", flush=True)

def hhi(counter):
    tot = sum(counter.values()); sh = np.array([v/tot for v in counter.values()])
    return float((sh**2).sum())
def dist_line(tag, counter):
    tot = sum(counter.values()); mapped = tot - counter.get("UNMAPPED", 0)
    cm = Counter({k: v for k, v in counter.items() if k != "UNMAPPED"})
    top = counter.most_common(5)
    print(f"DIST {tag} total={tot} mapped={mapped} mapped_rate={mapped/tot:.4f} "
          f"industries_present={len(cm)} hhi_incl_unmapped={hhi(counter):.4f} "
          f"hhi_mapped_only={hhi(cm):.4f} eff_ind_mapped={1/hhi(cm):.2f} "
          f"top5=" + ",".join(f"{k}:{v}({v/tot:.4f})" for k, v in top), flush=True)
    return top

cand_counter = Counter(ind[i] for v in cands_base.values() for i in v)
cand_uniq = Counter(ind[i] for i in set(i for v in cands_base.values() for i in v))
dist_line("candidate_stockdays", cand_counter)
dist_line("candidate_uniq_stocks", cand_uniq)
for k, v in cand_counter.most_common():
    print(f"IND_CAND {k} stockdays={v} share={v/sum(cand_counter.values()):.4f}", flush=True)

# baseline frozen 30 seeds @0.5 + costs
base = {}
for cost in COSTS:
    eqs = [run62(sd, cands_base, cost) for sd in range(30)]
    terms = np.array([x[0][-1] for x in eqs])
    base[cost] = (terms, eqs)
    print(f"BASE cost={cost:.2%} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
          f"p90={np.percentile(terms,90):.4f} trades_med={np.median([len(x[1]) for x in eqs]):.0f}", flush=True)
assert abs(np.median(base[0.005][0]) - 2.7307) < 5e-5
print("ASSERT reproduce_62_frozen_med@0.5%=2.7307 OK", flush=True)
eqs05 = base[0.005][1]
dds = [float(np.min(eq/np.maximum.accumulate(eq)-1)) for eq, _ in eqs05]
print(f"BASE_DD med={np.median(dds):.4f} p10={np.percentile(dds,10):.4f} p90={np.percentile(dds,90):.4f}", flush=True)
trade_counter = Counter(ind[i] for _, tr in eqs05 for _, i, _, _ in tr)
dist_line("baseline_seed_trades30", trade_counter)
for k, v in trade_counter.most_common():
    facs = [fac for _, tr in eqs05 for _, i, fac, _ in tr if ind[i] == k]
    print(f"IND_TRADE {k} n={v} share={v/sum(trade_counter.values()):.4f} "
          f"fac_med={np.median(facs):.4f} fac_mean={np.mean(facs):.4f}", flush=True)
# PIT-at-entry sensitivity on baseline trades (static vs latest VARYDATE<=entry)
diff = norow = tot_tr = 0
for _, tr in eqs05:
    for en, i, fac, ex in tr:
        tot_tr += 1
        rs = [r for r in sw_rows_by_code.get(code6[i], []) if r["VARYDATE"] <= days[en]]
        if not rs:
            if ind[i] != "UNMAPPED": norow += 1
        elif sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"] != ind[i]:
            diff += 1
print(f"PIT_SENS baseline_trades={tot_tr} static_vs_pit_diff={diff} ({diff/tot_tr:.4f}) "
      f"no_row_yet_but_static_mapped={norow} ({norow/tot_tr:.4f})", flush=True)
# daily holdings concentration baseline (slot-count share; capital weights not used)
maxshare8, maxshare_hold, hhi_day = [], [], []
for _, tr in eqs05:
    by_day = defaultdict(Counter)
    for en, i, fac, ex in tr:
        for t in range(en, max(ex, en+1)):
            if s <= t <= e: by_day[t][ind[i]] += 1
    for t, c in by_day.items():
        h = sum(c.values()); mx = max(c.values())
        maxshare8.append(mx/8); maxshare_hold.append(mx/h)
        cm = Counter({k: v for k, v in c.items() if k != "UNMAPPED"})
        if cm: hhi_day.append(hhi(cm))
for nm, v in (("max_ind_share_of_8slots", maxshare8), ("max_ind_share_of_holdings", maxshare_hold),
              ("daily_hhi_mapped", hhi_day)):
    v = np.array(v)
    print(f"HOLD_CONC {nm} n_days_pooled={len(v)} med={np.median(v):.4f} p90={np.percentile(v,90):.4f} "
          f"max={v.max():.4f} share_days_gt_0.25={float((v>0.25).mean()):.4f} "
          f"share_days_gt_0.375={float((v>0.375).mean()):.4f}", flush=True)

def run_cap(seed, cost, cap_slots, cap_unmapped=True):
    """62 engine with single-industry slot cap; sequential permutation pick (see header)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []; forgone = 0; cap_bind_days = 0
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                fac = P_coarse[t, i]/P_coarse[ent[j], i] - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands_base:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [int(i) for i in cands_base[t] if i not in held]
            if free and cl:
                cnt = Counter(ind[h] for h in hold if h >= 0)
                order = [cl[q] for q in rng.permutation(len(cl))]
                picked = []
                for i in order:
                    if len(picked) >= len(free): break
                    if ind[i] == "UNMAPPED" and not cap_unmapped:
                        pass
                    elif cnt[ind[i]] >= cap_slots:
                        continue
                    picked.append(i); cnt[ind[i]] += 1
                want = min(len(free), len(cl))
                if len(picked) < want:
                    forgone += want - len(picked); cap_bind_days += 1
                for j, i in zip(free, picked):
                    hold[j] = i; ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades, forgone, cap_bind_days

def weekly_t(trades):
    wk = {}
    for en, i, fac, ex in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

arms = [("cap8_seq_sanity", 8, True), ("cap3_37.5pct", 3, True),
        ("cap2_25pct", 2, True), ("cap1_12.5pct", 1, True),
        ("cap2_uncap_unmapped", 2, False)]
arm_terms05 = {}
for name, cs, cu in arms:
    for cost in COSTS:
        res = [run_cap(sd, cost, cs, cu) for sd in range(30)]
        terms = np.array([r[0][-1] for r in res])
        dd = [float(np.min(r[0]/np.maximum.accumulate(r[0])-1)) for r in res]
        line = (f"ARM {name} cost={cost:.2%} term_med={np.median(terms):.4f} "
                f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
                f"dd_med={np.median(dd):.4f} trades_med={np.median([len(r[1]) for r in res]):.0f} "
                f"forgone_med={np.median([r[2] for r in res]):.0f} "
                f"bind_days_med={np.median([r[3] for r in res]):.0f}")
        if cost == 0.005:
            arm_terms05[name] = terms
            ratio = terms/base[0.005][0]
            if 'cap8_seq_sanity' in arm_terms05 and name != 'cap8_seq_sanity':
                r8 = terms/arm_terms05['cap8_seq_sanity']
                print(f"PAIRED_VS_CAP8 {name} ratio_med={np.median(r8):.4f} "
                      f"p10={np.percentile(r8,10):.4f} p90={np.percentile(r8,90):.4f} "
                      f"share_above_cap8={float((r8>1).mean()):.4f}", flush=True)
            line += (f" paired_ratio_vs_base_med={np.median(ratio):.4f} "
                     f"paired_ratio_p10={np.percentile(ratio,10):.4f} "
                     f"paired_ratio_p90={np.percentile(ratio,90):.4f} "
                     f"share_seeds_above_base={float((ratio>1).mean()):.4f}")
            tc = Counter(ind[i] for r in res for _, i, _, _ in r[1])
            line += f" trade_mapped_rate={1-tc.get('UNMAPPED',0)/sum(tc.values()):.4f}"
            print(line, flush=True)
            dist_line(f"{name}_seed_trades30", tc)
            # verify cap never violated on entry-day holdings (mapped; unmapped if capped)
            viol = 0; mxshare = 0.0
            for r in res:
                by_day = defaultdict(Counter)
                for en, i, fac, ex in r[1]:
                    for t in range(en, max(ex, en+1)):
                        if s <= t <= e: by_day[t][ind[i]] += 1
                for t, c in by_day.items():
                    for k, v in c.items():
                        if k == "UNMAPPED" and not cu: continue
                        mxshare = max(mxshare, v/8)
                        if v > cs: viol += 1
            print(f"CAP_CHECK {name} violations={viol} max_capped_ind_share_of_8={mxshare:.4f} "
                  f"cap_share={cs/8:.4f}", flush=True)
            assert viol == 0
            if name in ("cap2_25pct", "cap1_12.5pct"):
                ms = int(np.argsort(terms)[15])
                nw, wt = weekly_t(res[ms][1])
                print(f"WEEKLY {name} median_seed={ms} weeks={nw} weekly_t={wt:.2f}", flush=True)
                for nm, cond in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
                    vals = [float(np.prod([x[2] for x in r[1] if cond(int(yrs[x[0]]))])**(1/8))
                            for r in res]
                    print(f"SEG {name} {nm} approx_slotlog_med={np.median(vals):.4f}", flush=True)
                for y in range(2021, 2027):
                    vals = [float(np.prod([x[2] for x in r[1] if int(yrs[x[0]]) == y])**(1/8))
                            if any(int(yrs[x[0]]) == y for x in r[1]) else np.nan for r in res]
                    cnt = np.mean([sum(1 for x in r[1] if int(yrs[x[0]]) == y) for r in res])
                    print(f"YEAR {name} {y} trades_mean={cnt:.1f} approx_slotlog_med={np.nanmedian(vals):.4f}",
                          flush=True)
        else:
            print(line, flush=True)
# baseline weekly/seg/year for P2 comparability
msb = int(np.argsort(base[0.005][0])[15])
nw, wt = weekly_t(eqs05[msb][1])
print(f"WEEKLY base median_seed={msb} weeks={nw} weekly_t={wt:.2f}", flush=True)
for nm, cond in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
    vals = [float(np.prod([x[2] for x in tr if cond(int(yrs[x[0]]))])**(1/8)) for _, tr in eqs05]
    print(f"SEG base {nm} approx_slotlog_med={np.median(vals):.4f}", flush=True)
for y in range(2021, 2027):
    vals = [float(np.prod([x[2] for x in tr if int(yrs[x[0]]) == y])**(1/8))
            if any(int(yrs[x[0]]) == y for x in tr) else np.nan for _, tr in eqs05]
    cnt = np.mean([sum(1 for x in tr if int(yrs[x[0]]) == y) for _, tr in eqs05])
    print(f"YEAR base {y} trades_mean={cnt:.1f} approx_slotlog_med={np.nanmedian(vals):.4f}", flush=True)
print("UNVERIFIED mainboard_equal_weight_not_rerun rolling_OOS_none VARYDATE_semantics "
      "static_SW_not_PIT capital_weighted_industry_share_not_computed(slot-count only) "
      "sina48_not_used", flush=True)
print(f"formal_pass=0 elapsed={time.time()-t0:.1f}s", flush=True)
