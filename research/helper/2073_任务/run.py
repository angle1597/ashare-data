#!/usr/bin/env python3
"""HELPER 2073: chain dedup of 43 near-duplicate pairs inside both-hot group.
Descriptive only: no model, no rule, no threshold scan, no pass claim (292), trials=0.
Frozen definitions from 2038/2043/2048/2053/2058: mirror episode prior10>=50%, merged,
head t0; features t0-10; both_hot vol20>=0.0446337 and turn20>=6.06064 (p75 kept 3410,
full-sample post-hoc, non-tradable); tail fwd10=C[t0+10]/C[t0]-1>=+50% close-to-close
hypothetical (fill unverified).
This item: 2068 found 43 near-duplicate pairs inside both-hot 2024-26 (2063 deduped
only the sz000158 pair). Here chain-dedup all 43: same symbol, consecutive kept
episodes both both-hot, t0 gap <=5 trading days (pre-specified, not scanned), clusters
keep earliest t0 (sensitivity latest); compare vs 2063 2/344 and 2068 rest 48/1463.
Cross-group 17 pairs counted separately, not deduped. Descriptive only."""
import numpy as np, os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')

BASE = os.path.expanduser("~/workspace/18w-work")
paths = [f"{BASE}/data/cache_full5_v2.npz", f"{BASE}/bs_aligned_v2.npz",
         f"{BASE}/turn_aligned_v2.npz", f"{BASE}/data/daily_bs.parquet"]
# note: computation reads first three aligned panels (2063/2068 caliber);
# daily_bs.parquet is manifest-hashed only (no parquet engine in env)
for p in paths:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    print(f"MANIFEST {p} sha256={h.hexdigest()} bytes={os.path.getsize(p)}")

c = np.load(paths[0]); C = c['C'].astype(float)
days = [str(d) for d in c['days']]; syms = c['syms']
b = np.load(paths[1]); isST = b['isST']; amt = b['amt'].astype(float)
t_ = np.load(paths[2]); turn = t_['turn'].astype(float)
assert (b['days'] == c['days']).all() and (t_['days'] == c['days']).all()
assert (b['syms'] == syms).all() and (t_['syms'] == syms).all()
T, N = C.shape
print(f"panel {days[0]}..{days[-1]} T={T} N={N}")

with np.errstate(invalid='ignore', divide='ignore'):
    mcap_daily = np.where((turn > 0) & np.isfinite(amt), amt / (turn / 100.0), np.nan)
    R = np.full_like(C, np.nan); R[1:] = C[1:] / C[:-1] - 1

chase_pairs, funnel = [], Counter()
for t in range(20, T - 10):
    lo = t - 19
    tw, mw, aw = turn[lo:t+1], mcap_daily[lo:t+1], amt[lo:t+1]
    cnt = np.sum(np.isfinite(tw) & np.isfinite(mw), axis=0)
    with np.errstate(invalid='ignore'):
        turn20 = np.nanmean(np.where(np.isfinite(tw), tw, np.nan), axis=0)
        mcap20 = np.nanmedian(mw, axis=0)
        amt20 = np.nanmedian(np.where(np.isfinite(aw), aw, np.nan), axis=0)
        vol20 = np.nanstd(R[lo:t+1], axis=0, ddof=1)
    nret = np.sum(np.isfinite(R[lo:t+1]), axis=0)
    prior20 = C[t] / C[t-20] - 1
    fut = C[t+10] / C[t] - 1
    prior10 = C[t] / C[t-10] - 1
    base = np.isfinite(C[t])
    funnel['finite_close'] += int(base.sum())
    funnel['nonST'] += int((base & ~isST[t]).sum())
    funnel['price>=3'] += int((base & ~isST[t] & (C[t] >= 3)).sum())
    elig = (base & ~isST[t] & (C[t] >= 3) & np.isfinite(fut) & np.isfinite(prior20)
            & np.isfinite(mcap20) & (mcap20 > 0) & np.isfinite(turn20) & (turn20 > 0)
            & np.isfinite(vol20) & np.isfinite(amt20) & (amt20 > 0)
            & (cnt >= 10) & (nret >= 15))
    funnel['eligible'] += int(elig.sum())
    for j in np.where(elig & np.isfinite(prior10) & (prior10 >= 0.50))[0]:
        chase_pairs.append((int(j), t))

