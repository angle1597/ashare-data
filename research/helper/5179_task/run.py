#!/usr/bin/env python3
"""5179 泰勒T4误差邻域审计（续5174）。

只审计、纯解析。复用5174/5169口径: P_excl(k)=Phi((k-1)*1.96),
P80(k)=Phi(k*2.801621-1.96), gap=P80-P_excl, k*=1.001309,
gap_max=30.0002pp, gap''(k*)=-184.7805pp/k^2。
新增: (a)四阶泰勒 T4=T2+三阶项+四阶项 的误差 err4=actual-T4 随
h=0.01..0.50 网格左右侧构成, 分解为五阶项/六阶项/七阶+余项,
及 P80侧/P_excl侧各自四阶泰勒误差之差, 与 err2 对照(改善倍数/变号/
|err|首超档位/T4何时反劣于T2/T4曲线驻点即预测下限);
(b)T2/T4 预测跌破 29.99/29.9/29/28/25/20/15/10pp 的半宽 vs 真实
左右半宽差对照(含 T4 无根档位)。
plug-in假设(sd冻结/正态近似/真diff=k*plug-in, 沿5174/5169)。
未校正多重检验。formal_pass=0。
"""
import math

Z95 = 1.96
Z80 = 0.841621
A = Z95 + Z80  # 2.801621

def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def pdf(x):
    return math.exp(-x * x / 2.0) / math.sqrt(2.0 * math.pi)

def p_excl(k): return phi((k - 1.0) * Z95)
def p80(k): return phi(k * A - Z95)
def gap(k): return p80(k) - p_excl(k)
def gap_d(k): return A * pdf(k * A - Z95) - Z95 * pdf((k - 1.0) * Z95)

# 单侧 Phi(c*k+d) 在 k 处的 1..6 阶导数 (x=c*k+d); 1..4 阶同5174
def side_derivs(c, x):
    p = pdf(x)
    return (c * p,
            -c**2 * x * p,
            -c**3 * (1.0 - x * x) * p,
            -c**4 * (x**3 - 3.0 * x) * p,
            c**5 * (x**4 - 6.0 * x * x + 3.0) * p,
            c**6 * (-x**5 + 10.0 * x**3 - 15.0 * x) * p)

