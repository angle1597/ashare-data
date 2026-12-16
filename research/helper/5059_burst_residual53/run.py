#!/usr/bin/env python3
"""5059 爆发残余剔top10后53笔构成审计(续5054):53笔逐日均值/胜率/三档成本
与top10逐票年份,判残余在剔右尾后是否只剩噪声.只审计不改规则.
复用5054定义:引擎ref3071截断exec,T信号,T+1收盘买,持10日,净=r-cost.
残余86=非2024爆发被挡141剔2026-08-18/19;63=再剔2025-02-17;53=63剔top10票.
in-sample,formal_pass=0."""
import pathlib, hashlib
from collections import Counter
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
rest = [r for r in ex if days[r[0]] not in ("2026-08-18", "2026-08-19")]
rows63 = [r for r in rest if days[r[0]] != "2025-02-17"]
sorted63 = sorted(rows63, key=lambda x: x[3], reverse=True)
top10, rem53 = sorted63[:10], sorted63[10:]
days53 = sorted(set(r[0] for r in rem53))
print(f"RECONCILE blocked={len(blocked)} ex2024={len(ex)} residual86={len(rest)} rows63={len(rows63)} "
      f"top10={len(top10)} rem53={len(rem53)} days53={[days[t] for t in days53]} "
      f"unique53={len(set(r[2] for r in rem53))} trunc53={sum(r[5] for r in rem53)} defer53={sum(r[6]>0 for r in rem53)}")
assert (len(blocked), len(ex), len(rest), len(rows63), len(rem53)) == (1965, 141, 86, 63, 53)
assert [days[t] for t in days53] == ["2022-10-20", "2023-11-15", "2025-02-10"]
assert len(set(r[2] for r in rem53)) == 53

def dist(lab, gross, cost=0.005):
    gross = np.asarray(gross, float); net = gross - cost
    q = np.percentile(net, [10, 25, 50, 75, 90])
    sd = net.std(ddof=1) if len(net) > 1 else 0.0
    tnaive = net.mean()/(sd/np.sqrt(len(net))) if sd > 0 else 0.0
    print(f"DIST {lab} cost={cost:.4f} n={len(net)} mean={net.mean():.4f} med={q[2]:.4f} "
          f"sum_net={net.sum():.4f} win={float((net>0).mean()):.4f} p10={q[0]:.4f} p25={q[1]:.4f} "
          f"p75={q[3]:.4f} p90={q[4]:.4f} min={net.min():.4f} max={net.max():.4f} sd={sd:.4f} t_naive={tnaive:.4f}")
    return net

def posneg(lab, gross, cost=0.005):
    net = np.asarray(gross, float) - cost
    print(f"POSNEG {lab} cost={cost:.4f} pos_n={int((net>0).sum())} pos_sum={net[net>0].sum():.4f} "
          f"neg_n={int((net<=0).sum())} neg_sum={net[net<=0].sum():.4f} net_sum={net.sum():.4f}")

sum86 = float(np.sum([r[3]-0.005 for r in rest]))
sum63 = float(np.sum([r[3]-0.005 for r in rows63]))
sum53 = float(np.sum([r[3]-0.005 for r in rem53]))
sumtop10 = float(np.sum([r[3]-0.005 for r in top10]))
print(f"RECONCILE5054 sum86={sum86:.4f} sum63={sum63:.4f} sum_top10={sumtop10:.4f} "
      f"share_top10_of63={sumtop10/sum63:.4f} sum53={sum53:.4f} mean53={sum53/53:.4f} "
      f"share53_of63={sum53/sum63:.4f} share53_of86={sum53/sum86:.4f}")
assert round(sum86,4)==2.0156 and round(sum63,4)==0.9466 and round(sum53,4)==0.0149
assert round(sumtop10,4)==0.9317

# ---------- 53笔整体三档 ----------
for cost in (0.0025, 0.005, 0.01):
    dist("REM53", [r[3] for r in rem53], cost); posneg("REM53", [r[3] for r in rem53], cost)
# 毛收益(零成本)对照: 53笔主体本身
dist("REM53_GROSS", [r[3] for r in rem53], 0.0)
# 盈亏平衡成本 = 毛均值
print(f"BREAKEVEN_COST53 gross_mean={np.mean([r[3] for r in rem53]):.4f} "
      f"(净均值=毛均值-成本, 成本高于此53笔均值翻负)")

# ---------- 53笔逐日(=逐年, 每年仅1信号日)三档/胜率 ----------
day_rows = {}
for t in days53:
    rows = [r for r in rem53 if r[0]==t]; day_rows[t] = rows
    orig = [r for r in rows63 if r[0]==t]; top_day = [r for r in top10 if r[0]==t]
    for cost in (0.0025, 0.005, 0.01):
        dist(f"REM53_DAY_{days[t]}", [r[3] for r in rows], cost)
    posneg(f"REM53_DAY_{days[t]}", [r[3] for r in rows])
    ss = float(np.sum([r[3]-0.005 for r in rows]))
    print(f"REM53_DAY_SHARE {days[t]} year={days[t][:4]} n53={len(rows)} n63_day={len(orig)} "
          f"top10_removed={len(top_day)} sum53={ss:.4f} share_of_sum53={ss/sum53:.4f} "
          f"share_of_sum63={ss/sum63:.4f} entry={days[rows[0][1]]} exits={sorted(set(days[r[4]] for r in rows))} "
          f"gross_mean={np.mean([r[3] for r in rows]):.4f}")
