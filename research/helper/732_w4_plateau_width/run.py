#!/usr/bin/env python3
"""732 W4阶梯三平台宽对照:近三分是巧合还是边距分布均匀(只描述,不立排序).

输入全部继承727报告/output.txt(727_w4_alpha_ladder),不重抽、不扫新参数:
6格边距(4位小数)与临界alpha=Phi(边距)^200;区间[0.01,0.20]内2个跳点
0.076862(n_sig近段,边距2.2338)/0.139518(amt_pct20近段,边距2.3339),
三平台宽0.066862/0.062656/0.060482。
新增计算仅:①平台宽对精确三分的偏离;②同一组跳点换到边距空间的间距
(区间端点边距=Phi^-1(A^(1/200)));③精确三分位置在边距空间的间距形状;
④d alpha/d边距在端点/跳点处的值(非线性变换斜率);⑤6格全部边距间距与
全部临界alpha间距的均匀性描述;⑥均匀alpha参照下2个iid均匀跳点间距
如此接近等分的模拟频率(固定种子,描述参照,非推断);⑦换界敏感度
(727已用界0.01/0.05/0.10/0.20的组合,描述)。
边距只报到4位小数,由其复算的临界alpha与727原值差约2e-5,主口径用727
原临界alpha;4位小数以外边距未核实。
"""
import random
import statistics
from statistics import NormalDist

N = NormalDist()

# 727 ORDER727: (格, 边距, 临界alpha) 按临界alpha升序;约1两格用717的1-alpha
CELLS = [
    ("ret20/early2021-23", 1.1188, 5.52455e-13),
    ("n_sig/recent2024-26", 2.2338, 0.076862),
    ("amt_pct20/recent2024-26", 2.3339, 0.139518),
    ("amt_pct20/early2021-23", 3.7497, 0.982452),
    ("ret20/recent2024-26", 6.0638, 1 - 1.32946e-07),
    ("n_sig/early2021-23", 6.1435, 1 - 8.06974e-08),
]
LO, HI = 0.01, 0.20
JUMPS = [0.076862, 0.139518]          # 727两跳点
JUMP_MARGINS = [2.2338, 2.3339]
WIDTHS727 = [0.066862, 0.062656, 0.060482]


def floor_margin(a):
    return N.inv_cdf(a ** (1 / 200))


