#!/usr/bin/env python3
"""5174 gap曲率泰勒误差邻域审计（续5169）。

只审计、纯解析。复用5169/5164口径: P_excl(k)=Phi((k-1)*1.96),
P80(k)=Phi(k*2.801621-1.96), gap=P80-P_excl, k*=1.001309,
gap_max=30.0002pp, gap''(k*)=-184.7805pp/k^2。
新增: (a)二阶泰勒 T2(k*+-h)=gap_max+0.5*gap''(k*)*h^2 的误差
err2=actual-T2 随 h=0.01..0.3 网格构成, 分解为三阶项/四阶项/五阶+
余项, 及 P80侧/P_excl侧各自二阶泰勒误差之差;
(b)泰勒(T2/T3/T4)预测跌破 29.99/29.9/29/28/25/20pp 的半宽 vs 真实
左右半宽对照。plug-in假设(sd冻结/正态近似/真diff=k*plug-in, 沿5169)。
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

# 单侧 Phi(c*k+d) 在 k 处的 1..4 阶导数 (x=c*k+d)
def side_derivs(c, x):
    p = pdf(x)
    return (c * p,
            -c**2 * x * p,
            -c**3 * (1.0 - x * x) * p,
            -c**4 * (x**3 - 3.0 * x) * p)

def bisect_root(f, lo, hi, flo_sign=+1):
    """f(lo) 与 f(hi) 异号时二分求根。"""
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
    print("formula_5174: P_excl(k)=Phi((k-1)*1.96), P80(k)=Phi(k*2.801621-1.96), gap(k)=P80-P_excl "
          "[raw设计, 沿5169/5164; plug-in假设sd冻结/正态近似/真diff=k*plug-in, 未重跑MC]")
    print("formula_5174: T2(k*+-h)=gap_max+0.5*gap''(k*)*h^2 (一阶项=0); err2=gap(k*+-h)-T2 "
          "= 三阶项 gap'''*(+-h)^3/6 + 四阶项 gap''''*h^4/24 + 五阶+余项; "
          "侧分解 err2=[P80-P80_T2side]-[P_excl-P_excl_T2side] (侧T2含各自一/二阶导)")

    # k* 二分 (沿5169)
    lo, hi = 0.0, 2.0
    assert gap_d(lo) > 0 > gap_d(hi)
    kstar = bisect_root(gap_d, lo, hi)
    gmax = gap(kstar)
    u_star, v_star = kstar * A - Z95, (kstar - 1.0) * Z95
    d80 = side_derivs(A, u_star)      # P80 在 k* 的 1..4 阶导
    dex = side_derivs(Z95, v_star)    # P_excl 在 k* 的 1..4 阶导
    g1, g2, g3, g4 = (d80[i] - dex[i] for i in range(4))
    # 对账5169关键数 (output.txt 为准)
    assert round(kstar, 6) == 1.001309, kstar
    assert round(gmax * 100, 4) == 30.0002, gmax
    assert round(g2 * 100, 4) == -184.7805, g2
    assert round(g3, 6) == 1.251683, g3
    assert round(g4, 6) == 33.172926, g4
    assert abs(g1) < 1e-12
    assert round(gap(1.0) * 100, 4) == 30.0000
    assert round(p_excl(kstar) * 100, 4) == 50.1024
    assert round(p80(kstar) * 100, 4) == 80.1025
    # 对账5169邻域 err2 与 29pp 带宽
    def t2_of(h): return gmax + 0.5 * g2 * h * h
    assert round((gap(kstar - 0.10) - t2_of(0.10)) * 100, 4) == -0.0066
    assert round((gap(kstar + 0.10) - t2_of(0.10)) * 100, 4) == 0.0340
    assert round((gap(kstar - 0.20) - t2_of(0.20)) * 100, 4) == 0.0641
    assert round((gap(kstar + 0.20) - t2_of(0.20)) * 100, 4) == 0.3617
    print(f"reconcile_5169 OK k*={kstar:.6f} gap_max={gmax*100:.4f}pp (5169:30.000152pp) "
          f"gap''(k*)={g2:.6f} ({g2*100:.4f}pp/k^2) gap'''(k*)={g3:.6f} gap''''(k*)={g4:.6f} "
          f"P_excl(k*)={p_excl(kstar)*100:.4f}% P80(k*)={p80(kstar)*100:.4f}%")
    print(f"deriv_5174 P80侧导数1-4阶={[round(x,6) for x in d80]} P_excl侧={[round(x,6) for x in dex]} "
          f"u*={u_star:.6f} v*={v_star:.6f}; gap导数1-4阶={[round(x,6) for x in (g1,g2,g3,g4)]} "
          f"(一阶两侧相消: {d80[0]:.6f}-{dex[0]:.6f}={g1:.3e})")

    # (a) h 网格 err2 构成
    hs = (0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30)
    for h in hs:
        t2 = t2_of(h)
        pred_drop = (gmax - t2) * 100
        for sgn, lab in ((-1, "k*-h"), (1, "k*+h")):
            k = kstar + sgn * h
            actual = gap(k)
            err2 = (actual - t2) * 100
            term3 = g3 * (sgn * h) ** 3 / 6.0 * 100
            term4 = g4 * h ** 4 / 24.0 * 100
            resid5 = err2 - term3 - term4
            # 侧分解: 侧 T2 含一/二阶导
            p80_t2 = p80(kstar) + d80[0] * sgn * h + 0.5 * d80[1] * h * h
            pex_t2 = p_excl(kstar) + dex[0] * sgn * h + 0.5 * dex[1] * h * h
            err80 = (p80(k) - p80_t2) * 100
            errex = (p_excl(k) - pex_t2) * 100
            assert abs((err80 - errex) - err2) < 1e-9
            assert abs((p80_t2 - pex_t2) - t2) < 1e-12
            print(f"err_5174 h={h:.3f} {lab} k={k:.6f}: gap={actual*100:.4f}pp T2={t2*100:.4f}pp "
                  f"err2={err2:+.4f}pp 预测drop={pred_drop:.4f}pp err2/预测drop={err2/pred_drop*100:+.2f}% | "
                  f"三阶项={term3:+.4f}pp 四阶项={term4:+.4f}pp 五阶+余项={resid5:+.4f}pp | "
                  f"P80侧err={err80:+.4f}pp P_excl侧err={errex:+.4f}pp (差={err80-errex:+.4f}pp)")
        gl, gr = gap(kstar - h), gap(kstar + h)
        el, er = (gl - t2) * 100, (gr - t2) * 100
        print(f"err_5174 h={h:.3f} 左右汇总: err2左={el:+.4f}pp err2右={er:+.4f}pp "
              f"平均err2={(el+er)/2:+.4f}pp(=四阶项+偶余项) 半差(err右-err左)/2={(er-el)/2:+.4f}pp(=三阶项+奇余项) "
              f"左右gap差={(gl-gr)*100:+.4f}pp")

    # err2 符号/量级跨越: 左侧变号点、两侧 |err2| 首超档位
    def err2_side(sgn, h): return (gap(kstar + sgn * h) - t2_of(h)) * 100
    # 左侧 err2: 小 h 为负(5169 h=0.10:-0.0066)、大 h 为正(h=0.20:+0.0641) -> 扫描找变号
    scan = [i * 0.001 for i in range(1, 301)]
    for sgn, lab in ((-1, "左"), (1, "右")):
        vals = [(h, err2_side(sgn, h)) for h in scan]
        crossings = []
        for (h0, e0), (h1, e1) in zip(vals, vals[1:]):
            if e0 == 0 or e0 * e1 < 0:
                crossings.append(bisect_root(lambda h: err2_side(sgn, h), h0, h1))
        print(f"cross_5174 {lab}侧 err2变号点(h in (0,0.3])={[round(c,6) for c in crossings]} "
              f"err2(h=0.01)={err2_side(sgn,0.01):+.4f}pp err2(h=0.30)={err2_side(sgn,0.30):+.4f}pp")
        for thr_err in (0.01, 0.05, 0.10, 0.50, 1.00):
            first = None
            for (h0, e0), (h1, e1) in zip(vals, vals[1:]):
                if abs(e0) < thr_err <= abs(e1):
                    first = bisect_root(lambda h: abs(err2_side(sgn, h)) - thr_err, h0, h1)
                    break
            print(f"cross_5174 {lab}侧 |err2|首超{thr_err:.2f}pp的h="
                  f"{('%.6f' % first) if first is not None else '未达(h<=0.3)'}")

    # (b) 跌破各档: T2/T3/T4 预测半宽 vs 真实左右半宽
    def taylor(sgn, h, order):
        val = gmax + 0.5 * g2 * h * h
        if order >= 3:
            val += g3 * (sgn * h) ** 3 / 6.0
        if order >= 4:
            val += g4 * h ** 4 / 24.0
        return val

    for thr_pp in (29.99, 29.9, 29.0, 28.0, 25.0, 20.0):
        thr = thr_pp / 100.0
        assert gmax > thr
        h_t2 = math.sqrt(2 * (gmax - thr) / (-g2))
        true_h, tay_h = {}, {}
        for sgn, lab in ((-1, "左"), (1, "右")):
            true_h[sgn] = bisect_root(lambda h: gap(kstar + sgn * h) - thr, 0.0, 0.9)
            for order in (3, 4):
                # 扫描找泰勒曲线首个跌破点 (T4远端回升, 只取首交)
                prev_h, prev_v = 0.0, taylor(sgn, 0.0, order) - thr
                root = None
                for i in range(1, 901):
                    hh = i * 0.001
                    vv = taylor(sgn, hh, order) - thr
                    if prev_v > 0 >= vv:
                        root = bisect_root(lambda h: taylor(sgn, h, order) - thr, prev_h, hh)
                        break
                    prev_h, prev_v = hh, vv
                tay_h[(sgn, order)] = root
        width = true_h[-1] + true_h[1]
        if thr_pp == 29.0:
            assert round(width, 6) == 0.209878, width  # 对账5169
            assert round(true_h[-1], 6) == 0.103694 and round(true_h[1], 6) == 0.106185
        print(f"band_5174 gap>={thr_pp:.2f}pp: 真实k区间=[{kstar-true_h[-1]:.6f}, {kstar+true_h[1]:.6f}] "
              f"宽={width:.6f} 左半宽={true_h[-1]:.6f} 右半宽={true_h[1]:.6f} | "
              f"T2预测半宽={h_t2:.6f} 预测宽={2*h_t2:.6f} 宽差(真实-T2)={width-2*h_t2:+.6f} "
              f"左差(真实-T2)={true_h[-1]-h_t2:+.6f} 右差={true_h[1]-h_t2:+.6f} "
              f"T2/左={h_t2/true_h[-1]:.4f} T2/右={h_t2/true_h[1]:.4f}")
        for sgn, lab in ((-1, "左"), (1, "右")):
            # T2 预测端点处真实 gap 超出阈值多少 (err2 在 h_t2 处)
            print(f"band_5174 gap>={thr_pp:.2f}pp {lab}侧: T3预测半宽={tay_h[(sgn,3)]:.6f} "
                  f"(真实-T3={true_h[sgn]-tay_h[(sgn,3)]:+.6f}) T4预测半宽={tay_h[(sgn,4)]:.6f} "
                  f"(真实-T4={true_h[sgn]-tay_h[(sgn,4)]:+.6f}) | "
                  f"T2端点k={kstar+sgn*h_t2:.6f} 该处真实gap={gap(kstar+sgn*h_t2)*100:.4f}pp "
                  f"超阈值={gap(kstar+sgn*h_t2)*100-thr_pp:+.4f}pp")

    print("note_5174: plug-in假设(sd冻结/正态近似/真diff=k*plug-in情景), 未重跑大B验证(未核实); "
          "泰勒误差/区间半宽均为5169公式解析延展, 不产生新证据; 未校正多重检验")
    print("formal_pass=0 DONE")

if __name__ == "__main__":
    main()
