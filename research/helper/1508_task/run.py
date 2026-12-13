#!/usr/bin/env python3
"""1508 接受恐慌不定区斜率扰动贡献登记（事后描述，不可交易）。

来源：原样继承 1503_task/output.txt 的输入数字（本脚本自包含、离线，
不读外部文件、不联网）。零点定义沿用 1503 口径：
    f(x) = slope * x + intercept = 0  =>  x_zero(%) = -intercept / slope
其中 x 以百分点（pp）计，slope 为每 pp 的斜率。

推导口径（名义值）：名义斜率/截距由两对角角点的算术均值推导，
    slope_nom = (slope_lo + slope_hi) / 2
    intercept_nom = (intercept_lo + intercept_hi) / 2
这只是为反事实分解设定的参照点，不等于 1503 的名义零点反推参数；
脚本同时打印均值参数隐含零点与 1503 名义零点的差，供核对。

反事实分解：
  - 只扰斜率：截距固定为 intercept_nom，斜率取两角点值，零点区间宽；
  - 只扰截距：斜率固定为 slope_nom，截距取两角点值，零点区间宽。
斜率扰动贡献占比 = 只扰斜率宽 / 不定区总宽；另给归一化占比
（只扰斜率宽 / (只扰斜率宽+只扰截距宽)）。因零点对斜率非线性
（1/slope），两项之和一般不等于总宽，差额为交互/非线性残差。

全部为事后描述：1% 以上外推、零点未核实、不可交易、无过线、新参数 0。
"""
import json

# 输入：原样继承 1503_task/output.txt
DATA = {
    1: dict(
        zone=(16.42, 21.69), width=5.2656,
        zeros=[16.42, 18.63, 18.73, 21.69],
        sub_widths=[2.2031, 0.1071, 2.9554],
        shares=[41.84, 2.03, 56.13],
        lo=dict(eb0=+0.00005, eb2=-0.00005, slope=-0.001067, intercept=0.017517),
        hi=dict(eb0=-0.00005, eb2=+0.00005, slope=-0.000800, intercept=0.017350),
        nominal_zero=18.6786,
    ),
    2: dict(
        zone=(11.71, 13.29), width=1.5837,
        zeros=[11.71, 12.42, 12.47, 13.29],
        sub_widths=[0.7141, 0.0500, 0.8196],
        shares=[45.09, 3.16, 51.75],
        lo=dict(eb0=None, eb2=None, slope=-0.002133, intercept=0.024983),
        hi=dict(eb0=None, eb2=None, slope=-0.001867, intercept=0.024817),
        nominal_zero=12.4500,
    ),
}


def zero(slope, intercept):
    return -intercept / slope


