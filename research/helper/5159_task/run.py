#!/usr/bin/env python3
"""5159 B80实际功效k敏感曲线审计（续5154）。

只审计、不重跑MC。逐字复用5154 ROWS六差/公式/假设：
真diff=k*plug-in diff；sd(d)冻结于B=1000 plug-in估计（SE1000不变，
SE(B)=SE1000*sqrt(1000/B)）；diff_hat(B)~Normal(k*diff, SE(B)^2)正态近似。
本项扩k=0.7,0.8,...,1.3（步长0.1）：
 (a) 六差所需B_excl严格整数(floor(raw)+1)与B80 ceil整数；
 (b) 按k=1设计B80_raw/B_excl_raw时真k下实际功效曲线（六差解析同值）；
 (c) 功效跌破50%/80%的k临界（解析）；
 (d) 所需B相对k=1倍数=1/k^2核对。
未校正多重检验。formal_pass=0。
"""
import math

B0 = 1000
Z95 = 1.96
Z80 = 0.841621  # 沿5154/5149 z_0.80
KS = (0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3)
# pool, 对照, diff_pp, se_pp(5144打印4位), hi_only, other_only, B_req_5144round, B_se0.50_5144round
# ——逐字复用5154 ROWS
ROWS = [
    ("A_main_nonST", "vs_drop2022", 2.60, 1.5798, 138, 112, 1418, 9983),
    ("A_main_nonST", "vs_drop2024", 2.80, 1.5410, 133, 105, 1164, 9498),
    ("B_A+price>=3", "vs_drop2022", 4.20, 1.5181, 137, 95, 502, 9219),
    ("B_A+price>=3", "vs_drop2024", 7.20, 1.5590, 160, 88, 180, 9722),
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2022", 2.80, 1.5603, 136, 108, 1193, 9738),
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2024", 7.30, 1.5424, 158, 85, 172, 9516),
]
# 5154对账值：含0三差 k=0.8/1.0/1.2 的 (B_excl严格, B80 ceil)
EXPECT_5154 = {
    ("A_main_nonST", "vs_drop2022"): {0.8: (2217, 4528), 1.0: (1419, 2898), 1.2: (985, 2013)},
    ("A_main_nonST", "vs_drop2024"): {0.8: (1819, 3715), 1.0: (1164, 2378), 1.2: (809, 1651)},
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2022"): {0.8: (1864, 3809), 1.0: (1193, 2438), 1.2: (829, 1693)},
    ("B_A+price>=3", "vs_drop2022"): {0.8: (785, 1603), 1.0: (502, 1026), 1.2: (349, 713)},
    ("B_A+price>=3", "vs_drop2024"): {0.8: (282, 576), 1.0: (181, 369), 1.2: (126, 256)},
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2024"): {0.8: (268, 548), 1.0: (172, 351), 1.2: (120, 244)},
}
# 5154 fixedB功效（%）：k=0.8/1.0/1.2 @B_excl(k=1) / @B80(k=1)
EXPECT_FIXEDB_5154 = {0.8: (34.75, 61.08), 1.0: (50.00, 80.00), 1.2: (65.25, 91.95)}


def se_from_counts(hi_only, other_only):
    net, disc = hi_only - other_only, hi_only + other_only
    var_d = (disc / B0 - (net / B0) ** 2) * B0 / (B0 - 1)
    return 100.0 * math.sqrt(var_d / B0)


def se_at(se0, B):
    return se0 * math.sqrt(B0 / B)


def b_excl_raw(diff_true, se0):
    return B0 * (Z95 * se0 / diff_true) ** 2


def b_power_raw(diff_true, se0, zq=Z80):
    return B0 * ((Z95 + zq) * se0 / diff_true) ** 2


def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def power_at(diff_true, se0, B):
    return phi(diff_true / se_at(se0, B) - Z95)


