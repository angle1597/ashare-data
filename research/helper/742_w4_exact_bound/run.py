#!/usr/bin/env python3
"""742 W4精确三分界位对邻域梯度构成(只描述,不立排序).

继承737冻结跳点 j1=0.076862/j2=0.139518,中间宽 m=0.062656,
精确三分界位对 L*=j1-m=0.014206/U*=j2+m=0.202174(737唯一界位对),
基界[0.01,0.20]导数 dL=-3.41/+1.74/+1.68,dU=-1.85/-1.74/+3.59 pp/+0.01。
本项只在(L*,U*)邻域独立重算:解析雅可比、两方向对照、有限步长
(预先声明 eps=0.001/0.002/0.005/0.01/0.02,正负两向,单界/同宽同窄/
平移四类方向)、maxdev<=1/2/5pp 邻域单界容忍与面积(步长0.0001扫描,
范围 L*+-0.03 x U*+-0.03)、线性预测vs实际(非线性/正负不对称)、
单位方向最陡/最缓(雅可比奇异值,解析式手算核对)。
0新参数挖掘,0排序/过滤;带宽1/2/5pp为圆整描述带,事前声明。
跳点6位小数以外未核实;份额为界位截断构成,非收益量。
"""
import math

J1, J2 = 0.076862, 0.139518
M = J2 - J1
LS, US = J1 - M, J2 + M
EPS = [0.001, 0.002, 0.005, 0.01, 0.02]
BANDS = [1.0, 2.0, 5.0]


def shares(lo, hi):
    w = [J1 - lo, M, hi - J2]
    t = hi - lo
    return [x / t for x in w]


def maxdev_pp(lo, hi):
    return max(abs(x - 1 / 3) for x in shares(lo, hi)) * 100


def jac(lo, hi):
    """ds/dL, ds/dU in pp per +0.01 bound move."""
    w = [J1 - lo, M, hi - J2]
    t = hi - lo
    dL = [(-t + w[0]) / t**2, w[1] / t**2, w[2] / t**2]
    dU = [-w[0] / t**2, -w[1] / t**2, (t - w[2]) / t**2]
    return [x for x in dL], [x for x in dU]  # fraction per unit; x1 = pp per 0.01


def fmt(v, nd=2):
    return "/".join(f"{x:+.{nd}f}" for x in v)


