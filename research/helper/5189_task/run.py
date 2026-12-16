#!/usr/bin/env python3
"""5189 T4翻转窗内误差构成审计（续5184）。

只审计、纯解析。复用5184/5179口径: P_excl(k)=Phi((k-1)*1.96),
P80(k)=Phi(k*2.801621-1.96), gap=P80-P_excl, k*=1.001309,
左侧 k=k*-h, 翻转窗 h in (0.139616,0.150928) (5184: |err4|=|err2|
两根, 左根 err4=-err2 分支、右根 err4=err2 即 T4=T2 分支)。
窗内细拆:
(a) err2/err4 符号分区 (窗内 err2 变号点 0.144954 切分) 与
    |err2|/|err4| 谁小、差 D=|err4|-|err2| 的形状/极值/斜率;
(b) 阶项构成: err2=三阶+四阶+五阶+六阶+七阶+余项,
    err4=五阶+六阶+七阶+余项, T4-T2=三阶+四阶;
    各阶项符号/量级/比值与相消指数 (gross/net);
(c) 阈值子窗宽度与 P80/P_excl 侧分解。
plug-in假设(sd冻结/正态近似/真diff=k*plug-in, 沿5184/5179)。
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

# 单侧 Phi(c*k+d) 在 k 处的 1..6 阶导数 (x=c*k+d); 同5184/5179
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
    print("formula_5189: 左侧 k=k*-h, gap(k)=Phi(k*2.801621-1.96)-Phi((k-1)*1.96) [raw设计, 沿5184/5179; "
          "plug-in假设sd冻结/正态近似/真diff=k*plug-in, 未重跑MC]")
    print("formula_5189: 翻转窗 h in (0.139616,0.150928) (5184 |err4|=|err2| 两根); "
          "err2=三阶项 gap3*(-h)^3/6+四阶项 gap4*h^4/24+五阶项 gap5*(-h)^5/120+六阶项 gap6*h^6/720+七阶+余项, "
          "err4=五阶+六阶+七阶+余项, T4-T2=三阶+四阶; D=|err4|-|err2| (窗内>0 即 T2 反优于 T4)")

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
    def term3(h): return g3 * (-h) ** 3 / 6.0 * 100
    def term4(h): return g4 * h ** 4 / 24.0 * 100
    def term5(h): return g5 * (-h) ** 5 / 120.0 * 100
    def term6(h): return g6 * h ** 6 / 720.0 * 100
    def resid7(h): return err(h, 4) - term5(h) - term6(h)
    def D(h): return abs(err(h, 4)) - abs(err(h, 2))
    def ratio(h): return abs(err(h, 2)) / abs(err(h, 4))
    def err_slope(h, order):
        # d/dh err_order(k*-h) (pp/单位h) = -gap'(k*-h) + T_order'(-h)
        delta = -h
        tp = g2 * delta
        if order >= 3:
            tp += g3 * delta ** 2 / 2.0
        if order >= 4:
            tp += g4 * delta ** 3 / 6.0
        return (-gap_d(kstar + delta) + tp) * 100
    def side_errs(h, order):
        def side_t(base, d):
            val = base - d[0] * h + 0.5 * d[1] * h * h
            if order >= 3:
                val -= d[2] * h ** 3 / 6.0
            if order >= 4:
                val += d[3] * h ** 4 / 24.0
            return val
        k = kstar - h
        e80 = (p80(k) - side_t(p80(kstar), d80)) * 100
        eex = (p_excl(k) - side_t(p_excl(kstar), dex)) * 100
        assert abs((e80 - eex) - err(h, order)) < 1e-9
        return e80, eex

    # 对账5184关键数字 (5184 output.txt 为准)
    assert round(kstar, 6) == 1.001309 and round(gmax * 100, 4) == 30.0002
    assert round(g3, 6) == 1.251683 and round(g4, 6) == 33.172926
    assert round(g5, 6) == -72.027001 and round(g6, 6) == -953.469518
    L = bisect_root(lambda h: err(h, 4) + err(h, 2), 0.10, 0.145)   # 左根 err4=-err2
    R = bisect_root(lambda h: err(h, 4) - err(h, 2), 0.145, 0.20)   # 右根 err4=err2=T4=T2
    cross = bisect_root(lambda h: err(h, 2), 0.10, 0.20)             # 窗内 err2 变号
    assert round(L, 6) == 0.139616 and round(R, 6) == 0.150928 and round(cross, 6) == 0.144954
    assert abs(R - 4.0 * g3 / g4) < 1e-9
    assert round(err(L, 2), 4) == -0.0021 and round(err(L, 4), 4) == 0.0021
    assert round(err(R, 2), 4) == 0.0030 and round(err(R, 4), 4) == 0.0030
    assert round(err(cross, 4), 4) == 0.0025 and round(err(0.15, 2), 4) == 0.0025
    assert round(err(0.15, 4), 4) == 0.0029 and round(ratio(0.15), 4) == 0.8520
    print(f"reconcile_5184 OK k*={kstar:.6f} gap_max={gmax*100:.4f}pp gap3={g3:.6f} gap4={g4:.6f} "
          f"gap5={g5:.6f} gap6={g6:.6f} 翻转窗=({L:.6f},{R:.6f}) 宽={R-L:.6f} err2变号={cross:.6f} "
          f"err2/err4 左根={err(L,2):+.4f}/{err(L,4):+.4f}pp 右根={err(R,2):+.4f}/{err(R,4):+.4f}pp "
          f"h=0.15 err2/err4={err(0.15,2):+.4f}/{err(0.15,4):+.4f}pp 比={ratio(0.15):.4f}")

    # (0) 窗的基本量: k/gap 范围与单调性 (细扫)
    n = 2000
    hs = [L + (R - L) * i / n for i in range(n + 1)]
    assert all(err(h, 4) > 0 for h in hs)                      # err4 窗内恒正
    assert all(err_slope(h, 4) > 0 for h in hs)                # err4 窗内单调升
    assert all(err_slope(h, 2) > 0 for h in hs)                # err2 窗内单调升 (穿零)
    assert all(D(h) > 0 for h in hs[1:-1])                     # 窗内 |err2|<|err4| (T2 优)
    assert all(term3(h) < 0 < term4(h) for h in hs)
    assert all(term5(h) > 0 > term6(h) for h in hs)
    assert all(resid7(h) < 0 for h in hs)
    assert all(abs((term3(h)+term4(h)+term5(h)+term6(h)+resid7(h)) - err(h, 2)) < 1e-9 for h in hs[::100])
    print(f"window_5189 h in ({L:.6f},{R:.6f}) 宽={R-L:.6f} 对应 k in ({kstar-R:.6f},{kstar-L:.6f}) "
          f"gap {gap(kstar-L)*100:.4f}pp(左根)->{gap(kstar-R)*100:.4f}pp(右根) (gap_max={gmax*100:.4f}pp); "
          f"细扫{n+1}点: err4恒正且单调升 {err(L,4):+.4f}->{err(R,4):+.4f}pp, err2单调升 {err(L,2):+.4f}->{err(R,2):+.4f}pp "
          f"(变号点{cross:.6f}, 距左根{cross-L:.6f}=窗宽{(cross-L)/(R-L)*100:.2f}%, 距右根{R-cross:.6f}); "
          f"窗内(开区间)恒 D=|err4|-|err2|>0 即 |err2|小、T2反优于T4, 两端点 D=0")

    # (a) 窗内网格: 十分位 + 变号点 + 中点 + h=0.15
    mid = (L + R) / 2
    pts = [(L + (R - L) * i / 10, f"窗{i*10}%") for i in range(11)]
    pts += [(cross, "err2变号"), (0.15, "h=0.15(5184)")]  # 窗中点即窗50%点
    for h, lab in sorted(pts):
        s2 = "负" if err(h, 2) < -1e-12 else ("零" if abs(err(h, 2)) <= 1e-12 else "正")
        print(f"grid_5189 {lab} h={h:.6f} k={kstar-h:.6f} gap={gap(kstar-h)*100:.4f}pp: "
              f"err2={err(h,2):+.4f}pp({s2}) err4={err(h,4):+.4f}pp(正) |err2|={abs(err(h,2)):.4f}pp |err4|={abs(err(h,4)):.4f}pp "
              f"D={D(h):+.4f}pp |err2|/|err4|={ratio(h):.4f} {'T2小' if D(h)>1e-12 else '等量'} | "
              f"三阶={term3(h):+.4f}pp 四阶={term4(h):+.4f}pp 三+四={term3(h)+term4(h):+.4f}pp "
              f"五阶={term5(h):+.4f}pp 六阶={term6(h):+.4f}pp 七阶+余项={resid7(h):+.4f}pp")

    # (a2) 符号分区与 D 形状/斜率 (变号点为 D 尖峰)
    for a, b, lab in ((L, cross, "左半窗(左根->err2变号)"), (cross, R, "右半窗(err2变号->右根)")):
        m = (a + b) / 2
        print(f"sign_5189 {lab} h in ({a:.6f},{b:.6f}) 宽={b-a:.6f} 中点h={m:.6f}: "
              f"err2={err(m,2):+.4f}pp({'负' if err(m,2)<0 else '正'}) err4={err(m,4):+.4f}pp(正) "
              f"D={D(m):+.4f}pp |err2|/|err4|={ratio(m):.4f} T2小; "
              f"该半窗 D 由 {D(a):+.4f}pp {'升至' if lab.startswith('左') else '降至'} {D(b):+.4f}pp")
    dmax = D(cross)
    print(f"shape_5189 D=|err4|-|err2| 窗内最大={dmax:+.4f}pp 恰在err2变号点h={cross:.6f} (err2=0, err4={err(cross,4):+.4f}pp, "
          f"|err2|/|err4|=0); D左段=err4+err2 斜率 err4'+err2' 在左根/变号点左="
          f"{err_slope(L,4)+err_slope(L,2):+.4f}/{err_slope(cross,4)+err_slope(cross,2):+.4f}pp/单位h (>0升), "
          f"D右段=err4-err2 斜率 err4'-err2' 在变号点右/右根="
          f"{err_slope(cross,4)-err_slope(cross,2):+.4f}/{err_slope(R,4)-err_slope(R,2):+.4f}pp/单位h (<0降), "
          f"变号点为尖峰(cusp); err2斜率 左根/变号/右根={err_slope(L,2):+.4f}/{err_slope(cross,2):+.4f}/{err_slope(R,2):+.4f}pp/单位h, "
          f"err4斜率={err_slope(L,4):+.4f}/{err_slope(cross,4):+.4f}/{err_slope(R,4):+.4f}pp/单位h "
          f"(err4斜率仅为err2的{err_slope(cross,4)/err_slope(cross,2)*100:.2f}%, 窗内err4近乎不动、D形状由err2穿零决定)")

    # (b) 阶项构成: 左根/变号/右根三点量级、比值、相消指数、带符号占比
    for h, lab in ((L, "左根"), (cross, "err2变号"), (R, "右根")):
        t3, t4, t5, t6, r7 = term3(h), term4(h), term5(h), term6(h), resid7(h)
        gross2 = abs(t3) + abs(t4) + abs(t5) + abs(t6) + abs(r7)
        gross4 = abs(t5) + abs(t6) + abs(r7)
        gross34 = abs(t3) + abs(t4)
        print(f"term_5189 {lab} h={h:.6f}: 三阶={t3:+.4f}pp 四阶={t4:+.4f}pp 五阶={t5:+.4f}pp 六阶={t6:+.4f}pp 七阶+余项={r7:+.4f}pp | "
              f"|四阶/三阶|={abs(t4/t3):.4f}(=h/R={h/R:.4f}) |六阶/五阶|={abs(t6/t5):.4f} |余项/五阶|={abs(r7/t5):.4f} | "
              f"三+四(T4-T2)={t3+t4:+.4f}pp 五+六+余项(err4)={t5+t6+r7:+.4f}pp err2={err(h,2):+.4f}pp | "
              f"相消指数 gross/net: 三四阶 {gross34:.4f}/{abs(t3+t4):.4f}pp="
              f"{(f'{gross34/abs(t3+t4):.2f}倍' if abs(t3+t4)>1e-12 else '发散(三+四=0)')}, "
              f"err4 {gross4:.4f}/{abs(err(h,4)):.4f}pp={gross4/abs(err(h,4)):.2f}倍, "
              f"err2 {gross2:.4f}/{abs(err(h,2)):.4f}pp="
              f"{(f'{gross2/abs(err(h,2)):.2f}倍' if abs(err(h,2))>1e-12 else '发散(err2=0)')}")
        print(f"share_5189 {lab} h={h:.6f}: err4带符号占比 五阶/err4={t5/err(h,4)*100:+.2f}% 六阶/err4={t6/err(h,4)*100:+.2f}% "
              f"余项/err4={r7/err(h,4)*100:+.2f}% (和=+100.00%); "
              + (f"err2带符号占比 三阶/err2={t3/err(h,2)*100:+.2f}% 四阶/err2={t4/err(h,2)*100:+.2f}% "
                 f"五阶/err2={t5/err(h,2)*100:+.2f}% 六阶/err2={t6/err(h,2)*100:+.2f}% 余项/err2={r7/err(h,2)*100:+.2f}% (和=+100.00%)"
                 if abs(err(h, 2)) > 1e-12 else
                 "err2=0 带符号占比无定义(分母为零), 阶项量级见term_5189行"))
    # 阶项全窗范围 (单调性: |三|/|四|/|五|/|六|/|余项| 均随 h 升)
    print(f"termrange_5189 全窗阶项范围(左根->右根): 三阶 {term3(L):+.4f}->{term3(R):+.4f}pp(恒负) "
          f"四阶 {term4(L):+.4f}->{term4(R):+.4f}pp(恒正) 五阶 {term5(L):+.4f}->{term5(R):+.4f}pp(恒正) "
          f"六阶 {term6(L):+.4f}->{term6(R):+.4f}pp(恒负) 七阶+余项 {resid7(L):+.4f}->{resid7(R):+.4f}pp(恒负); "
          f"量级序全窗 |三阶|>|四阶|>|五阶|>|六阶|>|余项| "
          f"(左根 {abs(term3(L)):.4f}>{abs(term4(L)):.4f}>{abs(term5(L)):.4f}>{abs(term6(L)):.4f}>{abs(resid7(L)):.4f}pp, "
          f"右根 {abs(term3(R)):.4f}={abs(term4(R)):.4f}>{abs(term5(R)):.4f}>{abs(term6(R)):.4f}>{abs(resid7(R)):.4f}pp, 右根三/四阶恰等量); "
          f"err2净值({err(L,2):+.4f}->{err(R,2):+.4f}pp)比三/四阶单项小一个量级以上, 纯相消产物")

    # (c1) 阈值子窗: ratio/D/|err2| 阈值的窗内子区间宽度
    def refine_interval(f, thr, mode):
        # mode='le': f<=thr; mode='ge': f>=thr; 在窗内找单段并二分精修边界
        m = 4000
        xs = [L + (R - L) * i / m for i in range(m + 1)]
        def inside(x):
            return f(x) <= thr if mode == 'le' else f(x) >= thr
        segs, ins, start = [], False, None
        for x in xs:
            now = inside(x)
            if now and not ins:
                start = x
            if ins and not now:
                segs.append((start, x))
            ins = now
        if ins:
            segs.append((start, xs[-1]))
        step = (R - L) / m
        refined = []
        for a, b in segs:
            lo = L if a <= L + step else bisect_root(lambda h: f(h) - thr, a - step, a)
            hi = R if b >= R - step else bisect_root(lambda h: f(h) - thr, b - step, b)
            refined.append((lo, hi))
        return refined
    for lab, f, thr, mode in (
            ("|err2|/|err4|<=0.50", ratio, 0.50, 'le'),
            ("|err2|/|err4|<=0.85", ratio, 0.85, 'le'),
            (f"D>=最大D一半({dmax/2:.4f}pp)", D, dmax / 2, 'ge'),
            ("|err2|<=0.0010pp", lambda h: abs(err(h, 2)), 0.0010, 'le')):
        segs = refine_interval(f, thr, mode)
        desc = "; ".join(f"[{a:.6f},{b:.6f}]宽{b-a:.6f}(占窗宽{(b-a)/(R-L)*100:.2f}%)" for a, b in segs)
        print(f"thresh_5189 窗内 {lab} 的h子区间: {desc}")

    # (c2) P80/P_excl 侧分解 (err2 与 err4 两口径)
    for h, lab in ((L, "左根"), (cross, "err2变号"), (R, "右根")):
        e80_2, eex_2 = side_errs(h, 2)
        e80_4, eex_4 = side_errs(h, 4)
        print(f"side_5189 {lab} h={h:.6f}: err2侧分解 P80侧={e80_2:+.4f}pp P_excl侧={eex_2:+.4f}pp (差={e80_2-eex_2:+.4f}pp=err2); "
              f"err4侧分解 P80侧={e80_4:+.4f}pp P_excl侧={eex_4:+.4f}pp (差={e80_4-eex_4:+.4f}pp=err4)")

    print("note_5189: plug-in假设(sd冻结/正态近似/真diff=k*plug-in情景), 未重跑大B验证(未核实); "
          "翻转窗内构成均为5184公式解析延展, 不产生新证据; 未校正多重检验")
    print("formal_pass=0 DONE")

if __name__ == "__main__":
    main()
