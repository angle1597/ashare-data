#!/usr/bin/env python3
"""5044 爆发簇去重后非2024残余审计(续5038): 去重118笔(first口径)剔2026簇32只
余86笔,核对与5038 EX_CLUSTER86(141剔55行)是否同一集合;拆四日构成
(2022-10-20/2023-11-15/2025-02-10/2025-02-17),重点2025两日同票重叠与
去重后构成,判残余正收益强度与集中度(剔top1日/票、胜率、成本三档).
被挡池构造与5038完全一致:引擎ref3071截断exec;T日信号,T+1收盘买
(mask[T]&elig[T+1]&traded[T+1]&~luS[T+1]),持10日,到期entry+10起首个
traded&~dnS收盘卖.净收益=r-cost.只审计不改规则,in-sample,formal_pass=0.
去重口径为会计反事实,非可交易规则."""
import pathlib, hashlib
from collections import Counter, defaultdict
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
    if len(net) == 0:
        print(f"DIST {lab} cost={cost:.4f} n=0"); return net
    q = np.percentile(net, [10, 50, 90])
    print(f"DIST {lab} cost={cost:.4f} n={len(net)} mean={net.mean():.4f} med={q[1]:.4f} "
          f"sum_net={net.sum():.4f} win={float((net>0).mean()):.4f} p10={q[0]:.4f} p90={q[2]:.4f} "
          f"min={net.min():.4f} max={net.max():.4f} sd={net.std(ddof=1) if len(net)>1 else 0:.4f}")
    return net

def ranks(x):
    order = np.argsort(np.argsort(x)).astype(float)
    xs = np.asarray(x); out = order.copy()
    for v in np.unique(xs):
        m = xs == v
        if m.sum() > 1: out[m] = order[m].mean()
    return out

# ---------- 对账5038 ----------
t18 = [t for t in ex_days if days[t] == "2026-08-18"][0]
t19 = [t for t in ex_days if days[t] == "2026-08-19"][0]
d18 = {r[2]: r for r in ex if r[0] == t18}
d19 = {r[2]: r for r in ex if r[0] == t19}
common26 = sorted(set(d18) & set(d19), key=lambda i: syms[i])
only18 = sorted(set(d18) - set(d19), key=lambda i: syms[i])
only19 = sorted(set(d19) - set(d18), key=lambda i: syms[i])
assert len(d18) == 27 and len(d19) == 28 and len(common26) == 23
# 去重118 first口径: 条目=(sig_t, sym_i, gross, 来源标签)
rest_rows = [r for r in ex if r[0] not in (t18, t19)]          # 5038 EX_CLUSTER86 原行
clus_first_entries = ([(t18, i, d18[i][3], "cluster_first") for i in common26] +
                      [(t18, i, d18[i][3], "cluster_first") for i in only18] +
                      [(t19, i, d19[i][3], "cluster_first") for i in only19])
dedup118_entries = ([(r[0], r[2], r[3], "rest") for r in rest_rows] + clus_first_entries)
assert len(rest_rows) == 86 and len(clus_first_entries) == 32 and len(dedup118_entries) == 118
for cost in (0.0025, 0.005, 0.01):
    dist("TOTAL_DEDUP118_FIRST", [x[2] for x in dedup118_entries], cost)
s118 = float(np.sum([x[2]-0.005 for x in dedup118_entries]))
m118 = float(np.mean([x[2]-0.005 for x in dedup118_entries]))
print(f"RECONCILE5038 dedup118_first_n=118 mean={m118:.4f} sum={s118:.4f} "
      f"cluster_unique={len(set(d18)|set(d19))}")
assert round(m118, 4) == 0.0358 and round(s118, 4) == 4.2295
dist("EX_CLUSTER86_5038", [r[3] for r in rest_rows])
assert round(float(np.mean([r[3]-0.005 for r in rest_rows])), 4) == 0.0234
assert round(float(np.sum([r[3]-0.005 for r in rest_rows])), 4) == 2.0156

