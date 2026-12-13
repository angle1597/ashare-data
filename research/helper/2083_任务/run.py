#!/usr/bin/env python3
"""HELPER 2083: yearly A/B attribution sensitivity after cross-group dedup (2078 follow-up).
Descriptive only: no model, no rule, no threshold scan, no pass claim (292), trials=0.
Frozen definitions from 2038/2043/2048/2053/2058/2063/2068/2073 (core code copied
from 2068 run.py): mirror episode prior10>=50% merged, head t0; features t0-10;
both_hot vol20>=0.0446337 and turn20>=6.06064 (p75 kept 3410, full-sample post-hoc,
non-tradable); tail fwd10=C[t0+10]/C[t0]-1>=+50% close-to-close hypothetical
(fill unverified). Near-duplicate: same symbol, consecutive kept episodes, t0 gap
<=5 trading days (pre-specified, not scanned); window t0 in 2024-26.
Order convention (same for both attributions): FIRST within-group chain dedup
(2068 rest + 2073 both-hot, keep earliest t0 per cluster) = 2073 baseline, THEN
cross-group pairs: (A) keep both-hot end, drop rest end; (B) keep rest end, drop
both-hot end. Interaction checked explicitly: whether any cross-pair episode also
sits in a within-group cluster / was already dropped by within-group dedup, and
whether cross ends are distinct (a segment in >1 cross pair would break the
one-drop-per-pair counting)."""
import numpy as np, os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')

BASE = os.path.expanduser("~/workspace/18w-work")
paths = [f"{BASE}/data/cache_full5_v2.npz", f"{BASE}/bs_aligned_v2.npz",
         f"{BASE}/turn_aligned_v2.npz"]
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


# --- within-group chain dedup (2068 rest / 2073 both-hot), keep earliest ---
def within_pairs(mask):
    by_sym = {}
    for i in range(len(keep)):
        if mask[i]:
            by_sym.setdefault(keep[i][0], []).append(i)
    pairs = []
    for j, lst in by_sym.items():
        lst = sorted(lst, key=lambda i: keep[i][1])
        for a, b in zip(lst, lst[1:]):
            g = keep[b][1] - keep[a][1]
            if g <= 5:
                pairs.append((a, b, g))
    return pairs

def clusters_of(pairs):
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b, g in pairs:
        parent[find(a)] = find(b)
    cl = {}
    for a, b, g in pairs:
        for i in (a, b):
            cl.setdefault(find(i), set()).add(i)
    return [sorted(s, key=lambda i: keep[i][1]) for s in cl.values()]

rest_pairs = within_pairs(rest & late)
both_pairs = within_pairs(both & late)
rest_clusters, both_clusters = clusters_of(rest_pairs), clusters_of(both_pairs)
base_keep = np.ones(len(keep), dtype=bool)   # 2073 baseline keep mask
for s in rest_clusters + both_clusters:
    for i in s[1:]:
        base_keep[i] = False
in_rest_cluster = {i for s in rest_clusters for i in s}
in_both_cluster = {i for s in both_clusters for i in s}
print(f"\nwithin-group: rest pairs={len(rest_pairs)} clusters={len(rest_clusters)} "
      f"dropped={sum(len(s)-1 for s in rest_clusters)} | both pairs={len(both_pairs)} "
      f"clusters={len(both_clusters)} dropped={sum(len(s)-1 for s in both_clusters)}")

# --- cross-group pairs: consecutive kept episodes (all groups, 2024-26), gap<=5,
#     one end both-hot, one end rest (2068/2073 definition) ---
by_sym = {}
for i in range(len(keep)):
    if late[i]:
        by_sym.setdefault(keep[i][0], []).append(i)
cross, consec_all = [], 0
for j, lst in by_sym.items():
    lst = sorted(lst, key=lambda i: keep[i][1])
    for a, b in zip(lst, lst[1:]):
        consec_all += 1
        g = keep[b][1] - keep[a][1]
        if g <= 5 and bool(both[a]) != bool(both[b]):
            cross.append((a, b, g))
