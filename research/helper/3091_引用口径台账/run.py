#!/usr/bin/env python3
"""3091 3071候选引用口径台账: 从本地既有 output.txt/report.md 提取四口径数字并 assert 交叉核对。
只归档不调参; 不重跑回测; 任一 assert 不过即停 (来源被改/口径漂移须先查清再引用)。"""
import re, pathlib
W = pathlib.Path.home() / "workspace"
SRC = {
 "3071": W/"helper3071_3075/3071_爆发日不进槽/output.txt",
 "3086": W/"helper3086_3090/3086_配对种子显著性/output.txt",
 "3081": W/"helper3081_3085/3081_确定性选股对照/output.txt",
 "3083": W/"helper3081_3085/3083_爆发日现金再配置/output.txt",
 "3076": W/"helper3076_3080/3076_爆发日精确复权/output.txt",
 "3077": W/"helper3076_3080/3077_爆发日留一簇/output.txt",
 "3078": W/"helper3076_3080/3078_爆发日滑点档/output.txt",
 "3090r": W/"helper3086_3090/3090_topic/report.md",
}
T = {k: p.read_text() for k, p in SRC.items()}
def grab(src, pat, cast=float):
    m = re.search(pat, T[src]); assert m, f"MISS {src} {pat}"; return cast(m.group(1))
def eq(name, a, b, tol=5e-5):
    assert abs(a-b) <= tol, f"ASSERT {name}: {a} != {b}"; print(f"ASSERT_OK {name}={a:.4f}")

# --- 口径1 边际中位 (3071) ---
var_med = grab("3071", r"VARIANT med=([\d.]+)"); base_med = grab("3071", r"BASELINE_REPLICA med=([\d.]+)")
med_diff = grab("3071", r"VARIANT .*vs_baseline_med_diff=([+-][\d.]+)")
eq("marginal_median_diff_recomputed", var_med-base_med, med_diff)
# --- 口径2 均值 (3086 TERMS/DIFF) ---
var_mean = grab("3086", r"TERMS variant .*mean=([\d.]+)"); base_mean = grab("3086", r"TERMS baseline .*mean=([\d.]+)")
mean_diff = grab("3086", r"DIFF n=30 mean=([+-][\d.]+)")
eq("mean_diff_recomputed", var_mean-base_mean, mean_diff)
# --- 口径3 配对中位/HL/胜负/p (3086), 与3083交叉核对 ---
pair_med = grab("3086", r"DIFF n=30 mean=[+-][\d.]+ median=([+-][\d.]+)")
hl = grab("3086", r"hodges_lehmann_median_diff=([+-][\d.]+)")
wins = grab("3086", r"DIFF .*wins=(\d+)/30", int)
sign_p = grab("3086", r"SIGN_TEST .*p_two_sided_exact=([\d.]+)")
wilc_p = grab("3086", r"PAIRED_TEST diff .*wilcoxon_W=[\d.]+ p_two_sided_exact=([\d.]+)")
t_p = grab("3086", r"PAIRED_TEST diff t=[+-][\d.]+ df=29 p_two_sided=([\d.]+)")
med_ratio_pair = grab("3086", r"median_ratio=([\d.]+)"); ratio_of_med = grab("3086", r"ratio_of_medians=([\d.]+)")
eq("3083_paired_median", grab("3083", r"paired_diff_med=([+-][\d.]+)"), pair_med)
eq("3083_paired_mean", grab("3083", r"paired_diff_mean=([+-][\d.]+)"), mean_diff)
assert grab("3083", r"paired_win_seeds=(\d+)/30", int) == wins == 15
eq("3086_medians_diff_vs_3071", grab("3086", r"median_of_variant_minus_median_of_baseline=([+-][\d.]+)"), med_diff)
# 右尾集中 (3086 TAIL)
top3 = grab("3086", r"top3_sum=([+-][\d.]+)"); net = grab("3086", r"net_sum=([+-][\d.]+)")
# --- 口径4 确定性单路径 (3081 字典序) ---
det = grab("3081", r"DET_FULL term=([\d.]+)"); det_pct = grab("3081", r"det_percentile=([\d.]+)")
det_dd = grab("3081", r"DET_FULL term=[\d.]+ dd=([+-][\d.]+)")
det_wk_t = grab("3081", r"WEEKLY deterministic .*t=([\d.]+)")
eq("3081_random_med_vs_3071", grab("3081", r"DET_VS_RANDOM30 med=([\d.]+)"), var_med)
# --- 固定表头数字 (3086/3071) ---
for c in ("0.0025","0.0050","0.0100"):
    print(f"COST {c} medians_diff={grab('3086', rf'COST {c} .*medians_diff=([+-][\d.]+)'):+.4f} "
          f"paired_median={grab('3086', rf'COST {c} .*paired_median=([+-][\d.]+)'):+.4f} "
          f"paired_mean={grab('3086', rf'COST {c} .*paired_mean=([+-][\d.]+)'):+.4f} wins=15/30")
