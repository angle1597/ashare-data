#!/usr/bin/env python3
"""5049 爆发残余2025-02-17单日构成审计(续5044): 该日23笔逐票收益/
与02-10同票9只次日行构成/剔该日后残余三档成本,判残余正收益是否单日事件.
引擎ref3071截断exec,口径与5044一致:T日信号,T+1收盘买
(mask[T]&elig[T+1]&traded[T+1]&~luS[T+1]),持10日,到期entry+10起首个
traded&~dnS收盘卖;净=r-cost.只审计不改规则,in-sample,formal_pass=0."""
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
# 残余86 = 非2024剔2026簇两日(与5044 rest_rows一致)
rest = [r for r in ex if days[r[0]] not in ("2026-08-18", "2026-08-19")]
res_days = sorted(set(r[0] for r in rest))
assert len(rest) == 86
assert [days[t] for t in res_days] == ["2022-10-20", "2023-11-15", "2025-02-10", "2025-02-17"]

def dist(lab, gross, cost=0.005):
    gross = np.asarray(gross, float); net = gross - cost
    if len(net) == 0:
        print(f"DIST {lab} cost={cost:.4f} n=0"); return net
    q = np.percentile(net, [10, 50, 90])
    print(f"DIST {lab} cost={cost:.4f} n={len(net)} mean={net.mean():.4f} med={q[1]:.4f} "
          f"sum_net={net.sum():.4f} win={float((net>0).mean()):.4f} p10={q[0]:.4f} p90={q[2]:.4f} "
          f"min={net.min():.4f} max={net.max():.4f} sd={net.std(ddof=1) if len(net)>1 else 0:.4f}")
    return net

def posneg(lab, gross, cost=0.005):
    net = np.asarray(gross, float) - cost
    print(f"POSNEG {lab} pos_n={int((net>0).sum())} pos_sum={net[net>0].sum():.4f} "
          f"neg_n={int((net<=0).sum())} neg_sum={net[net<=0].sum():.4f} net_sum={net.sum():.4f}")

res_sum = float(np.sum([r[3]-0.005 for r in rest]))
for cost in (0.0025, 0.005, 0.01):
    dist("RESIDUAL86", [r[3] for r in rest], cost)
print(f"RECONCILE5044 residual86_n=86 mean={np.mean([r[3]-0.005 for r in rest]):.4f} sum={res_sum:.4f} "
      f"unique_syms={len(set(r[2] for r in rest))} trunc={sum(r[5] for r in rest)} defer_gt0={sum(r[6]>0 for r in rest)}")
assert round(float(np.mean([r[3]-0.005 for r in rest])), 4) == 0.0234
assert round(res_sum, 4) == 2.0156

tA = [t for t in res_days if days[t] == "2025-02-10"][0]
tB = [t for t in res_days if days[t] == "2025-02-17"][0]
dA = {r[2]: r for r in rest if r[0] == tA}
dB = {r[2]: r for r in rest if r[0] == tB}
dayB = [r for r in rest if r[0] == tB]
common = sorted(set(dA) & set(dB), key=lambda i: syms[i])
onlyB = sorted(set(dB) - set(dA), key=lambda i: syms[i])
onlyA = sorted(set(dA) - set(dB), key=lambda i: syms[i])
assert len(dayB) == 23 and len(dA) == 20 and len(common) == 9 and len(onlyB) == 14
dayB_sum = float(np.sum([r[3]-0.005 for r in dayB]))
print(f"RECONCILE5044 dayB_n=23 mean={np.mean([r[3]-0.005 for r in dayB]):.4f} sum={dayB_sum:.4f} "
      f"share_of_residual={dayB_sum/res_sum:.4f} common9={len(common)} onlyB14={len(onlyB)} "
      f"entry={days[dayB[0][1]]} exits={sorted(set(days[r[4]] for r in dayB))} "
      f"trunc={sum(r[5] for r in dayB)} defer_gt0={sum(r[6]>0 for r in dayB)}")
assert round(float(np.mean([r[3]-0.005 for r in dayB])), 4) == 0.0465
assert round(dayB_sum, 4) == 1.0691 and round(dayB_sum/res_sum, 4) == 0.5304
commonB_sum = float(np.sum([dB[i][3]-0.005 for i in common]))
assert round(commonB_sum, 4) == 0.7418
print(f"RECONCILE5044 common9_dayB_sum={commonB_sum:.4f} share_of_dayB={commonB_sum/dayB_sum:.4f} "
      f"share_of_residual={commonB_sum/res_sum:.4f}")

