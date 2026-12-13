#!/usr/bin/env python3
"""2114 W4随机显著性裁定包: 核实2097的m族大小原文, 给2109校正p的CI与m敏感性.
只做校正记账裁定, 不改规则/不扫阈值/不换分半/不报过线. trials_param=0.
源: ../HELPER_TODO.md (407/2097/2109行), 2097 output.txt, 2109 output.txt (只读解析, 缺失则用内嵌常数并标未核实).
"""
import hashlib, math, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODO = HERE.parent / "HELPER_TODO.md"
OUT2097 = HERE.parent.parent / "helper-0117-1214" / "2097_任务" / "output.txt"
OUT2109 = Path.home() / "workspace" / "2109_task" / "output.txt"
ALPHA = 0.05

def sha(p):
    b = p.read_bytes(); return hashlib.sha256(b).hexdigest(), len(b)

checks = []
def check(name, ok):
    checks.append((name, bool(ok))); print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")

# ---------- 1. 核实 m 原文 ----------
todo = TODO.read_text(encoding="utf-8") if TODO.exists() else ""
lines = todo.splitlines()
def find_line(num):
    for ln in lines:
        if re.match(rf"^{num}\.\s", ln): return ln
    return ""
l407, l2097, l2109 = find_line(407), find_line(2097), find_line(2109)
print(f"SRC407 {l407[:160]}")
print(f"SRC2097 {l2097[-160:]}")
print(f"SRC2109 {l2109[-160:]}")
m407 = int(re.search(r"主族(\d+)个p", l407).group(1)) if re.search(r"主族(\d+)个p", l407) else None
print(f"M407 family_p_count={m407} (TODO407行原文解析)")
# 当前TODO已✅编号行数(上限口径的现值, 2097快照时2086)
done_now = sum(1 for ln in lines if re.match(r"^\d+\.\s", ln) and "✅" in ln)
numbered_now = sum(1 for ln in lines if re.match(r"^\d+\.\s", ln))
print(f"TODO_NOW numbered={numbered_now} done={done_now}")

# 2097 output 解析 TRIALS 行
t2097 = OUT2097.read_text(encoding="utf-8") if OUT2097.exists() else ""
mt = re.search(r"TRIALS m_low_407family=(\d+) m_residual_funnel=(\d+) m_upper_done=(\d+) "
               r"m_upper_done_plus_pk=(\d+) m_scenario_prehelper_15000=(\d+)", t2097)
if mt:
    m_low, m_res, m_up, m_up_pk, m_scen = map(int, mt.groups()); src2097 = "2097_output.txt解析"
else:
    m_low, m_res, m_up, m_up_pk, m_scen = 482, 767, 2086, 2093, 15000; src2097 = "内嵌常数未核实"
print(f"M2097 low407={m_low} residual={m_res} upper_done={m_up} upper_plus_pk={m_up_pk} "
      f"scenario_prehelper={m_scen}(未核实) src={src2097}")
print("M2097_NOTE m=482仅下限(407项2026-12-12主族, 此后只增, 成员清单未复核未核实); "
      "2097原文为双口径482/2086并列, 2109只取下限482且当时标反推未核实")

# ---------- 2. 2109 W4/组合 k,n,p,CI 解析 ----------
t2109 = OUT2109.read_text(encoding="utf-8") if OUT2109.exists() else ""
def rand2109(leg):
    m = re.search(rf"RAND2109 cost=0\.005 leg={leg} n=(\d+).*?k_ge_main_med=(\d+) "
                  rf"rand_ge_main_med=[\d.]+ p_plus1=([\d.e-]+) p_ci95_lo=([\d.e-]+) p_ci95_hi=([\d.e-]+)", t2109)
    return (int(m.group(1)), int(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5))) if m else None
w4 = rand2109("W4") or (20000, 0, 4.99975e-05, 0.0, 0.000184427)
combo = rand2109("COMBO") or (20000, 3, 0.00019999, 3.09347e-05, 0.0004383)
print(f"SRC2109 W4 n={w4[0]} k={w4[1]} p_plus1={w4[2]:.6g} ci95=[{w4[3]:.6g},{w4[4]:.6g}] src={'2109_output.txt解析' if t2109 else '内嵌常数未核实'}")
print(f"SRC2109 COMBO n={combo[0]} k={combo[1]} p_plus1={combo[2]:.6g} ci95=[{combo[3]:.6g},{combo[4]:.6g}]")

