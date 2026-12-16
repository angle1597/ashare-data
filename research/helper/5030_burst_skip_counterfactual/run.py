#!/usr/bin/env python3
"""5030 爆发日42日跳过反事实收益审计(续5024): 被挡可买候选若T+1收盘买持10日
的后续净收益分布 vs 已进槽913笔 vs 非爆发日全候选可买同口径基准.
引擎ref3071截断exec法,信号/价格层原样;离场同引擎:到期entry+10起首个
traded&~dnS收盘卖,至窗末e仍不可卖或到期>e则e强制截断并标注.
净收益=r-cost(同引擎rn口径). 全候选等权!=8槽组合反事实;in-sample,不改规则.
formal_pass=0."""
import pathlib, hashlib, collections
import numpy as np
ENG = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0517-1215/ref3071/run.py"
src = ENG.read_text()
print("ENGINE", ENG, "sha256", hashlib.sha256(src.encode()).hexdigest()[:16], "bytes", len(src))
cut = src.index("# ---------- 基线复现")
g = {"__name__": "ref3071_prefix"}
exec(compile(src[:cut], str(ENG), "exec"), g)
run, cand_lists = g["run"], g["cand_lists"]
days, mask, elig, traded, luS, dnS = g["days"], g["mask"], g["elig"], g["traded"], g["luS"], g["dnS"]
s, e, P = g["s"], g["e"], g["P_coarse"]
HD = 10
cn_all = np.array([int(mask[t].sum()) for t in range(len(days))])
sig = list(range(s, e))
burst_sig = [t for t in sig if cn_all[t] > 20]
nonburst_sig = [t for t in sig if cn_all[t] <= 20]
print(f"WINDOW panel={days[0]}..{days[-1]} backtest={days[s]}..{days[e]} signal_days={len(sig)} "
      f"burst_days={len(burst_sig)} nonburst_days={len(nonburst_sig)}")
assert len(burst_sig) == 42

def fwd(entry, i):
    """返回(gross_r, exit_t, truncated, deferred_days). 同引擎离场逻辑,窗末e截断."""
    due = entry + HD
    if due > e:
        return P[e, i]/P[entry, i]-1, e, True, 0
    for x in range(due, e+1):
        if traded[x, i] and not dnS[x, i]:
            return P[x, i]/P[entry, i]-1, x, False, x-due
    return P[e, i]/P[entry, i]-1, e, True, e-due

def collect(sig_days):
    """信号日t的次日可买候选(mask[t]&elig[t+1]&traded[t+1]&~luS[t+1])逐笔后续收益."""
    rows = []  # (sig_t, entry, i, gross, exit_t, trunc, defer)
    for t in sig_days:
        ent = t+1
        ii = np.where(mask[t] & elig[ent] & traded[ent] & ~luS[ent])[0]
        for i in ii:
            r, ex, tr, df = fwd(ent, int(i))
            rows.append((t, ent, int(i), float(r), ex, tr, df))
    return rows

def dist(lab, gross, cost=0.005):
    net = np.asarray(gross, float) - cost
    q = np.percentile(net, [5, 10, 25, 50, 75, 90, 95])
    print(f"DIST {lab} cost={cost:.4f} n={len(net)} mean={net.mean():.4f} med={np.median(net):.4f} "
          f"win={float((net>0).mean()):.4f} p5={q[0]:.4f} p10={q[1]:.4f} p25={q[2]:.4f} p75={q[4]:.4f} "
          f"p90={q[5]:.4f} p95={q[6]:.4f} le_-10pct={float((net<=-0.10).mean()):.4f} "
          f"ge_+10pct={float((net>=0.10).mean()):.4f} min={net.min():.4f} max={net.max():.4f} sd={net.std(ddof=1):.4f}")
    return net

blocked = collect(burst_sig)
nonburst = collect(nonburst_sig)
print(f"BLOCKED n={len(blocked)} trunc={sum(r[5] for r in blocked)} defer_gt0={sum(r[6]>0 for r in blocked)} "
      f"defer_max={max(r[6] for r in blocked)} hold_med={np.median([r[4]-r[1] for r in blocked]):.0f}")
print(f"NONBURST n={len(nonburst)} trunc={sum(r[5] for r in nonburst)} defer_gt0={sum(r[6]>0 for r in nonburst)} "
      f"defer_max={max(r[6] for r in nonburst)} hold_med={np.median([r[4]-r[1] for r in nonburst]):.0f}")
assert len(blocked) == 1965, "5024 blocked buyable reconcile failed"

# 已进槽笔: seed0变体台账913已平仓(与5017/5024对账)
cand_v = cand_lists(s, e, skip_burst=True)
eq0, tr0, _, open0 = run(0, 0.005, s, e, cand_v, P)
print(f"SEED0 terminal_eq={eq0[-1]:.6f} closed={len(tr0)} open={len(open0)}")
assert abs(eq0[-1]-2.167650) < 1e-5 and len(tr0) == 913 and len(open0) == 3
entered_gross = np.array([x[3] for x in tr0])