# ---------- 02-17 23笔逐票(降序) ----------
print("DAYB23_ROWS rank sym group gross net0025 net0050 net0100 share_dayB share_residual cum_share_dayB entry exit defer trunc codelast")
cum = 0.0
for rank, r in enumerate(sorted(dayB, key=lambda x: x[3], reverse=True), 1):
    net = r[3]-0.005; cum += net
    grp = "COMMON9" if r[2] in common else "ONLYB14"
    print(f"DAYB23 {rank} {syms[r[2]]} {grp} gross={r[3]:.4f} net0025={r[3]-0.0025:.4f} "
          f"net0050={net:.4f} net0100={r[3]-0.01:.4f} share_dayB={net/dayB_sum:.4f} "
          f"share_residual={net/res_sum:.4f} cum_share_dayB={cum/dayB_sum:.4f} "
          f"entry={days[r[1]]} exit={days[r[4]]} defer={r[6]} trunc={int(r[5])} codelast={syms[r[2]][-1]}")
for cost in (0.0025, 0.005, 0.01):
    dist("DAYB23", [r[3] for r in dayB], cost)
posneg("DAYB23", [r[3] for r in dayB])
# 日内集中: topk / 剔topk / 中位与均值差
sortedB = sorted(dayB, key=lambda x: x[3], reverse=True)
for k in (1, 2, 3, 5, 10):
    topk = float(np.sum([r[3]-0.005 for r in sortedB[:k]]))
    print(f"DAYB_TOP{k} sum={topk:.4f} share_dayB={topk/dayB_sum:.4f} share_residual={topk/res_sum:.4f}")
    dist(f"DAYB_EX_TOP{k}", [r[3] for r in sortedB[k:]])
# 日内奇偶(描述性)
for lab, pred in [("ODD", lambda i: int(syms[i][-1]) % 2 == 1),
                  ("EVEN", lambda i: int(syms[i][-1]) % 2 == 0)]:
    dist(f"DAYB23_CODELAST_{lab}", [r[3] for r in dayB if pred(r[2])])

# ---------- 同票9只次日行 vs 独有14只 ----------
for lab, idxs in [("COMMON9_DAYB", common), ("ONLYB14", onlyB)]:
    for cost in (0.0025, 0.005, 0.01):
        dist(lab, [dB[i][3] for i in idxs], cost)
    posneg(lab, [dB[i][3] for i in idxs])
    ss = float(np.sum([dB[i][3]-0.005 for i in idxs]))
    print(f"SHARE {lab} n={len(idxs)} sum={ss:.4f} share_dayB={ss/dayB_sum:.4f} share_residual={ss/res_sum:.4f} "
          f"list={[syms[i] for i in idxs]}")
print("COMMON9_ROWS sym netA_0210 netB_0217 diffB-A share_dayB share_residual")
for i in sorted(common, key=lambda i: dB[i][3], reverse=True):
    a, b = dA[i], dB[i]
    print(f"COMMON9 {syms[i]} netA={a[3]-0.005:.4f} netB={b[3]-0.005:.4f} diff={b[3]-a[3]:.4f} "
          f"share_dayB={(b[3]-0.005)/dayB_sum:.4f} share_residual={(b[3]-0.005)/res_sum:.4f}")
dist("COMMON9_DAYA", [dA[i][3] for i in common])
diff = np.array([dB[i][3]-dA[i][3] for i in common])
print(f"DIFF_COMMON9_BminusA mean={diff.mean():.4f} med={np.median(diff):.4f} pos={int((diff>0).sum())} neg={int((diff<0).sum())}")
print("ONLYB14_ROWS sym netB share_dayB share_residual (desc)")
for i in sorted(onlyB, key=lambda i: dB[i][3], reverse=True):
    net = dB[i][3]-0.005
    print(f"ONLYB14 {syms[i]} netB={net:.4f} share_dayB={net/dayB_sum:.4f} share_residual={net/res_sum:.4f}")
# 同票9只内部集中
sortedC = sorted(common, key=lambda i: dB[i][3], reverse=True)
for k in (1, 2, 3):
    topk = float(np.sum([dB[i][3]-0.005 for i in sortedC[:k]]))
    print(f"COMMON9_TOP{k} sum={topk:.4f} share_common9={topk/commonB_sum:.4f} "
          f"share_dayB={topk/dayB_sum:.4f} share_residual={topk/res_sum:.4f} "
          f"syms={[syms[i] for i in sortedC[:k]]}")

# ---------- 剔该日后残余(63笔)三档 + 构成 ----------
exday = [r for r in rest if r[0] != tB]
assert len(exday) == 63
for cost in (0.0025, 0.005, 0.01):
    dist("RESIDUAL_EX_20250217", [r[3] for r in exday], cost)
