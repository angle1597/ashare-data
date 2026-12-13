#!/usr/bin/env python3
"""1513 接受恐慌不定区斜率贡献残差构成登记。

输入原样继承 research/helper/1508_task/output.txt（经 gh_pat.py get-file 拉取核对）：
k=1/k=2 的不定区总宽、只扰斜率宽、只扰截距宽、对角角点 slope/intercept。
本脚本只做恒等分解复算：斜率贡献 + 截距贡献 + 残差 = 100%，
并把残差拆成三项构成。事后描述、不可交易、新参数 0。
"""
import json

# 继承自 1508_task/output.txt 的原样数字（pp 与角点参数）
CASES = {
    "k1": {
        "width_pp": 5.2656,
        "slope_only_width": 5.45307462511715,
        "intercept_only_width": 0.17889662560257236,
        "slope_lo": -0.001067, "slope_hi": -0.0008,
        "intercept_lo": 0.017517, "intercept_hi": 0.01735,
        "corner_width_recalc": 5.270442830365511,
        # 1508 报告标题数字（断言对象）
        "slope_contrib_pct_1508": 103.56,
        "intercept_contrib_pct_1508": 3.40,
        "residual_pct_1508": -6.96,
    },
    "k2": {
        "width_pp": 1.5837,
        "slope_only_width": 1.6632051087923578,
        "intercept_only_width": 0.08300000000000196,
        "slope_lo": -0.002133, "slope_hi": -0.001867,
        "intercept_lo": 0.024983, "intercept_hi": 0.024817,
        "corner_width_recalc": 1.5798364316599063,
        "slope_contrib_pct_1508": 105.02,
        "intercept_contrib_pct_1508": 5.24,
        "residual_pct_1508": -10.26,
    },
}


def zero(slope, intercept):
    return -intercept / slope


def main():
    out = {}
    for name, d in CASES.items():
        w = d["width_pp"]
        slope_pct = d["slope_only_width"] / w * 100
        intercept_pct = d["intercept_only_width"] / w * 100
        residual_pp = w - d["slope_only_width"] - d["intercept_only_width"]
        residual_pct = residual_pp / w * 100

        # 断言：与 1508 标题数字（四舍五入到 2 位）一致
        assert round(slope_pct, 2) == d["slope_contrib_pct_1508"], (name, slope_pct)
        assert round(intercept_pct, 2) == d["intercept_contrib_pct_1508"], (name, intercept_pct)
        assert round(residual_pct, 2) == d["residual_pct_1508"], (name, residual_pct)
        # 断言：恒等式 贡献+残差=100%
        assert abs(slope_pct + intercept_pct + residual_pct - 100.0) < 1e-9

        # 残差构成拆解（由继承角点参数推导，无新参数）：
        # 对角角点上 intercept 下降，其带符号效应为负（抵消斜率张开），
        # 但 1508 的截距贡献按无符号宽度计为正，故残差主项 = -2*截距贡献。
        # 带符号截距平均效应（两斜率端点平均）：
        s_lo, s_hi = d["slope_lo"], d["slope_hi"]
        i_lo, i_hi = d["intercept_lo"], d["intercept_hi"]
        intercept_signed_avg = ((zero(s_lo, i_hi) - zero(s_lo, i_lo))
                                + (zero(s_hi, i_hi) - zero(s_hi, i_lo))) / 2
        # 非线性差：|带符号截距平均效应| 与名义斜率处截距宽之差（1/slope 非线性）
        nonlin_pp = abs(intercept_signed_avg) - d["intercept_only_width"]
        # 舍入差：继承总宽与角点复核宽之差
        rounding_pp = w - d["corner_width_recalc"]
        double_offset_pct = -2 * intercept_pct
        nonlin_pct = -nonlin_pp / w * 100
        rounding_pct = rounding_pp / w * 100
        # 断言：三项构成之和 = 残差
        assert abs(double_offset_pct + nonlin_pct + rounding_pct - residual_pct) < 1e-9, name
        # 断言：对角宽 = 只扰斜率宽 + 带符号截距平均效应（析因恒等）
        assert abs(d["slope_only_width"] + intercept_signed_avg
                   - d["corner_width_recalc"]) < 1e-9, name
        # 纯交互项（斜率效应在两截距端点之差），仅登记量级，不与上三项重复相加
        interaction_pp = ((zero(s_hi, i_hi) - zero(s_lo, i_hi))
                          - (zero(s_hi, i_lo) - zero(s_lo, i_lo)))
        interaction_pct = interaction_pp / w * 100

        out[name] = {
            "width_pp": w,
            "slope_only_width": d["slope_only_width"],
            "intercept_only_width": d["intercept_only_width"],
            "slope_contrib_pct": slope_pct,
            "intercept_contrib_pct": intercept_pct,
            "residual_pp": residual_pp,
            "residual_pct": residual_pct,
            "identity_sum_pct": slope_pct + intercept_pct + residual_pct,
            "intercept_signed_avg_pp": intercept_signed_avg,
            "residual_double_offset_pct": double_offset_pct,
            "residual_nonlin_pp": nonlin_pp,
            "residual_nonlin_pct": nonlin_pct,
            "residual_rounding_pp": rounding_pp,
            "residual_rounding_pct": rounding_pct,
            "residual_parts_sum_pct": double_offset_pct + nonlin_pct + rounding_pct,
            "double_offset_share_of_abs_residual_pct":
                abs(double_offset_pct) / abs(residual_pct) * 100,
            "interaction_pp": interaction_pp,
            "interaction_pct_of_width": interaction_pct,
        }
        r = out[name]
        print(f"=== {name} ===")
        print(f"不定区总宽={w:.4f}pp 只扰斜率宽={d['slope_only_width']:.4f}pp "
              f"只扰截距宽={d['intercept_only_width']:.4f}pp")
        print(f"斜率贡献={slope_pct:.2f}% 截距贡献={intercept_pct:.2f}% "
              f"残差={residual_pct:.2f}%（{residual_pp:+.4f}pp）")
        print(f"恒等核对: {slope_pct:.2f}+{intercept_pct:.2f}+({residual_pct:.2f})"
              f"={r['identity_sum_pct']:.2f}%（未舍入和={r['identity_sum_pct']:.10f}%）")
        print(f"带符号截距平均效应={intercept_signed_avg:+.4f}pp（负=抵消斜率张开）")
        print(f"残差构成: 符号抵消双倍计数 -2*截距贡献={double_offset_pct:.2f}% ; "
              f"1/slope非线性差={nonlin_pct:.4f}%（{nonlin_pp:.6f}pp） ; "
              f"继承宽与角点复核宽舍入差={rounding_pct:+.4f}%（{rounding_pp:+.6f}pp）")
        print(f"构成合计={r['residual_parts_sum_pct']:.4f}% = 残差{residual_pct:.4f}% ; "
              f"双倍计数占|残差|={r['double_offset_share_of_abs_residual_pct']:.2f}%")
        print(f"纯交互项(登记量级,勿与上三项重复相加)={interaction_pp:+.6f}pp "
              f"={interaction_pct:+.4f}% of 总宽")
        print()
    print("结论: 斜率贡献103.56%/105.02%超100%的残差-6.96%/-10.26%主因是截距带符号效应为负、"
          "无符号贡献计正造成的双倍计数(-6.79%/-10.48%)，非线性与舍入仅为小项；"
          "事后描述、不可交易、无过线、新参数0。")
    print("JSON=" + json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
