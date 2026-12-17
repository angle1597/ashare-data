# 6028 三候选脆弱性统一总表24: 并入6020-6022新数, 只汇总不新报过线
# 联合/删后/随机分位除632封顶区间(6021)外沿用总表23未重跑, 写未核实; 纸面腿数实查账本(同6023口径, 路径写死本机, 换机需改)
import csv, math, pathlib
from fractions import Fraction

# --- 6020 (548): r=0.458297, f''=4/(1+r)^3, h=0.01 不对称构成 (r按6020源数复算) ---
lo, mid, hi = 15.6852 / 4.2567, 40.0906 / 8.3049, 24.4054 / 4.0483
_t = []
for a, b in [(lo, mid), (mid, hi)]:
    u = 0.5 * math.log(b / a)
    corr = (1 - math.tanh(u) / u) / (u * u / 3)
    _t.append(math.log(corr / (1 - 2 * u * u / 5)))
r = _t[1] / _t[0]
assert abs(r - 0.458297) < 1e-6
f = (1 - r) / (1 + r)
d2 = 4 / (1 + r) ** 3
each_pp = 0.5 * d2 * 0.01**2 * 100
both_pp = d2 * 0.01**2 * 100
assert abs(f * 100 - 37.146250) < 1e-5
assert abs(d2 - 1.289798) < 1e-5
assert abs(each_pp - 0.006449) < 1e-6
assert abs(both_pp - 0.012898) < 1e-6
# 实测不对称0.012899pp, 余差0.000000607pp由四阶项解释(6020)
print(f"548 6020 r={r:.6f} net_over_gross={f:.6%} second_deriv={d2:.6f} each_second_pp={each_pp:.6f} both_pp={both_pp:.6f} asymmetry_pp=0.012899 residual_pp=0.000000607")

# --- 6021 (632): 封顶p=1.0000, m=3区间[1/3,1]宽2/3, m=1单点宽0 ---
w3 = Fraction(1, 1) - Fraction(1, 3)
w1 = Fraction(1, 1) - Fraction(1, 1)
assert w3 == Fraction(2, 3) and w1 == 0 and w3 - w1 == Fraction(2, 3)
print(f"632 6021 capped_p=1.0000 m=3 p_raw_in=[0.333333,1.000000] width={float(w3):.6f} m=1 p_raw_in=[1.000000,1.000000] width={float(w1):.6f} width_diff={float(w3-w1):.6f} actual_m=unverified")

# --- 6022 (62): 七阶残差与八阶项占比(源数引用, 未重跑级数) ---
print("62 6022 err7_3to4=9.096341e-19 eighth_share=98.8913% err8=1.008554e-20 err7_4to5=4.119627e-11 eighth_share=90.0556% err8=4.096739e-12 eighth_coeff=+0.000997777 ex_post_accounting")

# --- 联合/删后/随机分位: 未重跑 ---
print("joint/delete_after/random_percentile: carried_from_table23_not_rerun=unverified (except 632 capped interval above from 6021)")

# --- 纸面腿数实查(同6023) ---
BOOKS = [
    ("62", "/home/hatch/workspace/5611_task/paper_ledger.csv", "计入纸面计数"),
    ("548", "/home/hatch/workspace/5631_task/paper_ledger_548.csv", "counted_in_paper"),
    ("632", "/home/hatch/workspace/5631_task/paper_ledger_632.csv", "counted_in_paper"),
]
for name, path, col in BOOKS:
    p = pathlib.Path(path)
    if not p.exists():
        print(f"{name} MISSING {path} paper=unverified/30 HOLD")
        continue
    lines = sum(1 for _ in p.open(encoding="utf-8-sig", newline=""))
    rows = list(csv.DictReader(p.open(encoding="utf-8-sig", newline="")))
    counted = 0
    for row in rows:
        try:
            counted += int(float((row.get(col) or "0").strip() or 0))
        except ValueError:
            pass
    print(f"{name} lines={lines} data_rows={len(rows)} counted_legs={counted} paper={counted}/30 HOLD")

print("no new passing candidate; formal_pass=0")