def main():
    out = {}
    for k, d in DATA.items():
        lo, hi = d["lo"], d["hi"]
        # 角点零点复核（与继承 zeros 两端对照，继承值为四舍五入显示）
        z_lo = zero(lo["slope"], lo["intercept"])
        z_hi = zero(hi["slope"], hi["intercept"])

        d_slope = hi["slope"] - lo["slope"]          # 上端 - 下端
        d_intercept = hi["intercept"] - lo["intercept"]
        slope_nom = (lo["slope"] + hi["slope"]) / 2
        intercept_nom = (lo["intercept"] + hi["intercept"]) / 2
        z_nom_mean = zero(slope_nom, intercept_nom)

        # 斜率相对差：以均值斜率绝对值为分母（另给以下端为分母）
        rel_slope_mean = abs(d_slope) / abs(slope_nom) * 100
        rel_slope_lo = abs(d_slope) / abs(lo["slope"]) * 100
        rel_intercept_mean = abs(d_intercept) / abs(intercept_nom) * 100

        # 宽度分解：两侧子段 vs 中间子段（继承 sub_widths/shares）
        sides_w = d["sub_widths"][0] + d["sub_widths"][2]
        sides_share = d["shares"][0] + d["shares"][2]
        mid_w, mid_share = d["sub_widths"][1], d["shares"][1]
        sub_sum = sum(d["sub_widths"])

        # 反事实：只扰斜率（截距固定名义）
        z_slope_only = sorted([zero(lo["slope"], intercept_nom),
                               zero(hi["slope"], intercept_nom)])
        w_slope_only = z_slope_only[1] - z_slope_only[0]
        # 反事实：只扰截距（斜率固定名义）
        z_int_only = sorted([zero(slope_nom, lo["intercept"]),
                             zero(slope_nom, hi["intercept"])])
        w_int_only = z_int_only[1] - z_int_only[0]

        total_w = d["width"]
        contrib_slope = w_slope_only / total_w * 100
        contrib_int = w_int_only / total_w * 100
        contrib_sum = contrib_slope + contrib_int
        residual = 100 - contrib_sum
        norm_slope = w_slope_only / (w_slope_only + w_int_only) * 100
        norm_int = 100 - norm_slope

        r = dict(
            zone=d["zone"], width_pp=total_w, zeros=d["zeros"],
            corner_zero_lo=z_lo, corner_zero_hi=z_hi,
            corner_width_recalc=z_hi - z_lo,
            slope_lo=lo["slope"], slope_hi=hi["slope"],
            intercept_lo=lo["intercept"], intercept_hi=hi["intercept"],
            d_slope=d_slope, d_intercept=d_intercept,
            slope_nom_mean=slope_nom, intercept_nom_mean=intercept_nom,
            zero_nominal_1503=d["nominal_zero"],
            zero_from_mean_params=z_nom_mean,
            zero_mean_minus_nominal=z_nom_mean - d["nominal_zero"],
            rel_slope_diff_pct_of_mean=rel_slope_mean,
            rel_slope_diff_pct_of_lo=rel_slope_lo,
            rel_intercept_diff_pct_of_mean=rel_intercept_mean,
            sub_widths=d["sub_widths"], shares=d["shares"],
            sub_widths_sum=sub_sum,
            sides_width=sides_w, sides_share_pct=sides_share,
            middle_width=mid_w, middle_share_pct=mid_share,
            sides_to_middle_ratio=sides_w / mid_w,
            slope_only_zero_interval=z_slope_only, slope_only_width=w_slope_only,
            intercept_only_zero_interval=z_int_only, intercept_only_width=w_int_only,
            slope_contrib_pct_of_total=contrib_slope,
            intercept_contrib_pct_of_total=contrib_int,
            contrib_sum_pct=contrib_sum, residual_pct=residual,
            slope_contrib_normalized_pct=norm_slope,
            intercept_contrib_normalized_pct=norm_int,
        )
        out[f"k{k}"] = r

        print(f"=== k={k} ===")
        print(f"不定区=[{d['zone'][0]:.2f},{d['zone'][1]:.2f})% 宽={total_w:.4f}pp "
              f"zeros={d['zeros']} 名义零点(1503)={d['nominal_zero']:.4f}%")
        print(f"下端角点 slope={lo['slope']:.6f} intercept={lo['intercept']:.6f} "
              f"-> 零点复核={z_lo:.4f}%")
        print(f"上端角点 slope={hi['slope']:.6f} intercept={hi['intercept']:.6f} "
              f"-> 零点复核={z_hi:.4f}%")
        print(f"角点复核宽={z_hi - z_lo:.4f}pp（继承宽={total_w:.4f}pp，"
              f"差={z_hi - z_lo - total_w:+.4f}pp，四舍五入量级）")
        print(f"对角角点斜率差(上-下)={d_slope:+.6f} 截距差(上-下)={d_intercept:+.6f}")
        print(f"斜率相对差: |Δslope|/|slope均值|={rel_slope_mean:.2f}%  "
              f"|Δslope|/|slope下端|={rel_slope_lo:.2f}%  "
              f"截距相对差 |Δintercept|/|intercept均值|={rel_intercept_mean:.2f}%")
        print(f"名义参数(两角点均值推导): slope_nom={slope_nom:.7f} "
              f"intercept_nom={intercept_nom:.7f} 隐含零点={z_nom_mean:.4f}% "
              f"(与1503名义零点差={z_nom_mean - d['nominal_zero']:+.4f}pp)")
        print(f"宽度分解: sub_widths={d['sub_widths']} 合计={sub_sum:.4f}pp "
              f"shares={d['shares']}%")
        print(f"  两侧子段合计={sides_w:.4f}pp 占比={sides_share:.2f}% ; "
              f"中间子段={mid_w:.4f}pp 占比={mid_share:.2f}% ; "
              f"两侧/中间={sides_w / mid_w:.2f}倍")
        print(f"反事实只扰斜率(截距固定{intercept_nom:.7f}): "
              f"零点区间=[{z_slope_only[0]:.4f},{z_slope_only[1]:.4f})% "
              f"宽={w_slope_only:.4f}pp")
        print(f"反事实只扰截距(斜率固定{slope_nom:.7f}): "
              f"零点区间=[{z_int_only[0]:.4f},{z_int_only[1]:.4f})% "
              f"宽={w_int_only:.4f}pp")
        print(f"斜率扰动贡献占比={contrib_slope:.2f}%（只扰斜率宽/总宽） "
              f"截距贡献占比={contrib_int:.2f}% 两项合计={contrib_sum:.2f}% "
              f"残差(交互/非线性)={residual:+.2f}%")
        print(f"归一化贡献: 斜率={norm_slope:.2f}% 截距={norm_int:.2f}%")
        print()

    print("结论: 两k不定区宽度几乎全由两侧子段构成（中间子段仅2.03%/3.16%），"
          "对角角点间斜率相对差远大于截距相对差，反事实分解下斜率扰动"
          "贡献占总宽绝大部分；事后描述、1%以上外推、零点未核实、不可交易、"
          "无过线、新参数0。")
    print("JSON=" + json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