def bisect_root(f, lo, hi):
    flo, fhi = f(lo), f(hi)
    assert flo * fhi < 0, (lo, hi, flo, fhi)
    for _ in range(200):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (flo > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def main():
    print("formula_5179: P_excl(k)=Phi((k-1)*1.96), P80(k)=Phi(k*2.801621-1.96), gap(k)=P80-P_excl "
          "[raw设计, 沿5174/5169; plug-in假设sd冻结/正态近似/真diff=k*plug-in, 未重跑MC]")
    print("formula_5179: T2(k*+-h)=gap_max+0.5*gap''(k*)*h^2; T4=T2+gap'''(k*)*(+-h)^3/6+gap''''(k*)*h^4/24; "
          "err2=gap-T2, err4=gap-T4=五阶项 gap5*(+-h)^5/120+六阶项 gap6*h^6/720+七阶+余项; "
          "侧分解 err4=[P80-P80_T4side]-[P_excl-P_excl_T4side] (侧T4含各自1..4阶导)")

    lo, hi = 0.0, 2.0
    assert gap_d(lo) > 0 > gap_d(hi)
    kstar = bisect_root(gap_d, lo, hi)
    gmax = gap(kstar)
    u_star, v_star = kstar * A - Z95, (kstar - 1.0) * Z95
    d80 = side_derivs(A, u_star)
    dex = side_derivs(Z95, v_star)
    g = [d80[i] - dex[i] for i in range(6)]  # gap 1..6 阶导
    g1, g2, g3, g4, g5, g6 = g

    def taylor(sgn, h, order):
        val = gmax + 0.5 * g2 * h * h
        if order >= 3:
            val += g3 * (sgn * h) ** 3 / 6.0
        if order >= 4:
            val += g4 * h ** 4 / 24.0
        return val
    def err(sgn, h, order):
        return (gap(kstar + sgn * h) - taylor(sgn, h, order)) * 100

    # 对账5174关键数字 (5174 output.txt 为准)
    assert round(kstar, 6) == 1.001309, kstar
    assert round(gmax * 100, 4) == 30.0002, gmax
    assert round(g2 * 100, 4) == -184.7805, g2
    assert round(g3, 6) == 1.251683 and round(g4, 6) == 33.172926
    assert abs(g1) < 1e-12
    assert round(err(-1, 0.10, 2), 4) == -0.0066 and round(err(1, 0.10, 2), 4) == 0.0340
    assert round(err(-1, 0.20, 2), 4) == 0.0641 and round(err(1, 0.20, 2), 4) == 0.3617
    assert round(err(-1, 0.30, 2), 4) == 0.5938 and round(err(1, 0.30, 2), 4) == 1.4636
    # 5174 五阶+余项 = 本项 err4 (h=0.20/0.30 左右)
    assert round(err(-1, 0.20, 4), 4) == 0.0099 and round(err(1, 0.20, 4), 4) == -0.0264
    assert round(err(-1, 0.30, 4), 4) == 0.0374 and round(err(1, 0.30, 4), 4) == -0.2193
    # 5174 左侧 err2 变号点 0.144954
    cross_l2 = bisect_root(lambda h: err(-1, h, 2), 0.10, 0.20)
    assert round(cross_l2, 6) == 0.144954, cross_l2
    print(f"reconcile_5174 OK k*={kstar:.6f} gap_max={gmax*100:.4f}pp gap''(k*)={g2:.6f} ({g2*100:.4f}pp/k^2) "
          f"gap'''(k*)={g3:.6f} gap''''(k*)={g4:.6f} err2(h=0.30)左/右={err(-1,0.30,2):+.4f}/{err(1,0.30,2):+.4f}pp "
          f"左侧err2变号点h={cross_l2:.6f} err4(h=0.30)左/右={err(-1,0.30,4):+.4f}/{err(1,0.30,4):+.4f}pp(=5174五阶+余项)")
    print(f"deriv_5179 P80侧导数1-6阶={[round(x,6) for x in d80]} P_excl侧={[round(x,6) for x in dex]} "
          f"u*={u_star:.6f} v*={v_star:.6f}; gap导数1-6阶={[round(x,6) for x in g]} "
          f"(五阶gap5={g5:.6f}=P80侧{d80[4]:.6f}-P_excl侧{dex[4]:.6f}; 六阶gap6={g6:.6f}几乎全来自P80侧{ d80[5]:.6f})")

    # (a) h 网格 err4 构成 vs err2
    hs = (0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50)
    for h in hs:
        for sgn, lab in ((-1, "k*-h"), (1, "k*+h")):
            k = kstar + sgn * h
            actual = gap(k)
            e2, e4 = err(sgn, h, 2), err(sgn, h, 4)
            term5 = g5 * (sgn * h) ** 5 / 120.0 * 100
            term6 = g6 * h ** 6 / 720.0 * 100
            resid7 = e4 - term5 - term6
            # 侧分解: 侧 T4 含 1..4 阶导
            def side_t4(base, d):
                return (base + d[0] * sgn * h + 0.5 * d[1] * h * h
                        + d[2] * (sgn * h) ** 3 / 6.0 + d[3] * h ** 4 / 24.0)
            p80_t4 = side_t4(p80(kstar), d80)
            pex_t4 = side_t4(p_excl(kstar), dex)
            err80 = (p80(k) - p80_t4) * 100
            errex = (p_excl(k) - pex_t4) * 100
            assert abs((err80 - errex) - e4) < 1e-9
            assert abs((p80_t4 - pex_t4) - taylor(sgn, h, 4)) < 1e-12
            ratio = abs(e2) / abs(e4) if e4 != 0 else float("inf")
            print(f"err_5179 h={h:.3f} {lab} k={k:.6f}: gap={actual*100:.4f}pp T2={taylor(sgn,h,2)*100:.4f}pp "
                  f"T4={taylor(sgn,h,4)*100:.4f}pp err2={e2:+.4f}pp err4={e4:+.4f}pp |err2|/|err4|={ratio:.2f}倍 | "
                  f"五阶项={term5:+.4f}pp 六阶项={term6:+.4f}pp 七阶+余项={resid7:+.4f}pp | "
                  f"P80侧err4={err80:+.4f}pp P_excl侧err4={errex:+.4f}pp (差={err80-errex:+.4f}pp)")
        print(f"err_5179 h={h:.3f} 左右汇总: err4左={err(-1,h,4):+.4f}pp err4右={err(1,h,4):+.4f}pp "
              f"平均err4={(err(-1,h,4)+err(1,h,4))/2:+.4f}pp(=六阶项+偶余项) "
              f"半差(err4右-err4左)/2={(err(1,h,4)-err(-1,h,4))/2:+.4f}pp(=五阶项右+奇余项) "
              f"err2左/右={err(-1,h,2):+.4f}/{err(1,h,2):+.4f}pp")

    # err4 符号/量级跨越 + T4 反劣于 T2 的 h (扫描 0..0.5)
    scan = [i * 0.001 for i in range(1, 501)]
    for sgn, lab in ((-1, "左"), (1, "右")):
        vals = [(h, err(sgn, h, 4)) for h in scan]
        crossings = []
        for (h0, e0), (h1, e1) in zip(vals, vals[1:]):
            if e0 * e1 < 0:
                crossings.append(bisect_root(lambda h: err(sgn, h, 4), h0, h1))
        print(f"cross_5179 {lab}侧 err4变号点(h in (0,0.5])={[round(c,6) for c in crossings]} "
              f"err4(h=0.01)={err(sgn,0.01,4):+.4f}pp err4(h=0.30)={err(sgn,0.30,4):+.4f}pp err4(h=0.50)={err(sgn,0.50,4):+.4f}pp")
        for thr_err in (0.01, 0.05, 0.10, 0.50, 1.00):
            first = None
            for (h0, e0), (h1, e1) in zip(vals, vals[1:]):
                if abs(e0) < thr_err <= abs(e1):
                    first = bisect_root(lambda h: abs(err(sgn, h, 4)) - thr_err, h0, h1)
                    break
            print(f"cross_5179 {lab}侧 |err4|首超{thr_err:.2f}pp的h="
                  f"{('%.6f' % first) if first is not None else '未达(h<=0.5)'}")
        # |err4|>|err2| 首现 (T4 反劣于 T2)
        worse = None
        prev_h, prev_d = 0.001, abs(err(sgn, 0.001, 4)) - abs(err(sgn, 0.001, 2))
        for h in scan[1:]:
            d = abs(err(sgn, h, 4)) - abs(err(sgn, h, 2))
            if prev_d < 0 <= d:
                worse = bisect_root(lambda hh: abs(err(sgn, hh, 4)) - abs(err(sgn, hh, 2)), prev_h, h)
                break
            prev_h, prev_d = h, d
        print(f"cross_5179 {lab}侧 |err4|>|err2|(T4反劣于T2)首现h="
              f"{('%.6f' % worse) if worse is not None else '未现(h<=0.5)'}")

    # T4 曲线驻点: dT4/ddelta=delta*(g2+g3*delta/2+g4*delta^2/6)=0 的非零根 = T4 预测下限
    qa, qb, qc = g4 / 6.0, g3 / 2.0, g2
    disc = qb * qb - 4 * qa * qc
    assert disc > 0
    for s in (1, -1):
        delta = (-qb + s * math.sqrt(disc)) / (2 * qa)
        sgn = 1 if delta > 0 else -1
        print(f"t4min_5179 {'右' if sgn>0 else '左'}侧 T4驻点delta={delta:+.6f} (h={abs(delta):.6f}) "
              f"T4下限={taylor(sgn,abs(delta),4)*100:.4f}pp 该处真实gap={gap(kstar+delta)*100:.4f}pp "
              f"err4={err(sgn,abs(delta),4):+.4f}pp; 阈值低于此下限时T4无跌破根")

    # (b) 跌破各档: T2/T4 预测半宽 vs 真实左右半宽
    # 对账5174: T2宽差 29/25/20pp = +0.001789/+0.021619/+0.068435; T4半宽差见下断言
    expect_t2_width_diff = {29.0: 0.001789, 25.0: 0.021619, 20.0: 0.068435}
    expect_t4_diff = {(29.0, -1): 0.000028, (29.0, 1): -0.000054,
                      (25.0, -1): 0.000470, (25.0, 1): -0.002520,
                      (20.0, -1): 0.000849, (20.0, 1): -0.024811}
    for thr_pp in (29.99, 29.9, 29.0, 28.0, 25.0, 20.0, 15.0, 10.0):
        thr = thr_pp / 100.0
        assert gmax > thr
        h_t2 = math.sqrt(2 * (gmax - thr) / (-g2))
        true_h, t4_h = {}, {}
        for sgn in (-1, 1):
            true_h[sgn] = bisect_root(lambda h: gap(kstar + sgn * h) - thr, 0.0, 0.99)
            prev_h, prev_v = 0.0, taylor(sgn, 0.0, 4) - thr
            root = None
            for i in range(1, 2001):
                hh = i * 0.0005
                vv = taylor(sgn, hh, 4) - thr
                if prev_v > 0 >= vv:
                    root = bisect_root(lambda h: taylor(sgn, h, 4) - thr, prev_h, hh)
                    break
                prev_h, prev_v = hh, vv
            t4_h[sgn] = root
        width = true_h[-1] + true_h[1]
        if thr_pp in expect_t2_width_diff:
            assert round(width - 2 * h_t2, 6) == expect_t2_width_diff[thr_pp], thr_pp
        for sgn in (-1, 1):
            if (thr_pp, sgn) in expect_t4_diff:
                assert round(true_h[sgn] - t4_h[sgn], 6) == expect_t4_diff[(thr_pp, sgn)], (thr_pp, sgn)
        t4_width = (t4_h[-1] + t4_h[1]) if (t4_h[-1] is not None and t4_h[1] is not None) else None
        print(f"band_5179 gap>={thr_pp:.2f}pp: 真实k区间=[{kstar-true_h[-1]:.6f}, {kstar+true_h[1]:.6f}] "
              f"宽={width:.6f} 左半宽={true_h[-1]:.6f} 右半宽={true_h[1]:.6f} | "
              f"T2预测半宽={h_t2:.6f} 预测宽={2*h_t2:.6f} 宽差(真实-T2)={width-2*h_t2:+.6f} "
              f"左差={true_h[-1]-h_t2:+.6f} 右差={true_h[1]-h_t2:+.6f} | "
              f"T4预测宽={('%.6f' % t4_width) if t4_width is not None else '无(至少一侧无根)'} "
              f"宽差(真实-T4)={('%+.6f' % (width-t4_width)) if t4_width is not None else '无'}")
        for sgn, lab in ((-1, "左"), (1, "右")):
            if t4_h[sgn] is None:
                print(f"band_5179 gap>={thr_pp:.2f}pp {lab}侧: T4预测半宽=无根(T4下限高于阈值) "
                      f"真实半宽={true_h[sgn]:.6f} T2预测半宽={h_t2:.6f} 左/右差(真实-T2)={true_h[sgn]-h_t2:+.6f} | "
                      f"T4在真实半宽处={taylor(sgn,true_h[sgn],4)*100:.4f}pp 超阈值={taylor(sgn,true_h[sgn],4)*100-thr_pp:+.4f}pp")
            else:
                print(f"band_5179 gap>={thr_pp:.2f}pp {lab}侧: T4预测半宽={t4_h[sgn]:.6f} "
                      f"(真实-T4={true_h[sgn]-t4_h[sgn]:+.6f}) T2预测半宽={h_t2:.6f} "
                      f"(真实-T2={true_h[sgn]-h_t2:+.6f}) | "
                      f"T4端点k={kstar+sgn*t4_h[sgn]:.6f} 该处真实gap={gap(kstar+sgn*t4_h[sgn])*100:.4f}pp "
                      f"超阈值={gap(kstar+sgn*t4_h[sgn])*100-thr_pp:+.4f}pp "
                      f"T2端点该处真实gap超阈值={gap(kstar+sgn*h_t2)*100-thr_pp:+.4f}pp")

    print("note_5179: plug-in假设(sd冻结/正态近似/真diff=k*plug-in情景), 未重跑大B验证(未核实); "
          "T4误差/半宽对照均为5174/5169公式解析延展, 不产生新证据; 未校正多重检验")
    print("formal_pass=0 DONE")

if __name__ == "__main__":
    main()
