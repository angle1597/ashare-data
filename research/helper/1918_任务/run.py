#!/usr/bin/env python3
"""1918 1913分配不唯一报告口径模板: 包络来源拆分的约定/中间步敏感性固定附表草案.

只设计模板, 不改判定、不扫阈值、不宣称过线. 本脚本:
  1) 定义固定附表的必填字段与校验规则 (validate_appendix);
  2) 用 1913 已有数字做示例填充并渲染附表 (render_appendix);
  3) 校验示例数字与 1913 output.txt 转录常数一致、三列恒等闭合.
不读数据、不执行上游代码. 行业口径未核实.
示例数字溯源: research/helper/1913_任务/output.txt 的 SUB1913 / IDENTITY1913 /
UNIQUE1913 / NONUNIQUE1913 / PATH1913 行 (含其内嵌 1908 NONUNIQUE1908 行).
"""
import sys

TOL_PP = 0.0002  # 沿1913: 精确vs公布舍入差容差

# ---- 示例填充: 全部转录自 1913 output.txt, 单位 pp/笔 ----
EXAMPLE = {
    "claim_id": "1913示例: 1908偏差侧经M2中间步再拆",
    "endpoints": "起点M1(代理自身加权偏差eff_bias) -> 终点E2(全局极值格包络) 的偏差侧部分",
    "intermediate": "M2段均值包络 (预设, 沿1898/1908; 非事后挑选)",
    "steps": [  # (步标签, L下端, U上端, 对称绑定端2L, 占对称%)
        ("段间漂移修正步(M1->M2偏差部分)", 0.1075, 0.1633, 0.2150, 60.84),
        ("弃段均值取极值步(M2->E2)",     0.0692, 0.0719, 0.1384, 39.16),
    ],
    "total": ("合计=1908偏差侧", 0.1767, 0.2352, 0.3535, 100.0),
    "binding_end": "下端 (两步与总计均L<U; min族合流为数值巧合非结构保证)",
    "conventions": [  # (约定, 步1对称, 步2对称)
        ("自有min 2min(L,U)", 0.2150, 0.1384),
        ("顺序(漂移步先)",     0.2150, 0.1384),
        ("顺序(极值步先)",     0.2150, 0.1384),
        ("Shapley(两序均值)",  0.2150, 0.1384),
        ("绑定端主账(预声明主约定)", 0.2150, 0.1384),
        ("按端移动比例 prorata", 0.2324, 0.1211),
    ],
    "primary_convention": "绑定端主账 (事前预声明; 禁止事后换约定救结论)",
    "cross_pairing_residual_pp": 0.0,   # 1913层为0; 对照1908层为0.0326
    "alt_intermediate": "总端点改经E1段加权包络: 第一步对称0.1944 vs 经M2的0.2478, 差0.0534pp; 两路总和同为0.3862pp (含代理移动; 偏差侧单独备选中间步未计算=未核实)",
    "label_purity": "两步标签非纯来源: 漂移步捆绑段间漂移+代理相对段均值偏离+已弃w21/w24权重; 极值步=段内跨代理离散. 禁因果措辞(导致/源于), 只许步序措辞(经..步记为..)",
    "extrapolation": "偏差标定于有标签234笔(全2015年前IPO), 套用于无标签351笔(95.16%为>=2016年IPO)纯属算术外推; 行业口径未核实",
    "judgment_firewall": "附表只描述分配不唯一性; 不改变任何过线/不过线判定, 不扫阈值, 不挑构造, 不换分半",
}
# 对照层 (1908, 同在1913 output内嵌): 展示交叉配对残差非零时附表如何填
CONTRAST_1908 = {
    "proxy_symmetric_by_convention": "own_min=0.0000 sequential_proxy_first=0.0000 prorata=0.0147 shapley=0.0163 binding_lower_primary=0.0326 sequential_bias_first=0.0326",
    "bias_symmetric_range_pp": "0.3535..0.3861",
    "cross_pairing_residual_pp": 0.0326,
}

