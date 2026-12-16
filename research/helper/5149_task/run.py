#!/usr/bin/env python3
"""5149 MC含0三差B外推解析核对（续5144）。

只做解析审计，不重跑MC、不改种子/口径。输入为5144 output.txt已打印的
六差 diff/配对SE/2x2不一致计数（B=1000），逐字抄入下方 ROWS。
外推假设（标注）：diff与sd(d)冻结在B=1000的plug-in估计，SE(B)=SE1000*sqrt(1000/B)；
真实加大B时diff_hat与sd都会向真值收敛，故B_req是plug-in量、非保证。未校正多重检验。
"""
import math

B0 = 1000
Z95 = 1.96
# pool, 对照, diff_pp, se_pp(5144打印4位), hi_only, other_only, B_req_5144, B_se0.50_5144, se相对不确定度%(5144 delta法)
ROWS = [
    ("A_main_nonST", "vs_drop2022", 2.60, 1.5798, 138, 112, 1418, 9983, 2.7),
    ("A_main_nonST", "vs_drop2024", 2.80, 1.5410, 133, 105, 1164, 9498, 2.8),
    ("B_A+price>=3", "vs_drop2022", 4.20, 1.5181, 137, 95, 502, 9219, 2.9),
    ("B_A+price>=3", "vs_drop2024", 7.20, 1.5590, 160, 88, 180, 9722, 2.7),
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2022", 2.80, 1.5603, 136, 108, 1193, 9738, 2.8),
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2024", 7.30, 1.5424, 158, 85, 172, 9516, 2.8),
]


def se_from_counts(hi_only, other_only):
    """d_i in {-1,0,1}: mean=net/B0, E[d^2]=discordant/B0, 样本方差ddof=1。"""
    net, disc = hi_only - other_only, hi_only + other_only
    var_d = (disc / B0 - (net / B0) ** 2) * B0 / (B0 - 1)
    return 100.0 * math.sqrt(var_d / B0), var_d


def se_at(se0, B):
    return se0 * math.sqrt(B0 / B)


def b_req_raw(diff, se0):
    """CI下界>0 <=> diff > 1.96*se0*sqrt(B0/B) <=> B > B0*(1.96*se0/diff)^2。"""
    return B0 * (Z95 * se0 / diff) ** 2