# 逐年即逐日核查
print(f"YEAR_MAP53 { {y: sorted(set(days[r[0]] for r in rem53 if days[r[0]][:4]==y)) for y in sorted(set(days[r[0]][:4] for r in rem53))} }")
for y in sorted(set(days[r[0]][:4] for r in rem53)):
    for cost in (0.0025, 0.005, 0.01):
        dist(f"REM53_YEAR_{y}", [r[3] for r in rem53 if days[r[0]][:4]==y], cost)
# 两段
for lab, yrs in [("SEG_2021_23", ("2021","2022","2023")), ("SEG_2024_26", ("2024","2025","2026"))]:
    rows = [r for r in rem53 if days[r[0]][:4] in yrs]
    for cost in (0.0025, 0.005, 0.01):
        dist(f"REM53_{lab}", [r[3] for r in rows], cost)

# ---------- top10逐票年份 ----------
print("TOP10_ROWS rank sigday year sym gross net0050 share63 share86 cum_share63 entry exit")
cum = 0.0
for rank, r in enumerate(top10, 1):
    net = r[3]-0.005; cum += net
    print(f"TOP {rank} {days[r[0]]} year={days[r[0]][:4]} {syms[r[2]]} gross={r[3]:.4f} net0050={net:.4f} "
          f"share63={net/sum63:.4f} share86={net/sum86:.4f} cum_share63={cum/sum63:.4f} "
          f"entry={days[r[1]]} exit={days[r[4]]}")
for y in sorted(set(days[r[0]][:4] for r in top10)):
    rows = [r for r in top10 if days[r[0]][:4]==y]
    ss = float(np.sum([r[3]-0.005 for r in rows]))
    print(f"TOP10_YEAR {y} n={len(rows)} sum={ss:.4f} share_top10={ss/sumtop10:.4f} share63={ss/sum63:.4f} "
          f"mean_net={ss/len(rows):.4f} syms={[syms[r[2]] for r in rows]}")
print(f"TOP10_BY_DAY_COUNT {dict(sorted(Counter(days[r[0]] for r in top10).items()))}")

# ---------- 53笔内部再集中度: 次右尾(top11起)与底部 ----------
print("REM53_TOP10_ROWS(=原top11-20) rank_in53 rank_in63 sigday sym net0050 cum_sum53")
cum = 0.0
for rank, r in enumerate(rem53[:10], 1):
    net = r[3]-0.005; cum += net
    print(f"REM53TOP {rank} {rank+10} {days[r[0]]} {syms[r[2]]} net0050={net:.4f} cum_sum={cum:.4f}")
for k in (1, 3, 5, 10):
    ss = float(np.sum([r[3]-0.005 for r in rem53[:k]]))
    print(f"REM53_NEXT_TOP{k} sum={ss:.4f} (vs sum53={sum53:.4f}) ex_next_top{k}_sum={sum53-ss:.4f}")
    for cost in (0.0025, 0.005, 0.01):
        dist(f"REM53_EX_NEXT_TOP{k}", [r[3] for r in rem53[k:]], cost)
print("REM53_BOTTOM5_ROWS")
for rank, r in enumerate(rem53[-5:], 1):
    print(f"REM53BOTTOM {rank} {days[r[0]]} {syms[r[2]]} net0050={r[3]-0.005:.4f}")
# 剔最差1笔(2022-10-20 sz002892)敏感性, 会计反事实
dist("REM53_EX_WORST1", [r[3] for r in rem53[:-1]])
for t in days53:
    rows = [r for r in rem53[:-1] if r[0]==t]
    if rows: dist(f"REM53_EX_WORST1_DAY_{days[t]}", [r[3] for r in rows])

# ---------- 留一日电(53口径) / 按日等权 / 奇偶 ----------
for t in days53:
    rows = [r for r in rem53 if r[0]!=t]
    for cost in (0.0025, 0.005, 0.01):
        dist(f"REM53_EXDAY_{days[t]}", [r[3] for r in rows], cost)
    posneg(f"REM53_EXDAY_{days[t]}", [r[3] for r in rows])
dm = np.array([np.mean([r[3]-0.005 for r in day_rows[t]]) for t in days53])
tstat = float(dm.mean()/(dm.std(ddof=1)/np.sqrt(len(dm))))
print(f"DAY_EQUAL_WEIGHT REM53 n_days=3 day_means={[round(float(x),4) for x in dm]} "
      f"mean_of_day_means={dm.mean():.4f} sd={dm.std(ddof=1):.4f} t_descriptive={tstat:.4f} "
      f"pos_days={int((dm>0).sum())}/3")
for lab, pred in [("ODD", lambda i: int(syms[i][-1])%2==1), ("EVEN", lambda i: int(syms[i][-1])%2==0)]:
    dist(f"REM53_CODELAST_{lab}", [r[3] for r in rem53 if pred(r[2])])
# 53笔收益分布形态: 正负笔数/幅度比
net53 = np.array([r[3]-0.005 for r in rem53])
print(f"SHAPE53 pos_n={int((net53>0).sum())} neg_n={int((net53<=0).sum())} "
      f"pos_mean={net53[net53>0].mean():.4f} neg_mean={net53[net53<=0].mean():.4f} "
      f"abs_ratio={abs(net53[net53>0].mean()/net53[net53<=0].mean()):.4f} "
      f"within_1pct_n={int((np.abs(net53)<=0.01).sum())} within_2pct_n={int((np.abs(net53)<=0.02).sum())}")
print("NOTE audit only: in-sample, rule unchanged; top10 removal is accounting counterfactual, "
      "not ex-ante tradable; evidence unit is 3 signal days, t values descriptive not inferential; "
      "all-candidate equal-weight != 8-slot portfolio")
print("formal_pass=0")
