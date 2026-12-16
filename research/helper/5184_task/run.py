#!/usr/bin/env python3
"""5184 T4左侧相消邻域审计（续5179）。

只审计、纯解析。复用5179/5174口径: P_excl(k)=Phi((k-1)*1.96),
P80(k)=Phi(k*2.801621-1.96), gap=P80-P_excl, k*=1.001309,
gap_max=30.0002pp。只看左侧 k=k*-h:
(a) err4=gap-T4 的变号点 h0 邻域: 符号、斜率、|err4|<=阈值的
    邻域宽度, 及五阶项/六阶项/七阶+余项、P80侧/P_excl侧误差构成;
    纯五/六阶相消点 (五阶项+六阶项=0) 与 h0 的距离及余项作用;
    err4 左侧峰值点。
(b) T2/T4 优劣翻转: |err4|=|err2| 的全部根 (分 err4=-err2 与
    err4=err2 两分支; 后者等价 T4=T2), 翻转窗构成与窗内 err2
    变号点, 窗外/窗内谁优; 扫描延至 h=0.80 查有无再翻转。
plug-in假设(sd冻结/正态近似/真diff=k*plug-in, 沿5179/5174)。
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

# 单侧 Phi(c*k+d) 在 k 处的 1..6 阶导数 (x=c*k+d); 同5179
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

def scan_roots(f, hmax, step=0.0005):
    roots, prev_h, prev_v = [], step, f(step)
    i = 2
    while i * step <= hmax + 1e-12:
        h, v = i * step, f(i * step)
        if prev_v * v < 0:
            roots.append(bisect_root(f, prev_h, h))
        prev_h, prev_v = h, v
        i += 1
    return roots

def main():
    print("formula_5184: 左侧 k=k*-h, gap(k)=Phi(k*2.801621-1.96)-Phi((k-1)*1.96) [raw设计, 沿5179/5174; "
          "plug-in假设sd冻结/正态近似/真diff=k*plug-in, 未重跑MC]")
    print("formula_5184: err2=gap-T2, err4=gap-T4=五阶项 gap5*(-h)^5/120+六阶项 gap6*h^6/720+七阶+余项; "
          "左侧五阶项为正(gap5<0)、六阶项为负(gap6<0), 相消; |err4|=|err2| 分 err4=-err2 / err4=err2 两分支, "
          "后者等价 T4-T2=gap3*(-h)^3/6+gap4*h^4/24=0")

    kstar = bisect_root(gap_d, 0.0, 2.0)
    gmax = gap(kstar)
    u_star, v_star = kstar * A - Z95, (kstar - 1.0) * Z95
    d80 = side_derivs(A, u_star)
    dex = side_derivs(Z95, v_star)
    g = [d80[i] - dex[i] for i in range(6)]
    g1, g2, g3, g4, g5, g6 = g

    def taylor_left(h, order):
        val = gmax + 0.5 * g2 * h * h
        if order >= 3:
            val += g3 * (-h) ** 3 / 6.0
        if order >= 4:
            val += g4 * h ** 4 / 24.0
        return val
    def err(h, order):  # 左侧, pp
        return (gap(kstar - h) - taylor_left(h, order)) * 100
    def term5(h): return g5 * (-h) ** 5 / 120.0 * 100
    def term6(h): return g6 * h ** 6 / 720.0 * 100
    def resid7(h): return err(h, 4) - term5(h) - term6(h)
    def side_errs(h):
        def side_t4(base, d):
            return (base - d[0] * h + 0.5 * d[1] * h * h
                    - d[2] * h ** 3 / 6.0 + d[3] * h ** 4 / 24.0)
        k = kstar - h
        e80 = (p80(k) - side_t4(p80(kstar), d80)) * 100
        eex = (p_excl(k) - side_t4(p_excl(kstar), dex)) * 100
        assert abs((e80 - eex) - err(h, 4)) < 1e-9
        return e80, eex
    def err4_slope(h):
        # d/dh err4(k*-h) (pp/单位h) = -gap'(k*-h) + T4'(-h), T4'(delta)=g2*delta+g3*delta^2/2+g4*delta^3/6
        delta = -h
        return (-gap_d(kstar + delta) + (g2 * delta + g3 * delta ** 2 / 2.0 + g4 * delta ** 3 / 6.0)) * 100

    # 对账5179关键数字 (5179 output.txt 为准)
    assert round(kstar, 6) == 1.001309 and round(gmax * 100, 4) == 30.0002
    assert round(g2 * 100, 4) == -184.7805
    assert round(g3, 6) == 1.251683 and round(g4, 6) == 33.172926
    assert round(g5, 6) == -72.027001 and round(g6, 6) == -953.469518
    assert round(err(0.30, 4), 4) == 0.0374 and round(err(0.40, 4), 4) == 0.0036
    assert round(err(0.50, 4), 4) == -0.4245 and round(err(0.15, 4), 4) == 0.0029
    assert round(err(0.15, 2), 4) == 0.0025 and round(err(0.40, 2), 4) == 2.2069
    assert round(abs(err(0.15, 2)) / abs(err(0.15, 4)), 2) == 0.85
    assert round(abs(err(0.40, 2)) / abs(err(0.40, 4)), 2) == 610.97
    h0 = bisect_root(lambda h: err(h, 4), 0.40, 0.41)
    assert round(h0, 6) == 0.402418, h0          # 5179 左侧 err4 变号点
    cross_l2 = bisect_root(lambda h: err(h, 2), 0.10, 0.20)
    assert round(cross_l2, 6) == 0.144954, cross_l2  # 5179/5174 左侧 err2 变号点
    print(f"reconcile_5179 OK k*={kstar:.6f} gap_max={gmax*100:.4f}pp gap5={g5:.6f} gap6={g6:.6f} "
          f"err4左 h=0.30/0.40/0.50={err(0.30,4):+.4f}/{err(0.40,4):+.4f}/{err(0.50,4):+.4f}pp "
          f"err4变号点h0={h0:.6f} err2变号点={cross_l2:.6f} "
          f"|err2|/|err4| h=0.15/0.40={abs(err(0.15,2))/abs(err(0.15,4)):.2f}/{abs(err(0.40,2))/abs(err(0.40,4)):.2f}倍")

    # (a1) err4 左侧全程符号/峰值/变号 (扫至0.80)
    roots_e4 = scan_roots(lambda h: err(h, 4), 0.80)
    assert len(roots_e4) == 1 and round(roots_e4[0], 6) == 0.402418
    h_peak = bisect_root(err4_slope, 0.30, 0.40)
    print(f"sign_5184 左侧 err4变号点(h in (0,0.80])={[round(r,6) for r in roots_e4]}: h<h0 时err4>0(T4低估gap), "
          f"h>h0 时err4<0(T4高估gap); err4左侧峰值点h={h_peak:.6f} err4峰值={err(h_peak,4):+.4f}pp "
          f"(h=0.30/0.35/0.40 err4={err(0.30,4):+.4f}/{err(0.35,4):+.4f}/{err(0.40,4):+.4f}pp), "
          f"峰后单调下穿零点, 斜率 err4'(h0)={err4_slope(h0):+.4f}pp/单位h (每+0.01h 约{err4_slope(h0)*0.01:+.4f}pp), "
          f"err4'(0.45)={err4_slope(0.45):+.4f} err4'(0.50)={err4_slope(0.50):+.4f}pp/单位h (下穿后加速变负)")

    # (a2) 相消点邻域构成: h0 +- delta 网格
    for dh in (-0.10, -0.05, -0.02, -0.01, -0.005, 0.0, 0.005, 0.01, 0.02, 0.05, 0.10):
        h = h0 + dh
        e80, eex = side_errs(h)
        print(f"neigh_5184 h=h0{dh:+.3f}={h:.6f} k={kstar-h:.6f}: gap={gap(kstar-h)*100:.4f}pp "
              f"err4={err(h,4):+.4f}pp err2={err(h,2):+.4f}pp |err2|/|err4|={('%.2f倍' % (abs(err(h,2))/abs(err(h,4)))) if abs(err(h,4))>1e-9 else '发散(err4=0)'} | "
              f"五阶项={term5(h):+.4f}pp 六阶项={term6(h):+.4f}pp 五+六={term5(h)+term6(h):+.4f}pp 七阶+余项={resid7(h):+.4f}pp "
              f"|六阶|/五阶={abs(term6(h))/term5(h):.4f} | P80侧err4={e80:+.4f}pp P_excl侧err4={eex:+.4f}pp (差={e80-eex:+.4f}pp)")

    # (a3) |err4|<=阈值 的 h 集合 (左侧, h<=0.60): 区间构成
    for thr in (0.001, 0.005, 0.01, 0.02, 0.05, 0.10):
        # 采样定界 + 二分精修每段边界
        step, segs, inside, start = 0.0002, [], False, None
        hs = [i * step for i in range(1, 3001)]
        for h in hs:
            now = abs(err(h, 4)) <= thr
            if now and not inside:
                start = h
            if inside and not now:
                segs.append((start, h))
            inside = now
        if inside:
            segs.append((start, hs[-1]))
        refined = []
        for a, b in segs:
            lo = 0.0 if a <= step else bisect_root(lambda h: abs(err(h, 4)) - thr, a - step, a)
            hi = b if b >= hs[-1] else bisect_root(lambda h: abs(err(h, 4)) - thr, b - step, b)
            refined.append((lo, hi))
        desc = "; ".join(f"[{a:.6f},{b:.6f}]宽{b-a:.6f}" for a, b in refined)
        print(f"band_5184 左侧 |err4|<={thr:.3f}pp 的h区间(h<=0.60): {desc}")

    # (a4) 纯五/六阶相消点 vs err4 变号点: 余项把变号点提前多少
    h56 = bisect_root(lambda h: term5(h) + term6(h), 0.40, 0.50)
    h56_formula = 6.0 * abs(g5) / abs(g6)  # |六阶|/五阶 = |g6|h/(6|g5|) =1
    assert abs(h56 - h56_formula) < 1e-9
    e80_0, eex_0 = side_errs(h0)
    print(f"cancel_5184 纯五/六阶相消点 h56=6|gap5|/|gap6|={h56:.6f}: 该处五阶项={term5(h56):+.4f}pp 六阶项={term6(h56):+.4f}pp "
          f"七阶+余项={resid7(h56):+.4f}pp 故err4(h56)={err(h56,4):+.4f}pp(纯余项, 已为负); "
          f"err4变号点h0={h0:.6f} 比h56提前{h56-h0:.6f}: h0处五阶项={term5(h0):+.4f}pp 六阶项={term6(h0):+.4f}pp "
          f"五+六={term5(h0)+term6(h0):+.4f}pp 七阶+余项={resid7(h0):+.4f}pp 两者相消为零, "
          f"|六阶|/五阶(h0)={abs(term6(h0))/term5(h0):.4f}(=h0/h56), 余项/五阶={resid7(h0)/term5(h0):+.4f}; "
          f"侧分解h0处 P80侧={e80_0:+.4f}pp P_excl侧={eex_0:+.4f}pp 两侧等量相消, 单侧量级约为净误差邻域斜率尺度的"
          f"{abs(e80_0)/abs(err4_slope(h0)*0.01):.1f}倍(每0.01h净变化{abs(err4_slope(h0)*0.01):.4f}pp)")

    # (b) T2/T4 优劣翻转: |err4|=|err2| 全根与分支
    roots_abs = scan_roots(lambda h: abs(err(h, 4)) - abs(err(h, 2)), 0.80)
    roots_minus = scan_roots(lambda h: err(h, 4) + err(h, 2), 0.80)   # err4=-err2 分支
    roots_plus = scan_roots(lambda h: err(h, 4) - err(h, 2), 0.80)    # err4=err2 分支 = T4=T2
    h_t4t2_formula = 4.0 * g3 / g4
    assert len(roots_abs) == 2 and len(roots_minus) == 1 and len(roots_plus) == 1
    assert round(roots_abs[0], 6) == 0.139616  # 5179 左侧 |err4|>|err2| 首现
    assert abs(roots_plus[0] - h_t4t2_formula) < 1e-9
    assert abs(roots_abs[0] - roots_minus[0]) < 1e-9 and abs(roots_abs[1] - roots_plus[0]) < 1e-9
    print(f"flip_5184 左侧 |err4|=|err2| 全根(h in (0,0.80])={[round(r,6) for r in roots_abs]}: "
          f"左根{roots_abs[0]:.6f}属 err4=-err2 分支, 右根{roots_abs[1]:.6f}属 err4=err2 分支(=T4=T2点, 公式4*gap3/gap4={h_t4t2_formula:.6f}); "
          f"T4反劣于T2的窗=({roots_abs[0]:.6f},{roots_abs[1]:.6f}) 宽={roots_abs[1]-roots_abs[0]:.6f}, 窗外(h<=0.80)T4恒优于T2, 无再翻转")
    for h, lab in ((roots_abs[0], "左根(err4=-err2)"), (cross_l2, "窗内err2变号点"),
                   ((roots_abs[0] + roots_abs[1]) / 2, "窗中点"), (0.15, "h=0.15(5179)"),
                   (roots_abs[1], "右根(err4=err2,T4=T2)")):
        t3 = g3 * (-h) ** 3 / 6.0 * 100
        t4 = g4 * h ** 4 / 24.0 * 100
        print(f"flip_5184 {lab} h={h:.6f}: err2={err(h,2):+.4f}pp err4={err(h,4):+.4f}pp "
              f"|err2|/|err4|={abs(err(h,2))/abs(err(h,4)):.4f}倍 T4-T2={t3+t4:+.4f}pp "
              f"(三阶项={t3:+.4f}pp 四阶项={t4:+.4f}pp) 五阶项={term5(h):+.4f}pp 六阶项={term6(h):+.4f}pp 七阶+余项={resid7(h):+.4f}pp")
    # 窗内 |err4|-|err2| 最大处 = err2 变号点 (err2=0)
    print(f"flip_5184 窗内构成: err2在{roots_abs[0]:.6f}处={err(roots_abs[0],2):+.4f}pp、变号点{cross_l2:.6f}处=0、"
          f"{roots_abs[1]:.6f}处={err(roots_abs[1],2):+.4f}pp, err4全窗为正约{err(roots_abs[0],4):+.4f}~{err(roots_abs[1],4):+.4f}pp; "
          f"|err4|-|err2|窗内最大={err(cross_l2,4):+.4f}pp(在err2变号点, 纯因err2相消为零, 非T4变差); "
          f"窗左邻h=0.13: err2={err(0.13,2):+.4f}pp err4={err(0.13,4):+.4f}pp 改善{abs(err(0.13,2))/abs(err(0.13,4)):.2f}倍; "
          f"窗右邻h=0.16: err2={err(0.16,2):+.4f}pp err4={err(0.16,4):+.4f}pp 改善{abs(err(0.16,2))/abs(err(0.16,4)):.2f}倍; "
          f"相消邻域h0处改善倍数发散(err4=0, err2={err(h0,2):+.4f}pp), h0+-0.01处"
          f"{abs(err(h0-0.01,2))/abs(err(h0-0.01,4)):.1f}/{abs(err(h0+0.01,2))/abs(err(h0+0.01,4)):.1f}倍, 均为相消点数字不可当阶数优劣证据")

    # 符号/优劣分区表 (关键点切分)
    cuts = [0.0, roots_abs[0], cross_l2, roots_abs[1], h_peak, h0, h56, 0.80]
    labels = ["0", "翻转左根", "err2变号", "翻转右根=T4=T2", "err4峰值", "err4变号h0", "五六相消h56", "0.80"]
    for (a, b, la, lb) in zip(cuts, cuts[1:], labels, labels[1:]):
        mid = (a + b) / 2 if a > 0 else b / 2
        print(f"zone_5184 h in ({a:.6f},{b:.6f}) [{la}->{lb}] 中点h={mid:.6f}: err2={err(mid,2):+.4f}pp err4={err(mid,4):+.4f}pp "
              f"五+六={term5(mid)+term6(mid):+.4f}pp T4-T2={(taylor_left(mid,4)-taylor_left(mid,2))*100:+.4f}pp "
              f"{'T4劣于T2' if abs(err(mid,4))>abs(err(mid,2)) else 'T4优于T2'} 改善{abs(err(mid,2))/abs(err(mid,4)):.2f}倍")

    print("note_5184: plug-in假设(sd冻结/正态近似/真diff=k*plug-in情景), 未重跑大B验证(未核实); "
          "左侧相消邻域/翻转窗均为5179公式解析延展, 不产生新证据; 未校正多重检验")
    print("formal_pass=0 DONE")

if __name__ == "__main__":
    main()