REQUIRED_FIELDS = ["claim_id", "endpoints", "intermediate", "steps", "total",
                   "binding_end", "conventions", "primary_convention",
                   "cross_pairing_residual_pp", "alt_intermediate",
                   "label_purity", "extrapolation", "judgment_firewall"]
REQUIRED_CONVENTIONS = ["自有min", "顺序", "Shapley", "绑定端", "prorata"]


def validate_appendix(a):
    """固定附表校验: 缺字段/缺约定/恒等不闭合/裸份额 均报错. 返回错误列表."""
    errs = []
    for f in REQUIRED_FIELDS:
        if f not in a or a[f] in (None, "", []):
            errs.append(f"missing_field:{f} (未算须写未核实, 不许留空省略)")
    if errs:
        return errs
    conv_names = " ".join(c[0] for c in a["conventions"])
    for rc in REQUIRED_CONVENTIONS:
        if rc not in conv_names:
            errs.append(f"missing_convention:{rc}")
    if "预声明" not in a["primary_convention"] and "预设" not in a["primary_convention"]:
        errs.append("primary_convention_not_predeclared")
    # 三列恒等闭合
    for i, col in ((1, "lower"), (2, "upper"), (3, "symmetric")):
        s = sum(st[i] for st in a["steps"])
        if abs(s - a["total"][i]) > TOL_PP:
            errs.append(f"identity_open:{col} steps_sum={s:.4f} total={a['total'][i]:.4f}")
    # 每步对称列须与绑定端一致 (2L 或 2min, 容差内); 份额和=100
    for st in a["steps"]:
        if abs(st[3] - 2 * min(st[1], st[2])) > TOL_PP:
            errs.append(f"symmetric_not_2min:{st[0]}")
    if abs(sum(st[4] for st in a["steps"]) - 100.0) > 0.02:
        errs.append("shares_not_100")
    # 约定范围: 主约定值须落在全部约定 min..max 内; 范围宽度须可算
    for k in (1, 2):
        vals = [c[k] for c in a["conventions"]]
        if not (min(vals) - TOL_PP <= a["steps"][k - 1][3] <= max(vals) + TOL_PP):
            errs.append(f"primary_outside_convention_range:step{k}")
    if "未核实" not in a["extrapolation"]:
        errs.append("extrapolation_missing_未核实标记")
    return errs


def convention_range(a, step_idx):
    vals = [c[step_idx + 1] for c in a["conventions"]]
    return min(vals), max(vals), max(vals) - min(vals)


def render_appendix(a):
    lines = []
    lines.append(f"APPENDIX1918 claim={a['claim_id']}")
    lines.append(f"APPENDIX1918 endpoints={a['endpoints']}")
    lines.append(f"APPENDIX1918 intermediate={a['intermediate']}")
    for st in a["steps"]:
        lines.append(f"APPENDIX1918 step {st[0]} L_pp={st[1]:.4f} U_pp={st[2]:.4f} "
                     f"symmetric_pp={st[3]:.4f} share_pct={st[4]:.2f} "
                     f"width_pp={st[1]+st[2]:.4f} asym_pp={st[2]-st[1]:+.4f}")
    t = a["total"]
    lines.append(f"APPENDIX1918 total {t[0]} L_pp={t[1]:.4f} U_pp={t[2]:.4f} symmetric_pp={t[3]:.4f}")
    lines.append(f"APPENDIX1918 binding_end={a['binding_end']}")
    for c in a["conventions"]:
        lines.append(f"APPENDIX1918 convention {c[0]} step1_sym_pp={c[1]:.4f} step2_sym_pp={c[2]:.4f}")
    for i, st in enumerate(a["steps"]):
        lo, hi, w = convention_range(a, i)
        lines.append(f"APPENDIX1918 convention_range step{i+1} {lo:.4f}..{hi:.4f}pp width_pp={w:.4f}")
    lines.append(f"APPENDIX1918 primary_convention={a['primary_convention']}")
    lines.append(f"APPENDIX1918 cross_pairing_residual_pp={a['cross_pairing_residual_pp']:.4f}")
    lines.append(f"APPENDIX1918 alt_intermediate={a['alt_intermediate']}")
    lines.append(f"APPENDIX1918 label_purity={a['label_purity']}")
    lines.append(f"APPENDIX1918 extrapolation={a['extrapolation']}")
    lines.append(f"APPENDIX1918 judgment_firewall={a['judgment_firewall']}")
    # 强制引用句模板 (份额禁止裸报)
    s1, s2 = a["steps"]
    lo, hi, _ = convention_range(a, 0)
    lines.append(f"CITE1918 「经{a['intermediate'].split(' ')[0]}中间步、{a['primary_convention'].split(' ')[0]}: "
                 f"{s1[0]}对称{s1[3]:.4f}pp({s1[4]:.2f}%)、{s2[0]}对称{s2[3]:.4f}pp({s2[4]:.2f}%); "
                 f"约定全距步1 {lo:.4f}..{hi:.4f}pp; 换中间步敏感性见附表; 行业口径未核实」")
    return lines


