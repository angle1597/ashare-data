#!/usr/bin/env python3
"""5024 62台账拥挤审计(续5017): 同日入场分布/持仓重叠峰值/槽位占用/爆发日>20触发频率.
插桩ref3071引擎(截断至基线段前exec,信号/组合层原样);候选计数取mask全候选(非入场笔冒充),
台账笔数与5017 seed0对账. formal_pass=0审计项,不改候选状态."""
import pathlib, hashlib, collections
import numpy as np
ENG = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0517-1215/ref3071/run.py"
src = ENG.read_text()
print("ENGINE", ENG, "sha256", hashlib.sha256(src.encode()).hexdigest()[:16], "bytes", len(src))
cut = src.index("# ---------- 基线复现")
g = {"__name__": "ref3071_prefix"}
exec(compile(src[:cut], str(ENG), "exec"), g)
run, cand_lists = g["run"], g["cand_lists"]
days, mask, elig, traded, luS = g["days"], g["mask"], g["elig"], g["traded"], g["luS"]
s, e, P = g["s"], g["e"], g["P_coarse"]
K, HD = 8, 10
cn_all = np.array([int(mask[t].sum()) for t in range(len(days))])

# --- 爆发日触发频率: 信号日全候选计数(mask),非台账入场笔 ---
sig = list(range(s, e))                      # 5017/3071口径信号日 s..e-1
cn = cn_all[sig]
burst_sig = [t for t in sig if cn_all[t] > 20]
print(f"BURST_TRIGGER signal_days={len(sig)} burst_days={len(burst_sig)} share={len(burst_sig)/len(sig):.4f} "
      f"cand_on_burst={int(cn[cn>20].sum())} cand_total={int(cn.sum())} cand_share_on_burst={cn[cn>20].sum()/cn.sum():.4f}")
for lo, hi, lab in [(0,0,"0"),(1,5,"1-5"),(6,10,"6-10"),(11,15,"11-15"),(16,18,"16-18"),(19,20,"19-20"),(21,30,"21-30"),(31,10**9,">30")]:
    n = int(((cn>=lo)&(cn<=hi)).sum())
    print(f"CAND_DAY_BIN {lab} days={n} share={n/len(cn):.4f} cand={int(cn[(cn>=lo)&(cn<=hi)].sum())}")
by_year = collections.Counter(days[t][:4] for t in burst_sig)
print("BURST_BY_YEAR " + " ".join(f"{y}={by_year.get(str(y),0)}" for y in range(2021,2027)))
# 引擎实际跳过的入场日: cand_lists t in [s,e), 判 mask[t-1]>20 (与sig口径错位1日,单独报)
skip_entry = [t for t in range(s, e) if cn_all[t-1] > 20]
print(f"ENGINE_SKIP entry_days_checked={e-s} skipped={len(skip_entry)} share={len(skip_entry)/(e-s):.4f} "
      f"first={days[skip_entry[0]] if skip_entry else '-'} last={days[skip_entry[-1]] if skip_entry else '-'}")
# 爆发信号日次日真正可买候选(elig&traded&非封涨停): 被挡的可买候选数(非入场笔)
buyable_blocked = []
for t in burst_sig:
    if t+1 <= e:
        buyable_blocked.append(int((mask[t] & elig[t+1] & traded[t+1] & ~luS[t+1]).sum()))
bb = np.array(buyable_blocked)
print(f"BLOCKED_BUYABLE burst_days_with_next={len(bb)} total={int(bb.sum())} per_day_med={np.median(bb):.1f} "
      f"per_day_max={int(bb.max())} days_ge8={int((bb>=8).sum())}")

cand_v = cand_lists(s, e, skip_burst=True)
cand_base = cand_lists(s, e)                 # 不跳爆发日(反事实对照,路径依赖)

def crowding(trades, open_pos):
    """trades=(ent,exit,i,r,rn,cap); open_pos=(ent,i,cap,r). 返回同日入场/占用统计."""
    ents = [x[0] for x in trades] + [x[0] for x in open_pos]
    per_day = collections.Counter(ents)
    occ = np.zeros(e-s+1, int)               # 收盘后在仓: ent<=t<exit; 未平仓至e
    for ent, ex, *_ in trades:
        occ[ent-s:ex-s] += 1
    for ent, *_ in open_pos:
        occ[ent-s:e-s+1] += 1
    return per_day, occ