var_p10 = grab("3071", r"VARIANT med=[\d.]+ p10=([\d.]+)"); var_p90 = grab("3071", r"VARIANT med=[\d.]+ p10=[\d.]+ p90=([\d.]+)")
var_dd = grab("3071", r"VARIANT .*dd_med=([+-][\d.]+)"); base_dd = grab("3071", r"BASELINE_REPLICA .*dd_med=([+-][\d.]+)")
seg1v, seg1b = grab("3086", r"SEG 2021-23 baseline_med=([\d.]+) variant_med=([\d.]+)"), None
m = re.search(r"SEG 2021-23 baseline_med=([\d.]+) variant_med=([\d.]+).*paired_median=([+-][\d.]+) paired_mean=([+-][\d.]+) wins=(\d+)/30 sign_p=([\d.]+)", T["3086"]); seg1 = m.groups()
m = re.search(r"SEG 2024-26 baseline_med=([\d.]+) variant_med=([\d.]+).*paired_median=([+-][\d.]+) paired_mean=([+-][\d.]+) wins=(\d+)/30 sign_p=([\d.]+)", T["3086"]); seg2 = m.groups()
years = re.findall(r"YEAR (\d{4}) .*?baseline_med=([\d.]+) variant_med=([\d.]+).*?paired_median=([+-][\d.]+) paired_mean=([+-][\d.]+) wins=(\d+)/30", T["3086"])
assert len(years) == 6, years
wk_t = grab("3086", r"WEEKLY variant .*t=([\d.]+)"); wk_p = grab("3086", r"WEEKLY variant .*p~([\d.]+)")
ew = grab("3086", r"EW_ELIG_COARSE terminal=([\d.]+)"); rnd = grab("3086", r"variant_random_skip_med=([\d.]+)")
roll = grab("3086", r"ROLL variant fixed-param cum2023-26=([\d.]+)")
# --- 保留项数字: 2024簇(3077)/滑点(3078)/精确复权(3076,口径不同)/纸面(3090) ---
log_all = grab("3077", r"FULL skip_all .*log_gain=([+-][\d.]+)")
log_ex24 = grab("3077", r"remove_2024_cluster_remaining_gain_log=([+-][\d.]+)")
burst24 = grab("3086", r"YEAR 2024 .*burst_sig_days=(\d+)", int)
slip02_odd = re.search(r"HALF SLIP_0\.2pct_side_cost0\.009 odd .*score=(\d)/5", T["3078"]).group(1)
slip02_even = re.search(r"HALF SLIP_0\.2pct_side_cost0\.009 even .*score=(\d)/5", T["3078"]).group(1)
slip02_gate = re.search(r"GATE SLIP_0\.2pct_side_cost0\.009 .*both_halves_five=(\w+).*formal_pass=(\d)", T["3078"]).groups()
exact_var = grab("3076", r"VARIANT_EXACT med=([\d.]+)"); exact_base = grab("3076", r"EXACT_BASELINE_REPLICA med=([\d.]+)")
exact_diff = grab("3076", r"VARIANT_EXACT .*vs_exact_baseline_diff=([+-][\d.]+)")
assert "纸面0/30" in T["3090r"], "paper 0/30 not in 3090 report"

print(f"LEDGER1 marginal_median variant={var_med:.4f} baseline={base_med:.4f} diff={med_diff:+.4f} ratio_of_medians={ratio_of_med:.4f}")
print(f"LEDGER2 mean variant={var_mean:.4f} baseline={base_mean:.4f} diff={mean_diff:+.4f} top3_sum={top3:+.4f} net_sum={net:+.4f} top3_share={top3/net:.4f}")
print(f"LEDGER3 paired_median={pair_med:+.4f} median_ratio={med_ratio_pair:.4f} HL={hl:+.4f} wins={wins}/30 sign_p={sign_p:.4f} wilcoxon_p={wilc_p:.4f} paired_t_p={t_p:.4f}")
print(f"LEDGER4 deterministic_lexicographic term={det:.4f} percentile_vs_random30={det_pct:.1f} dd={det_dd:.4f} weekly_t={det_wk_t:.4f} det_minus_random_med={det-var_med:+.4f}")
print(f"HEADER variant_med/p10/p90={var_med:.4f}/{var_p10:.4f}/{var_p90:.4f} dd_med variant={var_dd:.4f} baseline={base_dd:.4f}")
print(f"HEADER seg2021-23 base/var/paired_med/paired_mean/wins/sign_p={seg1} seg2024-26={seg2}")
for y in years: print(f"HEADER year {y[0]} baseline_med={y[1]} variant_med={y[2]} paired_med={y[3]} paired_mean={y[4]} wins={y[5]}/30")
print(f"HEADER weekly_t={wk_t:.4f} p~{wk_p:.4f} ew_elig={ew:.4f} random_skip_med={rnd:.4f} roll2023-26={roll:.4f} (非真OOS)")
print(f"RESERVE burst2024={burst24}/42 log_gain_all={log_all:+.4f} log_gain_ex2024cluster={log_ex24:+.4f} remaining_share={log_ex24/log_all:.4f}")
print(f"RESERVE slip0.2pct_side odd_score={slip02_odd}/5 even_score={slip02_even}/5 both_halves_five={slip02_gate[0]} formal_pass={slip02_gate[1]}")
print(f"RESERVE exact_adjusted variant_med={exact_var:.4f} baseline_med={exact_base:.4f} diff={exact_diff:+.4f} (精确复权口径, 不可与粗复权四口径混引)")
print("RESERVE paper=0/30 (3090_topic/report.md) formal_mainline=0")
print("TRIALS configs=0 (只归档既有数字, 不调参不扫阈值)")
print("formal_pass=0")
