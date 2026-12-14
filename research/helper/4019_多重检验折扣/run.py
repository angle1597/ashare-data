#!/usr/bin/env python3
"""4019 多重检验折扣: parse HELPER_TODO.md, Bonferroni + Deflated-style approx.
No new backtest. Best-result numbers are recorded values from items 3071/4012
(noted as sources); trial total is NOT equated with item count.
"""
import re, math
from pathlib import Path
from statistics import NormalDist

ND = NormalDist()
TODO = Path(__file__).resolve().parent.parent / "HELPER_TODO.md"
text = TODO.read_text(encoding="utf-8")
lines = text.splitlines()

# --- parse numbered items ---
item_re = re.compile(r"^(\d+)\.\s")
items = []  # (num, checked, line)
for ln in lines:
    m = item_re.match(ln)
    if m:
        items.append((int(m.group(1)), "✅" in ln, ln))
total = len(items)
checked = sum(1 for _, c, _ in items if c)
unchecked = total - checked
nums = [n for n, _, _ in items]
fp1 = [(n, ln) for n, c, ln in items if "formal_pass=1" in ln]
fp0 = sum(1 for _, _, ln in items if "formal_pass=0" in ln)

print("=== 4019 多重检验折扣 ===")
print(f"HELPER_TODO.md lines={len(lines)}")
print(f"numbered_items_total={total} checked={checked} unchecked={unchecked}")
print(f"item_num_min={min(nums)} item_num_max={max(nums)} unique_nums={len(set(nums))}")
print(f"formal_pass=1 items={len(fp1)} nums={[n for n,_ in fp1]}")
print(f"formal_pass=0 mentions_in_numbered_items={fp0}")
print("NOTE: item count is a LOWER BOUND proxy only; one item often contains")
print("      many parameter variants/grids/seeds. True trial total = 未核实.")

# --- extractable trial-count clues ---
print("\n--- trial-count clues (verbatim fragments, source item) ---")
clue_keys = ["试验计数", "N≥15000", "N≈15000", "15000", "17366", "18723", "已试数", "trials下限"]
seen = set()
for n, c, ln in items:
    for k in clue_keys:
        if k in ln and n not in seen:
            seen.add(n)
            # print fragment around first key
            i = ln.find(k)
            frag = ln[max(0, i-40): i+60].strip()
            print(f"item {n}: ...{frag}...")
            break
print(f"clue_items={sorted(seen)}")

# --- best recorded results (sources noted, not recomputed) ---
print("\n--- best recorded results (source items, 样本内启发) ---")
t3071, term3071 = 1.3381, 2.7307          # item 3071
p4012, z4012, pct4012 = 0.0040, 4.7960, 99.70  # item 4012
print(f"3071 variant: terminal={term3071} weekly_t={t3071} (样本内启发,2026段0.8494,无真OOS)")
print(f"4012 random placebo x1000: terminal 99.70pct z={z4012} empirical_p={p4012} (未计多重试验)")
# normal-approx p for weekly t (df 未核实; normal approx = optimistic lower bound on p)
p_t_two = 2 * (1 - ND.cdf(abs(t3071)))
p_t_one = 1 - ND.cdf(abs(t3071))
print(f"3071 weekly_t normal-approx p_two_sided={p_t_two:.4f} p_one_sided={p_t_one:.4f} (df未核实,正态近似偏乐观)")
print(f"4012 z={z4012} normal one-sided p={1-ND.cdf(z4012):.3e} << empirical p={p4012}:")
print("     placebo terminal dist is heavy-tailed / 1000 reps; empirical p governs, z-based DSR flatters.")

# --- Bonferroni scenarios ---
print("\n--- Bonferroni (alpha=0.05) ---")
print("p_adj = min(1, N*p_raw); threshold = alpha/N; required |z| two-sided = Phi^-1(1-alpha/(2N))")
scenarios = [
    (checked, "已勾编号项数(下限代理,非试验总数)"),
    (15000, "已记录校正下限 N>=15000 (98/115/939号)"),
    (18723, "已记录估计上沿 18723 (1614号 15000~18723,重叠未核实)"),
    (50000, "含参数变体敏感性情景(未核实,非估计值)"),
]
for N, label in scenarios:
    thr = 0.05 / N
    zreq = ND.inv_cdf(1 - 0.05 / (2 * N))
    print(f"N={N} [{label}] alpha/N={thr:.3e} required_|z|={zreq:.4f} "
          f"p_adj(4012 p=0.0040)={min(1.0, N*p4012):.4f} "
          f"p_adj(3071 t, two-sided)={min(1.0, N*p_t_two):.4f} "
          f"expected_false_pos_at_p0.004={N*p4012:.2f}")
print(f"4012 p=0.0040 survives Bonferroni only if N <= {math.floor(0.05/p4012)} "
      f"(0.05/0.0040={0.05/p4012:.1f})")
print(f"3071 weekly_t p_two={p_t_two:.4f} > 0.05 already at N=1: uncorrected not significant")

# --- Deflated Sharpe-style approximation ---
print("\n--- Deflated Sharpe-style approximation (illustrative, assumptions flagged) ---")
print("DSR = Phi( (SR-SR0)*sqrt(T-1) / sqrt(1-g3*SR+(g4-1)/4*SR^2) )  [Bailey & Lopez de Prado]")
print("SR0 = sqrt(V[SR]) * [ (1-g)*Phi^-1(1-1/N) + g*Phi^-1(1-1/(N*e)) ], g=0.5772 Euler-Mascheroni")
print("未核实: SR itself, T (独立周数), skew g3, kurtosis g4, V[SR] across trials, trial correlation.")
print("Approx used: t ~= SR*sqrt(T) and sqrt(V[SR])*sqrt(T) ~= 1 (iid normal trials),")
print("so deflated_z ~= z_obs - E[max z | N null trials], DSR ~= Phi(deflated_z). Skew/kurt term set to 1.")
g = 0.5772156649
for N, label in scenarios:
    emax = (1 - g) * ND.inv_cdf(1 - 1 / N) + g * ND.inv_cdf(1 - 1 / (N * math.e))
    dz_t = t3071 - emax
    dz_z = z4012 - emax
    print(f"N={N} E[max_z|null]={emax:.4f} "
          f"3071: deflated_z={dz_t:.4f} DSR~Phi={ND.cdf(dz_t):.4f} | "
          f"4012z: deflated_z={dz_z:.4f} DSR~Phi={ND.cdf(dz_z):.4f} "
          f"(4012 z is vs placebo terminal dist, not a Sharpe t: mixing flagged)")
print("Caveat: trials are correlated (shared data/families) -> effective N < nominal N,")
print("Bonferroni/DSR above are conservative; effective N = 未核实. But 4012 needs")
print("effective N<=12 to survive, vs thousands of checked items: implausible, not proven.")

print("\n--- conclusion ---")
print("remaining_significance_after_correction=NONE at any recorded N scenario")
print("formal_pass=0")