# --- seed0 详细 + 与5017对账 ---
eq0, tr0, _, open0 = run(0, 0.005, s, e, cand_v, P)
print(f"SEED0 terminal_eq={eq0[-1]:.6f} closed={len(tr0)} open={len(open0)} entries={len(tr0)+len(open0)}")
assert abs(eq0[-1]-2.167650) < 1e-5 and len(tr0)==913 and len(open0)==3, "5017 reconcile failed"
burst_entries = sum(1 for x in tr0 if cn_all[x[0]-1] > 20)
print(f"SEED0_BURST_ENTRIES {burst_entries} (爆发日不进槽校验)")
per_day, occ = crowding(tr0, open0)
dist = collections.Counter(per_day.values())
print(f"SAMEDAY_ENTRY seed0 entry_days={len(per_day)} window_days={e-s+1} zero_entry_days={e-s+1-len(per_day)} "
      f"max={max(per_day.values())} mean_per_entry_day={sum(per_day.values())/len(per_day):.4f} "
      f"mean_per_window_day={sum(per_day.values())/(e-s+1):.4f}")
print("SAMEDAY_DIST " + " ".join(f"{k}笔:{dist.get(k,0)}日" for k in range(1, K+1)))
for k in (4, 6, 8):
    print(f"SAMEDAY_GE{k} days={sum(1 for n in per_day.values() if n>=k)} "
          f"share_entry_days={sum(1 for n in per_day.values() if n>=k)/len(per_day):.4f} "
          f"entries_in_those={sum(n for n in per_day.values() if n>=k)}")
top = sorted(per_day.items(), key=lambda x: (-x[1], x[0]))[:5]
print("SAMEDAY_TOP " + " ".join(f"{days[t]}:{n}笔/cand_prev={cn_all[t-1]}" for t, n in top))
cpd = np.array([cn_all[x[0]-1] for x in tr0] + [cn_all[x[0]-1] for x in open0])
print(f"LEDGER_CAND_PREV max={int(cpd.max())} p90={np.percentile(cpd,90):.1f} entries_cand16_20={int(((cpd>=16)&(cpd<=20)).sum())} "
      f"entries_cand19_20={int(((cpd>=19)&(cpd<=20)).sum())} (入场笔口径,非候选数)")
print(f"OCCUPANCY seed0 peak={int(occ.max())}/{K} mean={occ.mean():.4f} slot_util={occ.mean()/K:.4f} "
      f"p50={np.percentile(occ,50):.1f} p90={np.percentile(occ,90):.1f} p99={np.percentile(occ,99):.1f}")
odist = collections.Counter(occ.tolist())
print("OCC_DIST " + " ".join(f"{k}仓:{odist.get(k,0)}日({odist.get(k,0)/len(occ):.3f})" for k in range(0, K+1)))
print(f"OCC_FULL days={int((occ==K).sum())} share={float((occ==K).mean()):.4f} "
      f"OCC_GE6 days={int((occ>=6).sum())} share={float((occ>=6).mean()):.4f} OCC_EMPTY days={int((occ==0).sum())}")
for y in range(2021, 2027):
    ii = [t-s for t in range(s, e+1) if days[t][:4] == str(y)]
    print(f"OCC_YEAR {y} days={len(ii)} mean_occ={occ[ii].mean():.3f} util={occ[ii].mean()/K:.3f} full_share={float((occ[ii]==K).mean()):.3f}")
holds = np.array([x[1]-x[0] for x in tr0])
print(f"HOLD seed0 med={np.median(holds):.0f} mean={holds.mean():.3f} max={int(holds.max())} defer_gt0={int((holds>HD).sum())}")

# --- 30种子拥挤分布(变体) ---
rows = []
for sd in range(30):
    _, tr, _, op = run(sd, 0.005, s, e, cand_v, P)
    pd_, oc = crowding(tr, op)
    rows.append((len(tr)+len(op), max(pd_.values()), sum(1 for n in pd_.values() if n>=6),
                 oc.mean()/K, float((oc==K).mean()), int(oc.max())))
R = np.array(rows, float)
for j, lab in enumerate(["entries","sameday_max","days_ge6_entries","slot_util","full_day_share","occ_peak"]):
    print(f"SEEDS30 {lab} med={np.median(R[:,j]):.4f} p10={np.percentile(R[:,j],10):.4f} p90={np.percentile(R[:,j],90):.4f}")

# --- 反事实: 不跳爆发日 seed0/30种子, 爆发信号日入场笔(路径依赖,槽位占用不同) ---
eqb, trb, _, opb = run(0, 0.005, s, e, cand_base, P)
be = [x for x in trb if cn_all[x[0]-1] > 20]
print(f"COUNTERFACTUAL seed0_no_skip terminal={eqb[-1]:.4f} closed={len(trb)} burst_signal_entries={len(be)} "
      f"burst_entry_days={len({x[0] for x in be})}")
be30 = []
for sd in range(30):
    _, tr, _, _ = run(sd, 0.005, s, e, cand_base, P)
    be30.append(sum(1 for x in tr if cn_all[x[0]-1] > 20))
print(f"COUNTERFACTUAL seeds30 burst_signal_entries med={np.median(be30):.1f} p10={np.percentile(be30,10):.1f} p90={np.percentile(be30,90):.1f}")
print("formal_pass=0")