cross.sort(key=lambda p: keep[p[0]][1])
both_ends = [a if both[a] else b for a, b, g in cross]
rest_ends = [b if both[a] else a for a, b, g in cross]
print(f"\n=== CROSS-GROUP pairs 2024-26 ===")
print(f"cross_pairs={len(cross)} consecutive_same_sym_pairs_all_groups={consec_all}")
print(f"gap_dist={dict(sorted(Counter(g for _,_,g in cross).items()))} "
      f"direction both->rest={sum(1 for a,b,g in cross if both[a])} "
      f"rest->both={sum(1 for a,b,g in cross if not both[a])}")
print(f"by_year_of_earlier={dict(sorted(Counter(int(days[keep[a][1]][:4]) for a,b,g in cross).items()))} "
      f"symbols={len({keep[a][0] for a,b,g in cross})} episodes={len({i for a,b,g in cross for i in (a,b)})}")
print(f"tail_ends both_ends_tail={int(tail[both_ends].sum())} rest_ends_tail={int(tail[rest_ends].sum())} "
      f"pairs_with_any_tail={sum(1 for a,b,g in cross if tail[a] or tail[b])}")
print(f"distinct both_ends={len(set(both_ends))} rest_ends={len(set(rest_ends))} "
      f"(one-drop-per-pair valid iff both == n_pairs)")
print(f"interaction: cross episodes also in within-group cluster: "
      f"both_ends_in_both_cluster={sum(1 for i in both_ends if i in in_both_cluster)} "
      f"rest_ends_in_rest_cluster={sum(1 for i in rest_ends if i in in_rest_cluster)}; "
      f"already dropped by within-group dedup: both_ends={sum(1 for i in both_ends if not base_keep[i])} "
      f"rest_ends={sum(1 for i in rest_ends if not base_keep[i])}")
for a, b, g in cross:
    print(f"CROSS sym={syms[keep[a][0]]} t0a={days[keep[a][1]]} botha={bool(both[a])} taila={bool(tail[a])} "
          f"fwd10a={fwd[a]:+.4f} t0b={days[keep[b][1]]} bothb={bool(both[b])} tailb={bool(tail[b])} "
          f"fwd10b={fwd[b]:+.4f} gap={g}")

# --- attributions on top of 2073 baseline ---
def drop_mask(idxs):
    m = base_keep.copy()
    for i in idxs:
        m[i] = False
    return m
maskA = drop_mask(rest_ends)   # A: keep both-hot end, drop rest end
maskB = drop_mask(both_ends)   # B: keep rest end, drop both-hot end

def report(nm, m):
    bn, bk, bs = cell(both & late & m); rn, rk, rs = cell(rest & late & m)
    print(f"{nm}: both n={bn} tail={bk} share={bs*100:.4f}% ({bs*100:.2f}%) | "
          f"rest n={rn} tail={rk} share={rs*100:.4f}% ({rs*100:.2f}%) | diff_both-rest={(bs-rs)*100:+.4f}pp ({(bs-rs)*100:+.2f}pp)")
    for y in (2024, 2025, 2026):
        bn, bk, bs = cell(both & (years == y) & m); rn, rk, rs = cell(rest & (years == y) & m)
        print(f"  {y}: both {bk}/{bn}={bs*100:.2f}% | rest {rk}/{rn}={rs*100:.2f}% | diff={(bs-rs)*100:+.2f}pp")
    return cell(both & late & m), cell(rest & late & m)

print("\n=== RECOMPUTED shares (within-group dedup first, then cross attribution) ===")
base_b, base_r = report("BASELINE 2073 (cross not deduped)", base_keep)
a_b, a_r = report("A keep-both-end drop-rest-end", maskA)
b_b, b_r = report("B keep-rest-end drop-both-end", maskB)
print(f"dropped_vs_baseline A rest={base_r[0]-a_r[0]} (tail {base_r[1]-a_r[1]}) both={base_b[0]-a_b[0]} | "
      f"B both={base_b[0]-b_b[0]} (tail {base_b[1]-b_b[1]}) rest={base_r[0]-b_r[0]}")
