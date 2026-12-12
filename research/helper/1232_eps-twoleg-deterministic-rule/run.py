#!/usr/bin/env python3
"""1232 eps两腿选股确定性规则定义+本地模拟校验. SIM占位票, 不生成真实候选, 不dispatch.
规则v1(见report.md): eps冷门腿=SHA256(signal_date|code)升序(替代rng.choice种子抽选,
无alpha主张); 恐慌腿=冻结分数qr(r20)+qr(vr)升序, 并列依次qr(r20)/qr(vr)/code升序.
trials: 1条规则定义, 0组回测参数(未按任何收益选规则)."""
import hashlib, json, math, random, statistics

RULE_VERSION = "eps_twoleg_det_v1"
RULE_TEXT = (
    "eps_twoleg_det_v1: eps_cold pool=PIT maskA_and_epsTTM_gt_0 & entry_tradable & "
    "not sealed_lu & not held (gate_above20 else no pick; any unverified flag => blocked, no pick); "
    "order by sha256('eps_twoleg_det_v1|eps_cold|{signal_date}|{code}') hex asc, tie code asc; "
    "take first min(free_slots,len(pool)), assign to free slots by slot index asc. "
    "panic pool=universe(main&valid&nonST&price>=3&finite r20,vr at signal close) filtered "
    "entry_valid & entry_ret<0.095 & not held; qr(X)=(rank of (X,code) asc +0.5)/n_universe; "
    "order by (qr_r20+qr_vr, qr_r20, qr_vr, code) asc; take first min(free_slots,len(pool)). "
    "duplicate code in a leg input => invalid input, fail closed (no pick). "
    "candidate_order_hash=sha256(canonical_json{rule_version,signal_date,eps_cold_ordered,panic_ordered})."
)

def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()

def _check_dup(cands, leg):
    codes = [c["code"] for c in cands]
    if len(codes) != len(set(codes)):
        raise ValueError(f"duplicate_code:{leg}")

def eps_order(cands, signal_date, free_slots, held=(), gate_above20=True, hash_fn=None):
    """返回(ordered_codes, picks). hash_fn仅供并列打破模拟注入."""
    _check_dup(cands, "eps_cold")
    if not gate_above20 or free_slots <= 0:
        return [], []
    held = set(held)
    pool = [c for c in cands
            if c.get("maskA") is True and c.get("eps_flag") is True
            and c.get("entry_tradable") is True and c.get("sealed_lu") is False
            and c["code"] not in held]
    def key(c):
        h = hash_fn(c["code"]) if hash_fn else sha(f"{RULE_VERSION}|eps_cold|{signal_date}|{c['code']}")
        return (h, c["code"])
    ordered = [c["code"] for c in sorted(pool, key=key)]
    return ordered, ordered[:min(free_slots, len(ordered))]

def _qr(universe, field):
    """qr: 按(value,code)升序排名, (pos+0.5)/n; 并列由code打破(引擎argsort未定此处冻结)."""
    ranked = sorted(universe, key=lambda c: (c[field], c["code"]))
    n = len(ranked)
    return {c["code"]: (pos + 0.5) / n for pos, c in enumerate(ranked)}

def panic_order(cands, free_slots, held=()):
    _check_dup(cands, "panic")
    if free_slots <= 0:
        return [], []
    held = set(held)
    universe = [c for c in cands if c.get("in_universe") is True
                and isinstance(c.get("r20"), (int, float)) and math.isfinite(c["r20"])
                and isinstance(c.get("vr"), (int, float)) and math.isfinite(c["vr"])]
    if not universe:
        return [], []
    qr_r, qr_v = _qr(universe, "r20"), _qr(universe, "vr")
    pool = [c for c in universe if c.get("entry_valid") is True
            and isinstance(c.get("entry_ret"), (int, float)) and c["entry_ret"] < 0.095
            and c["code"] not in held]
    def key(c):
        return (qr_r[c["code"]] + qr_v[c["code"]], qr_r[c["code"]], qr_v[c["code"]], c["code"])
    ordered = [c["code"] for c in sorted(pool, key=key)]
    return ordered, ordered[:min(free_slots, len(ordered))]

def candidate_order_hash(signal_date, eps_ordered, panic_ordered):
    canon = json.dumps({"rule_version": RULE_VERSION, "signal_date": signal_date,
                        "eps_cold_ordered": eps_ordered, "panic_ordered": panic_ordered},
                       sort_keys=True, separators=(",", ":"))
    return sha(canon)