def main():
    print("formula_5149: diff_pp=100*mean(d), d_i=ind_hi-ind_other in {-1,0,1}; "
          "SE(B)=100*sd(d)/sqrt(B)=SE1000*sqrt(1000/B) [plug-in假设: diff与sd(d)冻结于B=1000估计, 未重跑]")
    print("formula_5149: 95%CI excl0 <=> diff>1.96*SE(B) <=> B>B_req_raw=1000*(1.96*SE1000/diff)^2"
          "=1000*(1.96/z1000)^2; SE目标s: B=1000*(SE1000/s)^2; 弹性 dlnB_req=2*dlnSE-2*dlndiff")
    print("inputs_5149: 5144 output.txt table_5144/counts_5144/se_uncertainty_5144, B0=1000, "
          "含0三差=A vs_drop2022/A vs_drop2024/C vs_drop2022, B/C池并列其余三差作对照")

    data = []
    for pool, vs, diff, se_print, hi, other, breq5144, bse5144, rel in ROWS:
        se, var_d = se_from_counts(hi, other)
        net, disc = hi - other, hi + other
        assert abs(net / 10 - diff) < 1e-9, (pool, vs, net, diff)  # 每rep 0.10pp
        assert round(se, 4) == se_print, (pool, vs, se, se_print)
        raw = b_req_raw(diff, se)
        b_round, b_strict = round(raw), math.floor(raw) + 1  # 严格>raw的最小整数
        bse_raw = B0 * (se / 0.50) ** 2
        assert b_round == breq5144 and round(bse_raw) == bse5144, (pool, vs, raw, bse_raw)
        z = diff / se
        ci_lo_1000 = diff - Z95 * se
        lo_round = diff - Z95 * se_at(se, b_round)
        lo_strict = diff - Z95 * se_at(se, b_strict)
        lo_strict_m1 = diff - Z95 * se_at(se, b_strict - 1)
        assert lo_strict > 0 >= lo_strict_m1
        data.append(dict(pool=pool, vs=vs, diff=diff, se=se, rel=rel, raw=raw,
                         b_round=b_round, b_strict=b_strict, z=z))
        print(f"table_5149 pool={pool} {vs}: diff={diff:+.2f}pp se1000={se:.6f}pp(打印{se_print:.4f}) "
              f"z1000={z:+.4f} ci95_lo1000={ci_lo_1000:+.4f}pp includes0={ci_lo_1000 <= 0} "
              f"net/disc={net:+d}/{disc} var_d={var_d:.6f}")
        print(f"breq_5149 pool={pool} {vs}: B_req_raw={raw:.4f} round={b_round}(5144={breq5144} OK) "
              f"strict_min_int={b_strict} round_vs_strict_d={b_strict - b_round:+d} "
              f"SE_at_round={se_at(se, b_round):.6f}pp ci_lo_at_round={lo_round:+.6f}pp "
              f"ci_lo_at_strict={lo_strict:+.6f}pp ci_lo_at_strict-1={lo_strict_m1:+.6f}pp "
              f"B_multiple_vs1000={raw / B0:.4f}x")
        print(f"se_target_5149 pool={pool} {vs}: B_se0.50_raw={bse_raw:.4f} round={round(bse_raw)}(5144={bse5144} OK) "
              f"strict_min_int={math.floor(bse_raw) + 1} B_se0.25_raw={B0 * (se / 0.25) ** 2:.4f} "
              f"B_se1.00_raw={B0 * (se / 1.00) ** 2:.4f}")

    print("scaling_5149 (含0三差, plug-in假设): B: SE_pp / z / ci95_lo_pp")
    for d in data:
        if d["diff"] - Z95 * d["se"] > 0:
            continue
        cells = []
        for B in (1000, 1500, 2000, 4000, 10000):
            s = se_at(d["se"], B)
            cells.append(f"B={B}: {s:.4f}/{d['diff'] / s:+.3f}/{d['diff'] - Z95 * s:+.4f}")
        print(f"scaling_5149 pool={d['pool']} {d['vs']}: " + " | ".join(cells) +
              f" | SE比 B4000/B1000={se_at(d['se'], 4000) / d['se']:.4f}(=1/2) "
              f"B10000/B1000={se_at(d['se'], 10000) / d['se']:.4f}(=1/sqrt10)")

    print("sensitivity_5149 (含0三差): B_req_raw对plug-in输入的敏感性, 均为解析情景非重跑")
    for d in data:
        if d["diff"] - Z95 * d["se"] > 0:
            continue
        diff, se, rel = d["diff"], d["se"], d["rel"] / 100
        scen = {f"diff{sgn:+d}x{k}SE": b_req_raw(diff + sgn * k * se, se)
                for k in (0.5, 1.0) for sgn in (-1, 1)}
        print(f"sensitivity_5149 pool={d['pool']} {d['vs']}: base_raw={d['raw']:.2f} "
              + " ".join(f"{k}={v:.2f}" for k, v in scen.items())
              + f" | SE估计相对不确定度~{d['rel']:.1f}%(5144 delta法) -> B_req约x(1+-{rel:.3f})^2 "
                f"[{d['raw'] * (1 - rel) ** 2:.2f},{d['raw'] * (1 + rel) ** 2:.2f}] "
                f"(+-{2 * d['rel']:.1f}%量级) | diff弹性-2: diff真值低10%则B_req x{1 / 0.9 ** 2:.4f}, "
                f"高10%则x{1 / 1.1 ** 2:.4f}")

    print("power_5149 (含0三差, 正态近似+真diff=plug-in diff假设): B_req只是中位跨越点, 非保证")
    for d in data:
        if d["diff"] - Z95 * d["se"] > 0:
            continue
        # P(diff_hat(B) > 1.96*SE(B)) = Phi(diff/SE(B)-1.96); 功效q需 diff/SE(B)=1.96+z_q
        parts = []
        for q, zq in ((0.50, 0.0), (0.80, 0.841621), (0.90, 1.281552)):
            b_q = B0 * ((Z95 + zq) * d["se"] / d["diff"]) ** 2
            parts.append(f"power{int(q * 100)}%_B_raw={b_q:.2f}(x{b_q / d['raw']:.4f} vs B_req)")
        print(f"power_5149 pool={d['pool']} {d['vs']}: " + " ".join(parts))

    print("side_by_side_5149 (pool: vs_drop2022 diff/se/z/B_req_raw/round/strict | vs_drop2024 ...):")
    for pool in ("A_main_nonST", "B_A+price>=3", "C_B+excl_entry_ret>=9.8%"):
        cells = []
        for d in data:
            if d["pool"] == pool:
                cells.append(f"{d['vs']} {d['diff']:+.2f}pp/{d['se']:.4f}pp/z={d['z']:+.3f}/"
                             f"Braw={d['raw']:.2f}/round={d['b_round']}/strict={d['b_strict']}")
        print(f"side_by_side_5149 pool={pool}: " + " | ".join(cells))

    incl = [d for d in data if d["diff"] - Z95 * d["se"] <= 0]
    assert [(d["pool"], d["vs"]) for d in incl] == [
        ("A_main_nonST", "vs_drop2022"), ("A_main_nonST", "vs_drop2024"),
        ("C_B+excl_entry_ret>=9.8%", "vs_drop2022")]
    print(f"reconcile_5144 OK 六差B_req round与B_se0.50 round全复现5144; 含0三差="
          f"A vs2022 raw{incl[0]['raw']:.2f}/round{incl[0]['b_round']}/strict{incl[0]['b_strict']}, "
          f"A vs2024 raw{incl[1]['raw']:.2f}/round{incl[1]['b_round']}/strict{incl[1]['b_strict']}, "
          f"C vs2022 raw{incl[2]['raw']:.2f}/round{incl[2]['b_round']}/strict{incl[2]['b_strict']}; "
          f"SE由不一致计数闭式复现打印值(4位)")
    print("formal_pass=0 DONE")


if __name__ == "__main__":
    main()