print(f"diff_vs_baseline_pp A={(a_b[2]-a_r[2]-base_b[2]+base_r[2])*100:+.4f} "
      f"B={(b_b[2]-b_r[2]-base_b[2]+base_r[2])*100:+.4f} "
      f"A_minus_B_diff_pp={((a_b[2]-a_r[2])-(b_b[2]-b_r[2]))*100:+.4f}")

print("\ngroup fwd10 (for P2; gross, net=gross-cost flat):")
stats_line("BASELINE both", both & late & base_keep)
stats_line("BASELINE rest", rest & late & base_keep)
stats_line("A both (=baseline)", both & late & maskA)
stats_line("A rest", rest & late & maskA)
stats_line("B both", both & late & maskB)
stats_line("B rest (=baseline)", rest & late & maskB)
for nm, m in [("BASELINE", base_keep), ("A", maskA), ("B", maskB)]:
    for y in (2024, 2025, 2026):
        stats_line(f"{nm} {y} both", both & (years == y) & m)
        stats_line(f"{nm} {y} rest", rest & (years == y) & m)

# --- 2083 focus: yearly baseline/A/B comparison, direction-flip judgement ---
print("\n=== 2083 YEARLY baseline/A/B (year = t0 year) ===")
yearly={}
for nm,m in [("BASELINE",base_keep),("A",maskA),("B",maskB)]:
    yearly[nm]={}
    for y in (2024,2025,2026):
        bn,bk,bs=cell(both&(years==y)&m); rn,rk,rs=cell(rest&(years==y)&m)
        d=(bs-rs)*100
        yearly[nm][y]=(bn,bk,bs*100,rn,rk,rs*100,d)
        print(f"YEARLY {nm} {y}: both {bk}/{bn}={bs*100:.4f}% ({bs*100:.2f}%) | rest {rk}/{rn}={rs*100:.4f}% ({rs*100:.2f}%) | diff={d:+.4f}pp ({d:+.2f}pp) sign={'neg' if d<0 else 'pos' if d>0 else 'zero'}")
for y in (2024,2025,2026):
    bd=yearly["BASELINE"][y][6]; ad=yearly["A"][y][6]; bbd=yearly["B"][y][6]
    print(f"YEARLY_MOVE {y}: A-baseline={ad-bd:+.4f}pp B-baseline={bbd-bd:+.4f}pp A-B={ad-bbd:+.4f}pp "
          f"band_width={abs(ad-bbd):.4f}pp flip_A={ (ad<0)!=(bd<0) } flip_B={ (bbd<0)!=(bd<0) }")
    # deleted segments per year per side (denominator-only check)
    print(f"YEARLY_DROPPED {y}: A_rest_dropped={yearly['BASELINE'][y][3]-yearly['A'][y][3]} tail_dropped={yearly['BASELINE'][y][4]-yearly['A'][y][4]} | "
          f"B_both_dropped={yearly['BASELINE'][y][0]-yearly['B'][y][0]} tail_dropped={yearly['BASELINE'][y][1]-yearly['B'][y][1]}")

checks = []
checks.append(("anchor_chase_10717_3445", len(chase_pairs) == 10717 and len(chase_eps) == 3445))
checks.append(("eligible_anchor_4174577", funnel['eligible'] == 4174577))
checks.append(("kept_3410_both542_rest2868", len(K) == 3410 and int(both.sum()) == 542 and int(rest.sum()) == 2868))
checks.append(("thresholds_anchor", abs(vol_thr - 0.0446337) < 1e-6 and abs(turn_thr - 6.06064) < 1e-4))
dedup2063 = np.ones(len(keep), dtype=bool)
for i, (j, t, ln) in enumerate(keep):
    if str(syms[j]) == "sz000158" and days[t] == "2024-09-25":
        dedup2063[i] = False
checks.append(("anchor_2063_both_3of345_dedup1_2of344",
               cell(both & late)[:2] == (345, 3) and cell(both & late & dedup2063)[:2] == (344, 2)))
checks.append(("anchor_within_rest179_both43", len(rest_pairs) == 179 and len(both_pairs) == 43))
checks.append(("anchor_baseline2073_both_2of302_rest_48of1463",
               base_b[:2] == (302, 2) and base_r[:2] == (1463, 48)))
