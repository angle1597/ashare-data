#!/usr/bin/env python3
"""5038 爆发日非2024两日簇同票重叠审计(续5033): 2026-08-18/19被挡同票23只
后续收益与两日各自构成,判簇是同一批票重复计数还是独立信号.
被挡池构造与5033完全一致:引擎ref3071截断exec;T日信号,T+1收盘买
(mask[T]&elig[T+1]&traded[T+1]&~luS[T+1]),持10日,到期entry+10起首个
traded&~dnS收盘卖.净收益=r-cost.只审计不改规则,in-sample,formal_pass=0."""
import pathlib, hashlib
import numpy as np
ENG = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0517-1215/ref3071/run.py"
src = ENG.read_text()
print("ENGINE", ENG, "sha256", hashlib.sha256(src.encode()).hexdigest()[:16], "bytes", len(src))
cut = src.index("# ---------- 基线复现")
g = {"__name__": "ref3071_prefix"}
exec(compile(src[:cut], str(ENG), "exec"), g)
days, mask, elig, traded, luS, dnS = g["days"], g["mask"], g["elig"], g["traded"], g["luS"], g["dnS"]
s, e, P, syms = g["s"], g["e"], g["P_coarse"], g["syms"]
HD = 10
cn_all = np.array([int(mask[t].sum()) for t in range(len(days))])
burst_sig = [t for t in range(s, e) if cn_all[t] > 20]
print(f"WINDOW panel={days[0]}..{days[-1]} backtest={days[s]}..{days[e]} burst_days={len(burst_sig)}")
assert len(burst_sig) == 42

def fwd(entry, i):
    due = entry + HD
    if due > e:
        return P[e, i]/P[entry, i]-1, e, True, 0
    for x in range(due, e+1):
        if traded[x, i] and not dnS[x, i]:
            return P[x, i]/P[entry, i]-1, x, False, x-due
    return P[e, i]/P[entry, i]-1, e, True, e-due

def collect(sig_days):
    rows = []
    for t in sig_days:
        ent = t+1
        ii = np.where(mask[t] & elig[ent] & traded[ent] & ~luS[ent])[0]
        for i in ii:
            r, ex, tr, df = fwd(ent, int(i))
            rows.append((t, ent, int(i), float(r), ex, tr, df))
    return rows

blocked = collect(burst_sig)
ex = [r for r in blocked if days[r[0]][:4] != "2024"]
ex_days = sorted(set(r[0] for r in ex))
print(f"RECONCILE blocked={len(blocked)} ex2024_n={len(ex)} ex2024_days={len(ex_days)} "
      f"dates={[days[t] for t in ex_days]} trunc={sum(r[5] for r in ex)} defer_gt0={sum(r[6]>0 for r in ex)}")
assert len(blocked) == 1965 and len(ex) == 141 and len(ex_days) == 6

def dist(lab, gross, cost=0.005):
    gross = np.asarray(gross, float); net = gross - cost
    q = np.percentile(net, [10, 50, 90])
    print(f"DIST {lab} cost={cost:.4f} n={len(net)} mean={net.mean():.4f} med={q[1]:.4f} "
          f"sum_net={net.sum():.4f} win={float((net>0).mean()):.4f} p10={q[0]:.4f} p90={q[2]:.4f} "
          f"min={net.min():.4f} max={net.max():.4f} sd={net.std(ddof=1) if len(net)>1 else 0:.4f}")
    return net

# 对账5033: 全141 + 两日
for cost in (0.0025, 0.005, 0.01):
    dist("EX2024_ALL141", [r[3] for r in ex], cost)
t18 = [t for t in ex_days if days[t] == "2026-08-18"][0]
t19 = [t for t in ex_days if days[t] == "2026-08-19"][0]
assert t19 - t18 == 1
d18 = {r[2]: r for r in ex if r[0] == t18}
d19 = {r[2]: r for r in ex if r[0] == t19}
assert len(d18) == 27 and len(d19) == 28
for lab, d in [("DAY_2026-08-18", d18), ("DAY_2026-08-19", d19)]:
    for cost in (0.0025, 0.005, 0.01):
        dist(lab, [r[3] for r in d.values()], cost)