def selection_obj(signal_date, eps_ordered, panic_ordered):
    """落1227 schema selection字段."""
    return {"method": "deterministic_sort", "seed": None,
            "deterministic_rule": RULE_TEXT,
            "candidate_order_hash": candidate_order_hash(signal_date, eps_ordered, panic_ordered)}

# ---------- 模拟输入(SIM占位, 非真实候选/非真实收益) ----------
SIGNAL = "2026-12-09"  # 仅借1227样本信号日作hash输入示例
eps_cands = []
for i in range(1, 41):
    eps_cands.append({"code": f"SIM{i:06d}", "maskA": i % 9 != 0,
                      "eps_flag": True if i % 7 != 0 else False,
                      "entry_tradable": i % 11 != 0, "sealed_lu": i % 13 == 0})
EPS_HELD = ["SIM000002"]  # 本应合格, 已持有须排除
panic_cands = []
for i in range(1, 25):
    panic_cands.append({"code": f"SIM{100000+i:06d}", "in_universe": i % 12 != 0,
                        "r20": ((i * 7) % 6 - 3) * 0.01,          # 故意大量并列
                        "vr": ((i * 5) % 4) * 0.25,               # 故意大量并列
                        "entry_valid": i % 10 != 0,
                        "entry_ret": 0.099 if i % 8 == 0 else 0.01})
panic_cands.append({"code": "SIM100099", "in_universe": True, "r20": float("nan"),
                    "vr": 0.5, "entry_valid": True, "entry_ret": 0.0})  # 非有限须排除
PANIC_HELD = ["SIM100001"]

checks = fails = 0
def check(name, ok, detail=""):
    global checks, fails
    checks += 1
    if not ok: fails += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

eps_ord, eps_pick = eps_order(eps_cands, SIGNAL, 6, held=EPS_HELD)
pan_ord, pan_pick = panic_order(panic_cands, 3, held=PANIC_HELD)
print(f"rule_version={RULE_VERSION} signal_date={SIGNAL} simulated_only=True real_candidate=False dispatch=False")
print(f"eps pool_ordered_n={len(eps_ord)} free_slots=6 picks={eps_pick}")
print(f"panic pool_ordered_n={len(pan_ord)} free_slots=3 picks={pan_pick}")
sel = selection_obj(SIGNAL, eps_ord, pan_ord)
print(f"selection method={sel['method']} seed={sel['seed']} candidate_order_hash={sel['candidate_order_hash']}")

# 1 同输入同输出(重复50次)
rep = [eps_order(eps_cands, SIGNAL, 6, held=EPS_HELD) for _ in range(50)]
rep_p = [panic_order(panic_cands, 3, held=PANIC_HELD) for _ in range(50)]
check("same_input_same_output_50x",
      all(r == (eps_ord, eps_pick) for r in rep) and all(r == (pan_ord, pan_pick) for r in rep_p),
      f"eps_pick={eps_pick} panic_pick={pan_pick}")

# 2 输入顺序打乱不变(反序+20次定种子打乱, 打乱仅测试脚手架)
rng = random.Random(1232); ok = True
for trial in range(21):
    e, p = eps_cands[:], panic_cands[:]
    if trial == 0: e.reverse(); p.reverse()
    else: rng.shuffle(e); rng.shuffle(p)
    ok &= eps_order(e, SIGNAL, 6, held=EPS_HELD) == (eps_ord, eps_pick)
    ok &= panic_order(p, 3, held=PANIC_HELD) == (pan_ord, pan_pick)
    ok &= candidate_order_hash(SIGNAL, eps_order(e, SIGNAL, 6, held=EPS_HELD)[0],
                               panic_order(p, 3, held=PANIC_HELD)[0]) == sel["candidate_order_hash"]
check("input_shuffle_invariant_21x", ok, "reverse+20 shuffles, order/picks/hash identical")

# 3 过滤口径: held/eps_flag=False/maskA=False/停牌/封板/非有限/入场涨幅>=9.5% 均不在池
excl_eps = {"SIM000002", "SIM000007", "SIM000009", "SIM000011", "SIM000013"}
excl_pan = {"SIM100001", "SIM100008", "SIM100010", "SIM100012", "SIM100099"}
check("filters_exclude_ineligible",
      not (excl_eps & set(eps_ord)) and not (excl_pan & set(pan_ord)),
      f"eps_excl_absent={sorted(excl_eps)} panic_excl_absent={sorted(excl_pan)}")