def episodes(pairs):
    eps = []
    for j, t in sorted(pairs):
        if eps and eps[-1][0] == j and eps[-1][1] + eps[-1][2] == t:
            eps[-1] = (j, eps[-1][1], eps[-1][2] + 1)
        else:
            eps.append((j, t, 1))
    return eps

chase_eps = episodes(chase_pairs)
print(f"signal_days {days[20]}..{days[T-11]} funnel(stock-days) {dict(funnel)}")
print(f"chase_stock_days={len(chase_pairs)} chase_episodes={len(chase_eps)}")

def feat_at(t, j):
    lo = t - 19
    if lo < 0: return None
    tw, mw, aw = turn[lo:t+1, j], mcap_daily[lo:t+1, j], amt[lo:t+1, j]
    cnt = np.sum(np.isfinite(tw) & np.isfinite(mw)); nret = np.sum(np.isfinite(R[lo:t+1, j]))
    with np.errstate(invalid='ignore'):
        turn20 = np.nanmean(np.where(np.isfinite(tw), tw, np.nan))
        mcap20 = np.nanmedian(mw); amt20 = np.nanmedian(np.where(np.isfinite(aw), aw, np.nan))
        vol20 = np.nanstd(R[lo:t+1, j], ddof=1)
    prior20 = C[t, j] / C[t-20, j] - 1 if t >= 20 else np.nan
    v = np.array([mcap20/1e8, amt20/1e8, turn20, vol20, prior20])
    if not (np.isfinite(v).all() and v[0] > 0 and v[1] > 0 and v[2] > 0 and cnt >= 10 and nret >= 15):
        return None
    return v

rows_m10, keep = [], []
for j, t, ln in chase_eps:
    v = feat_at(t - 10, j)
    if v is not None:
        rows_m10.append(v); keep.append((j, t, ln))
K = np.array(rows_m10)
print(f"shifted t0-10 chase kept={len(K)}/{len(chase_eps)} dropped={len(chase_eps)-len(K)}")

fwd = np.array([C[t+10, j] / C[t, j] - 1 for j, t, ln in keep])
years = np.array([int(days[t][:4]) for _, t, _ in keep])
vol_thr = float(np.quantile(K[:, 3], .75)); turn_thr = float(np.quantile(K[:, 2], .75))
print(f"HOT thresholds (p75 kept t0-10, full-sample descriptive): vol20>={vol_thr:.6g} turn20>={turn_thr:.6g}")
both = (K[:, 3] >= vol_thr) & (K[:, 2] >= turn_thr)
rest = ~both
tail = fwd >= 0.50
print(f"both_hot n={int(both.sum())} tail={int((both&tail).sum())} share={np.mean(tail[both])*100:.2f}%")
print(f"rest n={int(rest.sum())} tail={int((rest&tail).sum())} share={np.mean(tail[rest])*100:.2f}%")
print(f"all n={len(K)} tail={int(tail.sum())} share={np.mean(tail)*100:.2f}% fwd_finite={int(np.isfinite(fwd).sum())}/{len(fwd)}")

def cell(m):
    n=int(m.sum()); k=int((m & tail).sum())
    return n,k,(k/n if n else np.nan)

def stats_line(nm,m):
    x=fwd[m]; q=np.quantile(x,[.1,.5,.9])
    nets=" ".join(f"net{c*100:g}%_med={np.median(x-c):+.4f},mean={np.mean(x-c):+.4f}" for c in (0.0025,0.005,0.01))
    print(f"{nm} n={int(m.sum())} tail={int((m&tail).sum())} share={np.mean(tail[m])*100:.2f}% "
          f"fwd10 mean={x.mean():+.4f} p10/med/p90={q[0]:+.4f}/{q[1]:+.4f}/{q[2]:+.4f} {nets}")

late=(years>=2024)&(years<=2026)
print("\nanchors BEFORE dedup (2058/2053 reproduction):")
for y in (2024,2025,2026):
    bn,bk,bs=cell(both&(years==y)); rn,rk,rs=cell(rest&(years==y))
    print(f"{y}: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | diff={(bs-rs)*100:+.2f}pp")
bn,bk,bs=cell(both&late); rn,rk,rs=cell(rest&late)
print(f"2024-26: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | diff={(bs-rs)*100:+.2f}pp")


