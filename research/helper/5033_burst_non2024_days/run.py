#!/usr/bin/env python3
"""5033 爆发日非2024六日逐日审计(续5030): 非2024被挡141笔正收益是否单日/单票
集中;逐日均值/贡献份额,剔top1日/票/笔后分布,逐日leave-one-day-out.
被挡池构造与5030完全一致:引擎ref3071截断exec,信号/价格层原样;
T日信号,T+1收盘买(mask[T]&elig[T+1]&traded[T+1]&~luS[T+1]),持10日,
到期entry+10起首个traded&~dnS收盘卖,窗末截断标注.净收益=r-cost.
只审计不改规则,in-sample,formal_pass=0."""
import pathlib, hashlib, collections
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
sig = list(range(s, e))
burst_sig = [t for t in sig if cn_all[t] > 20]
print(f"WINDOW panel={days[0]}..{days[-1]} backtest={days[s]}..{days[e]} signal_days={len(sig)} burst_days={len(burst_sig)}")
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
    rows = []  # (sig_t, entry, i, gross, exit_t, trunc, defer)
    for t in sig_days:
        ent = t+1
        ii = np.where(mask[t] & elig[ent] & traded[ent] & ~luS[ent])[0]
        for i in ii:
            r, ex, tr, df = fwd(ent, int(i))
            rows.append((t, ent, int(i), float(r), ex, tr, df))
    return rows

blocked = collect(burst_sig)
assert len(blocked) == 1965, "5030 blocked reconcile failed"
ex = [r for r in blocked if days[r[0]][:4] != "2024"]
ex_days = sorted(set(r[0] for r in ex))
print(f"RECONCILE blocked={len(blocked)} ex2024_n={len(ex)} ex2024_days={len(ex_days)} "
      f"dates={[days[t] for t in ex_days]} trunc={sum(r[5] for r in ex)} defer_gt0={sum(r[6]>0 for r in ex)}")
assert len(ex) == 141 and len(ex_days) == 6

def dist(lab, gross, cost=0.005):
    gross = np.asarray(gross, float)
    if len(gross) == 0:
        print(f"DIST {lab} n=0"); return None
    net = gross - cost
    q = np.percentile(net, [5, 10, 25, 50, 75, 90, 95])
    print(f"DIST {lab} cost={cost:.4f} n={len(net)} mean={net.mean():.4f} med={np.median(net):.4f} "
          f"sum_net={net.sum():.4f} win={float((net>0).mean()):.4f} p5={q[0]:.4f} p10={q[1]:.4f} "
          f"p25={q[2]:.4f} p75={q[4]:.4f} p90={q[5]:.4f} p95={q[6]:.4f} "
          f"le_-10pct={float((net<=-0.10).mean()):.4f} ge_+10pct={float((net>=0.10).mean()):.4f} "
          f"min={net.min():.4f} max={net.max():.4f} sd={net.std(ddof=1) if len(net)>1 else 0:.4f}")
    return net

# 全池三成本(对账5030: 0.5% mean=0.0401 med=0.0259 win=0.7801)
for cost in (0.0025, 0.005, 0.01):
    dist("EX2024_ALL", [r[3] for r in ex], cost)

net_all = np.array([r[3] for r in ex]) - 0.005
total_sum = float(net_all.sum()); pos_sum = float(net_all[net_all > 0].sum())
neg_sum = float(net_all[net_all <= 0].sum())
print(f"SUM total_net={total_sum:.4f} pos_sum={pos_sum:.4f} pos_n={int((net_all>0).sum())} "
      f"neg_sum={neg_sum:.4f} neg_n={int((net_all<=0).sum())}")