# 4 并列打破: eps注入全同hash -> code升序; panic全同r20/vr -> code升序
tie_eps = [{"code": c, "maskA": True, "eps_flag": True, "entry_tradable": True, "sealed_lu": False}
           for c in ["SIM000030", "SIM000010", "SIM000020"]]
o, pk = eps_order(tie_eps, SIGNAL, 2, hash_fn=lambda code: "0" * 64)
tie_pan = [{"code": c, "in_universe": True, "r20": -0.01, "vr": 0.5,
            "entry_valid": True, "entry_ret": 0.0}
           for c in ["SIM100030", "SIM100010", "SIM100020"]]
o2, pk2 = panic_order(tie_pan, 2)
check("tie_break_code_asc", o == ["SIM000010", "SIM000020", "SIM000030"] and pk == o[:2]
      and o2 == ["SIM100010", "SIM100020", "SIM100030"] and pk2 == o2[:2],
      f"eps_tie_order={o} panic_tie_order={o2}")

# 5 边界: 门关/空槽/池小于空槽/重复code fail-closed
gate_off = eps_order(eps_cands, SIGNAL, 6, held=EPS_HELD, gate_above20=False)
small_o, small_pk = eps_order(tie_eps, SIGNAL, 8, hash_fn=lambda code: code)
dup_raised = False
try: eps_order(tie_eps + [dict(tie_eps[0])], SIGNAL, 2)
except ValueError: dup_raised = True
check("boundaries_gate_smallpool_dup",
      gate_off == ([], []) and len(small_pk) == 3 and dup_raised,
      f"gate_off={gate_off} pool3_free8_picks={len(small_pk)} dup_rejected={dup_raised}")

# 6 hash随信号日重排(防同一批code永久优先): 365个模拟信号日入选频次
from collections import Counter
cnt = Counter()
for d in range(365):
    _, pk_d = eps_order(eps_cands, f"SIMDATE-{d:03d}", 6, held=EPS_HELD)
    cnt.update(pk_d)
freq = [cnt.get(c, 0) for c in eps_ord]
check("hash_reranks_by_signal_date", min(freq) > 0 and max(freq) < 3 * statistics.median(freq),
      f"365 sim dates pool_n={len(eps_ord)} pick_freq min={min(freq)} median={statistics.median(freq):.1f} max={max(freq)} expected~{365*6/len(eps_ord):.1f}")

# 7 与30种子中位口径差异(合成收益仅示意口径, 非市场/非回测):
#    合成收益按code序号公式给定, 规则定义不看收益; 确定性=单路径一抽, 30种子=分布中位.
sim_ret = {c: (((int(c[3:]) * 37) % 41) - 20) / 1000.0 for c in eps_ord}
det_val = statistics.mean(sim_ret[c] for c in eps_pick)
seed_vals = []
for s in range(30):
    r = random.Random(s)
    seed_vals.append(statistics.mean(sim_ret[c] for c in r.sample(sorted(eps_ord), 6)))
sv = sorted(seed_vals)
med = statistics.median(sv); p10 = sv[int(0.10 * 29)]; p90 = sv[int(0.90 * 29)]
rank = sum(1 for v in sv if v < det_val)
print(f"synthetic_only det_single_path_mean={det_val:.6f} seed30_median={med:.6f} "
      f"seed30_p10={p10:.6f} seed30_p90={p90:.6f} det_minus_median={det_val-med:.6f} "
      f"det_below_count={rank}/30")
check("det_vs_seed30_median_not_equivalent", det_val != med,
      "deterministic=one path, seed30 median=distribution centre; equality not claimed, "
      "full-path rerun required before any equivalence/terminal claim")

# 8 selection落1227 schema字段约束
check("selection_schema_fields",
      sel["method"] == "deterministic_sort" and sel["seed"] is None
      and bool(sel["deterministic_rule"]) and len(sel["candidate_order_hash"]) == 64,
      f"method=deterministic_sort seed=None rule_len={len(sel['deterministic_rule'])} hash_len=64")

print(f"summary checks={checks} fails={fails} trials_rule_defined=1 trials_backtest_param_sets=0")
print("verdict item1232 deterministic_rule=DEFINED eps_hash_sort+panic_score_sort_tiebreak "
      "same_input_same_output=True shuffle_invariant=True det_eq_seed30_median=False "
      "real_candidate_generated=False dispatch=False no_passing_candidate=True")