# k=0 时 Clopper-Pearson 双侧95%上界解析式复核 + 单侧95%上界
n, k, p, ci_lo, ci_hi = w4
cp_hi_analytic = 1 - 0.025 ** (1 / n)          # k=0 双侧
onesided_hi = 1 - 0.05 ** (1 / n)              # k=0 单侧95%
print(f"W4_CI cp95_hi_analytic={cp_hi_analytic:.6g} vs2109={ci_hi:.6g} onesided95_hi={onesided_hi:.6g}")

# ---------- 3. m 敏感性: 校正点估计与校正CI上界 ----------
def bonf(m, x): return min(1.0, m * x)
print("MSENS leg=W4 alpha=0.05  (m=271/272为CI上界临界, 1000/1001为点估计临界, 均为算术边界非策略扫参)")
for m in [100, 271, 272, m_low, m_res, 1000, 1001, m_up, m_up_pk, done_now, m_scen]:
    print(f"MSENS m={m} bonf_p={bonf(m,p):.6f} bonf_ci95_hi={bonf(m,ci_hi):.6f} "
          f"bonf_onesided95_hi={bonf(m,onesided_hi):.6f} point_sig={bonf(m,p)<ALPHA} ci_hi_sig={bonf(m,ci_hi)<ALPHA}")
m_point_max = math.floor(ALPHA / p - 1e-12) if ALPHA / p != int(ALPHA / p) else int(ALPHA / p) - 1
# 点估计<alpha 的最大整数m: m < alpha/p
m_point_max = math.ceil(ALPHA / p) - 1 if abs(ALPHA/p - round(ALPHA/p)) < 1e-9 else math.floor(ALPHA / p)
m_ci_max = math.floor(ALPHA / ci_hi) if abs(ALPHA/ci_hi - round(ALPHA/ci_hi)) > 1e-9 else int(ALPHA/ci_hi) - 1
print(f"THRESH2114 alpha/p={ALPHA/p:.4f} max_m_point_sig={m_point_max} alpha/ci_hi={ALPHA/ci_hi:.4f} max_m_ci_hi_sig={m_ci_max}")
for m in [m_low, m_res, m_up]:
    print(f"COMBO_MSENS m={m} bonf_p={bonf(m,combo[2]):.6f} bonf_ci95_hi={bonf(m,combo[4]):.6f}")

# ---------- 4. 若继续扩容: k保持0时所需 n (须预注册总n, 不许看结果停) ----------
def n_needed_point(m):   # (0+1)/(n+1)*m < alpha  -> n > m/alpha - 1
    return math.floor(m / ALPHA - 1) + 1
def n_needed_ci(m):      # (1-0.025^(1/n))*m < alpha -> n > ln(0.025)/ln(1-alpha/m)
    return math.floor(math.log(0.025) / math.log(1 - ALPHA / m)) + 1
for m in [m_low, m_res, m_up, done_now]:
    print(f"NEEDED m={m} n_for_point_sig_k0={n_needed_point(m)} n_for_ci95_hi_sig_k0={n_needed_ci(m)} "
          f"(现n={n}, 均须事前预注册总n; 序贯看结果停会使p失效)")

# ---------- 5. 裁定 ----------
print(f"VERDICT2114 m482_point={bonf(m_low,p):.6f}<0.05但ci95_hi={bonf(m_low,ci_hi):.6f}>0.05; "
      f"m2086_point={bonf(m_up,p):.6f}>0.05; m现值{done_now}_point={bonf(done_now,p):.6f}>0.05; "
      f"无代码末位奇偶分半五线 -> W4观察等级不上调, 维持观察/纸面, 不报过线")

for pth in [TODO, OUT2097, OUT2109]:
    if pth.exists():
        h, b = sha(pth); print(f"MANIFEST2114 {pth.name} sha256={h} bytes={b} path={pth}")

check("m407_eq_482", m407 == 482)
check("m2097_dual_482_2086", (m_low, m_up) == (482, 2086))
check("w4_k0_n20000", (k, n) == (0, 20000))
check("cp_hi_matches_2109", abs(cp_hi_analytic - ci_hi) < 1e-9)
check("bonf482_point_0.0241", abs(bonf(m_low, p) - 0.0240988) < 1e-6)
check("bonf482_ci_hi_gt_alpha", bonf(m_low, ci_hi) > ALPHA)
check("bonf2086_point_gt_alpha", bonf(m_up, p) > ALPHA)
check("bonf767_point_lt_alpha_ci_gt", bonf(m_res, p) < ALPHA < bonf(m_res, ci_hi))
check("m_point_max_1000", m_point_max == 1000)
check("m_ci_max_271", m_ci_max == 271)
check("done_now_ge_2086", done_now >= 2086)
check("combo_bonf482_nonsig", bonf(m_low, combo[2]) > ALPHA)
print(f"CHECKS all_pass={all(ok for _, ok in checks)} n={len(checks)} trials_param=0")