# 逐日: 分布 + 贡献份额(占总净和/占正收益和) + 日内top1笔份额
by_day = {t: [r for r in ex if r[0] == t] for t in ex_days}
day_stats = []
for t in ex_days:
    rows = by_day[t]
    net = dist(f"DAY_{days[t]}", [r[3] for r in rows], 0.005)
    top1 = max(rows, key=lambda r: r[3])
    day_stats.append((t, len(rows), float(net.mean()), float(net.sum())))
    print(f"DAY_SHARE {days[t]} cand_prev={cn_all[t]} buyable={len(rows)} sum_net={net.sum():.4f} "
          f"share_of_total={net.sum()/total_sum:.4f} share_of_pos={float(net[net>0].sum())/pos_sum:.4f} "
          f"pos_n={int((net>0).sum())} top1_sym={syms[top1[2]]} top1_net={top1[3]-0.005:.4f} "
          f"top1_share_of_day_sum={(top1[3]-0.005)/net.sum() if net.sum()!=0 else float('nan'):.4f} "
          f"defer_gt0={sum(r[6]>0 for r in rows)} trunc={sum(r[5] for r in rows)}")
    # 日内剔top1笔
    rest = [r[3] for r in rows if r is not top1]
    dist(f"DAY_{days[t]}_EX_TOP1ROW", rest, 0.005)

# 日间重叠: 相邻/全部两两同票重叠(重叠10日窗重复计数检查)
for a in range(len(ex_days)):
    for b in range(a+1, len(ex_days)):
        sa = set(r[2] for r in by_day[ex_days[a]]); sb = set(r[2] for r in by_day[ex_days[b]])
        if sa & sb:
            print(f"DAY_OVERLAP {days[ex_days[a]]} x {days[ex_days[b]]} common_syms={len(sa&sb)} "
                  f"of {len(sa)}/{len(sb)} gap_sig_days={ex_days[b]-ex_days[a]}")
print(f"UNIQUE_SYMS rows={len(ex)} unique_syms={len(set(r[2] for r in ex))}")

# top1日: 按sum贡献与按mean各一(可能不同)
top_day_sum = max(day_stats, key=lambda x: x[3])
top_day_mean = max(day_stats, key=lambda x: x[2])
print(f"TOP1_DAY_BY_SUM {days[top_day_sum[0]]} n={top_day_sum[1]} mean={top_day_sum[2]:.4f} "
      f"sum={top_day_sum[3]:.4f} share_of_total={top_day_sum[3]/total_sum:.4f}")
print(f"TOP1_DAY_BY_MEAN {days[top_day_mean[0]]} n={top_day_mean[1]} mean={top_day_mean[2]:.4f} "
      f"sum={top_day_mean[3]:.4f} share_of_total={top_day_mean[3]/total_sum:.4f}")
# top2日份额
ds_sorted = sorted(day_stats, key=lambda x: -x[3])
print(f"TOP2_DAY_SHARE days={[days[x[0]] for x in ds_sorted[:2]]} "
      f"share_of_total={sum(x[3] for x in ds_sorted[:2])/total_sum:.4f} "
      f"n_share={sum(x[1] for x in ds_sorted[:2])/len(ex):.4f}")

for lab, tdrop in [("EX_TOP1DAY_BY_SUM", top_day_sum[0]), ("EX_TOP1DAY_BY_MEAN", top_day_mean[0])]:
    rest = [r[3] for r in ex if r[0] != tdrop]
    for cost in (0.0025, 0.005, 0.01):
        dist(f"{lab}[drop {days[tdrop]}]", rest, cost)
# 逐日leave-one-day-out(0.5%)
for t in ex_days:
    rest = [r[3] for r in ex if r[0] != t]
    dist(f"LODO_drop_{days[t]}", rest, 0.005)
# 剔top2日
rest = [r[3] for r in ex if r[0] not in (ds_sorted[0][0], ds_sorted[1][0])]
dist("EX_TOP2DAYS_BY_SUM", rest, 0.005)

# 单票集中: 按sym聚合(跨日重复行合并)
by_sym = collections.defaultdict(list)
for r in ex:
    by_sym[r[2]].append(r)
