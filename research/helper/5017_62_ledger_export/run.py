#!/usr/bin/env python3
"""5017 62 burst-day seed0逐笔台账导出+30种子对账. 插桩ref3071引擎(截断至基线段前exec,信号/组合层原样),不改候选状态,formal_pass=0审计项."""
import pathlib, csv, math, datetime, hashlib
import numpy as np
ENG = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0517-1215/ref3071/run.py"
src = ENG.read_text()
print("ENGINE", ENG, "sha256", hashlib.sha256(src.encode()).hexdigest()[:16], "bytes", len(src))
cut = src.index("# ---------- 基线复现")
g = {"__name__": "ref3071_prefix"}
exec(compile(src[:cut], str(ENG), "exec"), g)
run, stats, cand_lists = g["run"], g["stats"], g["cand_lists"]
days, syms, mask, elig, Rc = g["days"], g["syms"], g["mask"], g["elig"], g["Rc"]
s, e, P = g["s"], g["e"], g["P_coarse"]
seeds = list(range(30))
cand_v = cand_lists(s, e, skip_burst=True)
cand_vr = cand_lists(s, e, random=True, skip_burst=True)

# 30种子终值+成本三列
for cost in (0.0025, 0.005, 0.01):
    r = stats(seeds, cost, s, e, cand_v, P)
    print(f"COST {cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")
    if cost == 0.005:
        var = r; terms = r["terms"]
        print("TERMS30", " ".join(f"{x:.4f}" for x in terms))
        print(f"RECONCILE med={r['med']:.4f} target=2.7307 diff={r['med']-2.7307:+.6f}")
        assert abs(r["med"] - 2.7307) < 0.00005, "median reconcile failed"

# seed0 台账: run() trades=(ent,exit,i,r_gross,r_net,cap_ent); open_pos=(ent,i,cap_ent,r)
eq0, tr0, _, open0 = run(0, 0.005, s, e, cand_v, P)
print(f"SEED0 terminal_eq={eq0[-1]:.6f} closed_trades={len(tr0)} open_pos={len(open0)}")
# 台账复算终值: 8槽各 cap_ent*(1+r_net) 连乘 + 未平仓市值; 需槽归属——run未记录槽号,
# 用 cap_ent 链复算: 每槽终值=末笔 cap_ent*(1+r_net) 或未平仓 cap_ent*(1+r); 按 cap_ent 连续性分组不可靠,
# 改为校验: eq[-1] 与 trades/open 的独立复算见下方 slot 复刻(同seed重演选票逻辑仅记槽号)
rows = []
for k, (ent, ex, i, r, rn, ce) in enumerate(sorted(tr0, key=lambda x: (x[0], x[1], x[2]))):
    rows.append(dict(seq=k, code=syms[i], entry_date=days[ent], exit_date=days[ex],
                     hold_days=ex-ent, defer_days=(ex-ent)-10, gross_r=f"{r:.6f}", net_r_05=f"{rn:.6f}",
                     cap_ent=f"{ce:.8f}", burst_signal_day=int(int(mask[ent-1].sum()) > 20),
                     cand_prev_day=int(mask[ent-1].sum()), status="closed"))
for ent, i, ce, r in open0:
    rows.append(dict(seq=len(rows), code=syms[i], entry_date=days[ent], exit_date=days[e],
                     hold_days=e-ent, defer_days="", gross_r=f"{r:.6f}", net_r_05="",
                     cap_ent=f"{ce:.8f}", burst_signal_day=int(int(mask[ent-1].sum()) > 20),
                     cand_prev_day=int(mask[ent-1].sum()), status="open_at_end_marked"))
out = pathlib.Path(__file__).parent / "ledger_62_seed0.csv"
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f"LEDGER {out.name} rows={len(rows)} closed={len(tr0)} open={len(open0)} burst_entry_rows={sum(r['burst_signal_day'] for r in rows)}")
net = np.array([x[4] for x in tr0]); gross = np.array([x[3] for x in tr0])
print(f"LEDGER_STATS net_mean={net.mean():.6f} net_med={np.median(net):.6f} win={float((net>0).mean()):.4f} gross_mean={gross.mean():.6f}")
weeks = sorted({datetime.date.fromisoformat(days[x[0]]).isocalendar()[:2] for x in tr0})
print(f"LEDGER_WEEKS independent_entry_weeks={len(weeks)} entry_days={len({x[0] for x in tr0})} unique_codes={len({x[2] for x in tr0})}")
print(f"SEED0_MDD {float(np.min(eq0/np.maximum.accumulate(eq0)-1)):.4f}")
# 按周等权t: seed0 eq周对数收益 vs elig等权(同3071口径)
ew = np.zeros(len(days))
for t in range(s, e+1):
    ii = np.where(elig[t])[0]; ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
cum = np.cumprod(1+ew)
def weekly(fn):
    wk = {}
    for t in range(s, e+1):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]] = fn(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
w_s = weekly(lambda t: eq0[t-s]); w_b = weekly(lambda t: cum[t]/cum[s-1])
m = min(len(w_s), len(w_b)); diff = w_s[:m]-w_b[:m]
tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m))
print(f"WEEKLY seed0_vs_eligEW n={m} excess_mean={diff.mean():.5f} t={tstat:.4f}")
print(f"EW_ELIG terminal={float(np.prod(1+ew[s:e+1])):.4f}")

def seg(a, b, cands_fn):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cands_fn(ss, ee), P)
for lab, a, b in [("2021-23", "2021-01-04", "2023-12-31"), ("2024-26", "2024-01-01", "2026-11-30")]:
    r = seg(a, b, lambda ss, ee: cand_lists(ss, ee, skip_burst=True))
    print(f"SEG {lab} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")
yr = {}
for y in range(2021, 2027):
    r = seg(f"{y}-01-01", f"{y}-12-31" if y < 2026 else "2026-11-30",
            lambda ss, ee: cand_lists(ss, ee, skip_burst=True))
    yr[y] = r["med"]; print(f"YEAR {y} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")
print(f"ROLL cum2023-26={float(np.prod([yr[y] for y in range(2023,2027)])):.4f} (固定参数逐年中位连乘,非真OOS)")
rnd = stats(seeds, 0.005, s, e, cand_vr, P)
print(f"RANDOM_SKIP med={rnd['med']:.4f} p10={rnd['p10']:.4f} incr={var['med']-rnd['med']:.4f} diff_t=未核实(对照逐笔未导出)")
print("formal_pass=0")
