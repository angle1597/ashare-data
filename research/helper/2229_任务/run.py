# 2229 2227静默错值守卫规格与构造重演（只规格不改生产代码）
# 守卫规格原型（供生产代码照此实现，本文件不改 research/scripts/backtest.py）：
#   guard_price(value, site, field):
#     1) 类型: 必须 int/float 且非 bool；str/None/其它一律拒（防 float("nan")/float("inf") 混入）
#     2) 有限: math.isfinite(value) 为真（拒 NaN/+inf/-inf）
#     3) 下界: value >= MIN_PRICE=0.01（一个最小价位；拒 0/负/极小如 1e-9）
#        注: 复权价是否可合法 <0.01 未核实，落地前须核对数据口径，见 report.md
#     4) 拒绝动作: raise ValueError(f"GUARD {site} {field}={value!r}")，响亮抛错；
#        禁止静默 return []/continue/clamp/填值；调用方须计数并记录，不得吞错
#     5) 通过: 原样返回 float(value)，不改值（正常价不误拒、不变形）
#   peak(L120) 同规格: 有限且 >=0.01（peak 为权益倍数，语义不同但下界同理拒极小/零/负/非有限）
import math

MIN_PRICE = 0.01

def guard_price(value, site, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"GUARD {site} {field}={value!r} type")
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"GUARD {site} {field}={value!r} not-finite")
    if v < MIN_PRICE:
        raise ValueError(f"GUARD {site} {field}={value!r} below-min")
    return v

# 2227 核实的无守卫分母 10 处（含 peak 为第 10 处；9 处价格分母 + peak）
sites = [
 ("L59 pct", "c[-2]", lambda d: (10.0/d-1)*100),
 ("L64 ret20", "c[-21]", lambda d: (10.0/d-1)*100),
 ("L65 upper", "x.c", lambda d: (10.5-d)/d*100),
 ("L68 night", "k[j-1].c", lambda d: 10.0/d-1),
 ("L69 intra", "k[j].o", lambda d: 10.0/d-1),
 ("L80 mom5", "c[-6]", lambda d: (10.0/d-1)*100),
 ("L82 atrp", "c[-1]", lambda d: 0.2/d*100),
 ("L83 vol10", "c[j-1]", lambda d: 10.0/d-1),
 ("L93-99 outcome", "b=T+1 open", lambda d: 10.0/d-1),
 ("L120 rotation", "peak", lambda d: 1.0/d-1),
]
bad = [("zero", 0.0), ("negative", -10.0), ("nan", float("nan")),
       ("inf", float("inf")), ("neg_inf", float("-inf")), ("tiny", 1e-9),
       ("below_tick", 0.009), ("missing_None", None),
       ("str_nan", "nan"), ("str_inf", "inf"), ("bool_True", True)]
good = [("tick_min", 0.01), ("low", 0.5), ("price3", 3.0),
        ("normal", 10.0), ("high", 100.0), ("very_high", 1000.0), ("int_price", 10)]

checks = []
def ck(n, c):
    checks.append(bool(c)); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")

rejected = accepted_bad = 0
for site, field, fn in sites:
    for name, val in bad:
        try:
            d = guard_price(val, site, field); r = fn(d)
            accepted_bad += 1
            print(f"CASE {site} denom={field} input={name} result={r} LEAK")
        except ValueError as e:
            rejected += 1
            print(f"CASE {site} denom={field} input={name} REJECT {e}")
passed = false_reject = deformed = 0
for site, field, fn in sites:
    for name, val in good:
        try:
            d = guard_price(val, site, field); r = fn(d)
            if r != fn(float(val)):
                deformed += 1
            passed += 1
            print(f"CASE {site} denom={field} input={name} result={r} OK")
        except ValueError as e:
            false_reject += 1
            print(f"CASE {site} denom={field} input={name} FALSE_REJECT {e}")

print(f"TOTAL sites={len(sites)} bad_cases={len(sites)*len(bad)} rejected={rejected} leak={accepted_bad} "
      f"good_cases={len(sites)*len(good)} passed={passed} false_reject={false_reject} deformed={deformed}")
ck("sites_10_incl_peak", len(sites) == 10 and sites[-1][1] == "peak")
ck("all_bad_rejected", rejected == len(sites)*len(bad) and accepted_bad == 0)
ck("no_false_reject", passed == len(sites)*len(good) and false_reject == 0)
ck("normal_not_deformed", deformed == 0)
ck("boundary_tick_accepted", guard_price(0.01, "spec", "p") == 0.01)
try:
    guard_price(0.009, "spec", "p"); ck("below_tick_rejected", False)
except ValueError:
    ck("below_tick_rejected", True)
# 真实复核 2227 四类静默输入全拒：
def _rej(v):
    try:
        guard_price(v, "spec", "p"); return False
    except ValueError:
        return True
ck("2227_silent_classes_rejected",
   all(_rej(v) for v in [-10.0, float("nan"), float("inf"), 1e-9]))
def _capture():
    try:
        guard_price(float("nan"), "L59 pct", "c[-2]")
    except ValueError as e:
        return e
ck("guard_error_carries_site_field",
   "L59 pct" in str(_capture()) and "c[-2]" in str(_capture()))

p = sum(checks)
print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p == len(checks)