sym_stats = sorted(
    [(i, len(rs), float(sum(x[3]-0.005 for x in rs)),
      float(np.mean([x[3]-0.005 for x in rs])), [days[x[0]] for x in rs])
     for i, rs in by_sym.items()],
    key=lambda x: -x[2])
print(f"SYM_COUNT unique={len(sym_stats)} multi_row_syms={sum(1 for x in sym_stats if x[1]>1)} "
      f"max_rows_per_sym={max(x[1] for x in sym_stats)}")
for rank, (i, n, ssum, smean, dts) in enumerate(sym_stats[:10], 1):
    print(f"TOP_SYM rank={rank} sym={syms[i]} rows={n} sum_net={ssum:.4f} mean_net={smean:.4f} "
          f"share_of_total={ssum/total_sum:.4f} dates={dts}")
top_sym = sym_stats[0]
print(f"TOP5_SYM_SHARE share_of_total={sum(x[2] for x in sym_stats[:5])/total_sum:.4f} "
      f"rows={sum(x[1] for x in sym_stats[:5])}")
print(f"TOP10_SYM_SHARE share_of_total={sum(x[2] for x in sym_stats[:10])/total_sum:.4f} "
      f"rows={sum(x[1] for x in sym_stats[:10])}")
for lab, drop_syms in [("EX_TOP1SYM", {top_sym[0]}),
                       ("EX_TOP5SYM", {x[0] for x in sym_stats[:5]})]:
    rest = [r[3] for r in ex if r[2] not in drop_syms]
    for cost in (0.0025, 0.005, 0.01) if lab == "EX_TOP1SYM" else (0.005,):
        dist(f"{lab}[drop {syms[top_sym[0]] if lab=='EX_TOP1SYM' else 'top5'}]", rest, cost)

# 单笔集中: top笔份额 + 剔top1/5/10笔
rows_sorted = sorted(ex, key=lambda r: -r[3])
for rank, r in enumerate(rows_sorted[:10], 1):
    print(f"TOP_ROW rank={rank} date={days[r[0]]} sym={syms[r[2]]} net={r[3]-0.005:.4f} "
          f"share_of_total={(r[3]-0.005)/total_sum:.4f} share_of_pos={(r[3]-0.005)/pos_sum:.4f}")
for k in (1, 5, 10):
    drop_ids = set(id(r) for r in rows_sorted[:k])
    rest = [r[3] for r in ex if id(r) not in drop_ids]
    print(f"TOP{k}_ROW_SHARE share_of_total={sum(r[3]-0.005 for r in rows_sorted[:k])/total_sum:.4f}")
    dist(f"EX_TOP{k}ROWS", rest, 0.005)

# 组合剔除: top1日(by sum)+top1票(若票在该日内则已含)
rest = [r[3] for r in ex if r[0] != top_day_sum[0] and r[2] != top_sym[0]]
dist("EX_TOP1DAY_PLUS_TOP1SYM", rest, 0.005)

# 等日权口径(6日日均值的分布,避免笔数加权)
dm = np.array([x[2] for x in day_stats])
print(f"DAYMEAN_EX2024 days={len(dm)} equalday_mean={dm.mean():.4f} med={np.median(dm):.4f} "
      f"min={dm.min():.4f} max={dm.max():.4f} pos={int((dm>0).sum())} neg={int((dm<0).sum())}")
dm_ex = np.array([x[2] for x in day_stats if x[0] != top_day_sum[0]])
print(f"DAYMEAN_EX_TOP1DAY days={len(dm_ex)} equalday_mean={dm_ex.mean():.4f} med={np.median(dm_ex):.4f} "
      f"min={dm_ex.min():.4f} pos={int((dm_ex>0).sum())} neg={int((dm_ex<0).sum())}")

print("NOTE audit only: 6 days are not 6 independent events (adjacent-day windows overlap where noted); "
      "all-candidate equal-weight != 8-slot portfolio; in-sample, rule unchanged")
print("formal_pass=0")