common = sorted(set(d18) & set(d19), key=lambda i: syms[i])
only18 = sorted(set(d18) - set(d19), key=lambda i: syms[i])
only19 = sorted(set(d19) - set(d18), key=lambda i: syms[i])
print(f"OVERLAP common={len(common)} only18={len(only18)} only19={len(only19)} "
      f"cluster_rows={len(d18)+len(d19)} cluster_unique={len(set(d18)|set(d19))} "
      f"jaccard={len(common)/len(set(d18)|set(d19)):.4f} "
      f"common_share_of_18={len(common)/len(d18):.4f} common_share_of_19={len(common)/len(d19):.4f} "
      f"dup_rows_share_of_cluster={len(common)/(len(d18)+len(d19)):.4f}")
assert len(common) == 23 and len(only18) == 4 and len(only19) == 5

total_sum = float(np.sum([r[3]-0.005 for r in ex]))
cluster_sum = float(np.sum([r[3]-0.005 for r in ex if r[0] in (t18, t19)]))
print(f"SUM total141_net={total_sum:.4f} cluster55_net={cluster_sum:.4f} "
      f"cluster_share_of_total={cluster_sum/total_sum:.4f}")

# 23只同票逐票两行
print("COMMON_ROWS sym net18 net19 diff19-18 mean2 entry18 exit18 entry19 exit19")
for i in common:
    a, b = d18[i], d19[i]
    print(f"COMMON {syms[i]} net18={a[3]-0.005:.4f} net19={b[3]-0.005:.4f} "
          f"diff={b[3]-a[3]:.4f} mean2={(a[3]+b[3])/2-0.005:.4f} "
          f"entry18={days[a[1]]} exit18={days[a[4]]} entry19={days[b[1]]} exit19={days[b[4]]} "
          f"defer={a[6]}/{b[6]} trunc={int(a[5])}/{int(b[5])}")
g18c = np.array([d18[i][3] for i in common]); g19c = np.array([d19[i][3] for i in common])
dist("COMMON23_DAY18", g18c); dist("COMMON23_DAY19", g19c)
dist("COMMON23_TWOROWS46", np.concatenate([g18c, g19c]))
dist("COMMON23_MEAN2_PER_SYM", (g18c+g19c)/2)
for cost in (0.0025, 0.01):
    dist("COMMON23_DAY18", g18c, cost); dist("COMMON23_DAY19", g19c, cost)
    dist("COMMON23_MEAN2_PER_SYM", (g18c+g19c)/2, cost)
# 份额: 同票两行各自占当日净和/簇净和/141总净和
for lab, gg, dayd in [("18", g18c, d18), ("19", g19c, d19)]:
    cs = float(np.sum(gg-0.005)); ds = float(np.sum([r[3]-0.005 for r in dayd.values()]))
    print(f"COMMON_SHARE day{lab} common_sum={cs:.4f} share_of_day={cs/ds:.4f} "
          f"share_of_cluster={cs/cluster_sum:.4f} share_of_total141={cs/total_sum:.4f}")
print(f"COMMON_SHARE both46_sum={float(np.sum(np.concatenate([g18c,g19c])-0.005)):.4f} "
      f"share_of_cluster={float(np.sum(np.concatenate([g18c,g19c])-0.005))/cluster_sum:.4f} "
      f"share_of_total141={float(np.sum(np.concatenate([g18c,g19c])-0.005))/total_sum:.4f}")

# 相关/差值(净收益差=毛收益差,成本抵消)
diff = g19c - g18c
def ranks(x):
    order = np.argsort(np.argsort(x)).astype(float)
    # 平均秩处理并列
    xs = np.asarray(x); out = order.copy()
    for v in np.unique(xs):
        m = xs == v
        if m.sum() > 1: out[m] = order[m].mean()
    return out
pear = float(np.corrcoef(g18c, g19c)[0, 1])
spear = float(np.corrcoef(ranks(g18c), ranks(g19c))[0, 1])
print(f"CORR pearson={pear:.4f} spearman={spear:.4f} n={len(common)}")
print(f"DIFF19minus18 mean={diff.mean():.4f} med={np.median(diff):.4f} sd={diff.std(ddof=1):.4f} "
      f"min={diff.min():.4f} max={diff.max():.4f} absmean={np.abs(diff).mean():.4f} "
      f"absmed={np.median(np.abs(diff)):.4f} pos={int((diff>0).sum())} neg={int((diff<0).sum())} "
      f"abs_le_1pct={int((np.abs(diff)<=0.01).sum())} abs_le_2pct={int((np.abs(diff)<=0.02).sum())} "
      f"abs_le_5pct={int((np.abs(diff)<=0.05).sum())}")
