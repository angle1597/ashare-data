#!/usr/bin/env python3
"""5154 80%功效B三差plug-in敏感审计（续5149）。

只审计、不重跑MC。输入逐字复用5149 ROWS（源自5144 output.txt六差
diff/配对SE打印值/不一致计数，B0=1000）。
新增量：真diff = k * plug-in diff，k in {0.8, 1.0, 1.2} 时，
  (a) 排除0所需B（中位跨越/确定性plug-in口径：点估计=真diff时CI下界严格>0）；
  (b) 80%功效所需B（正态近似：P(diff_hat(B)-1.96*SE(B)>0)=0.80）。
假设（标注）：sd(d)冻结于B=1000 plug-in估计（SE1000不变，SE(B)=SE1000*sqrt(1000/B)），
diff_hat(B) ~ Normal(k*diff, SE(B)^2)；真diff缩放不联动改sd(d)。
故两者均按 B(k)=B(1)/k^2 缩放（B∝1/diff^2）。未校正多重检验。formal_pass=0。
整数口径：排除0须 CI下界严格>0 <=> B>B_raw，取 floor(B_raw)+1；
80%功效须 B>=B80_raw（等号即恰80%），取 ceil(B80_raw)。
"""
import math

B0 = 1000
Z95 = 1.96
Z80 = 0.841621  # 沿5149 power_5149 的 z_0.80
KS = (0.8, 1.0, 1.2)
# pool, 对照, diff_pp, se_pp(5144打印4位), hi_only, other_only, B_req_5144round, B_se0.50_5144round
ROWS = [
    ("A_main_nonST", "vs_drop2022", 2.60, 1.5798, 138, 112, 1418, 9983),
    ("A_main_nonST", "vs_drop2024", 2.80, 1.5410, 133, 105, 1164, 9498),
    ("B_A+price>=3", "vs_drop2022", 4.20, 1.5181, 137, 95, 502, 9219),
    ("B_A+price>=3", "vs_drop2024", 7.20, 1.5590, 160, 88, 180, 9722),
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2022", 2.80, 1.5603, 136, 108, 1193, 9738),
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2024", 7.30, 1.5424, 158, 85, 172, 9516),
]
# 5149报告对账值：含0三差 (B_req_raw, round, strict, B80_raw, B90_raw)
EXPECT_5149 = {
    ("A_main_nonST", "vs_drop2022"): (1418.2867, 1418, 1419, 2897.82, 3879.34),
    ("A_main_nonST", "vs_drop2024"): (1163.5219, 1164, 1164, 2377.28, 3182.50),
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2022"): (1192.9514, 1193, 1193, 2437.41, 3263.00),
}
Z90 = 1.281552


def se_from_counts(hi_only, other_only):
    net, disc = hi_only - other_only, hi_only + other_only
    var_d = (disc / B0 - (net / B0) ** 2) * B0 / (B0 - 1)
    return 100.0 * math.sqrt(var_d / B0)


def se_at(se0, B):
    return se0 * math.sqrt(B0 / B)


def b_excl_raw(diff_true, se0):
    """点估计=diff_true时 CI下界>0 <=> B > B0*(1.96*se0/diff_true)^2。"""
    return B0 * (Z95 * se0 / diff_true) ** 2


def b_power_raw(diff_true, se0, zq=Z80):
    """P(diff_hat-1.96*SE(B)>0)=Phi(diff_true/SE(B)-1.96)=q
    <=> diff_true/SE(B)=1.96+z_q <=> B=B0*((1.96+z_q)*se0/diff_true)^2。"""
    return B0 * ((Z95 + zq) * se0 / diff_true) ** 2


def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def power_at(diff_true, se0, B):
    return phi(diff_true / se_at(se0, B) - Z95)