posneg("RESIDUAL_EX_20250217", [r[3] for r in exday])
ex_sum = float(np.sum([r[3]-0.005 for r in exday]))
print(f"EXDAY sum={ex_sum:.4f} share_of_residual={ex_sum/res_sum:.4f} unique_syms={len(set(r[2] for r in exday))} "
      f"trunc={sum(r[5] for r in exday)} defer_gt0={sum(r[6]>0 for r in exday)}")
for t in res_days:
    rows = [r for r in rest if r[0] == t]
    dist(f"DAY_{days[t]}", [r[3] for r in rows])
    ss = float(np.sum([r[3]-0.005 for r in rows]))
    print(f"DAY_SHARE {days[t]} n={len(rows)} sum={ss:.4f} share_residual={ss/res_sum:.4f} "
          f"entry={days[rows[0][1]]} exits={sorted(set(days[r[4]] for r in rows))}")
# 剔日后两段/逐年/奇偶/按日等权(描述性)
dist("EXDAY_SEG_2021_23", [r[3] for r in exday if days[r[0]][:4] in ("2021", "2022", "2023")])
dist("EXDAY_SEG_2024_26", [r[3] for r in exday if days[r[0]][:4] in ("2024", "2025", "2026")])
dist("RESIDUAL_SEG_2021_23", [r[3] for r in rest if days[r[0]][:4] in ("2021", "2022", "2023")])
dist("RESIDUAL_SEG_2024_26", [r[3] for r in rest if days[r[0]][:4] in ("2024", "2025", "2026")])
for lab, pred in [("ODD", lambda i: int(syms[i][-1]) % 2 == 1),
                  ("EVEN", lambda i: int(syms[i][-1]) % 2 == 0)]:
    dist(f"EXDAY_CODELAST_{lab}", [r[3] for r in exday if pred(r[2])])
    dist(f"RESIDUAL86_CODELAST_{lab}", [r[3] for r in rest if pred(r[2])])
for lab, rows in [("RESIDUAL86", rest), ("EXDAY63", exday)]:
    dm = np.array([np.mean([r[3]-0.005 for r in rows if r[0] == t])
                   for t in sorted(set(r[0] for r in rows))])
    tstat = float(dm.mean()/(dm.std(ddof=1)/np.sqrt(len(dm)))) if len(dm) > 1 else float("nan")
    print(f"DAY_EQUAL_WEIGHT {lab} n_days={len(dm)} day_means={[round(float(x),4) for x in dm]} "
          f"mean_of_day_means={dm.mean():.4f} sd={dm.std(ddof=1):.4f} t_descriptive={tstat:.4f}")
# 剔日后集中度: top票/剔top2日对照
sorted_ex = sorted(exday, key=lambda x: x[3], reverse=True)
for rank, r in enumerate(sorted_ex[:5], 1):
    print(f"EXDAY_TOP{rank} {days[r[0]]} {syms[r[2]]} net={r[3]-0.005:.4f} share_exday_sum={(r[3]-0.005)/ex_sum:.4f}")
for k in (1, 3, 5, 10):
    dist(f"EXDAY_EX_TOP{k}TICKET", [r[3] for r in sorted_ex[k:]])
# 只剔同票9只次日行(残余77,=5044只取首日口径) / 只剔独有14只(残余72)
ex_commonB = [r for r in rest if not (r[0] == tB and r[2] in common)]
ex_onlyB = [r for r in rest if not (r[0] == tB and r[2] in onlyB)]
for lab, rows in [("RESIDUAL_EX_COMMON9_DAYB", ex_commonB), ("RESIDUAL_EX_ONLYB14", ex_onlyB)]:
    for cost in (0.0025, 0.005, 0.01):
        dist(lab, [r[3] for r in rows], cost)
# 对照差值(描述性,非独立t)
print(f"CONTRAST dayB_mean={np.mean([r[3]-0.005 for r in dayB]):.4f} exday_mean={np.mean([r[3]-0.005 for r in exday]):.4f} "
      f"diff={np.mean([r[3]-0.005 for r in dayB])-np.mean([r[3]-0.005 for r in exday]):.4f} "
      f"dayA0210_mean={np.mean([r[3]-0.005 for r in dA.values()]):.4f} "
      f"common9B_mean={np.mean([dB[i][3]-0.005 for i in common]):.4f} "
      f"onlyB14_mean={np.mean([dB[i][3]-0.005 for i in onlyB]):.4f}")
print("NOTE audit only: in-sample, rule unchanged; evidence unit is signal days (4 residual / 3 ex-day), "
      "day-level t descriptive not inferential; all-candidate equal-weight != 8-slot portfolio")
print("formal_pass=0")