# --- 2073: chain dedup inside both-hot group (43 pairs found in 2068 context) ---
# Definition reused from 2068: same symbol, consecutive kept episodes within group+window,
# t0 gap <=5 trading days; chain pairs into clusters; keep earliest (sensitivity latest).
# Cross-group pairs counted separately, NOT deduped (attribution ambiguous).

def census(mask, label, print_pairs=True):
    idxs = [i for i in range(len(keep)) if mask[i]]
    by_sym = {}
    for i in idxs:
        by_sym.setdefault(keep[i][0], []).append(i)
    pairs, all_pairs, consec_gaps = [], [], []
    for j, lst in by_sym.items():
        lst = sorted(lst, key=lambda i: keep[i][1])
        for a, b in zip(lst, lst[1:]):
            g = keep[b][1] - keep[a][1]
            consec_gaps.append(g)
            if g <= 5:
                pairs.append((a, b, g))
        for x in range(len(lst)):
            for y in range(x + 1, len(lst)):
                g = keep[lst[y]][1] - keep[lst[x]][1]
                if g <= 5:
                    all_pairs.append((lst[x], lst[y], g))
                else:
                    break
    pairs.sort(key=lambda p: (keep[p[0]][1], str(syms[keep[p[0]][0]])))
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b, g in pairs:
        parent[find(a)] = find(b)
    clusters = {}
    for a, b, g in pairs:
        for i in (a, b):
            clusters.setdefault(find(i), set()).add(i)
    cluster_list = [sorted(s, key=lambda i: keep[i][1]) for s in clusters.values()]
    cluster_list.sort(key=lambda s: keep[s[0]][1])
    print(f"\n=== CENSUS {label} ===")
    print(f"episodes n={len(idxs)} tail={int(tail[idxs].sum())} symbols={len(by_sym)} "
          f"consecutive_same_sym_pairs={len(consec_gaps)}")
    print(f"near_dup_consecutive_pairs(gap<=5)={len(pairs)} "
          f"all_unordered_pairs(gap<=5)={len(all_pairs)} clusters={len(cluster_list)} "
          f"episodes_in_clusters={sum(len(s) for s in cluster_list)} "
          f"dropped_keep_earliest={sum(len(s)-1 for s in cluster_list)}")
    print(f"gap_dist_consecutive_near={dict(sorted(Counter(g for _,_,g in pairs).items()))}")
    print(f"cluster_size_dist={dict(sorted(Counter(len(s) for s in cluster_list).items()))}")
    tt = Counter((bool(tail[a]), bool(tail[b])) for a, b, g in pairs)
    print(f"pair_tail_types (earlier,later): tail-tail={tt.get((True,True),0)} "
          f"tail-nontail={tt.get((True,False),0)} nontail-tail={tt.get((False,True),0)} "
          f"nontail-nontail={tt.get((False,False),0)}")
    print(f"episodes_in_clusters_tail={sum(int(tail[i]) for s in cluster_list for i in s)} "
          f"dropped_tail_keep_earliest={sum(int(tail[i]) for s in cluster_list for i in s[1:])} "
          f"dropped_tail_keep_latest={sum(int(tail[i]) for s in cluster_list for i in s[:-1])}")
    print(f"pairs_by_year_of_earlier={dict(sorted(Counter(int(days[keep[a][1]][:4]) for a,_,_ in pairs).items()))}")
    for a, b, g in (pairs if print_pairs else []):
        ja, ta, la = keep[a]; jb, tb, lb = keep[b]
        print(f"PAIR sym={syms[ja]} t0a={days[ta]} eplena={la} taila={bool(tail[a])} fwd10a={fwd[a]:+.4f} "
              f"t0b={days[tb]} eplenb={lb} tailb={bool(tail[b])} fwd10b={fwd[b]:+.4f} gap={g}")
    for s in cluster_list:
        if len(s) > 2:
            print("CLUSTER>2 sym=" + str(syms[keep[s[0]][0]]) + " " +
                  " ".join(f"{days[keep[i][1]]}(tail={bool(tail[i])},fwd10={fwd[i]:+.4f})" for i in s))
    return pairs, all_pairs, cluster_list