def main():
    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))

    print("===1918 ALLOCATION_NONUNIQUENESS_REPORT_TEMPLATE (design only, example=1913 numbers)===")
    for ln in render_appendix(EXAMPLE):
        print(ln)
    print(f"CONTRAST1918 1908_layer proxy_symmetric_by_convention {CONTRAST_1908['proxy_symmetric_by_convention']} "
          f"bias_range_pp={CONTRAST_1908['bias_symmetric_range_pp']} "
          f"cross_pairing_residual_pp={CONTRAST_1908['cross_pairing_residual_pp']:.4f} "
          f"(残差非零时附表必须单列该行, 不许摊入任一来源)")
    # 校验: 示例须全过; 篡改样本须被拦 (模板的门, 非判定门)
    errs = validate_appendix(EXAMPLE)
    chk("example_valid", errs == [])
    bad = dict(EXAMPLE); bad = {k: v for k, v in EXAMPLE.items() if k != "alt_intermediate"}
    chk("missing_alt_intermediate_rejected", any("alt_intermediate" in e for e in validate_appendix(bad)))
    bad2 = dict(EXAMPLE); bad2["steps"] = [EXAMPLE["steps"][0], ("x", 0.0692, 0.0719, 0.2000, 39.16)]
    chk("open_identity_rejected", len(validate_appendix(bad2)) > 0)
    bad3 = dict(EXAMPLE); bad3["conventions"] = [c for c in EXAMPLE["conventions"] if "prorata" not in c[0]]
    chk("missing_prorata_rejected", any("prorata" in e for e in validate_appendix(bad3)))
    # 数字溯源锚点 (1913 output)
    chk("anchor_bias_sym_0.3535", abs(EXAMPLE["total"][3] - 0.3535) < 1e-9)
    chk("anchor_drift_share_60.84", abs(EXAMPLE["steps"][0][4] - 60.84) < 1e-9)
    chk("anchor_prorata_gap_0.0174", abs((0.2324 - 0.2150) - 0.0174) < 1e-9)
    chk("anchor_path_gap_0.0534", abs((0.2478 - 0.1944) - 0.0534) < 1e-9)
    lo, hi, w = convention_range(EXAMPLE, 0)
    chk("convention_range_step1", abs(lo - 0.2150) < 1e-9 and abs(hi - 0.2324) < 1e-9 and abs(w - 0.0174) < 1e-9)
    n_pass = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(f"CHECK1918 {name} {'ok' if ok else 'FAIL'}")
    print(f"CHECK1918 all {n_pass}/{len(checks)} checks passed" if n_pass == len(checks)
          else f"CHECK1918 {n_pass}/{len(checks)} passed, FAILURES present")
    print("TRIALS1918 design_only=1 template_fields=13 conventions_required=5 "
          "(own-min/sequential x2/Shapley/binding-end primary/prorata); example numbers transcribed "
          "from 1913 output.txt only, no new data, no upstream code executed; new_param_search=0; "
          "does not change any pass/fail judgment, no threshold scan, no convention rescue; "
          "industry口径未核实; descriptive only, no pass claim")
    return 0 if n_pass == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
