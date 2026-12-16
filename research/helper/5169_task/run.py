#!/usr/bin/env python3
"""5169 gap最大k*邻域构成审计（续5164）。

只审计、纯解析。复用5164口径: P_excl(k)=Phi((k-1)*1.96),
P80(k)=Phi(k*2.801621-1.96), gap=P80-P_excl, k*=1.0013最大30.00pp,
含0三差B_excl strict 1419/1164/1193、B80 ceil 2898/2378/2438。
新增: (a)k*邻域+-0.01/0.05/0.1/0.2 gap值与二阶曲率/泰勒近似误差;
(b)gap>=29/28/25pp的k区间宽; (c)三差整数B设计下功效与gap在k*/k=1处
构成、与raw设计差。plug-in假设(sd冻结/正态近似/真diff=k*plug-in)。
未校正多重检验。formal_pass=0。
"""
import math

B0 = 1000
Z95 = 1.96
Z80 = 0.841621
A = Z95 + Z80  # 2.801621
# 逐字复用5164 ROWS 含0三差: pool, vs, diff_pp, se_print, hi_only, other_only
ROWS3 = [
    ("A_main_nonST", "vs_drop2022", 2.60, 1.5798, 138, 112),
    ("A_main_nonST", "vs_drop2024", 2.80, 1.5410, 133, 105),
    ("C_B+excl_entry_ret>=9.8%", "vs_drop2022", 2.80, 1.5603, 136, 108),
]

def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def pdf(x):
    return math.exp(-x * x / 2.0) / math.sqrt(2.0 * math.pi)

def p_excl(k): return phi((k - 1.0) * Z95)
def p80(k): return phi(k * A - Z95)
def gap(k): return p80(k) - p_excl(k)
def gap_d(k): return A * pdf(k * A - Z95) - Z95 * pdf((k - 1.0) * Z95)
def gap_dd(k):
    u, v = k * A - Z95, (k - 1.0) * Z95
    return -A * A * u * pdf(u) + Z95 * Z95 * v * pdf(v)
def gap_ddd(k):
    # gap''' = -A^3*(1-u^2)pdf(u) + Z95^3*(1-v^2)pdf(v)  [d/dk(-c^2 x pdf)= -c^3(1-x^2)pdf, sign for 2nd term flipped]
    u, v = k * A - Z95, (k - 1.0) * Z95
    return -A**3 * (1.0 - u*u) * pdf(u) + Z95**3 * (1.0 - v*v) * pdf(v)
def gap_dddd(k):
    u, v = k * A - Z95, (k - 1.0) * Z95
    return -A**4 * (u**3 - 3*u) * pdf(u) + Z95**4 * (v**3 - 3*v) * pdf(v)

def se_from_counts(hi, other):
    net, disc = hi - other, hi + other
    var_d = (disc / B0 - (net / B0) ** 2) * B0 / (B0 - 1)
    return 100.0 * math.sqrt(var_d / B0)

def se_at(se0, B): return se0 * math.sqrt(B0 / B)
def b_excl_raw(diff, se0): return B0 * (Z95 * se0 / diff) ** 2
def b_power_raw(diff, se0): return B0 * (A * se0 / diff) ** 2
def power_at(k, diff, se0, B): return phi(k * diff / se_at(se0, B) - Z95)

