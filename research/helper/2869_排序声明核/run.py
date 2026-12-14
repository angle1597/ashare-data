#!/usr/bin/env python3
"""2869 排序声明核 — SYNTHETIC 合成小例 only, no real data, no repo write.

实测:
 1) 2864 漏检面: 不相交块全局逆序时每symbol判据放行 / 全局判据拦截 (+对照组)
 2) 漏检面量化: 小网格全排列中 per-symbol 过而 global 不过的占比
 3) 下游有序假设危害: 单遍连续分组 / 遇大即停扫描在漏检布局下的错分/漏读
只核不改判据. formal_pass=0.
"""
from itertools import permutations

# rows: list[(date:int, symbol:str)] in file order. SYNTHETIC dates 1,2,3.
def global_viol(rows):
    return sum(1 for i in range(1, len(rows)) if rows[i][0] < rows[i-1][0])

def per_symbol_viol(rows):
    last, v = {}, 0
    for d, s in rows:
        if s in last and d < last[s]:
            v += 1
        last[s] = d
    return v

def dup_keys(rows):
    return len(rows) - len(set(rows))

def consecutive_date_groups(rows):
    """单遍流式 groupby(连续同日) 的组数; date-major 应 = 不同日期数."""
    return sum(1 for i, r in enumerate(rows) if i == 0 or r[0] != rows[i-1][0])

def scan_until_gt(rows, target):
    """有序假设扫描: 收集 date==target, 遇 date>target 即停 (二分/流式同类假设)."""
    got = []
    for d, s in rows:
        if d > target:
            break
        if d == target:
            got.append(s)
    return got

print("SYNTHETIC synthetic_only=1 formal_pass=0")

# --- 1) 对照夹具 ---
cases = {
    # date-major 干净: D1(A,B) D2(A,B) D3(A,B)
    "A_date_major_clean":      [(1,"A"),(1,"B"),(2,"A"),(2,"B"),(3,"A"),(3,"B")],
    # symbol-major: A(D1..D3) B(D1..D3) — 无声明时全局判误杀合法布局(2864)
    "B_symbol_major":          [(1,"A"),(2,"A"),(3,"A"),(1,"B"),(2,"B"),(3,"B")],
    # 不相交块全局逆序: 块1={A,B}@D3, 块2={C,D}@D1, 块3={E,F}@D2; symbol集两两不相交
    "C_disjoint_blocks_rev":   [(3,"A"),(3,"B"),(1,"C"),(1,"D"),(2,"E"),(2,"F")],
    # 不相交 symbol 块逆序(2864原例形): A块晚日期在前, B块早日期在后
    "C2_disjoint_sym_rev":     [(2,"A"),(3,"A"),(1,"B"),(2,"B")],
    # 重叠块逆序: 追加块含已有symbol且日期更早 -> 每symbol判据能拦
    "D_overlap_block_rev":     [(2,"A"),(2,"B"),(3,"A"),(3,"B"),(1,"A"),(1,"B")],
    # symbol内乱序
    "E_within_symbol_disorder":[(1,"A"),(3,"A"),(2,"A"),(1,"B"),(2,"B"),(3,"B")],
    # 重复等日键
    "F_duplicate_key":         [(1,"A"),(1,"A"),(1,"B"),(2,"A"),(2,"B")],
}
print("\n[1] fixtures (file-order judgement)")
for name, rows in cases.items():
    g, p, dup = global_viol(rows), per_symbol_viol(rows), dup_keys(rows)
    print(f"{name}: rows={len(rows)} global_viol={g} per_symbol_viol={p} dup_keys={dup} "
          f"global_pass={int(g==0)} per_symbol_pass={int(p==0)}")

# 核心断言: 漏检面存在且仅在不相交时
assert global_viol(cases["C_disjoint_blocks_rev"]) == 1  # 3块全逆序也只有1处相邻回退: 回退计数低估块级逆序
assert per_symbol_viol(cases["C_disjoint_blocks_rev"]) == 0   # 漏检
assert global_viol(cases["C2_disjoint_sym_rev"]) == 1
assert per_symbol_viol(cases["C2_disjoint_sym_rev"]) == 0    # 漏检
assert per_symbol_viol(cases["D_overlap_block_rev"]) == 2    # 重叠则拦得住
assert global_viol(cases["B_symbol_major"]) == 1 and per_symbol_viol(cases["B_symbol_major"]) == 0
assert global_viol(cases["F_duplicate_key"]) == 0 and per_symbol_viol(cases["F_duplicate_key"]) == 0
assert dup_keys(cases["F_duplicate_key"]) == 1               # 须重复键守卫(2856已含)

# --- 2) 漏检面量化: 全排列枚举 ---
print("\n[2] permutation leak surface (SYNTHETIC grid, exhaustive)")
for nsym, ndate in [(2, 3), (3, 3)]:
    syms = [chr(ord("A") + i) for i in range(nsym)]
    grid = [(d, s) for s in syms for d in range(1, ndate + 1)]
    total = per_pass = glob_pass = leak = glob_only = 0
    for perm in permutations(grid):
        total += 1
        pp, gp = per_symbol_viol(perm) == 0, global_viol(perm) == 0
        per_pass += pp; glob_pass += gp
        leak += (pp and not gp)        # 每symbol放行但全局违规 = 漏检面
        glob_only += (gp and not pp)   # 全局放行但每symbol违规 (理论应为0: 全局非递减=>子序列非递减)
    print(f"grid {nsym}sym x {ndate}date: total_perms={total} per_symbol_pass={per_pass} "
          f"global_pass={glob_pass} leak_per_pass_global_fail={leak} "
          f"leak_share_of_per_pass={leak/per_pass:.4f} global_pass_per_fail={glob_only}")
    assert glob_only == 0 and leak == per_pass - glob_pass and leak > 0

# --- 3) 下游有序假设危害 (漏检布局下) ---
print("\n[3] downstream ordered-assumption harm (SYNTHETIC)")
for name in ["A_date_major_clean", "B_symbol_major", "C_disjoint_blocks_rev"]:
    rows = cases[name]
    nd = len({d for d, _ in rows})
    grp = consecutive_date_groups(rows)
    # 扫 target=最小日期: 真值行数 vs 遇大即停实得
    tgt = min(d for d, _ in rows)
    truth = sum(1 for d, _ in rows if d == tgt)
    got = len(scan_until_gt(rows, tgt))
    print(f"{name}: distinct_dates={nd} consecutive_groups={grp} "
          f"scan_target={tgt} truth_rows={truth} scan_got={got} missed={truth-got}")
# date-major: 分组正确、不漏; symbol-major/不相交逆序: 同日被拆组
assert consecutive_date_groups(cases["A_date_major_clean"]) == 3
assert consecutive_date_groups(cases["B_symbol_major"]) == 6
assert len(scan_until_gt(cases["C_disjoint_blocks_rev"], 1)) == 0  # 首行D3>1即停, D1两行全漏
assert sum(1 for d, _ in cases["C_disjoint_blocks_rev"] if d == 1) == 2

print("\nconclusion: per_symbol_pass_does_not_imply_global_date_major=1 "
      "global_implies_per_symbol=1 formal_pass=0")
print("ALL_ASSERTS_PASS exit=0")