def main():
    print("formula_5159: 真diff=k*diff_plugin, k=0.7/0.8/0.9/1.0/1.1/1.2/1.3; sd(d)冻结plug-in"
          "(SE1000不变), SE(B)=SE1000*sqrt(1000/B), 正态近似 [假设标注, 未重跑MC]")
    print("formula_5159: B_excl_raw(k)=1000*(1.96*SE1000/(k*diff))^2=B_excl_raw(1)/k^2, 严格整数=floor(raw)+1; "
          "B80_raw(k)=1000*((1.96+0.841621)*SE1000/(k*diff))^2=B80_raw(1)/k^2, 整数=ceil(raw)")
    f80 = ((Z95 + Z80) / Z95) ** 2
    print(f"formula_5159: B80/B_excl同k比=x{f80:.4f}; 相对k=1倍数1/k^2: " +
          ", ".join(f"k={k:.1f} x{1/k**2:.4f}" for k in KS))
    assert round(f80, 4) == 2.0432

    data = []
    for pool, vs, diff, se_print, hi, other, breq5144, bse5144 in ROWS:
        se = se_from_counts(hi, other)
        assert abs((hi - other) / 10 - diff) < 1e-9
        assert round(se, 4) == se_print, (pool, vs, se)
        raw1 = b_excl_raw(diff, se)
        assert round(raw1) == breq5144 and round(B0 * (se / 0.50) ** 2) == bse5144
        incl0 = diff - Z95 * se <= 0
        data.append(dict(pool=pool, vs=vs, diff=diff, se=se, incl0=incl0))
        print(f"base_5159 pool={pool} {vs}: diff={diff:+.2f}pp se1000={se:.6f}pp includes0={incl0} "
              f"B_excl_raw(k=1)={raw1:.4f} strict={math.floor(raw1)+1} "
              f"B80_raw(k=1)={b_power_raw(diff, se):.4f} ceil={math.ceil(b_power_raw(diff, se))}")

    # 对账5154：六差k=0.8/1.0/1.2严格/ceil + fixedB功效61.08/80/91.95等
    for d in data:
        for k, (strict_e, ceil_e) in EXPECT_5154[(d["pool"], d["vs"])].items():
            dt = k * d["diff"]
            assert math.floor(b_excl_raw(dt, d["se"])) + 1 == strict_e, (d, k)
            assert math.ceil(b_power_raw(dt, d["se"])) == ceil_e, (d, k)
    for k, (pe, pp) in EXPECT_FIXEDB_5154.items():
        assert round(phi((k - 1) * Z95) * 100, 2) == pe
        assert round(phi(k * (Z95 + Z80) - Z95) * 100, 2) == pp
    print("reconcile_5154 OK 六差k=0.8/1.0/1.2 B_excl严格/B80ceil全复现(见EXPECT_5154); "
          "fixedB功效@B_excl(k=1)=34.75/50.00/65.25%, @B80(k=1)=61.08/80.00/91.95%")

    # (a)+(d) 六差 x k 所需B与1/k^2核对
    for label, subset in (("含0三差", [d for d in data if d["incl0"]]),
                          ("B/C池其余三差对照", [d for d in data if not d["incl0"]])):
        print(f"scale_5159 [{label}]")
        for d in subset:
            raw_e1, raw_p1 = b_excl_raw(d["diff"], d["se"]), b_power_raw(d["diff"], d["se"])
            for k in KS:
                dt = k * d["diff"]
                raw_e, raw_p = b_excl_raw(dt, d["se"]), b_power_raw(dt, d["se"])
                assert abs(raw_e / raw_e1 - 1 / k**2) < 1e-12
                assert abs(raw_p / raw_p1 - 1 / k**2) < 1e-12
                assert abs(raw_p / raw_e - f80) < 1e-12
                b_strict, b_ceil = math.floor(raw_e) + 1, math.ceil(raw_p)
                lo_s = dt - Z95 * se_at(d["se"], b_strict)
                lo_s1 = dt - Z95 * se_at(d["se"], b_strict - 1)
                assert lo_s > 0 >= lo_s1
                pw_c, pw_c1 = power_at(dt, d["se"], b_ceil), power_at(dt, d["se"], b_ceil - 1)
                assert pw_c >= 0.80 > pw_c1
                print(f"scale_5159 pool={d['pool']} {d['vs']} k={k:.1f} diff_true={dt:+.2f}pp "
                      f"mult_vs_k1=x{1/k**2:.4f}: B_excl_raw={raw_e:.4f} strict={b_strict} | "
                      f"B80_raw={raw_p:.4f} ceil={b_ceil} power@ceil={pw_c*100:.4f}%")

    # (b) 按k=1设计B（raw口径，沿5154）时实际功效曲线；六差解析同值，逐差断言
    print("fixedB_5159 按k=1设计B_excl_raw/B80_raw(raw口径), 真k下实际功效(六差同值, 解析): "
          "power@B_excl(k=1)=Phi((k-1)*1.96), power@B80(k=1)=Phi(k*2.801621-1.96)")
    for k in KS:
        pe, pp = phi((k - 1) * Z95), phi(k * (Z95 + Z80) - Z95)
        for d in data:
            assert abs(power_at(k * d["diff"], d["se"], b_excl_raw(d["diff"], d["se"])) - pe) < 1e-9
            assert abs(power_at(k * d["diff"], d["se"], b_power_raw(d["diff"], d["se"])) - pp) < 1e-9
        print(f"fixedB_5159 k={k:.1f}: power@B_excl(k=1)={pe*100:.2f}% power@B80(k=1)={pp*100:.2f}% "
              f"miss@B80={(1-pp)*100:.2f}%")
    # 整数设计版贴边核对（含0三差）：ceil/strict比raw略大，功效略高于raw曲线
    print("fixedBint_5159 含0三差按k=1整数设计(strict/ceil)时实际功效范围(真k):")
    incl = [d for d in data if d["incl0"]]
    for k in KS:
        pes = [power_at(k * d["diff"], d["se"], math.floor(b_excl_raw(d["diff"], d["se"])) + 1) for d in incl]
        pps = [power_at(k * d["diff"], d["se"], math.ceil(b_power_raw(d["diff"], d["se"]))) for d in incl]
        print(f"fixedBint_5159 k={k:.1f}: power@strict(k=1)={min(pes)*100:.2f}-{max(pes)*100:.2f}% "
              f"power@ceilB80(k=1)={min(pps)*100:.2f}-{max(pps)*100:.2f}%")

    # (c) 临界k解析：Phi(x)=0.50<=>x=0; Phi(x)=0.80<=>x=z80=0.841621
    k_b80_50 = Z95 / (Z95 + Z80)          # k*2.801621-1.96=0
    k_b80_80 = (Z95 + Z80) / (Z95 + Z80)  # =1
    k_excl_50 = 1.0                        # (k-1)*1.96=0
    k_excl_80 = 1 + Z80 / Z95              # (k-1)*1.96=0.841621
    assert abs(phi(k_b80_50 * (Z95 + Z80) - Z95) - 0.5) < 1e-12
    assert abs(phi((k_excl_80 - 1) * Z95) - phi(Z80)) < 1e-12
    print(f"crit_5159 @B80(k=1)设计: 功效=80% <=> k={k_b80_80:.4f}(k<1即跌破80%); "
          f"功效=50% <=> k=1.96/2.801621={k_b80_50:.4f}(k<{k_b80_50:.4f}跌破50%, k=0.7时功效见fixedB)")
    print(f"crit_5159 @B_excl(k=1)设计: 功效=50% <=> k={k_excl_50:.4f}(k<1跌破50%); "
          f"功效=80% <=> k=1+0.841621/1.96={k_excl_80:.4f}(超出本曲线k<=1.3, 曲线内恒<80%)")
    print(f"crit_5159 所需B倍数端点: k=0.7 x{1/0.49:.4f}, k=1.3 x{1/1.69:.4f}, "
          f"k=0.7/k=1.3所需B比=x{(1.3/0.7)**2:.4f}")

    print("note_5159: plug-in假设(sd冻结/正态近似/真diff=k*plug-in情景), 未重跑大B验证(未核实); "
          "加大B只消模拟噪声, 不产生经济显著性; 未校正多重检验")
    print("formal_pass=0 DONE")


if __name__ == "__main__":
    main()
