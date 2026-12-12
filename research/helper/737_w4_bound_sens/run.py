#!/usr/bin/env python3
"""737 W4平台宽换界敏感构成:近三分对界位选择的敏感度(只描述,不立排序).

输入全部继承727/732冻结打印数字,不重跑面板、不重抽:
两跳点 j1=0.076862(n_sig近段)/j2=0.139518(amt_pct20近段),中间宽
0.062656;[0.01,0.20]三宽0.066862/0.062656/0.060482(份额
35.19%/32.98%/31.83%);[0.05,0.20]份额17.91%/41.77%/40.32%(732)。

预先声明(写死在本脚本、全部打印、不挑界):
- 界位网格 L in {0.00,0.01,...,0.07}(8) x U in {0.15,0.16,...,0.25}(11)
  =88组,步长0.01;L<j1、U>j2保证三段恒存在。网格范围是描述性选择,
  结论只对该范围成立;界更宽/更窄机械上偏离更大(见导数与精确三分位)。
- 描述带(圆整、事前):maxdev<=2/5/10pp;max/min<=1.1055(732锚点比值)/
  1.2/1.5/2.0。只计数,不按计数选界、不立规则。
- 单变量表(U=0.20变L;L=0.01变U)与有限移位均为网格子集,不另计试次。
新增计算仅:份额/max-min/maxdev算术、精确三分界位、基点导数(pp/0.01界移)、
+-5pp窗宽(1e-6步长数值扫描)。0新参数挖掘,0排序/过滤规则。
跳点6位小数以外、边距4位小数以外未核实;临界alpha为名义量(727/732 caveat)。
"""
import statistics

J1, J2 = 0.076862, 0.139518
MID = J2 - J1
LS = [i / 100 for i in range(0, 8)]        # 0.00..0.07
US = [i / 100 for i in range(15, 26)]      # 0.15..0.25
BANDS_PP = [2.0, 5.0, 10.0]
BANDS_RATIO = [1.1055, 1.2, 1.5, 2.0]


def shares(lo, hi):
    w = [J1 - lo, MID, hi - J2]
    t = hi - lo
    return w, [x / t for x in w]


def metrics(lo, hi):
    w, s = shares(lo, hi)
    return s, max(w) / min(w), max(abs(x - 1 / 3) for x in s) * 100


def fmt_s(s):
    return "/".join(f"{x * 100:.2f}" for x in s)