# ---------- 核心核对: 去重118剔簇32条目 vs EX_CLUSTER86 ----------
residual_entries = [x for x in dedup118_entries if x[3] == "rest"]
set_residual = set((x[0], x[1]) for x in residual_entries)
set_excluster = set((r[0], r[2]) for r in rest_rows)
gross_residual = {(x[0], x[1]): x[2] for x in residual_entries}
gross_excluster = {(r[0], r[2]): r[3] for r in rest_rows}
max_gross_diff = max(abs(gross_residual[k]-gross_excluster[k]) for k in set_residual & set_excluster)
print(f"SET_CHECK residual_n={len(residual_entries)} ex_cluster86_n={len(rest_rows)} "
      f"identical_set={set_residual == set_excluster} "
      f"symdiff={len(set_residual ^ set_excluster)} max_gross_diff={max_gross_diff:.2e}")
assert set_residual == set_excluster and max_gross_diff == 0.0
# 另一种读法: 按票全局剔除簇32只(残余中同票行也删)会剩多少
cluster_syms = set(d18) | set(d19)
residual_syms = set(r[2] for r in rest_rows)
overlap_syms = sorted(cluster_syms & residual_syms, key=lambda i: syms[i])
ticker_global = [r for r in rest_rows if r[2] not in cluster_syms]
print(f"TICKER_GLOBAL_CHECK cluster_unique={len(cluster_syms)} residual_unique_syms={len(residual_syms)} "
      f"overlap_syms={len(overlap_syms)} overlap_list={[syms[i] for i in overlap_syms]} "
      f"ticker_global_removal_n={len(ticker_global)}")
if ticker_global:
    dist("RESIDUAL_TICKER_GLOBAL_EXCL", [r[3] for r in ticker_global])

# ---------- 残余86四日构成 ----------
res_days = sorted(set(r[0] for r in rest_rows))
assert [days[t] for t in res_days] == ["2022-10-20", "2023-11-15", "2025-02-10", "2025-02-17"]
res_sum = float(np.sum([r[3]-0.005 for r in rest_rows]))
for cost in (0.0025, 0.005, 0.01):
    dist("RESIDUAL86", [r[3] for r in rest_rows], cost)
print(f"RESIDUAL86 trunc={sum(r[5] for r in rest_rows)} defer_gt0={sum(r[6]>0 for r in rest_rows)} "
      f"unique_syms={len(residual_syms)} rows={len(rest_rows)}")
day_rows = {}
for t in res_days:
    rows = [r for r in rest_rows if r[0] == t]
    day_rows[t] = rows
    for cost in (0.0025, 0.005, 0.01):
        dist(f"DAY_{days[t]}", [r[3] for r in rows], cost)
    ds = float(np.sum([r[3]-0.005 for r in rows]))
    print(f"DAY_SHARE {days[t]} n={len(rows)} sum={ds:.4f} share_of_residual_sum={ds/res_sum:.4f} "
          f"entry={days[rows[0][1]]} exits={sorted(set(days[r[4]] for r in rows))} "
          f"trunc={sum(r[5] for r in rows)} defer_gt0={sum(r[6]>0 for r in rows)}")
# 两段与逐年(残余口径)
seg1 = [r[3] for r in rest_rows if days[r[0]][:4] in ("2021", "2022", "2023")]
seg2 = [r[3] for r in rest_rows if days[r[0]][:4] in ("2024", "2025", "2026")]
dist("RESIDUAL_SEG_2021_23", seg1); dist("RESIDUAL_SEG_2024_26", seg2)
for y in sorted(set(days[r[0]][:4] for r in rest_rows)):
    dist(f"RESIDUAL_YEAR_{y}", [r[3] for r in rest_rows if days[r[0]][:4] == y])
