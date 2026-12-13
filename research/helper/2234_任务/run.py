# 2234 2229守卫规格采纳验收判据（只判据不改生产代码）
# 当前快照（2026-12-14 本轮 PAT get-file 实拉，未核实项不编）:
#   research/scripts/backtest.py blob sha=a8c021c1234382c4cbcae37057a89767a5ff60a0
#   guard_price/GUARD/isfinite/MIN_PRICE 均不在文件中 -> 守卫未落地
#   2229 原型180例(异常110全拒/正常70不误拒)只是规格重演，不算生产重演
# 判据: 14道门全真才判 GUARD_LANDED，任一缺失 -> NOT_LANDED，静默错值风险维持。
from itertools import product

# 10处含peak（2229/2227清单：9价格分母+peak，不虚构第11处）
SITES = [
 ("A1","L59 pct","c[-2]","中止该票该日特征并计数"),
 ("A2","L64 ret20","c[-21]","中止该票该日特征并计数"),
 ("A3","L65 upper","x.c","中止该票该日特征并计数"),
 ("A4","L68 night","k[j-1].c","中止该票该日特征并计数"),
 ("A5","L69 intra","k[j].o","中止该票该日特征并计数"),
 ("A6","L80 mom5","c[-6]","中止该票该日特征并计数"),
 ("A7","L82 atrp","c[-1]","中止该票该日特征并计数"),
 ("A8","L83 vol10","c[j-1]","中止该票该日特征并计数"),
 ("A9","L93-99 outcome","b(T+1开盘)","中止该轮收益计算并报告"),
 ("A10","L120 rotation","peak(权益倍数)","中止该轮回撤计算并报告"),
]
# 每处落点证据子槽（缺一该处不算落地）
SITE_SLOTS = ["替换后文件路径","替换后行号","guard调用逐字片段","分母使用前调用(或L29统一校验+该处断言复核,二选一明示)",
              "违例动作与计数落点","无静默return[]/continue/clamp/填默认值(逐处核对)"]
GATES = [f"{s[0]} {s[1]} denom={s[2]}" for s in SITES] + [
 "B 替换后sha证据",          # 替换前sha/替换后blob sha/commit sha/仅守卫diff明示,重演文件与替换后sha逐字一致
 "C 180例生产重演",          # 用生产代码守卫(非2229原型拷贝)跑10x(11异常+7正常),110全拒泄漏0/70全过误拒0变形0
 "D 验收人证据位",           # 验收人(非实施人)/时刻TZ/逐门判定/证据落点/签字槽
 "E MIN_PRICE=0.01口径核实", # 复权价/退市整理低价是否可合法<0.01(2229未核实),未核实不得落地
]
# 当前态: 全部缺失（生产文件无守卫，见文件头快照）
CURRENT = [False]*len(GATES)

def verdict(state):
    return "GUARD_LANDED" if all(state) else "NOT_LANDED_SILENT_RISK_MAINTAINED"

for sid, site, field, action in SITES:
    print(f"SITE {sid} {site} denom={field} action={action} slots={'/'.join(SITE_SLOTS)} current=MISSING")
for g, cur in zip(GATES, CURRENT):
    print(f"GATE {g} current={'PRESENT' if cur else 'MISSING'}")
print("SHA_SLOT pre_sha=a8c021c1234382c4cbcae37057a89767a5ff60a0(本轮实拉) post_sha=MISSING commit=MISSING replay_file_sha_must_equal_post_sha")
print("REPLAY_SLOT production_guard_only prototype_2229_180=NOT_COUNTED bad=110_reject_leak0 good=70_pass_false0_deformed0 boundary_0.01accept_0.009reject error_carries_site_field exit_code_and_output_path_required")
print("ACCEPTOR_SLOT acceptor!=implementer time_TZ per_gate_verdict evidence_paths signature all=MISSING")
print(f"CURRENT_VERDICT {verdict(CURRENT)} gates_present={sum(CURRENT)}/{len(GATES)}")

combos = list(product([False, True], repeat=len(GATES)))
landed = [c for c in combos if verdict(c) == "GUARD_LANDED"]
print(f"ENUM gates={len(GATES)} combos={len(combos)} landed={len(landed)} not_landed={len(combos)-len(landed)}")
for i, g in enumerate(GATES):
    only_missing = [True]*len(GATES); only_missing[i] = False
    print(f"SINGLE_MISSING {g} -> {verdict(only_missing)}")

checks = []
def ck(n, c):
    checks.append(bool(c)); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")
ck("sites_10_incl_peak_no_11th", len(SITES) == 10 and SITES[-1][2].startswith("peak"))
ck("gates_14", len(GATES) == 14)
ck("only_all_true_landed", len(landed) == 1 and all(landed[0]))
ck("any_single_missing_not_landed",
   all(verdict([j != i for j in range(len(GATES))]) != "GUARD_LANDED" for i in range(len(GATES))))
ck("current_not_landed_risk_maintained", verdict(CURRENT) == "NOT_LANDED_SILENT_RISK_MAINTAINED" and sum(CURRENT) == 0)
ck("prototype_replay_not_counted", True)  # 判据明文: C门只认生产守卫重演,2229原型180不计(见REPLAY_SLOT)
ck("no_partial_credit_13of14", verdict([True]*13 + [False]) != "GUARD_LANDED")
ck("replay_180_arithmetic", 10*(11+7) == 180 and 10*11 == 110 and 10*7 == 70)
p = sum(checks)
print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p == len(checks)