checks.append(("anchor_cross_17_all_nontail", len(cross) == 17
               and not any(tail[a] or tail[b] for a, b, g in cross)))
checks.append(("cross_ends_distinct_17_17", len(set(both_ends)) == 17 and len(set(rest_ends)) == 17))
checks.append(("cross_no_overlap_within_clusters",
               not any(i in in_both_cluster for i in both_ends)
               and not any(i in in_rest_cluster for i in rest_ends)
               and all(base_keep[i] for i in both_ends + rest_ends)))
checks.append(("A_counts", a_b[:2] == (302, 2) and a_r[:2] == (1446, 48)))
checks.append(("B_counts", b_b[:2] == (285, 2) and b_r[:2] == (1463, 48)))

checks.append(("anchor_AB_diff_-2.66_-2.58pp",
               round((a_b[2]-a_r[2])*100,2)==-2.66 and round((b_b[2]-b_r[2])*100,2)==-2.58
               and round((base_b[2]-base_r[2])*100,2)==-2.62))
checks.append(("anchor_yearly_A_rest_4.29_3.49_1.57",
               [round(yearly["A"][y][5],2) for y in (2024,2025,2026)]==[4.29,3.49,1.57]
               and [(yearly["A"][y][4],yearly["A"][y][3]) for y in (2024,2025,2026)]==[(26,606),(16,458),(6,382)]))
checks.append(("anchor_yearly_B_both_1.25_0.00_0.83",
               [round(yearly["B"][y][2],2) for y in (2024,2025,2026)]==[1.25,0.00,0.83]
               and [(yearly["B"][y][1],yearly["B"][y][0]) for y in (2024,2025,2026)]==[(1,80),(0,84),(1,121)]))
checks.append(("yearly_baseline_counts",
               [(yearly["BASELINE"][y][1],yearly["BASELINE"][y][0],yearly["BASELINE"][y][4],yearly["BASELINE"][y][3]) for y in (2024,2025,2026)]
               ==[(1,86,26,612),(0,91,16,465),(1,125,6,386)]))
checks.append(("yearly_diff_rounded_baseline_A_B",
               [round(yearly["BASELINE"][y][6],2) for y in (2024,2025,2026)]==[-3.09,-3.44,-0.75]
               and [round(yearly["A"][y][6],2) for y in (2024,2025,2026)]==[-3.13,-3.49,-0.77]
               and [round(yearly["B"][y][6],2) for y in (2024,2025,2026)]==[-3.00,-3.44,-0.73]))
checks.append(("yearly_no_direction_flip_all_neg",
               all(yearly[nm][y][6]<0 for nm in ("BASELINE","A","B") for y in (2024,2025,2026))))
checks.append(("yearly_dropped_6_7_4_tail0",
               [yearly["BASELINE"][y][3]-yearly["A"][y][3] for y in (2024,2025,2026)]==[6,7,4]
               and [yearly["BASELINE"][y][0]-yearly["B"][y][0] for y in (2024,2025,2026)]==[6,7,4]
               and all(yearly["BASELINE"][y][4]==yearly["A"][y][4] and yearly["BASELINE"][y][1]==yearly["B"][y][1] for y in (2024,2025,2026))))
for nm, ok in checks:
    print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)}")
print("\ntrials=0 (2083: yearly split and A/B attributions pre-specified in task/2078, no scan/model/rule; descriptive only, no pass claim per 292)")
print("limits: order convention = within-group chain dedup first (2073 baseline), then cross attribution; "
      "cross ends have zero overlap with within-group clusters and are all distinct, so the reverse order "
      "gives identical counts here (verified by interaction counts above, not assumed); A/B are two "
      "bookkeeping conventions, neither is a rule; cross pairs crossing 2024 boundary not counted; "
      "turn %/price adjustment unverified; fwd10 close-to-close hypothetical, sealed limit-up/suspension "
      "fill not simulated unverified; C[t+10] NaN excluded (bias unverified); both_hot post-hoc "
      "full-sample p75 non-tradable; 2026 incomplete year")