def main():
    print("MANIFEST732 plateau-width description only: inputs inherited from 727 "
          "(6 cells margins/alpha_crit, jumps 0.076862/0.139518, bounds "
          "[0.01,0.20]); no redraw, 0 new parameter mining, 0 ranking/filter; "
          "margin-space spacings via floor margin PhiInv(A^(1/200)); "
          "uniform-alpha reference simulation seed=732 T=2000000 descriptive")
    widths = [JUMPS[0] - LO, JUMPS[1] - JUMPS[0], HI - JUMPS[1]]
    for w, ref in zip(widths, WIDTHS727):
        assert abs(w - ref) < 5e-7, (w, ref)
    print("REPRODUCE727_WIDTHS OK widths=" +
          "/".join(f"{w:.6f}" for w in widths))
    # 边距4位小数复算alpha的舍入差
    for name, m, a in CELLS[1:3]:
        print(f"ROUND732 {name} margin={m:.4f} alpha_from_rounded_margin="
              f"{N.cdf(m)**200:.6f} alpha727={a:.6f} "
              f"diff={N.cdf(m)**200 - a:+.2e} (margin beyond 4dp unverified)")

    third = (HI - LO) / 3
    print(f"THIRD732 interval_width={HI-LO:.6f} exact_third={third:.6f} "
          f"max_over_min={max(widths)/min(widths):.4f} "
          f"range_over_mean={(max(widths)-min(widths))/statistics.mean(widths):.4f} "
          f"cv_pop={statistics.pstdev(widths)/statistics.mean(widths):.4f}")
    for i, w in enumerate(widths):
        kind = "cell-cell" if i == 1 else "bound-truncated"
        print(f"PLATEAU732 idx={i} width={w:.6f} frac={w/(HI-LO):.4f} "
              f"dev_from_third={w-third:+.6f} dev_pct={w/third-1:+.4%} "
              f"kind={kind}")

    # 边距空间同一组间距
    mlo, mhi = floor_margin(LO), floor_margin(HI)
    mgaps = [JUMP_MARGINS[0] - mlo, JUMP_MARGINS[1] - JUMP_MARGINS[0],
             mhi - JUMP_MARGINS[1]]
    print(f"MARGINBOUNDS732 floor_margin(0.01)={mlo:.4f} "
          f"floor_margin(0.20)={mhi:.4f} span={mhi-mlo:.4f}")
    for i, g in enumerate(mgaps):
        print(f"MARGINGAP732 idx={i} gap={g:.4f} frac_of_span={g/(mhi-mlo):.4f}")
    print(f"MARGINGAPSUM732 max_over_min={max(mgaps)/min(mgaps):.4f} "
          f"cv_pop={statistics.pstdev(mgaps)/statistics.mean(mgaps):.4f} "
          f"(alpha-space max/min={max(widths)/min(widths):.4f})")

    # 精确三分位置在边距空间的形状:变换本身预言不等距
    tpos = [LO + third, LO + 2 * third]
    tm = [floor_margin(a) for a in tpos]
    tgaps = [tm[0] - mlo, tm[1] - tm[0], mhi - tm[1]]
    print(f"THIRDMARGIN732 third_alpha_pos={tpos[0]:.6f}/{tpos[1]:.6f} "
          f"third_margins={tm[0]:.4f}/{tm[1]:.4f} "
          f"actual_jump_margin_dev={JUMP_MARGINS[0]-tm[0]:+.4f}/"
          f"{JUMP_MARGINS[1]-tm[1]:+.4f}")
    print("THIRDMARGINGAPS732 " + " ".join(
        f"gap{i}={g:.4f}({g/(mhi-mlo):.4f})" for i, g in enumerate(tgaps)) +
        " <- exact alpha-thirds already imply unequal margin gaps")
    # 反之:边距均匀的期望分位(1/3,2/3处)在alpha空间的位置
    for q in (1 / 3, 2 / 3):
        m = mlo + q * (mhi - mlo)
        print(f"UNIFMARGIN732 q={q:.4f} margin={m:.4f} alpha={N.cdf(m)**200:.6f}")
    um = [N.cdf(mlo + q * (mhi - mlo)) ** 200 for q in (1 / 3, 2 / 3)]
    uw = [um[0] - LO, um[1] - um[0], HI - um[1]]
    print("UNIFMARGINWIDTHS732 " + "/".join(f"{w:.6f}" for w in uw) +
          " (uniform margins would give strongly increasing alpha widths)")

    # 变换斜率 d alpha/d margin = 200*Phi(m)^199*phi(m)
    for lab, m in [("bound0.01", mlo), ("jump1", JUMP_MARGINS[0]),
                   ("jump2", JUMP_MARGINS[1]), ("bound0.20", mhi)]:
        d = 200 * N.cdf(m) ** 199 * N.pdf(m)
        print(f"SLOPE732 {lab} margin={m:.4f} dalpha_dmargin={d:.4f}")

    # 6格全部间距均匀性
    margins = [c[1] for c in CELLS]
    gaps = [margins[i + 1] - margins[i] for i in range(5)]
    print("ALLMARGINGAPS732 " + "/".join(f"{g:.4f}" for g in gaps) +
          f" mean={statistics.mean(gaps):.4f} median={statistics.median(gaps):.4f} "
          f"cv_pop={statistics.pstdev(gaps)/statistics.mean(gaps):.4f} "
          f"max_over_min={max(gaps)/min(gaps):.2f} "
          f"inrange_cell_gap_rank={sorted(gaps).index(gaps[1])+1}/5"
          f"(2nd smallest)")
    alphas = [c[2] for c in CELLS]
    agaps = [alphas[i + 1] - alphas[i] for i in range(5)]
    print("ALLALPHAGAPS732 " + "/".join(f"{g:.6g}" for g in agaps))

    # 均匀alpha参照:2个iid均匀跳点的三间距如此等分的频率(描述,非推断)
    random.seed(732)
    T = 2000000
    obs_ratio = max(widths) / min(widths)
    obs_range_frac = (max(widths) - min(widths)) / (HI - LO)
    cnt_r = cnt_g = 0
    for _ in range(T):
        x, y = sorted((random.random(), random.random()))
        s = (x, y - x, 1 - y)
        if max(s) / min(s) <= obs_ratio:
            cnt_r += 1
        if max(s) - min(s) <= obs_range_frac:
            cnt_g += 1
    print(f"UNIFALPHA732 T={T} seed=732 P(max/min<={obs_ratio:.4f})={cnt_r/T:.5f} "
          f"P(range_frac<={obs_range_frac:.4f})={cnt_g/T:.5f} "
          f"(near-equal spacings are rare under uniform alpha, "
          f"i.e. not what uniformity typically produces)")

    # 换界敏感度(727已用界组合)
    for a, b in [(0.01, 0.10), (0.05, 0.20), (0.01, 0.15), (0.01, 0.20)]:
        pts = [a] + [j for j in JUMPS if a < j < b] + [b]
        w = [pts[i + 1] - pts[i] for i in range(len(pts) - 1)]
        print(f"BOUNDS732 [{a:.2f},{b:.2f}] widths=" +
              "/".join(f"{x:.6f}" for x in w) + " fracs=" +
              "/".join(f"{x/(b-a):.4f}" for x in w))
    print("TRIALS732 descriptive only: inherited 727 numbers, spacing "
          "arithmetic + transform slopes + 1 fixed-seed uniform reference "
          "simulation; 0 new parameter mining, 0 ranking/filter rules, "
          "no bound selected by result")
    print("NOTE732 only the middle plateau is a cell-cell spacing; the two "
          "outer plateaus are bound-truncated (bound-to-cell), so their "
          "widths are set jointly by the chosen bounds 0.01/0.20 and cell "
          "positions. alpha_crit nominal (200 independent halves assumed, "
          "727 caveat); cells non-independent (same 100 splits, correlated "
          "fields); margin sampling-error scale not estimated; near-third "
          "noticed post hoc in 732. Descriptive only, paper only, no ranking.")
    print("DONE732")


if __name__ == "__main__":
    main()
