"""548 P3回绕修正重报: t=0下标回绕修正后三腿2018-20终值重报+与P3原值逐项对比.
方法: 导入P_replay/run.py的Panel与三腿引擎(冻结规则零新参数), 仅给run_cold加t>=1守卫
(原版 range(a,b+1) 内 above[t-1]/maskA[t-1], a=0时回绕到面板末日2026-12-08, 538定位/544结案).
W4: w4_events range(max(a,2),b) en-1/en-2恒>=0; 恐慌: run_panic显式 t-1>=0 -- 两腿守卫
本就存在, 本项以独立重跑逐值复现原值+signal<entry断言证明不变, 不改其代码.
先跑原版冷门复现0.8883(证明同一引擎/数据), 再跑修正版三腿+组合, 逐项对比P3原值.
纸面研究, 不下单. 不推GitHub/不改HELPER_TODO.
"""
import os, sys, json, hashlib, importlib.util, inspect
import numpy as np

SRC = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-20261212-0917/P_replay/run.py")
spec = importlib.util.spec_from_file_location("p_replay", SRC)
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
W = os.path.expanduser("~/workspace/18w-work")

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

# ---- 修正版冷门: 与原版逐行相同, 唯一改动 if t<b and t>=1 and p.above[t-1] ----
def run_cold_fixed(p, a, b, cost, seed):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros(b-a+1); trades = []; orders = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append(dict(leg="cold", sym=p.syms[i], signal=p.days[ent[j]-1],
                    entry=p.days[ent[j]], exit=p.days[t],
                    entry_px=round(float(p.Cf[ent[j], i]), 4), exit_px=round(float(p.Cf[t, i]), 4),
                    gross=round(float(r), 6), net=round(float(r-cost), 6),
                    forced=int(t == b and t < exd[j])))
                hold[j] = -1
        if t < b and t >= 1 and p.above[t-1]:   # <-- 548修正: t>=1守卫, 封死t=0回绕
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10
                    orders.append(dict(date=p.days[t], leg="cold", sym=p.syms[i],
                                       action="buy_close", signal=p.days[t-1], cand_n=len(cl)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades, orders

# 守卫存在性: 源码级核查(544结论复核)
src_cold = inspect.getsource(M.run_cold); src_w4 = inspect.getsource(M.w4_events)
src_panic = inspect.getsource(M.run_panic)
print(f"GUARD cold_orig_has_t_ge_1={'t>=1' in src_cold} (期望False, 即回绕源)")
print(f"GUARD w4_events_range_max_a_2={'range(max(a,2),b)' in src_w4} (en-2>=0恒成立)")
print(f"GUARD panic_has_t_minus1_ge_0={'t-1>=0' in src_panic}")

p9 = M.Panel(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in p9.files:
    print(f"MANIFEST9Y {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
a3 = p9.di.get("2018-01-02", 0)
b3 = max(i for i, d in enumerate(p9.days) if d <= "2020-12-31")
print(f"WINDOW a={a3}({p9.days[a3]}) b={b3}({p9.days[b3]}) ndays={b3-a3+1} panel_last={p9.days[-1]}")
print(f"WRAP_CHECK above[-1]={bool(p9.above[-1])} maskA[-1]_n={int(p9.maskA[-1].sum())} "
      f"(原版t=0读到的即此末日门/候选)")

ORIG = {  # P3原值: summary.json pre2021 + report_P3.md/output.txt组合行
 "cold":  {0.0025: 0.9723787812923423, 0.005: 0.888294230267885, 0.01: 0.7409582165960702,
           "p10_005": 0.812604100519257, "p90_005": 0.9466842164245282,
           "mdd_005": -0.28186721750763444, "ntr0": 295},
 "w4":    {0.0025: 2.626906035253132, 0.005: 2.2108446043081615, 0.01: 1.5640506852791587,
           "p10_005": 2.0388735895328143, "p90_005": 2.4476263380551666,
           "mdd_005": -0.18249246565880795, "ntr0": 73},
 "panic": {0.0025: 1.1399613031938725, 0.005: 1.0982289260681108, 0.01: 1.0190061013188534,
           "p10_005": 1.0982289260681108, "p90_005": 1.0982289260681108,
           "mdd_005": -0.26581777605263746, "ntr0": 45},
 "combo_term": 1.2920, "combo_mdd": -0.1211, "ew_term": 0.9571}

# 1) 原版冷门复现(证明引擎/数据与P3一致, 回绕笔可复现)
for cost in M.COSTS:
    fins = []; tr0 = None
    for sd in range(30):
        eq, tr, od = M.run_cold(p9, a3, b3, cost, sd); fins.append(eq[-1])
        if sd == 0: tr0 = tr
    anom = [t for t in tr0 if t["signal"] > t["entry"]]
    print(f"REPRO_ORIG cold cost={cost}: term_med={np.median(fins):.4f} "
          f"orig={ORIG['cold'][cost]:.4f} diff={np.median(fins)-ORIG['cold'][cost]:+.6f} "
          f"ntr0={len(tr0)} anomaly_signal_gt_entry={len(anom)} {anom}")

# 2) 修正版三腿+组合: 替换模块内run_cold后走原run_window(组合/EW口径不变)
M.run_cold = run_cold_fixed
out = M.run_window(p9, a3, b3, "P3_FIXED")

# 3) 逐项对比 + 异常断言
print("== COMPARE fixed vs P3_orig (0.5%为主, 三成本全列)")
for leg in ("cold", "w4", "panic"):
    for cost in M.COSTS:
        d = out[f"{leg}@{cost}"]; o = ORIG[leg][cost]
        print(f"COMPARE {leg} cost={cost}: fixed={d['term_med']:.4f} orig={o:.4f} "
              f"diff={d['term_med']-o:+.4f} ({(d['term_med']/o-1)*100:+.2f}%)")
    d = out[f"{leg}@0.005"]
    print(f"COMPARE {leg} @0.5% p10 fixed={d['term_p10']:.4f} orig={ORIG[leg]['p10_005']:.4f} | "
          f"p90 fixed={d['term_p90']:.4f} orig={ORIG[leg]['p90_005']:.4f} | "
          f"mdd_med fixed={d['mdd_med']:.4f} orig={ORIG[leg]['mdd_005']:.4f} | "
          f"ntr0 fixed={d['ntrades_seed0']} orig={ORIG[leg]['ntr0']}")
    tr = out[leg + "_trades"]
    anom = [t for t in tr if t["signal"] > t["entry"]]
    print(f"ANOMALY {leg} seed0 trades={len(tr)} signal_gt_entry={len(anom)} "
          f"first_signal={min(t['signal'] for t in tr) if tr else None} "
          f"first_entry={min(t['entry'] for t in tr) if tr else None}")
combo = out["combo_eq"]; ew = out["ew_eq"]
print(f"COMPARE combo term fixed={combo[-1]:.4f} orig={ORIG['combo_term']:.4f} "
      f"diff={combo[-1]-ORIG['combo_term']:+.4f} mdd fixed={M.summ(combo)['mdd']:.4f} orig={ORIG['combo_mdd']:.4f}")
print(f"COMPARE ew_main_gross fixed={ew[-1]:.4f} orig={ORIG['ew_term']:.4f} (对照不变校验)")
print(f"PANIC_DAYS n={len(out.get('panic_days') or [])} {out.get('panic_days')}")
res = {k: v for k, v in out.items() if isinstance(v, dict)}
res["combo"] = dict(term=float(combo[-1]), mdd=float(M.summ(combo)["mdd"]))
res["ew"] = dict(term=float(ew[-1]), mdd=float(M.summ(ew)["mdd"]))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
          "summary_fixed.json"), "w"), ensure_ascii=False, indent=2)
print("TRIALS 0 new parameter sets (1 guard fix, 3 frozen legs x3 costs, 30 seeds cold/w4, panic deterministic)")
print("NOTE pseudo-OOS only; 2018-20 universe survivorship/delisted coverage unverified; "
      "2018H1 truncated by nhist>=120 warmup (no 2017 data); slippage beyond cost unverified; "
      "Cf dividend adjustment unverified. Paper only, no orders.")
print("DONE")
