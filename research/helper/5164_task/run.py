#!/usr/bin/env python3
"""5164 B_excl与B80功效临界k对照审计（续5159）。

只审计、不重跑MC。逐字复用5159前段ROWS六差/公式/假设/断言：
真diff=k*plug-in diff；sd(d)冻结于B=1000 plug-in估计（SE1000不变，
SE(B)=SE1000*sqrt(1000/B)）；diff_hat(B)~Normal(k*diff, SE(B)^2)正态近似。
两设计均按k=1定B(raw口径,整数版并列): D_excl:B=B_excl_raw(1)(严格整数
5149口径含0三差1419/1164/1193); D80:B=B80_raw(1)=2.0432*B_excl_raw(1)。
新增: (a)两设计实际功效曲线对照P_excl(k)=Phi((k-1)*1.96) vs
P80(k)=Phi(k*2.801621-1.96),k=0.7-1.3,差gap与交点; (b)临界k构成:
功效达50%/80%、所需B相等B80(k)=B_excl(1)/B_excl(k)=B80(1)等(定义见
cross_5164打印); (c)含0三差整数设计临界k并列。纯解析。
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
    print("formula_5164: 真diff=k*diff_plugin, k=0.7/0.8/0.9/1.0/1.1/1.2/1.3; sd(d)冻结plug-in"
          "(SE1000不变), SE(B)=SE1000*sqrt(1000/B), 正态近似 [假设标注, 未重跑MC]")
    print("formula_5164: B_excl_raw(k)=1000*(1.96*SE1000/(k*diff))^2=B_excl_raw(1)/k^2, 严格整数=floor(raw)+1; "
          "B80_raw(k)=1000*((1.96+0.841621)*SE1000/(k*diff))^2=B80_raw(1)/k^2, 整数=ceil(raw)")
    f80 = ((Z95 + Z80) / Z95) ** 2
    print(f"formula_5164: B80/B_excl同k比=x{f80:.4f}; 相对k=1倍数1/k^2: " +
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
        print(f"base_5164 pool={pool} {vs}: diff={diff:+.2f}pp se1000={se:.6f}pp includes0={incl0} "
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
        print(f"scale_5164 [{label}]")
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
                print(f"scale_5164 pool={d['pool']} {d['vs']} k={k:.1f} diff_true={dt:+.2f}pp "
                      f"mult_vs_k1=x{1/k**2:.4f}: B_excl_raw={raw_e:.4f} strict={b_strict} | "
                      f"B80_raw={raw_p:.4f} ceil={b_ceil} power@ceil={pw_c*100:.4f}%")

    # (b) 按k=1设计B（raw口径，沿5154）时实际功效曲线；六差解析同值，逐差断言
    print("fixedB_5164 按k=1设计B_excl_raw/B80_raw(raw口径), 真k下实际功效(六差同值, 解析): "
          "power@B_excl(k=1)=Phi((k-1)*1.96), power@B80(k=1)=Phi(k*2.801621-1.96)")
    for k in KS:
        pe, pp = phi((k - 1) * Z95), phi(k * (Z95 + Z80) - Z95)
        for d in data:
            assert abs(power_at(k * d["diff"], d["se"], b_excl_raw(d["diff"], d["se"])) - pe) < 1e-9
            assert abs(power_at(k * d["diff"], d["se"], b_power_raw(d["diff"], d["se"])) - pp) < 1e-9
        print(f"fixedB_5164 k={k:.1f}: power@B_excl(k=1)={pe*100:.2f}% power@B80(k=1)={pp*100:.2f}% "
              f"miss@B80={(1-pp)*100:.2f}%")
    # 整数设计版贴边核对（含0三差）：ceil/strict比raw略大，功效略高于raw曲线
    print("fixedBint_5164 含0三差按k=1整数设计(strict/ceil)时实际功效范围(真k):")
    incl = [d for d in data if d["incl0"]]
    for k in KS:
        pes = [power_at(k * d["diff"], d["se"], math.floor(b_excl_raw(d["diff"], d["se"])) + 1) for d in incl]
        pps = [power_at(k * d["diff"], d["se"], math.ceil(b_power_raw(d["diff"], d["se"]))) for d in incl]
        print(f"fixedBint_5164 k={k:.1f}: power@strict(k=1)={min(pes)*100:.2f}-{max(pes)*100:.2f}% "
              f"power@ceilB80(k=1)={min(pps)*100:.2f}-{max(pps)*100:.2f}%")

    # (c) 临界k解析：Phi(x)=0.50<=>x=0; Phi(x)=0.80<=>x=z80=0.841621
    k_b80_50 = Z95 / (Z95 + Z80)          # k*2.801621-1.96=0
    k_b80_80 = (Z95 + Z80) / (Z95 + Z80)  # =1
    k_excl_50 = 1.0                        # (k-1)*1.96=0
    k_excl_80 = 1 + Z80 / Z95              # (k-1)*1.96=0.841621
    assert abs(phi(k_b80_50 * (Z95 + Z80) - Z95) - 0.5) < 1e-12
    assert abs(phi((k_excl_80 - 1) * Z95) - phi(Z80)) < 1e-12
    print(f"crit_5164 @B80(k=1)设计: 功效=80% <=> k={k_b80_80:.4f}(k<1即跌破80%); "
          f"功效=50% <=> k=1.96/2.801621={k_b80_50:.4f}(k<{k_b80_50:.4f}跌破50%, k=0.7时功效见fixedB)")
    print(f"crit_5164 @B_excl(k=1)设计: 功效=50% <=> k={k_excl_50:.4f}(k<1跌破50%); "
          f"功效=80% <=> k=1+0.841621/1.96={k_excl_80:.4f}(超出本曲线k<=1.3, 曲线内恒<80%)")
    print(f"crit_5164 所需B倍数端点: k=0.7 x{1/0.49:.4f}, k=1.3 x{1/1.69:.4f}, "
          f"k=0.7/k=1.3所需B比=x{(1.3/0.7)**2:.4f}")


    # ---- 5164新增: 两设计功效曲线交点与临界k构成 ----
    # 定义: D_excl设计B=B_excl_raw(1), D80设计B=B80_raw(1)=f80*B_excl_raw(1), 均按k=1定B;
    # 真k下 P_excl(k)=Phi((k-1)*Z95), P80(k)=Phi(k*(Z95+Z80)-Z95), 六差解析同值(上已逐差断言)。
    print("cross_5164 定义: D_excl B=B_excl_raw(1)[整数strict,含0三差1419/1164/1193=5149口径], "
          "D80 B=B80_raw(1)=x2.0432*B_excl_raw(1)[整数ceil]; 真diff=k*plug-in, k=0.7-1.3")
    # 对账5159 fixedB全曲线
    EXPECT_5164_FIXEDB = {0.7:(27.83,50.05),0.8:(34.75,61.08),0.9:(42.23,71.28),1.0:(50.00,80.00),
                          1.1:(57.77,86.90),1.2:(65.25,91.95),1.3:(72.17,95.37)}
    for k,(pe_e,pp_e) in EXPECT_5164_FIXEDB.items():
        assert round(phi((k-1)*Z95)*100,2)==pe_e and round(phi(k*(Z95+Z80)-Z95)*100,2)==pp_e
    assert [math.floor(b_excl_raw(d["diff"],d["se"]))+1 for d in incl]==[1419,1164,1193]
    print("reconcile_5159 OK k=0.7-1.3两设计功效全曲线复现(50.05%/71.28%@B80真k=0.7/0.9等); "
          "含0三差B_excl strict=1419/1164/1193, B80 ceil=2898/2378/2438")
    for k in KS:
        pe, pp = phi((k-1)*Z95), phi(k*(Z95+Z80)-Z95)
        print(f"cross_5164 k={k:.1f}: P_excl={pe*100:.2f}% P80={pp*100:.2f}% gap(P80-P_excl)={(pp-pe)*100:.2f}pp "
              f"miss_excl={(1-pe)*100:.2f}% miss80={(1-pp)*100:.2f}%")
    # 交点: P_excl=P80 <=> (k-1)*Z95=k*(Z95+Z80)-Z95 <=> -k*Z80=0 <=> k=0; k>0恒P80>P_excl
    for k in [i/100 for i in range(1,301)]:
        assert phi(k*(Z95+Z80)-Z95) > phi((k-1)*Z95)
    assert abs(phi(-Z95)-phi(-Z95))<1e-15  # k=0两式同为Phi(-1.96)
    print(f"cross_5164 交点: P_excl(k)=P80(k) <=> k=0(两式同为Phi(-1.96)={phi(-Z95)*100:.2f}%), "
          f"k>0无交点, D80曲线恒在D_excl上方(数值核k=0.01-3.00步0.01)")
    # gap最大值: gap'(k)=(Z95+Z80)*pdf(k*(Z95+Z80)-Z95)-Z95*pdf((k-1)*Z95)=0, 二分
    def pdf(x): return math.exp(-x*x/2)/math.sqrt(2*math.pi)
    def gapd(k): return (Z95+Z80)*pdf(k*(Z95+Z80)-Z95)-Z95*pdf((k-1)*Z95)
    lo,hi=0.0,2.0
    assert gapd(lo)>0>gapd(hi)
    for _ in range(200):
        mid=(lo+hi)/2
        if gapd(mid)>0: lo=mid
        else: hi=mid
    k_gap=(lo+hi)/2
    gap_max=phi(k_gap*(Z95+Z80)-Z95)-phi((k_gap-1)*Z95)
    print(f"cross_5164 gap最大: k*={k_gap:.4f}时gap={gap_max*100:.2f}pp "
          f"(P_excl={phi((k_gap-1)*Z95)*100:.2f}% P80={phi(k_gap*(Z95+Z80)-Z95)*100:.2f}%); "
          f"k=0.7/1.0/1.3 gap={(phi(0.7*(Z95+Z80)-Z95)-phi(-0.3*Z95))*100:.2f}/"
          f"{(phi(Z80)-0.5)*100:.2f}/{(phi(1.3*(Z95+Z80)-Z95)-phi(0.3*Z95))*100:.2f}pp")
    # 临界k构成(解析恒等式): 注意两组临界重合
    k1 = 1+Z80/Z95            # P_excl=80%; 亦 B80(k)=B_excl(1): f80/k^2=1
    k2 = Z95/(Z95+Z80)        # P80=50%;   亦 B_excl(k)=B80(1): 1/k^2=f80
    assert abs(k1-math.sqrt(f80))<1e-12 and abs(k2-1/math.sqrt(f80))<1e-12
    assert abs(k1*k2-1)<1e-12
    for d in data:
        assert abs(b_power_raw(k1*d["diff"],d["se"])/b_excl_raw(d["diff"],d["se"])-1)<1e-9
        assert abs(b_excl_raw(k2*d["diff"],d["se"])/b_power_raw(d["diff"],d["se"])-1)<1e-9
        assert abs(b_power_raw(d["diff"],d["se"])/b_excl_raw(d["diff"],d["se"])-f80)<1e-12
    print(f"critk_5164 P_excl达80% <=> k=1+0.841621/1.96={k1:.4f}; P80达80% <=> k=1.0000; "
          f"P_excl达50% <=> k=1.0000; P80达50% <=> k=1.96/2.801621={k2:.4f}")
    print(f"critk_5164 所需B相等: B80(k)=B_excl(1) <=> k=sqrt(2.0432)={k1:.4f}(与P_excl=80%同一k); "
          f"B_excl(k)=B80(1) <=> k=1/sqrt(2.0432)={k2:.4f}(与P80=50%同一k); "
          f"B80(k)=B_excl(k)无解(同k比恒x{f80:.4f}); B_excl(k)=B_excl(1)或B80(k)=B80(1) <=> k=1.0000; "
          f"两临界互为倒数 k1*k2={k1*k2:.4f}")
    print(f"critk_5164 读法: k<{k2:.4f}两设计功效均<50%; {k2:.4f}<k<1 D80在50-80%/D_excl<50%; "
          f"1<k<{k1:.4f} D80>80%/D_excl在50-80%; k>{k1:.4f}两设计均>80%(曲线k<=1.3内D_excl恒<80%)")
    # 含0三差并列: 整数设计B/增量/整数临界k(解 power(k;B_int)=q: k=(Z95+zq)*SE(B_int)/diff)
    for d in incl:
        be_raw, bp_raw = b_excl_raw(d["diff"],d["se"]), b_power_raw(d["diff"],d["se"])
        be_int, bp_int = math.floor(be_raw)+1, math.ceil(bp_raw)
        def kcrit(B,zq,d=d): return (Z95+zq)*se_at(d["se"],B)/d["diff"]
        print(f"three_5164 pool={d['pool']} {d['vs']}: B_excl raw={be_raw:.4f} strict={be_int} | "
              f"B80 raw={bp_raw:.4f} ceil={bp_int} | D80多跑{ bp_int-be_int}次(x{bp_int/be_int:.4f}整数比) | "
              f"整数临界k: P_excl=80% k={kcrit(be_int,Z80):.4f}, P80=80% k={kcrit(bp_int,Z80):.4f}, "
              f"P_excl=50% k={kcrit(be_int,0.0):.4f}, P80=50% k={kcrit(bp_int,0.0):.4f}")
        print(f"three_5164 pool={d['pool']} {d['vs']}: 临界k处所需B(raw): k={k1:.4f}时B80(k)={b_power_raw(k1*d['diff'],d['se']):.4f}"
              f"(=B_excl(1)raw) B_excl(k)={b_excl_raw(k1*d['diff'],d['se']):.4f}; "
              f"k={k2:.4f}时B_excl(k)={b_excl_raw(k2*d['diff'],d['se']):.4f}(=B80(1)raw) "
              f"B80(k)={b_power_raw(k2*d['diff'],d['se']):.4f}")

    print("note_5164: plug-in假设(sd冻结/正态近似/真diff=k*plug-in情景), 未重跑大B验证(未核实); "
          "加大B只消模拟噪声, 不产生经济显著性; 未校正多重检验")
    print("formal_pass=0 DONE")


if __name__ == "__main__":
    main()