# 按日等权(4个信号日,描述性;n=4不可靠,不作独立t推断)
day_means = np.array([np.mean([r[3]-0.005 for r in day_rows[t]]) for t in res_days])
t_day = float(day_means.mean()/(day_means.std(ddof=1)/np.sqrt(len(day_means)))) if len(day_means) > 1 else float("nan")
print(f"DAY_EQUAL_WEIGHT n_days={len(day_means)} day_means={[round(float(x),4) for x in day_means]} "
      f"mean_of_day_means={day_means.mean():.4f} sd={day_means.std(ddof=1):.4f} t_descriptive={t_day:.4f}")
# 代码末位奇偶分半(描述性稳健性,非五线判定)
for lab, pred in [("ODD", lambda i: int(syms[i][-1]) % 2 == 1),
                  ("EVEN", lambda i: int(syms[i][-1]) % 2 == 0)]:
    dist(f"RESIDUAL86_CODELAST_{lab}", [r[3] for r in rest_rows if pred(r[2])])

# ---------- 2025两日重叠与去重 ----------
tA = [t for t in res_days if days[t] == "2025-02-10"][0]
tB = [t for t in res_days if days[t] == "2025-02-17"][0]
dA = {r[2]: r for r in rest_rows if r[0] == tA}
dB = {r[2]: r for r in rest_rows if r[0] == tB}
common25 = sorted(set(dA) & set(dB), key=lambda i: syms[i])
onlyA = sorted(set(dA) - set(dB), key=lambda i: syms[i])
onlyB = sorted(set(dB) - set(dA), key=lambda i: syms[i])
print(f"OVERLAP2025 dayA_n={len(dA)} dayB_n={len(dB)} common={len(common25)} onlyA={len(onlyA)} "
      f"onlyB={len(onlyB)} rows={len(dA)+len(dB)} unique={len(set(dA)|set(dB))} "
      f"jaccard={len(common25)/len(set(dA)|set(dB)):.4f} "
      f"common_share_of_A={len(common25)/len(dA):.4f} common_share_of_B={len(common25)/len(dB):.4f} "
      f"sig_gap_trading_days={tB-tA}")
rows25 = [r for r in rest_rows if r[0] in (tA, tB)]
for cost in (0.0025, 0.005, 0.01):
    dist("Y2025_TWODAYS_ROWS", [r[3] for r in rows25], cost)
s25 = float(np.sum([r[3]-0.005 for r in rows25]))
print(f"Y2025_SHARE rows_sum={s25:.4f} share_of_residual_sum={s25/res_sum:.4f}")
if common25:
    print("COMMON2025_ROWS sym netA netB diffB-A mean2 entryA exitA entryB exitB")
    for i in common25:
        a, b = dA[i], dB[i]
        print(f"COMMON2025 {syms[i]} netA={a[3]-0.005:.4f} netB={b[3]-0.005:.4f} "
              f"diff={b[3]-a[3]:.4f} mean2={(a[3]+b[3])/2-0.005:.4f} "
              f"entryA={days[a[1]]} exitA={days[a[4]]} entryB={days[b[1]]} exitB={days[b[4]]} "
              f"defer={a[6]}/{b[6]} trunc={int(a[5])}/{int(b[5])}")
    gA = np.array([dA[i][3] for i in common25]); gB = np.array([dB[i][3] for i in common25])
    dist("COMMON2025_DAYA", gA); dist("COMMON2025_DAYB", gB)
    dist("COMMON2025_TWOROWS", np.concatenate([gA, gB]))
    dist("COMMON2025_MEAN2_PER_SYM", (gA+gB)/2)
    diff = gB - gA
    if len(common25) > 2:
        print(f"CORR2025 pearson={float(np.corrcoef(gA,gB)[0,1]):.4f} "
              f"spearman={float(np.corrcoef(ranks(gA),ranks(gB))[0,1]):.4f} n={len(common25)}")
    print(f"DIFF2025_BminusA mean={diff.mean():.4f} med={np.median(diff):.4f} "
          f"sd={diff.std(ddof=1) if len(diff)>1 else 0:.4f} pos={int((diff>0).sum())} neg={int((diff<0).sum())}")
    nA, nB = gA-0.005, gB-0.005
    print(f"SIGN2025 both_pos={int(((nA>0)&(nB>0)).sum())} both_neg={int(((nA<=0)&(nB<=0)).sum())} "
          f"flip={int(((nA>0)!=(nB>0)).sum())}")
    print(f"WINDOW2025 entry_gap_days={sorted(set(dB[i][1]-dA[i][1] for i in common25))} "
          f"exit_gap_days={sorted(set(dB[i][4]-dA[i][4] for i in common25))} hold={HD} "
          f"shared_hold_days={HD-(tB-tA)}")
    for lab, gg, dd in [("A", gA, dA), ("B", gB, dB)]:
        cs = float(np.sum(gg-0.005)); ds = float(np.sum([r[3]-0.005 for r in dd.values()]))
        print(f"COMMON2025_SHARE day{lab} common_sum={cs:.4f} share_of_day={cs/ds:.4f} "
              f"share_of_2025rows={cs/s25:.4f} share_of_residual={cs/res_sum:.4f}")