def main():
    print("MANIFEST737 bound-sensitivity description only: jumps inherited "
          "from 727/732 (0.076862/0.139518, mid width 0.062656); "
          "predeclared grid L=0.00..0.07 step0.01 (8) x U=0.15..0.25 "
          "step0.01 (11) = 88 bound pairs, all printed, none selected; "
          "bands maxdev<=2/5/10pp, max/min<=1.1055/1.2/1.5/2.0; "
          "no panel rerun, 0 parameter mining, 0 ranking/filter")
    # 锚点复现732
    w, s = shares(0.01, 0.20)
    for got, ref in zip(w, [0.066862, 0.062656, 0.060482]):
        assert abs(got - ref) < 5e-7, (got, ref)
    for got, ref in zip(s, [0.3519, 0.3298, 0.3183]):
        assert abs(got - ref) < 5e-5, (got, ref)
    print(f"ANCHOR737 [0.01,0.20] widths=" +
          "/".join(f"{x:.6f}" for x in w) + f" shares_pct={fmt_s(s)} "
          "near-third reproduced OK")
    w2, s2 = shares(0.05, 0.20)
    for got, ref in zip(s2, [0.1791, 0.4177, 0.4032]):
        assert abs(got - ref) < 5e-5, (got, ref)
    print(f"ANCHOR737 [0.05,0.20] widths=" +
          "/".join(f"{x:.6f}" for x in w2) + f" shares_pct={fmt_s(s2)} "
          "732 bound-change reproduced OK")

    # 88组网格全部打印
    rows = []
    for lo in LS:
        for hi in US:
            s, ratio, maxdev = metrics(lo, hi)
            rows.append((lo, hi, s, ratio, maxdev))
            print(f"GRID737 L={lo:.2f} U={hi:.2f} shares_pct={fmt_s(s)} "
                  f"max_over_min={ratio:.4f} maxdev_pp={maxdev:.2f}")
    assert len(rows) == 88
    ratios = sorted(r[3] for r in rows)
    devs = sorted(r[4] for r in rows)

    def q(sorted_vals, p):
        return sorted_vals[min(len(sorted_vals) - 1,
                               int(p * len(sorted_vals)))]
    print(f"GRID737_SUMMARY n=88 max_over_min median={statistics.median(ratios):.4f} "
          f"p10={q(ratios, 0.10):.4f} p90={q(ratios, 0.90):.4f} "
          f"min={ratios[0]:.4f} max={ratios[-1]:.4f}")
    print(f"GRID737_SUMMARY n=88 maxdev_pp median={statistics.median(devs):.2f} "
          f"p10={q(devs, 0.10):.2f} p90={q(devs, 0.90):.2f} "
          f"min={devs[0]:.2f} max={devs[-1]:.2f}")
    for b in BANDS_PP:
        c = sum(1 for r in rows if r[4] <= b)
        print(f"BAND737 maxdev_pp<={b:.0f} count={c}/88 frac={c / 88:.4f}")
    for b in BANDS_RATIO:
        c = sum(1 for r in rows if r[3] <= b)
        print(f"BAND737 max_over_min<={b} count={c}/88 frac={c / 88:.4f}")

    # 单变量表(网格子集)
    for lo in LS:
        s, ratio, maxdev = metrics(lo, 0.20)
        print(f"OAT737 U=0.20 L={lo:.2f} shares_pct={fmt_s(s)} "
              f"max_over_min={ratio:.4f} maxdev_pp={maxdev:.2f}")
    for hi in US:
        s, ratio, maxdev = metrics(0.01, hi)
        print(f"OAT737 L=0.01 U={hi:.2f} shares_pct={fmt_s(s)} "
              f"max_over_min={ratio:.4f} maxdev_pp={maxdev:.2f}")

    # 精确三分界位:外侧宽=中间宽时唯一
    l_star, u_star = J1 - MID, J2 + MID
    s_star, r_star, d_star = metrics(l_star, u_star)
    assert abs(r_star - 1.0) < 1e-12 and d_star < 1e-9
    print(f"EXACT737 equal-thirds bounds L*={l_star:.6f} U*={u_star:.6f} "
          f"shares_pct={fmt_s(s_star)}; base [0.01,0.20] offset "
          f"L-L*={0.01 - l_star:+.6f} U-U*={0.20 - u_star:+.6f} "
          "(exact third is a single bound pair, not a region)")

    # 基点导数:界移+0.01时各份额变化(pp,解析)
    lo, hi = 0.01, 0.20
    w, s = shares(lo, hi)
    t = hi - lo
    dL = [(-t + w[0]) / t ** 2, w[1] / t ** 2, w[2] / t ** 2]
    dU = [-w[0] / t ** 2, -w[1] / t ** 2, (t - w[2]) / t ** 2]
    print("DERIV737 at [0.01,0.20] pp per +0.01 bound move: dL=" +
          "/".join(f"{x:+.2f}" for x in dL) + " dU=" +
          "/".join(f"{x:+.2f}" for x in dU) +
          " (middle width fixed; its share moves only via total width)")

    # 有限移位(网格子集/锚点)
    for lab, a, b in [("L-0.01", 0.00, 0.20), ("L+0.01", 0.02, 0.20),
                      ("U-0.01", 0.01, 0.19), ("U+0.01", 0.01, 0.21),
                      ("both_widen0.01", 0.00, 0.21),
                      ("both_narrow0.01", 0.02, 0.19),
                      ("L_to_0.05", 0.05, 0.20)]:
        s, ratio, maxdev = metrics(a, b)
        print(f"SHIFT737 {lab} [{a:.2f},{b:.2f}] shares_pct={fmt_s(s)} "
              f"max_over_min={ratio:.4f} maxdev_pp={maxdev:.2f}")

    # +-5pp窗:固定一界,另一界的可行区间(数值扫描步长1e-6)
    def window(fixed, vary_lo):
        ok = []
        x = 0.0
        while x < 0.30:
            a, b = (x, fixed) if vary_lo else (fixed, x)
            if a < J1 and b > J2:
                _, _, md = metrics(a, b)
                if md <= 5.0:
                    ok.append(x)
            x += 1e-6
        return (min(ok), max(ok)) if ok else None
    wl = window(0.20, True)
    wu = window(0.01, False)
    print(f"WINDOW737 maxdev<=5pp: U=0.20 -> L in [{wl[0]:.4f},{wl[1]:.4f}] "
          f"width={wl[1] - wl[0]:.4f}; L=0.01 -> U in [{wu[0]:.4f},{wu[1]:.4f}] "
          f"width={wu[1] - wu[0]:.4f} (scan step 1e-6)")

    print("TRIALS737 descriptive only: 88 predeclared bound pairs all "
          "printed (OAT/shift tables are subsets, not extra trials); "
          "bands predeclared round values; 0 parameter mining, "
          "0 ranking/filter rules, no bound selected by result")
    print("NOTE737 middle segment is the only cell-cell spacing and its "
          "width is bound-invariant; both outer shares are bound-truncated "
          "by construction, so share composition is a function of bound "
          "choice, not of the margin distribution alone. Grid range is a "
          "descriptive choice: wider/narrower bounds deviate mechanically "
          "more. Jump positions beyond 6dp unverified; alpha_crit nominal "
          "(200 independent halves assumed, 727 caveat); cells "
          "non-independent; near-third noticed post hoc in 732. "
          "Descriptive only, paper only, no ranking.")
    print("DONE737")


if __name__ == "__main__":
    main()