pairs, all_pairs, clusters = census(both & late, "PRIMARY both_hot 2024-26 (43 pairs per 2068)")
# rest census only to reproduce 2068 deduped rest comparator 48/1463
rpairs, _, rclusters = census(rest & late, "COMPARATOR rest 2024-26 (2068 dedup)", print_pairs=False)

def dedup_mask(cluster_list, keep_latest=False):
    m = np.ones(len(keep), dtype=bool)
    for s in cluster_list:
        for i in (s[:-1] if keep_latest else s[1:]):
            m[i] = False
    return m

# 2063 comparator mask: drop only sz000158 2024-09-25
both2063 = np.ones(len(keep), dtype=bool)
for i, (j, t, ln) in enumerate(keep):
    if str(syms[j]) == "sz000158" and days[t] == "2024-09-25":
        both2063[i] = False

rdm = dedup_mask(rclusters)  # 2068 rest keep-earliest
for label, dm in [("AFTER both dedup keep-earliest", dedup_mask(clusters)),
                  ("AFTER both dedup keep-latest sensitivity", dedup_mask(clusters, True))]:
    print(f"\n{label}: dropped={int((both & late & ~dm).sum())} "
          f"dropped_tail={int((both & late & ~dm & tail).sum())}")
    for y in (2024, 2025, 2026):
        bn, bk, bs = cell(both & (years == y) & dm)
        b0 = cell(both & (years == y)); b63 = cell(both & (years == y) & both2063)
        rn, rk, rs = cell(rest & (years == y) & rdm)
        print(f"{y}: both n={bn} tail={bk} share={bs*100:.2f}% (before {b0[1]}/{b0[0]}={b0[2]*100:.2f}%; "
              f"2063 {b63[1]}/{b63[0]}={b63[2]*100:.2f}%) | rest_dedup2068 n={rn} tail={rk} share={rs*100:.2f}% | "
              f"diff_both-rest={(bs-rs)*100:+.2f}pp diff_vs2063={(bs-b63[2])*100:+.2f}pp")
    bn, bk, bs = cell(both & late & dm); b63 = cell(both & late & both2063)
    rn, rk, rs = cell(rest & late & rdm)
    print(f"2024-26: both n={bn} tail={bk} share={bs*100:.2f}% (before 3/345=0.87%; "
          f"2063 {b63[1]}/{b63[0]}={b63[2]*100:.2f}%) | rest_dedup2068 n={rn} tail={rk} share={rs*100:.2f}% | "
          f"diff_both-rest={(bs-rs)*100:+.2f}pp diff_vs2063={(bs-b63[2])*100:+.2f}pp")

# --- cross-group pairs: separate count only, not deduped ---
idxs = [i for i in range(len(keep)) if late[i]]
by_sym = {}
for i in idxs:
    by_sym.setdefault(keep[i][0], []).append(i)
cross, consec_all = [], 0
for j, lst in by_sym.items():
    lst = sorted(lst, key=lambda i: keep[i][1])
    for a, b in zip(lst, lst[1:]):
        consec_all += 1
        if keep[b][1] - keep[a][1] <= 5 and bool(both[a]) != bool(both[b]):
            cross.append((a, b, keep[b][1] - keep[a][1]))
cross.sort(key=lambda p: keep[p[0]][1])
print(f"\n=== CROSS-GROUP separate count (not deduped) ===")
print(f"cross_pairs={len(cross)} consecutive_same_sym_pairs_all_groups_2024-26={consec_all}")
print(f"cross_gap_dist={dict(sorted(Counter(g for _,_,g in cross).items()))}")
print(f"cross_direction both->rest={sum(1 for a,b,_ in cross if both[a])} "
      f"rest->both={sum(1 for a,b,_ in cross if not both[a])}")
tt = Counter((bool(tail[a]), bool(tail[b])) for a, b, g in cross)
print(f"cross_pair_tail_types tail-tail={tt.get((True,True),0)} tail-nontail={tt.get((True,False),0)} "
      f"nontail-tail={tt.get((False,True),0)} nontail-nontail={tt.get((False,False),0)}")
print(f"cross_by_year_of_earlier={dict(sorted(Counter(int(days[keep[a][1]][:4]) for a,_,_ in cross).items()))}")
print(f"cross_symbols={len(set(keep[a][0] for a,_,_ in cross))} "
      f"cross_episodes={len(set([a for a,_,_ in cross]+[b for _,b,_ in cross]))}")