def main():
    print("formula_5169: P_excl(k)=Phi((k-1)*1.96), P80(k)=Phi(k*2.801621-1.96), gap(k)=P80-P_excl "
          "[raw设计, 沿5164; plug-in假设sd冻结/正态近似/真diff=k*plug-in, 未重跑MC]")
    print("formula_5169: gap'(k)=2.801621*pdf(k*2.801621-1.96)-1.96*pdf((k-1)*1.96); "
          "gap''(k)=-2.801621^2*u*pdf(u)+1.96^2*v*pdf(v), u=k*2.801621-1.96, v=(k-1)*1.96")

    # k* 二分 (沿5164)
    lo, hi = 0.0, 2.0
    assert gap_d(lo) > 0 > gap_d(hi)
    for _ in range(200):
        mid = (lo + hi) / 2
        if gap_d(mid) > 0: lo = mid
        else: hi = mid
    kstar = (lo + hi) / 2
    gmax = gap(kstar)
    # 对账5164关键数
    assert round(kstar, 4) == 1.0013, kstar
    assert round(gmax * 100, 2) == 30.00
    assert round(p_excl(kstar) * 100, 2) == 50.10
    assert round(p80(kstar) * 100, 2) == 80.10
    assert round(gap(1.0) * 100, 2) == 30.00
    assert round(gap(0.7) * 100, 2) == 22.22
    assert round(gap(1.3) * 100, 2) == 23.20
    assert round(p_excl(1.0) * 100, 2) == 50.00 and round(p80(1.0) * 100, 2) == 80.00
    assert abs(gap_d(kstar)) < 1e-12
    print(f"reconcile_5164 OK k*={kstar:.6f}(5164:1.0013) gap_max={gmax*100:.4f}pp(5164:30.00pp) "
          f"P_excl(k*)={p_excl(kstar)*100:.4f}% P80(k*)={p80(kstar)*100:.4f}% (5164:50.10%/80.10%); "
          f"gap(k=1)={gap(1.0)*100:.4f}pp gap(0.7)={gap(0.7)*100:.4f}pp gap(1.3)={gap(1.3)*100:.4f}pp")
    print(f"kstar_5169 k*={kstar:.6f} k*-1={kstar-1:+.6f} gap_max={gmax*100:.6f}pp "
          f"gap(k=1)={gap(1.0)*100:.6f}pp gap_max-gap(1)={(gmax-gap(1.0))*100:.6f}pp "
          f"gap'(k*)={gap_d(kstar):.3e} gap'(1)={gap_d(1.0):+.6f}/k(pp单位x100={gap_d(1.0)*100:+.4f}pp/k)")

    # (a) 曲率与泰勒
    g2, g3, g4 = gap_dd(kstar), gap_ddd(kstar), gap_dddd(kstar)
    # 数值核二阶导
    eps = 1e-5
    g2_num = (gap(kstar+eps) - 2*gap(kstar) + gap(kstar-eps)) / eps**2
    assert abs(g2 - g2_num) < 1e-5, (g2, g2_num)
    assert g2 < 0
    print(f"curv_5169 gap''(k*)={g2:.6f} (pp单位x100={g2*100:.4f}pp/k^2) 数值核={g2_num:.6f}; "
          f"gap'''(k*)={g3:.6f} gap''''(k*)={g4:.6f}; "
          f"二阶泰勒 gap(k*+h)~gap_max+0.5*gap''(k*)*h^2 (一阶项=0)")
    print(f"curv_5169 构成: u*=k**2.801621-1.96={kstar*A-Z95:.6f} v*=(k*-1)*1.96={(kstar-1)*Z95:.6f} "
          f"-A^2*u*pdf(u*)={-A*A*(kstar*A-Z95)*pdf(kstar*A-Z95):.6f} "
          f"+1.96^2*v*pdf(v*)={Z95*Z95*(kstar-1)*Z95*pdf((kstar-1)*Z95):.6f} 合={g2:.6f}")
    for h in (0.01, 0.05, 0.1, 0.2):
        for sgn, lab in ((-1, "k*-"), (1, "k*+")):
            k = kstar + sgn * h
            t2 = gmax + 0.5 * g2 * h * h
            t3 = t2 + g3 * (sgn*h)**3 / 6.0
            t4 = t3 + g4 * h**4 / 24.0
            print(f"neigh_5169 h={h:.2f} {lab}{h:.2f} k={k:.6f}: P_excl={p_excl(k)*100:.4f}% P80={p80(k)*100:.4f}% "
                  f"gap={gap(k)*100:.4f}pp drop_from_max={(gmax-gap(k))*100:.4f}pp | "
                  f"Taylor2={t2*100:.4f}pp err2(actual-T2)={(gap(k)-t2)*100:+.4f}pp "
                  f"Taylor3={t3*100:.4f}pp err3={(gap(k)-t3)*100:+.4f}pp "
                  f"Taylor4={t4*100:.4f}pp err4={(gap(k)-t4)*100:+.4f}pp")
        # 左右不对称
        gl, gr = gap(kstar-h), gap(kstar+h)
        print(f"neigh_5169 h={h:.2f} 左右不对称: gap(k*-h)-gap(k*+h)={(gl-gr)*100:+.4f}pp "
              f"平均gap={(gl+gr)/2*100:.4f}pp 平均drop={(gmax-(gl+gr)/2)*100:.4f}pp "
              f"二阶预测drop={-0.5*g2*h*h*100:.4f}pp")

    # (b) gap>=阈值区间
    for thr_pp in (29.0, 28.0, 25.0):
        thr = thr_pp / 100.0
        assert gap(kstar) > thr
        # 左根 in (0,kstar), gap递增段; 右根 in (kstar,3), 递减段
        lo_, hi_ = 0.0, kstar
        assert gap(lo_) < thr < gap(hi_)
        for _ in range(200):
            mid = (lo_+hi_)/2
            if gap(mid) < thr: lo_ = mid
            else: hi_ = mid
        kL = (lo_+hi_)/2
        lo_, hi_ = kstar, 3.0
        assert gap(lo_) > thr > gap(hi_)
        for _ in range(200):
            mid = (lo_+hi_)/2
            if gap(mid) > thr: lo_ = mid
            else: hi_ = mid
        kR = (lo_+hi_)/2
        assert abs(gap(kL)-thr) < 1e-12 and abs(gap(kR)-thr) < 1e-12
        # 二阶泰勒预测半宽
        h_taylor = math.sqrt(2*(gmax-thr)/(-g2))
        print(f"band_5169 gap>={thr_pp:.0f}pp: k in [{kL:.6f}, {kR:.6f}] 宽={kR-kL:.6f} "
              f"左距k*={kstar-kL:.6f} 右距k*={kR-kstar:.6f} 中点={(kL+kR)/2:.6f} 中点-k*={(kL+kR)/2-kstar:+.6f} | "
              f"端点P_excl/P80左={p_excl(kL)*100:.4f}%/{p80(kL)*100:.4f}% 右={p_excl(kR)*100:.4f}%/{p80(kR)*100:.4f}% | "
              f"Taylor2预测半宽={h_taylor:.6f} 预测宽={2*h_taylor:.6f} 宽差(actual-Taylor)={(kR-kL)-2*h_taylor:+.6f}")
    # 附: gap>=29.9/29.99 窄带(平坦度直观) —— 仅构成补充, 同法
    for thr_pp in (29.9, 29.99):
        thr = thr_pp/100.0
        lo_, hi_ = 0.0, kstar
        for _ in range(200):
            mid=(lo_+hi_)/2
            if gap(mid) < thr: lo_=mid
            else: hi_=mid
        kL=(lo_+hi_)/2
        lo_, hi_ = kstar, 3.0
        for _ in range(200):
            mid=(lo_+hi_)/2
            if gap(mid) > thr: lo_=mid
            else: hi_=mid
        kR=(lo_+hi_)/2
        print(f"band_5169 gap>={thr_pp:.2f}pp: k in [{kL:.6f}, {kR:.6f}] 宽={kR-kL:.6f} 左距k*={kstar-kL:.6f} 右距k*={kR-kstar:.6f}")

    # (c) 三差整数B设计 vs raw
    data = []
    for pool, vs, diff, se_print, hi, other in ROWS3:
        se = se_from_counts(hi, other)
        assert round(se, 4) == se_print
        assert abs((hi-other)/10 - diff) < 1e-9
        assert diff - Z95*se <= 0  # 含0
        data.append(dict(pool=pool, vs=vs, diff=diff, se=se))
    stricts = [math.floor(b_excl_raw(d["diff"], d["se"]))+1 for d in data]
    ceils = [math.ceil(b_power_raw(d["diff"], d["se"])) for d in data]
    raws_e = [round(b_excl_raw(d["diff"], d["se"]), 4) for d in data]
    raws_p = [round(b_power_raw(d["diff"], d["se"]), 4) for d in data]
    assert stricts == [1419, 1164, 1193], stricts
    assert ceils == [2898, 2378, 2438], ceils
    assert raws_e == [1418.2867, 1163.5219, 1192.9514], raws_e
    assert raws_p == [2897.8151, 2377.2847, 2437.4143], raws_p
    print(f"reconcile_5164b OK 含0三差 B_excl strict={stricts} B80 ceil={ceils} "
          f"B_excl_raw={raws_e} B80_raw={raws_p}")
    for k_lab, k in (("k=1", 1.0), ("k=k*", kstar)):
        print(f"int_5169 raw设计 {k_lab} k={k:.6f}: P_excl_raw={p_excl(k)*100:.4f}% P80_raw={p80(k)*100:.4f}% gap_raw={gap(k)*100:.4f}pp")
        for d, be_int, bp_int in zip(data, stricts, ceils):
            be_raw, bp_raw = b_excl_raw(d["diff"], d["se"]), b_power_raw(d["diff"], d["se"])
            pe_i = power_at(k, d["diff"], d["se"], be_int)
            pp_i = power_at(k, d["diff"], d["se"], bp_int)
            # raw设计逐差功效应等于解析曲线
            assert abs(power_at(k, d["diff"], d["se"], be_raw) - p_excl(k)) < 1e-9
            assert abs(power_at(k, d["diff"], d["se"], bp_raw) - p80(k)) < 1e-9
            print(f"int_5169 {k_lab} pool={d['pool']} {d['vs']}: B_excl raw={be_raw:.4f} strict={be_int} (+{be_int-be_raw:.4f}) "
                  f"B80 raw={bp_raw:.4f} ceil={bp_int} (+{bp_int-bp_raw:.4f}) | "
                  f"P_excl_int={pe_i*100:.4f}% (vs raw {(pe_i-p_excl(k))*100:+.4f}pp) "
                  f"P80_int={pp_i*100:.4f}% (vs raw {(pp_i-p80(k))*100:+.4f}pp) "
                  f"gap_int={(pp_i-pe_i)*100:.4f}pp (vs raw {((pp_i-pe_i)-gap(k))*100:+.4f}pp)")
    # 整数设计各自gap最大点(数值寻优, 构成对照): gap_int'(k)=0 二分, 导数解析
    for d, be_int, bp_int in zip(data, stricts, ceils):
        ce = d["diff"]/se_at(d["se"], be_int)   # P_excl_int=Phi(ce*k-Z95)
        cp = d["diff"]/se_at(d["se"], bp_int)
        def gd(k, ce=ce, cp=cp): return cp*pdf(cp*k-Z95) - ce*pdf(ce*k-Z95)
        lo_, hi_ = 0.0, 2.0
        assert gd(lo_) > 0 > gd(hi_)
        for _ in range(200):
            mid=(lo_+hi_)/2
            if gd(mid) > 0: lo_=mid
            else: hi_=mid
        ks_i = (lo_+hi_)/2
        gi = phi(cp*ks_i-Z95) - phi(ce*ks_i-Z95)
        print(f"intmax_5169 pool={d['pool']} {d['vs']}: 整数设计gap最大 k*_int={ks_i:.6f} (vs raw k* {ks_i-kstar:+.6f}) "
              f"gap_max_int={gi*100:.4f}pp (vs raw {(gi-gmax)*100:+.4f}pp) "
              f"P_excl_int={phi(ce*ks_i-Z95)*100:.4f}% P80_int={phi(cp*ks_i-Z95)*100:.4f}% "
              f"斜率ce/cp={ce:.6f}/{cp:.6f} (raw 1.960000/2.801621)")

    print("note_5169: plug-in假设(sd冻结/正态近似/真diff=k*plug-in情景), 未重跑大B验证(未核实); "
          "曲率/区间/整数差均为5164公式解析延展, 不产生新证据; 未校正多重检验")
    print("formal_pass=0 DONE")

if __name__ == "__main__":
    main()