def main():
    print("formula_5154: 真diff=k*diff_plugin, k=0.8/1.0/1.2; sd(d)冻结plug-in(SE1000不变), "
          "SE(B)=SE1000*sqrt(1000/B) [假设标注, 未重跑MC]")
    print("formula_5154: 排除0(中位跨越) B_excl_raw(k)=1000*(1.96*SE1000/(k*diff))^2=B_excl_raw(1)/k^2, "
          "严格整数=floor(raw)+1(CI下界严格>0); 80%功效 B80_raw(k)=1000*((1.96+0.841621)*SE1000/(k*diff))^2"
          "=B80_raw(1)/k^2, 整数=ceil(raw)(等号恰80%)")
    f80 = ((Z95 + Z80) / Z95) ** 2
    print(f"formula_5154: 缩放因子 1/k^2: k=0.8 x{1/0.8**2:.4f}, k=1.0 x1.0000, k=1.2 x{1/1.2**2:.4f}; "
          f"80%功效/B_excl 同k比=((1.96+0.841621)/1.96)^2=x{f80:.4f} (5149: x2.0432); "
          f"相对k=1的B_excl: 80%功效 k=0.8 x{f80/0.64:.4f}, k=1.0 x{f80:.4f}, k=1.2 x{f80/1.44:.4f}")
    assert round(f80, 4) == 2.0432
    assert abs(1 / 0.8**2 - 1.5625) < 1e-12 and abs(1 / 1.2**2 - 0.6944444444) < 1e-9

    data = []
    for pool, vs, diff, se_print, hi, other, breq5144, bse5144 in ROWS:
        se = se_from_counts(hi, other)
        assert abs((hi - other) / 10 - diff) < 1e-9
        assert round(se, 4) == se_print, (pool, vs, se)
        raw1 = b_excl_raw(diff, se)
        assert round(raw1) == breq5144 and round(B0 * (se / 0.50) ** 2) == bse5144
        incl0 = diff - Z95 * se <= 0
        data.append(dict(pool=pool, vs=vs, diff=diff, se=se, incl0=incl0))
        print(f"base_5154 pool={pool} {vs}: diff={diff:+.2f}pp se1000={se:.6f}pp z1000={diff/se:+.4f} "
              f"ci95_lo1000={diff-Z95*se:+.4f}pp includes0={incl0} B_excl_raw(k=1)={raw1:.4f} "
              f"round={round(raw1)} strict={math.floor(raw1)+1} B80_raw(k=1)={b_power_raw(diff, se):.2f}")

    incl = [d for d in data if d["incl0"]]
    assert [(d["pool"], d["vs"]) for d in incl] == list(EXPECT_5149.keys())
    for d in incl:  # 对账5149关键数字
        raw_e, rnd_e, strict_e, b80_e, b90_e = EXPECT_5149[(d["pool"], d["vs"])]
        raw1 = b_excl_raw(d["diff"], d["se"])
        assert abs(raw1 - raw_e) < 5e-5 and round(raw1) == rnd_e and math.floor(raw1) + 1 == strict_e
        assert abs(b_power_raw(d["diff"], d["se"]) - b80_e) < 0.005 + 1e-9, (d, b_power_raw(d["diff"], d["se"]))
        assert abs(b_power_raw(d["diff"], d["se"], Z90) - b90_e) < 0.005 + 1e-9
    print("reconcile_5149 OK 含0三差 B_excl_raw=1418.2867/1163.5219/1192.9514 round=1418/1164/1193 "
          "strict=1419/1164/1193; B80_raw(k=1)=2897.82/2377.28/2437.41 (x2.0432); "
          "B90_raw=3879.34/3182.50/3263.00; 六差SE闭式复现打印值(4位)")

    for label, subset in (("含0三差", incl), ("B/C池其余三差对照", [d for d in data if not d["incl0"]])):
        print(f"scale_5154 [{label}] 真diff=k*plug-in: 排除0 B_raw/严格整数(CI下界@严格/@严格-1) | "
              f"80%功效 B_raw/ceil整数(功效@ceil/@ceil-1)")
        for d in subset:
            for k in KS:
                dt = k * d["diff"]
                raw_e, raw_p = b_excl_raw(dt, d["se"]), b_power_raw(dt, d["se"])
                # 缩放恒等式断言
                assert abs(raw_e - b_excl_raw(d["diff"], d["se"]) / k**2) < 1e-9
                assert abs(raw_p - b_power_raw(d["diff"], d["se"]) / k**2) < 1e-9
                assert abs(raw_p / raw_e - f80) < 1e-12
                b_strict, b_ceil = math.floor(raw_e) + 1, math.ceil(raw_p)
                lo_s = dt - Z95 * se_at(d["se"], b_strict)
                lo_s1 = dt - Z95 * se_at(d["se"], b_strict - 1)
                assert lo_s > 0 >= lo_s1
                pw_c, pw_c1 = power_at(dt, d["se"], b_ceil), power_at(dt, d["se"], b_ceil - 1)
                assert pw_c >= 0.80 > pw_c1, (d, k, pw_c, pw_c1)
                print(f"scale_5154 pool={d['pool']} {d['vs']} k={k:.1f} diff_true={dt:+.2f}pp: "
                      f"B_excl_raw={raw_e:.4f} strict={b_strict} ci_lo@strict={lo_s:+.6f}pp "
                      f"ci_lo@strict-1={lo_s1:+.6f}pp | B80_raw={raw_p:.4f} ceil={b_ceil} "
                      f"power@ceil={pw_c*100:.4f}% power@ceil-1={pw_c1*100:.4f}% "
                      f"| vs k=1 B_excl: excl x{raw_e/b_excl_raw(d['diff'], d['se']):.4f} "
                      f"B80 x{raw_p/b_excl_raw(d['diff'], d['se']):.4f}")

    print("fixedB_5154 含0三差: 若按k=1设计B(B_excl_raw/B80_raw的raw值), 真k偏离时实际功效(正态近似)")
    for d in incl:
        b_e1, b_p1 = b_excl_raw(d["diff"], d["se"]), b_power_raw(d["diff"], d["se"])
        cells = []
        for k in KS:
            dt = k * d["diff"]
            cells.append(f"k={k:.1f}: power@B_excl(k=1)={power_at(dt, d['se'], b_e1)*100:.2f}% "
                         f"power@B80(k=1)={power_at(dt, d['se'], b_p1)*100:.2f}%")
        # 解析校验: @B_excl(k=1) 功效=Phi((k-1)*1.96); @B80(k=1) 功效=Phi(k*2.801621-1.96)
        for k in KS:
            assert abs(power_at(k * d["diff"], d["se"], b_e1) - phi((k - 1) * Z95)) < 1e-9
            assert abs(power_at(k * d["diff"], d["se"], b_p1) - phi(k * (Z95 + Z80) - Z95)) < 1e-9
        print(f"fixedB_5154 pool={d['pool']} {d['vs']}: " + " | ".join(cells))

    print("note_5154: plug-in假设(sd冻结/正态近似/真diff=k*plug-in情景), 未重跑大B验证(未核实); "
          "加大B只消模拟噪声, 不产生经济显著性; 未校正多重检验")
    print("formal_pass=0 DONE")


if __name__ == "__main__":
    main()