for cost in (0.0025, 0.005, 0.01):
    dist("BLOCKED", [r[3] for r in blocked], cost)
    dist("ENTERED913", entered_gross, cost)
    dist("NONBURST", [r[3] for r in nonburst], cost)
# 非爆发基准剔窗末截断敏感性(截断笔持有<10日,单列)
nb_ex = [r[3] for r in nonburst if not r[5]]
print(f"NONBURST_EXTRUNC n={len(nb_ex)} trunc_excluded={len(nonburst)-len(nb_ex)}")
dist("NONBURST_EXTRUNC", nb_ex, 0.005)
bl_ex = [r[3] for r in blocked if not r[5]]
if len(bl_ex) != len(blocked):
    dist("BLOCKED_EXTRUNC", bl_ex, 0.005)

# 差值(0.5%): 仅描述,不做伪独立t
for lab, a, b in [("BLOCKED-ENTERED", np.array([r[3] for r in blocked]), entered_gross),
                  ("BLOCKED-NONBURST", np.array([r[3] for r in blocked]), np.array([r[3] for r in nonburst])),
                  ("BLOCKED-NONBURST_EXTRUNC", np.array([r[3] for r in blocked]), np.array(nb_ex))]:
    print(f"DIFF {lab} mean_diff={a.mean()-b.mean():.4f} med_diff={np.median(a)-np.median(b):.4f} "
          f"win_diff={float((a>0.005).mean())-float((b>0.005).mean()):.4f}")

# 逐年(信号年;2024簇单列+非2024合并),0.5%
for lab, rows in [("BLOCKED", blocked), ("NONBURST", nonburst)]:
    for y in range(2021, 2027):
        gg = [r[3] for r in rows if days[r[0]][:4] == str(y)]
        if gg:
            dist(f"{lab}_Y{y}", gg, 0.005)
        else:
            print(f"DIST {lab}_Y{y} n=0")
    gg24 = [r[3] for r in rows if days[r[0]][:4] == "2024"]
    ggx = [r[3] for r in rows if days[r[0]][:4] != "2024"]
    if gg24: dist(f"{lab}_2024CLUSTER", gg24, 0.005)
    if ggx: dist(f"{lab}_EX2024", ggx, 0.005)
# 已进槽逐年(入场年)
for y in range(2021, 2027):
    gg = [x[3] for x in tr0 if days[x[0]][:4] == str(y)]
    if gg: dist(f"ENTERED_Y{y}", gg, 0.005)

# 逐爆发日日均值分布(避免1965笔伪独立): 日均净收益(0.5%)的分布
def day_means(rows, sig_days):
    by = collections.defaultdict(list)
    for r in rows:
        by[r[0]].append(r[3]-0.005)
    return [(t, len(by[t]), float(np.mean(by[t])), float(np.median(by[t])),
             float((np.array(by[t])>0).mean())) for t in sig_days if t in by]

for lab, rows, sd_ in [("BLOCKED", blocked, burst_sig), ("NONBURST", nonburst, nonburst_sig)]:
    dm = day_means(rows, sd_)
    m = np.array([x[2] for x in dm]); w = np.array([x[1] for x in dm], float)
    print(f"DAYMEAN {lab} days={len(dm)} daymean_mean_equalday={m.mean():.4f} daymean_med={np.median(m):.4f} "
          f"p25={np.percentile(m,25):.4f} p75={np.percentile(m,75):.4f} min={m.min():.4f} max={m.max():.4f} "
          f"pos_days={int((m>0).sum())} neg_days={int((m<0).sum())} zero_days={int((m==0).sum())} "
          f"pos_share={float((m>0).mean()):.4f} cand_per_day_med={np.median(w):.1f} cand_per_day_max={int(w.max())}")
    if lab == "BLOCKED":
        for t, n, mean_, med_, win_ in dm:
            print(f"BURST_DAY {days[t]} cand_prev={cn_all[t]} buyable={n} mean_net={mean_:.4f} med_net={med_:.4f} win={win_:.4f}")
        m24 = np.array([x[2] for x in dm if days[x[0]][:4] == "2024"])
        mx = np.array([x[2] for x in dm if days[x[0]][:4] != "2024"])
        print(f"DAYMEAN BLOCKED_2024 days={len(m24)} med={np.median(m24):.4f} mean_equalday={m24.mean():.4f} "
              f"pos={int((m24>0).sum())} neg={int((m24<0).sum())}")
        print(f"DAYMEAN BLOCKED_EX2024 days={len(mx)} med={np.median(mx):.4f} mean_equalday={mx.mean():.4f} "
              f"pos={int((mx>0).sum())} neg={int((mx<0).sum())}")

print("NOTE all-candidate equal-weight != 8-slot random-entry portfolio counterfactual; "
      "5024: seed0 no-skip terminal 3.6790 vs skip 2.1677, 30-seed median opposite direction; "
      "this audit judges blocked-pool return quality only, in-sample, rule unchanged")
print("formal_pass=0")