n18, n19 = g18c-0.005, g19c-0.005
print(f"SIGN both_pos={int(((n18>0)&(n19>0)).sum())} both_neg={int(((n18<=0)&(n19<=0)).sum())} "
      f"flip={int((((n18>0)!=(n19>0))).sum())} day18_pos={int((n18>0).sum())} day19_pos={int((n19>0).sum())}")
# 窗口重叠: 入场/出场相差交易日数
print(f"WINDOW entry_gap_days={sorted(set(d19[i][1]-d18[i][1] for i in common))} "
      f"exit_gap_days={sorted(set(d19[i][4]-d18[i][4] for i in common))} hold={HD} "
      f"shared_hold_days={HD-1}")

# 非重叠票构成
for lab, only, d in [("ONLY18", only18, d18), ("ONLY19", only19, d19)]:
    for i in only:
        r = d[i]
        print(f"{lab} {syms[i]} net={r[3]-0.005:.4f} entry={days[r[1]]} exit={days[r[4]]}")
    dist(lab, [d[i][3] for i in only])
    ss = float(np.sum([d[i][3]-0.005 for i in only]))
    ds = float(np.sum([r[3]-0.005 for r in d.values()]))
    print(f"{lab}_SHARE sum={ss:.4f} share_of_day={ss/ds:.4f} share_of_cluster={ss/cluster_sum:.4f} "
          f"share_of_total141={ss/total_sum:.4f}")
dist("ONLY_BOTH9", [d18[i][3] for i in only18] + [d19[i][3] for i in only19])

# 簇去重三口径(32只唯一票): 只取首日/只取次日/两日均值
clus_first = [d18[i][3] for i in common] + [d18[i][3] for i in only18] + [d19[i][3] for i in only19]
clus_second = [d19[i][3] for i in common] + [d18[i][3] for i in only18] + [d19[i][3] for i in only19]
clus_mean = [float((d18[i][3]+d19[i][3])/2) for i in common] + \
            [d18[i][3] for i in only18] + [d19[i][3] for i in only19]
dist("CLUSTER55_ROWS", [r[3] for r in ex if r[0] in (t18, t19)])
for lab, gg in [("CLUSTER_DEDUP32_FIRST", clus_first), ("CLUSTER_DEDUP32_SECOND", clus_second),
                ("CLUSTER_DEDUP32_MEAN2", clus_mean)]:
    for cost in (0.0025, 0.005, 0.01):
        dist(lab, gg, cost)
    ss = float(np.sum(np.asarray(gg)-0.005))
    print(f"{lab}_SUM sum={ss:.4f} vs_cluster55_sum={cluster_sum:.4f} "
          f"removed={cluster_sum-ss:.4f} removed_share_of_cluster={(cluster_sum-ss)/cluster_sum:.4f} "
          f"dedup_share_of_total141_raw={ss/total_sum:.4f}")

# 141笔总池去重三口径: 删23行重复(首/次)或46行压23均值
rest86 = [r[3] for r in ex if r[0] not in (t18, t19)]
for lab, gg in [("TOTAL_DEDUP118_FIRST", rest86+clus_first),
                ("TOTAL_DEDUP118_SECOND", rest86+clus_second),
                ("TOTAL_DEDUP118_MEAN2", rest86+clus_mean)]:
    for cost in (0.0025, 0.005, 0.01):
        dist(lab, gg, cost)
    ss = float(np.sum(np.asarray(gg)-0.005))
    print(f"{lab}_SUM sum={ss:.4f} vs_total141_sum={total_sum:.4f} "
          f"cluster_share_of_dedup_total={float(np.sum(np.asarray(gg[86:])-0.005))/ss:.4f} "
          f"mean_change_vs141={float(np.mean(np.asarray(gg)-0.005))-float(np.mean([r[3]-0.005 for r in ex])):.4f}")
# 对照: 剔整个簇(86笔,同5033)与只留簇去重
dist("EX_CLUSTER86", rest86)
print("NOTE audit only: dedup variants are accounting counterfactuals, not tradable rules; "
      "all-candidate equal-weight != 8-slot portfolio; in-sample, rule unchanged")
print("formal_pass=0")