def main():
    print("MANIFEST742 exact-third neighbourhood gradient description only: "
          "jumps/mid inherited 737 (0.076862/0.139518/0.062656), "
          f"L*={LS:.6f} U*={US:.6f}; eps={EPS} both signs; directions "
          "L-only/U-only/widen-narrow/translate; bands maxdev<=1/2/5pp; "
          "area scan step0.0001 over +-0.03 square; 0 mining, 0 ranking")
    # 锚点复现737
    assert abs(LS - 0.014206) < 5e-7 and abs(US - 0.202174) < 5e-7
    s0 = shares(LS, US)
    assert maxdev_pp(LS, US) < 1e-9
    print(f"ANCHOR742 exact shares_pct=" +
          "/".join(f"{x*100:.2f}" for x in s0) +
          f" total_width={US-LS:.6f} (=3m, m={M:.6f}) maxdev_pp=0.00")
    dLb, dUb = jac(0.01, 0.20)
    print(f"ANCHOR742 base[0.01,0.20] jac pp/+0.01 dL={fmt(dLb)} dU={fmt(dUb)} "
          "(737: -3.41/+1.74/+1.68, -1.85/-1.74/+3.59)")
    for got, ref in zip(dLb + dUb, [-3.41, 1.74, 1.68, -1.85, -1.74, 3.59]):
        assert abs(got - ref) < 0.005, (got, ref)

    # 精确点解析雅可比 + 闭式核对: 外侧 2/(9m), 内侧 1/(9m)
    dL, dU = jac(LS, US)
    outer, inner = 2 / (9 * M), 1 / (9 * M)
    print(f"JAC742 at exact pp/+0.01 dL={fmt(dL)} dU={fmt(dU)} "
          f"closed_form outer=2/(9m)={outer:.4f} inner=1/(9m)={inner:.4f} "
          f"ratio_outer_inner={outer/inner:.4f}")
    assert abs(abs(dL[0]) - outer) < 1e-9 and abs(dL[1] - inner) < 1e-9
    assert abs(dU[0] + inner) < 1e-9 and abs(dU[2] - outer) < 1e-9
    # 两方向对照:镜像对称度
    print(f"SYMM742 mirror check dL vs reversed(-dU): "
          f"max_abs_diff={max(abs(a+b) for a, b in zip(dL, reversed(dU))):.2e} "
          f"(exact point is L/U mirror-symmetric; base point was not: "
          f"|dL0|={abs(dLb[0]):.2f} vs |dU2|={abs(dUb[2]):.2f})")
    print(f"GRAD742 per-share gradient norm pp/+0.01 euclidean: "
          f"s1={math.hypot(dL[0], dU[0]):.4f} s2={math.hypot(dL[1], dU[1]):.4f} "
          f"s3={math.hypot(dL[2], dU[2]):.4f}")
    # 雅可比奇异值: J^T J 解析(2x2)
    a = sum(x * x for x in dL); b = sum(x * y for x, y in zip(dL, dU))
    c = sum(x * x for x in dU)
    tr, det = a + c, a * c - b * b
    disc = math.sqrt(max(tr * tr / 4 - det, 0))
    lam1, lam2 = tr / 2 + disc, tr / 2 - disc
    # 最陡方向特征向量 (dL,dU) for lam1
    vx, vy = b, lam1 - a
    n = math.hypot(vx, vy); vx, vy = vx / n, vy / n
    if vx < 0:
        vx, vy = -vx, -vy
    print(f"SVD742 share-vector singular values pp per 0.01 euclidean bound "
          f"move: sigma_max={math.sqrt(lam1):.4f} sigma_min={math.sqrt(lam2):.4f} "
          f"ratio={math.sqrt(lam1/lam2):.4f}; steepest dir (dL,dU)="
          f"({vx:+.4f},{vy:+.4f}) angle_deg={math.degrees(math.atan2(vy, vx)):.2f} "
          f"(45deg=translate both+, -45/135deg=widen/narrow)")

    # 有限步长四类方向,正负
    dirs = [("L_only", lambda e: (LS + e, US)),
            ("U_only", lambda e: (LS, US + e)),
            ("widen", lambda e: (LS - e, US + e)),
            ("translate", lambda e: (LS + e, US + e))]
    for name, f in dirs:
        for e in EPS:
            for sgn in (+1, -1):
                lo, hi = f(sgn * e)
                s = shares(lo, hi)
                ds = [(x - 1 / 3) * 100 for x in s]
                print(f"STEP742 {name} eps={sgn*e:+.3f} shares_pct=" +
                      "/".join(f"{x*100:.2f}" for x in s) +
                      f" dshare_pp={fmt(ds)} maxdev_pp={maxdev_pp(lo, hi):.4f}")
    # maxdev 增长斜率汇总(eps=0.01)与正负不对称
    for name, f in dirs:
        mp = maxdev_pp(*f(0.01)); mm = maxdev_pp(*f(-0.01))
        print(f"SLOPE742 {name} maxdev_pp at eps=+0.01:{mp:.4f} -0.01:{mm:.4f} "
              f"asym_pp={mp-mm:+.4f} per0.001(+side)={mp/10:.4f}")
    # 线性预测 vs 实际(单界)
    for name, dvec, f in [("L_only", dL, dirs[0][1]), ("U_only", dU, dirs[1][1])]:
        for e in (0.01, 0.02, -0.01, -0.02):
            lo, hi = f(e)
            actual = [(x - 1 / 3) * 100 for x in shares(lo, hi)]
            lin = [d * e / 0.01 for d in dvec]
            err = [a - l for a, l in zip(actual, lin)]
            print(f"LIN742 {name} eps={e:+.2f} actual_pp={fmt(actual)} "
                  f"linear_pp={fmt(lin)} err_pp={fmt(err)}")

    # 单界容忍: maxdev<=band 时另一界固定在精确值的可行半宽(1e-7二分/扫描)
    def tol(vary_lo, band):
        ok = []
        x = -0.05
        while x <= 0.05:
            lo, hi = (LS + x, US) if vary_lo else (LS, US + x)
            if lo < J1 and hi > J2 and maxdev_pp(lo, hi) <= band:
                ok.append(x)
            x += 1e-6
        return min(ok), max(ok)
    for band in BANDS:
        l0, l1 = tol(True, band); u0, u1 = tol(False, band)
        print(f"TOL742 maxdev<={band:.0f}pp L_only dL in [{l0:+.6f},{l1:+.6f}] "
              f"width={l1-l0:.6f}; U_only dU in [{u0:+.6f},{u1:+.6f}] "
              f"width={u1-u0:.6f} (scan step 1e-6)")
    # 对角方向容忍(平移/同宽窄, eps 参数)
    for name, f in [("translate", dirs[3][1]), ("widen", dirs[2][1])]:
        for band in BANDS:
            ok = [x / 1e6 for x in range(-50000, 50001)
                  if maxdev_pp(*f(x / 1e6)) <= band]
            print(f"TOL742 maxdev<={band:.0f}pp {name} eps in "
                  f"[{min(ok):+.6f},{max(ok):+.6f}] width={max(ok)-min(ok):.6f}")
    # 邻域面积扫描
    step = 0.0001
    counts = {b: 0 for b in BANDS}
    n = 0
    i = -300
    while i <= 300:
        lo = LS + i * step
        j = -300
        while j <= 300:
            hi = US + j * step
            md = maxdev_pp(lo, hi)
            for b in BANDS:
                if md <= b:
                    counts[b] += 1
            n += 1; j += 1
        i += 1
    for b in BANDS:
        area = counts[b] * step * step
        print(f"AREA742 maxdev<={b:.0f}pp grid_points={counts[b]}/{n} "
              f"area_approx={area:.6f} frac_of_0.06x0.06_square="
              f"{counts[b]/n:.4f} equiv_square_side={math.sqrt(area):.6f} "
              f"vs_737_grid_cell_0.0001 ratio={area/0.0001:.4f}")
    # 基界距精确点与该处 maxdev(737锚)
    print(f"BASE742 base[0.01,0.20] offset dL={0.01-LS:+.6f} dU={0.20-US:+.6f} "
          f"euclidean={math.hypot(0.01-LS, 0.20-US):.6f} "
          f"maxdev_pp={maxdev_pp(0.01, 0.20):.4f} shares_pct=" +
          "/".join(f"{x*100:.2f}" for x in shares(0.01, 0.20)))
    print("TRIALS742 descriptive only: eps/directions/bands predeclared "
          "above, all printed; 0 parameter mining, 0 ranking/filter, "
          "no bound selected by result")
    print("NOTE742 shares are bound-truncation composition, not returns; "
          "jump positions beyond 6dp unverified; alpha_crit nominal "
          "(727/737 caveats); steepness judged only against declared "
          "pp bands and 737 0.01 grid step, no external benchmark. "
          "Descriptive only, paper only, no ranking.")
    print("DONE742")


if __name__ == "__main__":
    main()