in_both_cl = set(i for s in clusters for i in s); in_rest_cl = set(i for s in rclusters for i in s)
print(f"cross_episodes_also_in_both_cluster={sum(1 for a,b,_ in cross for i in (a,b) if i in in_both_cl)} "
      f"also_in_rest_cluster={sum(1 for a,b,_ in cross for i in (a,b) if i in in_rest_cl)}")
for a, b, g in cross:
    print(f"CROSS sym={syms[keep[a][0]]} t0a={days[keep[a][1]]} botha={bool(both[a])} taila={bool(tail[a])} fwd10a={fwd[a]:+.4f} "
          f"t0b={days[keep[b][1]]} bothb={bool(both[b])} tailb={bool(tail[b])} fwd10b={fwd[b]:+.4f} gap={g}")

dm = dedup_mask(clusters)
print("\ngroup fwd10 (for P2; gross, net=gross-cost flat):")
stats_line("2024-26 both BEFORE", both & late)
stats_line("2024-26 both 2063 one-pair dedup", both & late & both2063)
stats_line("2024-26 both AFTER chain dedup keep-earliest", both & late & dm)
stats_line("2024-26 both AFTER chain dedup keep-latest", both & late & dedup_mask(clusters, True))
for y in (2024, 2025, 2026):
    stats_line(f"{y} both BEFORE", both & (years == y))
    stats_line(f"{y} both AFTER keep-earliest", both & (years == y) & dm)
stats_line("2024-26 rest AFTER 2068 dedup (comparator)", rest & late & rdm)

checks = []
checks.append(("anchor_chase_10717_3445", len(chase_pairs) == 10717 and len(chase_eps) == 3445))
checks.append(("eligible_anchor_4174577", funnel['eligible'] == 4174577))
checks.append(("kept_3410_both542_rest2868", len(K) == 3410 and int(both.sum()) == 542 and int(rest.sum()) == 2868))
checks.append(("thresholds_anchor", abs(vol_thr - 0.0446337) < 1e-6 and abs(turn_thr - 6.06064) < 1e-4))
checks.append(("anchor_both_2426_3of345_2063_2of344",
               cell(both & late)[:2] == (345, 3) and cell(both & late & both2063)[:2] == (344, 2)))
checks.append(("anchor_rest_2426_55of1642_dedup2068_48of1463",
               cell(rest & late)[:2] == (1642, 55) and cell(rest & late & rdm)[:2] == (1463, 48)))
checks.append(("pairs43_clusters39_in82", len(pairs) == 43 and len(clusters) == 39
               and sum(len(s) for s in clusters) == 82))
checks.append(("cross17", len(cross) == 17))
checks.append(("pairs_all_gaps_1to5_same_sym_both_late",
               all(1 <= g <= 5 and keep[a][0] == keep[b][0] and both[a] and both[b] and late[a] and late[b]
                   for a, b, g in pairs)))
checks.append(("dropped_equals_cluster_excess_43",
               int((both & late & ~dm).sum()) == sum(len(s) - 1 for s in clusters) == 43))
checks.append(("after_counts_consistent",
               cell(both & late & dm)[0] == 345 - int((both & late & ~dm).sum())
               and cell(both & late & dm)[1] == 3 - int((both & late & ~dm & tail).sum())))
for nm, ok in checks:
    print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)}")
print("\ntrials=0 (gap<=5 pre-specified in 2068/task, no threshold scan/model/rule; descriptive only, no pass claim per 292)")
print("limits: primary dedup restricted to episodes with t0 in 2024-26 and both in both-hot group; "
      "cross-group 17 pairs counted separately, not deduped (either-side attribution would be a new rule); "
      "window-boundary pairs not deduped; cluster chaining can span >5d end-to-end (CLUSTER>2 lines); "
      "keep-earliest vs keep-latest tail count same here, yearly denominators may shift across year boundary; "
      "turn %/price adjustment unverified; fwd10 close-to-close hypothetical, sealed limit-up/suspension "
      "fill not simulated unverified; C[t+10] NaN excluded (bias unverified); both_hot post-hoc full-sample "
      "p75 non-tradable; 2026 incomplete year; daily_bs.parquet manifest-hashed only, computation on "
      "aligned npz panels as 2063/2068")