for lab, only, dd in [("ONLY2025A", onlyA, dA), ("ONLY2025B", onlyB, dB)]:
    if only:
        dist(lab, [dd[i][3] for i in only])
        print(f"{lab}_LIST {[syms[i] for i in only]}")
# 2025两日去重三口径 + 残余整体(仅2025去重)三口径
y25_first = [dA[i][3] for i in common25] + [dA[i][3] for i in onlyA] + [dB[i][3] for i in onlyB]
y25_second = [dB[i][3] for i in common25] + [dA[i][3] for i in onlyA] + [dB[i][3] for i in onlyB]
y25_mean = [float((dA[i][3]+dB[i][3])/2) for i in common25] + \
           [dA[i][3] for i in onlyA] + [dB[i][3] for i in onlyB]
rest_non25 = [r[3] for r in rest_rows if r[0] not in (tA, tB)]
for lab, gg in [("Y2025_DEDUP_FIRST", y25_first), ("Y2025_DEDUP_SECOND", y25_second),
                ("Y2025_DEDUP_MEAN2", y25_mean)]:
    for cost in (0.0025, 0.005, 0.01):
        dist(lab, gg, cost)
    ss = float(np.sum(np.asarray(gg)-0.005))
    print(f"{lab}_SUM sum={ss:.4f} vs_2025rows_sum={s25:.4f} removed={s25-ss:.4f} "
          f"share_of_residual_raw_sum={ss/res_sum:.4f}")
for lab, gg in [("RESIDUAL_DEDUP2025_FIRST", rest_non25+y25_first),
                ("RESIDUAL_DEDUP2025_SECOND", rest_non25+y25_second),
                ("RESIDUAL_DEDUP2025_MEAN2", rest_non25+y25_mean)]:
    for cost in (0.0025, 0.005, 0.01):
        dist(lab, gg, cost)
    ss = float(np.sum(np.asarray(gg)-0.005)); yss = float(np.sum(np.asarray(gg[len(rest_non25):])-0.005))
    print(f"{lab}_SUM sum={ss:.4f} y2025_dedup_sum={yss:.4f} y2025_share_of_dedup_residual={yss/ss:.4f}")

# ---------- 残余内全部重复票(跨四日) ----------
cnt = Counter(r[2] for r in rest_rows)
dup_syms = sorted([i for i, c in cnt.items() if c > 1], key=lambda i: syms[i])
print(f"RESIDUAL_DUP unique_syms={len(residual_syms)} rows={len(rest_rows)} dup_syms={len(dup_syms)} "
      f"max_occurrences={max(cnt.values())}")
