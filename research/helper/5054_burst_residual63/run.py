#!/usr/bin/env python3
"""5054 爆发残余剔02-17后63笔构成审计(续5049): 剔日后三日逐日均值/
top10票份额/剔top10后三档成本,判残余剩余正收益靠2022-10-20单日还是多日.
复用5049残余86/剔日63定义与收益口径:引擎ref3071截断exec,T日信号,T+1收盘买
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
rest = [r for r in ex if days[r[0]] not in ("2026-08-18", "2026-08-19")]  # 残余86,同5049
res_days = sorted(set(r[0] for r in rest))
assert len(rest) == 86
assert [days[t] for t in res_days] == ["2022-10-20", "2023-11-15", "2025-02-10", "2025-02-17"]
tB = [t for t in res_days if days[t] == "2025-02-17"][0]
rows63 = [r for r in rest if r[0] != tB]  # 剔02-17后63笔
days63 = sorted(set(r[0] for r in rows63))
assert len(rows63) == 63 and [days[t] for t in days63] == ["2022-10-20", "2023-11-15", "2025-02-10"]
assert len(set(r[2] for r in rows63)) == 63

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
sum63 = float(np.sum([r[3]-0.005 for r in rows63]))
for cost in (0.0025, 0.005, 0.01):
    dist("RESIDUAL86", [r[3] for r in rest], cost)
    dist("RESIDUAL63_EX_20250217", [r[3] for r in rows63], cost)
posneg("RESIDUAL63", [r[3] for r in rows63])
print(f"RECONCILE5049 residual86_n=86 mean={np.mean([r[3]-0.005 for r in rest]):.4f} sum={res_sum:.4f} "
      f"exday63_n=63 mean={np.mean([r[3]-0.005 for r in rows63]):.4f} sum={sum63:.4f} "
      f"share_of_residual={sum63/res_sum:.4f} unique_syms63={len(set(r[2] for r in rows63))} "
      f"trunc={sum(r[5] for r in rows63)} defer_gt0={sum(r[6]>0 for r in rows63)}")
assert round(res_sum,4)==2.0156 and round(sum63,4)==0.9466
assert round(float(np.mean([r[3]-0.005 for r in rows63])),4)==0.0150

# ---------- 三日逐日: 三档/份额/正负/入出场 ----------
day_rows = {}
for t in days63:
    rows = [r for r in rows63 if r[0]==t]; day_rows[t]=rows
    lab = f"DAY_{days[t]}"
    for cost in (0.0025,0.005,0.01):
        dist(lab, [r[3] for r in rows], cost)
    posneg(lab, [r[3] for r in rows])
    ss = float(np.sum([r[3]-0.005 for r in rows]))
    print(f"DAY_SHARE {days[t]} n={len(rows)} sum={ss:.4f} share63={ss/sum63:.4f} share_residual86={ss/res_sum:.4f} "
          f"entry={days[rows[0][1]]} exits={sorted(set(days[r[4]] for r in rows))} "
          f"trunc={sum(r[5] for r in rows)} defer_gt0={sum(r[6]>0 for r in rows)} unique_syms={len(set(r[2] for r in rows))}")
# 跨日同票重叠(63笔63只唯一票的核查)
for a in days63:
    for b in days63:
        if b>a:
            inter = set(r[2] for r in day_rows[a]) & set(r[2] for r in day_rows[b])
            print(f"OVERLAP {days[a]} vs {days[b]} common={len(inter)} syms={[syms[i] for i in sorted(inter)]}")

# ---------- 留一日电: 逐一剔单日, 重点剔2022-10-20 ----------
for t in days63:
    rows = [r for r in rows63 if r[0]!=t]
    lab = f"EXDAY63_EX_{days[t]}"
    for cost in (0.0025,0.005,0.01):
        dist(lab, [r[3] for r in rows], cost)
    posneg(lab, [r[3] for r in rows])
    ss=float(np.sum([r[3]-0.005 for r in rows]))
    print(f"LODO {lab} n={len(rows)} sum={ss:.4f} share63={ss/sum63:.4f} remain_days={[days[x] for x in days63 if x!=t]}")
# 2022-10-20 vs 其余两日合并对照
t22 = days63[0]; other = [r for r in rows63 if r[0]!=t22]
for cost in (0.0025,0.005,0.01):
    dist("OTHER2DAYS_20231115_20250210", [r[3] for r in other], cost)
m22=float(np.mean([r[3]-0.005 for r in day_rows[t22]])); mo=float(np.mean([r[3]-0.005 for r in other]))
print(f"CONTRAST day20221020_mean={m22:.4f} other2_mean={mo:.4f} diff={m22-mo:.4f} "
      f"day20221020_sum_share63={float(np.sum([r[3]-0.005 for r in day_rows[t22]]))/sum63:.4f} "
      f"other2_sum_share63={float(np.sum([r[3]-0.005 for r in other]))/sum63:.4f}")

# ---------- top10票: 逐票/份额/所属日构成 ----------
sorted63 = sorted(rows63, key=lambda x: x[3], reverse=True)
print("TOP15_ROWS rank sigday sym gross net0050 share63 share_residual86 cum_share63 entry exit defer trunc codelast")
cum=0.0
for rank,r in enumerate(sorted63[:15],1):
    net=r[3]-0.005; cum+=net
    print(f"TOP {rank} {days[r[0]]} {syms[r[2]]} gross={r[3]:.4f} net0050={net:.4f} "
          f"share63={net/sum63:.4f} share_residual86={net/res_sum:.4f} cum_share63={cum/sum63:.4f} "
          f"entry={days[r[1]]} exit={days[r[4]]} defer={r[6]} trunc={int(r[5])} codelast={syms[r[2]][-1]}")
for k in (1,2,3,5,10,15):
    top=sorted63[:k]; ss=float(np.sum([r[3]-0.005 for r in top]))
    from collections import Counter
    cnt=Counter(days[r[0]] for r in top)
    ss_by={d: round(float(np.sum([r[3]-0.005 for r in top if days[r[0]]==d])),4) for d in sorted(cnt)}
    print(f"TOP{k} sum={ss:.4f} share63={ss/sum63:.4f} share_residual86={ss/res_sum:.4f} "
          f"by_day_count={dict(sorted(cnt.items()))} by_day_sum={ss_by} syms={[syms[r[2]] for r in top]}")
    for cost in (0.0025,0.005,0.01):
        dist(f"EX_TOP{k}TICKET", [r[3] for r in sorted63[k:]], cost)
    posneg(f"EX_TOP{k}TICKET", [r[3] for r in sorted63[k:]])
# 剔top10后剩余53笔的逐日构成
rem53 = sorted63[10:]
for t in days63:
    rows=[r for r in rem53 if r[0]==t]
    if rows:
        dist(f"EX_TOP10_DAY_{days[t]}", [r[3] for r in rows])
        ss=float(np.sum([r[3]-0.005 for r in rows]))
        print(f"EX_TOP10_DAY_SHARE {days[t]} n={len(rows)} sum={ss:.4f} share63={ss/sum63:.4f}")
# 底部/负票构成
print("BOTTOM5_ROWS")
for rank,r in enumerate(sorted63[-5:],1):
    print(f"BOTTOM {rank} {days[r[0]]} {syms[r[2]]} net0050={r[3]-0.005:.4f} share63={(r[3]-0.005)/sum63:.4f}")

# ---------- 两段/逐年/奇偶/按日等权(描述性) ----------
dist("SEG_2021_23", [r[3] for r in rows63 if days[r[0]][:4] in ("2021","2022","2023")])
dist("SEG_2024_26", [r[3] for r in rows63 if days[r[0]][:4] in ("2024","2025","2026")])
for y in sorted(set(days[r[0]][:4] for r in rows63)):
    dist(f"YEAR_{y}", [r[3] for r in rows63 if days[r[0]][:4]==y])
for lab,pred in [("ODD",lambda i:int(syms[i][-1])%2==1),("EVEN",lambda i:int(syms[i][-1])%2==0)]:
    dist(f"CODELAST_{lab}", [r[3] for r in rows63 if pred(r[2])])
    dist(f"EX_TOP10_CODELAST_{lab}", [r[3] for r in rem53 if pred(r[2])])
dm=np.array([np.mean([r[3]-0.005 for r in day_rows[t]]) for t in days63])
tstat=float(dm.mean()/(dm.std(ddof=1)/np.sqrt(len(dm))))
print(f"DAY_EQUAL_WEIGHT EXDAY63 n_days=3 day_means={[round(float(x),4) for x in dm]} "
      f"mean_of_day_means={dm.mean():.4f} sd={dm.std(ddof=1):.4f} t_descriptive={tstat:.4f}")
dm_other=np.array([np.mean([r[3]-0.005 for r in day_rows[t]]) for t in days63[1:]])
print(f"DAY_EQUAL_WEIGHT OTHER2 n_days=2 day_means={[round(float(x),4) for x in dm_other]} mean_of_day_means={dm_other.mean():.4f}")
print("NOTE audit only: in-sample, rule unchanged; evidence unit is 3 signal days, day-level t descriptive not inferential; "
      "all-candidate equal-weight != 8-slot portfolio; leave-one-day-out/topk removal are accounting counterfactuals")
print("formal_pass=0")