for i in dup_syms:
    occ = [(days[r[0]], round(r[3]-0.005, 4)) for r in rest_rows if r[2] == i]
    print(f"DUP_SYM {syms[i]} n={cnt[i]} occ={occ}")
# 任意两日同票重叠矩阵
for x in range(len(res_days)):
    for y in range(x+1, len(res_days)):
        sa = set(r[2] for r in day_rows[res_days[x]]); sb = set(r[2] for r in day_rows[res_days[y]])
        print(f"PAIR_OVERLAP {days[res_days[x]]} vs {days[res_days[y]]} common={len(sa&sb)} "
              f"jaccard={len(sa&sb)/len(sa|sb):.4f}")

# ---------- 集中度: top日 / top票 / 正负和 ----------
day_sums = sorted([(float(np.sum([r[3]-0.005 for r in day_rows[t]])), t) for t in res_days], reverse=True)
print(f"DAY_SUM_RANK {[(days[t], round(v,4), round(v/res_sum,4)) for v, t in day_sums]} "
      f"top1_share={day_sums[0][0]/res_sum:.4f} top2_share={(day_sums[0][0]+day_sums[1][0])/res_sum:.4f} "
      f"hhi_day_shares={float(np.sum([(v/res_sum)**2 for v,_ in day_sums])):.4f}")
for k in (1, 2):
    drop = set(t for _, t in day_sums[:k])
    keep = [r[3] for r in rest_rows if r[0] not in drop]
    for cost in (0.0025, 0.005, 0.01):
        dist(f"RESIDUAL_EX_TOP{k}DAY", keep, cost)
    print(f"EX_TOP{k}DAY dropped={[days[t] for t in drop]}")
sorted_rows = sorted(rest_rows, key=lambda r: r[3], reverse=True)
pos_sum = float(np.sum([r[3]-0.005 for r in rest_rows if r[3]-0.005 > 0]))
neg_sum = float(np.sum([r[3]-0.005 for r in rest_rows if r[3]-0.005 <= 0]))
print(f"POSNEG pos_n={sum(r[3]-0.005>0 for r in rest_rows)} pos_sum={pos_sum:.4f} "
      f"neg_n={sum(r[3]-0.005<=0 for r in rest_rows)} neg_sum={neg_sum:.4f} net_sum={res_sum:.4f}")
for rank, r in enumerate(sorted_rows[:10], 1):
    print(f"TOP{rank} {days[r[0]]} {syms[r[2]]} net={r[3]-0.005:.4f} "
          f"share_of_net_sum={(r[3]-0.005)/res_sum:.4f} share_of_pos_sum={(r[3]-0.005)/pos_sum:.4f}")
for k in (1, 3, 5, 10):
    keep = [r[3] for r in sorted_rows[k:]]
    for cost in (0.0025, 0.005, 0.01):
        dist(f"RESIDUAL_EX_TOP{k}TICKET", keep, cost)
    topk = float(np.sum([r[3]-0.005 for r in sorted_rows[:k]]))
    print(f"TOP{k}TICKET sum={topk:.4f} share_of_net_sum={topk/res_sum:.4f} share_of_pos_sum={topk/pos_sum:.4f}")
# 对照: 簇去重32 vs 残余86
clus_mean = float(np.mean([x[2]-0.005 for x in clus_first_entries]))
res_mean = float(np.mean([r[3]-0.005 for r in rest_rows]))
print(f"CONTRAST cluster_dedup32_first_mean={clus_mean:.4f} residual86_mean={res_mean:.4f} "
      f"diff_cluster_minus_residual={clus_mean-res_mean:.4f} "
      f"residual_share_of_dedup118_sum={res_sum/s118:.4f} cluster_share={1-res_sum/s118:.4f}")
print("NOTE audit only: dedup variants are accounting counterfactuals, not tradable rules; "
      "all-candidate equal-weight != 8-slot portfolio; in-sample, rule unchanged; "
      "4 signal days only, day-level t descriptive not inferential")
print("formal_pass=0")
