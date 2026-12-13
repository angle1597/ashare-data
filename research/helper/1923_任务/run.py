#!/usr/bin/env python3
"""1923 1918附表模板回填校验: 用1908/1903两层数字回填13字段附表并跑校验.

只设计不改判定、不扫阈值、不宣称过线; 行业口径未核实.
不读数据、不执行上游代码. 数字溯源:
  1908层: research/helper/1908_任务/output.txt SOURCE1908/IDENTITY1908/
          NONUNIQUE1908/BIASSUB1908 行.
  1903层: research/helper/1903_任务/output.txt DECOMP1903 (M1_to_M2_derived /
          M2_to_E2 / M1_to_E2 / M1_to_E1 / E1_to_E2) 行.
  模板与校验规则: research/helper/1918_任务/report.md 13字段 + run.py
          validate_appendix 逻辑 (容差0.0002pp沿1918).
派生量 (份额/prorata/约定补数) 由脚本从上述转录常数按明示公式算出并标注.
"""
import copy

TOL_PP = 0.0002  # 沿1918

# ---------- 1908层: M1->E2 对称部按来源拆 (代理选择 vs 偏差侧) ----------
# SOURCE1908: proxy L=0.0163 U=0.0000 sym_binding=0.0326 share=8.45 own_min=0.0000
#             bias  L=0.1767 U=0.2352 sym_binding=0.3535 share=91.55 own_min=0.3535
# IDENTITY1908: 0.0326+0.3535=0.3861 vs 锚点0.3862 diff=-0.0001 (舍入)
# NONUNIQUE1908: proxy约定 own_min=0 seq_proxy_first=0 prorata=0.0147
#                shapley=0.0163 binding=0.0326 seq_bias_first=0.0326;
#                bias范围0.3535..0.3861; 交叉配对残差0.0326
# 偏差侧约定值 = 总对称0.3861 - 代理约定值 (派生, 与bias范围两端一致)
LAYER1908 = {
    "claim_id": "1908层: M1->E2对称部按来源拆(代理选择 vs 偏差侧)",
    "endpoints": "起点M1(S2分段加权均值修正) -> 终点E2(全局极值格包络), 对称部0.3861pp(精确)/0.3862pp(1903公布锚点)",
    "intermediate": "无中间构造, 端点恒等式逐端拆(预设沿1908; 偏差侧子拆经M2见1903层)",
    "steps": [
        ("代理选择(换代理)", 0.0163, 0.0000, 0.0326, 8.45),
        ("偏差侧(段间修正->全局极值)", 0.1767, 0.2352, 0.3535, 91.55),
    ],
    "total": ("合计=M1->E2", 0.1931, 0.2352, 0.3861, 100.0),
    "binding_end": "下端 (总计L<U; 但代理步U=0.0000<L, 该步自身绑定端与总计不一致)",
    "conventions": [  # (约定, 步1代理, 步2偏差侧); 步2=0.3861-步1 派生
        ("自有min 2min(L,U)", 0.0000, 0.3861),
        ("顺序(代理步先)", 0.0000, 0.3861),
        ("顺序(偏差步先)", 0.0326, 0.3535),
        ("Shapley(两序均值)", 0.0163, 0.3698),
        ("绑定端主账(预声明主约定)", 0.0326, 0.3535),
        ("按端移动比例 prorata", 0.0147, 0.3714),
    ],
    "primary_convention": "绑定端主账 (预声明沿1908; 禁止事后换约定救结论)",
    "cross_pairing_residual_pp": 0.0326,
    "alt_intermediate": "总端点改经E1段加权包络: 第一步对称0.1944 vs 经M2的0.2478, 差0.0534pp (1903 DECOMP行); 来源层单独备选中间步未计算=未核实",
    "label_purity": "代理步=下端unlabeled->coh_2000_09换代理、上端younger_mkt两构造同为argmax故U=0; 偏差侧捆绑段间漂移+跨代理偏差离散+已弃段权重, 非纯漂移. 禁因果措辞, 只许步序措辞",
    "extrapolation": "偏差标定于有标签234笔(全2015年前IPO), 套用于无标签351笔(95.16%为>=2016年IPO)纯属算术外推; 行业口径未核实",
    "judgment_firewall": "附表只描述分配不唯一性; 不改变任何过线/不过线判定, 不扫阈值, 不挑构造, 不换分半",
}

# ---------- 1903层: M1->E2 经M2中间步拆 (两步路径) ----------
# DECOMP1903 M1_to_M2_derived L=0.1239 U=0.1633 sym=0.2478
# DECOMP1903 M2_to_E2         L=0.0692 U=0.0719 sym=0.1384
# DECOMP1903 M1_to_E2         L=0.1931 U=0.2352 sym=0.3862
# DECOMP1903 M1_to_E1 sym=0.1944; E1_to_E2 sym=0.1918 (备选中间步)
# 份额=步对称/0.3862 派生; prorata=总对称*步宽(L+U)/总宽 派生(公式沿1918示例复现);
# min族约定: 两步与总计均L<U, 自有min/顺序两序/Shapley/绑定端合流 (派生判定)
_s1, _s2, _tot = 0.2478, 0.1384, 0.3862
_w1, _w2 = 0.1239 + 0.1633, 0.0692 + 0.0719
_pr1 = round(_tot * _w1 / (_w1 + _w2), 4)
_pr2 = round(_tot - _pr1, 4)
LAYER1903 = {
    "claim_id": "1903层: M1->E2经M2中间步拆(塌缩段均值步 vs 取极值步)",
    "endpoints": "起点M1(S2分段加权均值修正) -> 终点E2(全局极值格包络), 对称部0.3862pp(1903公布)",
    "intermediate": "M2段均值包络 (预设, 沿1898/1903; 非事后挑选)",
    "steps": [
        ("塌缩为段均值包络步(M1->M2,含代理移动)", 0.1239, 0.1633, _s1, round(_s1 / _tot * 100, 2)),
        ("弃段均值取极值步(M2->E2)", 0.0692, 0.0719, _s2, round(_s2 / _tot * 100, 2)),
    ],
    "total": ("合计=M1->E2", 0.1931, 0.2352, _tot, 100.0),
    "binding_end": "下端 (两步与总计均L<U; min族合流为数值巧合非结构保证)",
    "conventions": [
        ("自有min 2min(L,U)", _s1, _s2),
        ("顺序(段均值步先)", _s1, _s2),
        ("顺序(极值步先)", _s1, _s2),
        ("Shapley(两序均值)", _s1, _s2),
        ("绑定端主账(预声明主约定)", _s1, _s2),
        ("按端移动比例 prorata", _pr1, _pr2),
    ],
    "primary_convention": "绑定端主账 (预声明沿1908/1918; 禁止事后换约定救结论)",
    "cross_pairing_residual_pp": 0.0000,  # 自有min之和0.3862=总对称, 派生
    "alt_intermediate": "改经E1段加权包络: 第一步对称0.1944 vs 经M2的0.2478, 差0.0534pp; 第二步0.1918 vs 0.1384, 差0.0534pp; 两路总和同为0.3862pp (1903 DECOMP行)",
    "label_purity": "段均值步捆绑代理移动(下端0.0163pp)+段间漂移+代理偏离+已弃权重, 非纯漂移; 极值步=段内跨代理离散. 禁因果措辞, 只许步序措辞",
    "extrapolation": "偏差标定于有标签234笔(全2015年前IPO), 套用于无标签351笔(95.16%为>=2016年IPO)纯属算术外推; 行业口径未核实",
    "judgment_firewall": "附表只描述分配不唯一性; 不改变任何过线/不过线判定, 不扫阈值, 不挑构造, 不换分半",
}

REQUIRED_FIELDS = ["claim_id", "endpoints", "intermediate", "steps", "total",
                   "binding_end", "conventions", "primary_convention",
                   "cross_pairing_residual_pp", "alt_intermediate",
                   "label_purity", "extrapolation", "judgment_firewall"]
REQUIRED_CONVENTIONS = ["自有min", "顺序", "Shapley", "绑定端", "prorata"]


def validate_appendix(a):
    """1918 validate_appendix 逻辑原样复用 (只设计校验, 不改判定)."""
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
    for i, col in ((1, "lower"), (2, "upper"), (3, "symmetric")):
        s = sum(st[i] for st in a["steps"])
        if abs(s - a["total"][i]) > TOL_PP:
            errs.append(f"identity_open:{col} steps_sum={s:.4f} total={a['total'][i]:.4f}")
    for st in a["steps"]:
        if abs(st[3] - 2 * min(st[1], st[2])) > TOL_PP:
            errs.append(f"symmetric_not_2min:{st[0]} sym={st[3]:.4f} 2min={2*min(st[1],st[2]):.4f}")
    if abs(sum(st[4] for st in a["steps"]) - 100.0) > 0.02:
        errs.append("shares_not_100")
    for k in (1, 2):
        vals = [c[k] for c in a["conventions"]]
        if not (min(vals) - TOL_PP <= a["steps"][k - 1][3] <= max(vals) + TOL_PP):
            errs.append(f"primary_outside_convention_range:step{k}")
    if "未核实" not in a["extrapolation"]:
        errs.append("extrapolation_missing_未核实标记")
    return errs


def render(tag, a):
    print(f"APPENDIX1923[{tag}] claim={a['claim_id']}")
    print(f"APPENDIX1923[{tag}] endpoints={a['endpoints']}")
    print(f"APPENDIX1923[{tag}] intermediate={a['intermediate']}")
    for name, L, U, sym, share in a["steps"]:
        print(f"APPENDIX1923[{tag}] step {name} L_pp={L:.4f} U_pp={U:.4f} "
              f"symmetric_pp={sym:.4f} share_pct={share:.2f} width_pp={L+U:.4f} asym_pp={U-L:+.4f}")
    n, L, U, sym, _ = a["total"]
    print(f"APPENDIX1923[{tag}] total {n} L_pp={L:.4f} U_pp={U:.4f} symmetric_pp={sym:.4f}")
    print(f"APPENDIX1923[{tag}] binding_end={a['binding_end']}")
    for name, v1, v2 in a["conventions"]:
        print(f"APPENDIX1923[{tag}] convention {name} step1_sym_pp={v1:.4f} step2_sym_pp={v2:.4f}")
    for k in (1, 2):
        vals = [c[k] for c in a["conventions"]]
        print(f"APPENDIX1923[{tag}] convention_range step{k} {min(vals):.4f}..{max(vals):.4f}pp "
              f"width_pp={max(vals)-min(vals):.4f}")
    print(f"APPENDIX1923[{tag}] primary_convention={a['primary_convention']}")
    print(f"APPENDIX1923[{tag}] cross_pairing_residual_pp={a['cross_pairing_residual_pp']:.4f}")
    print(f"APPENDIX1923[{tag}] alt_intermediate={a['alt_intermediate']}")
    print(f"APPENDIX1923[{tag}] label_purity={a['label_purity']}")
    print(f"APPENDIX1923[{tag}] extrapolation={a['extrapolation']}")
    print(f"APPENDIX1923[{tag}] judgment_firewall={a['judgment_firewall']}")


def main():
    print("===1923 APPENDIX_BACKFILL_VALIDATION (1918模板13字段, 1908/1903两层回填, design only)===")
    render("1908", LAYER1908)
    render("1903", LAYER1903)
    print("CITE1923[1908] 「经端点恒等式逐端拆(无中间构造)、绑定端主账: 代理选择步对称0.0326pp(8.45%)、"
          "偏差侧步对称0.3535pp(91.55%); 约定全距步1 0.0000..0.0326pp; 交叉配对残差0.0326pp单列; "
          "换中间步敏感性见附表; 行业口径未核实」")
    print("CITE1923[1903] 「经M2段均值包络中间步、绑定端主账: 塌缩为段均值包络步(M1->M2)对称0.2478pp(64.16%)、"
          "弃段均值取极值步(M2->E2)对称0.1384pp(35.84%); 约定全距步1 0.2478..0.2590pp; "
          "换中间步敏感性见附表; 行业口径未核实」")

    errs08 = validate_appendix(LAYER1908)
    errs03 = validate_appendix(LAYER1903)
    print(f"VALIDATE1923[1908] errors={errs08}")
    print(f"VALIDATE1923[1903] errors={errs03}")

    checks = []
    def chk(name, cond):
        checks.append(cond)
        print(f"CHECK1923 {name} {'ok' if cond else 'FAIL'}")

    # 1903层: 1918校验应全过
    chk("layer1903_valid_under_1918_rules", errs03 == [])
    # 1908层: 预期恰1类报错——代理步U=0使对称列(绑定端2L=0.0326) != 2min=0
    chk("layer1908_only_symmetric_not_2min", len(errs08) == 1 and errs08[0].startswith("symmetric_not_2min:代理选择"))
    # 三列恒等 (容差内): 1908 L和0.1930 vs 总0.1931 差0.0001
    chk("layer1908_identity_within_tol",
        abs(sum(s[1] for s in LAYER1908["steps"]) - 0.1931) <= TOL_PP and
        abs(sum(s[3] for s in LAYER1908["steps"]) - 0.3861) <= TOL_PP)
    chk("layer1903_identity_exact",
        abs(sum(s[1] for s in LAYER1903["steps"]) - 0.1931) < 1e-9 and
        abs(sum(s[2] for s in LAYER1903["steps"]) - 0.2352) < 1e-9 and
        abs(sum(s[3] for s in LAYER1903["steps"]) - 0.3862) < 1e-9)
    # 约定全距宽度 = 交叉配对残差 (1908层); 1903层全距宽=prorata差
    v = [c[1] for c in LAYER1908["conventions"]]
    chk("layer1908_range_width_eq_residual_0.0326", abs((max(v) - min(v)) - 0.0326) < 1e-9)
    v3 = [c[1] for c in LAYER1903["conventions"]]
    chk("layer1903_range_0.2478..0.2590", abs(min(v3) - 0.2478) < 1e-9 and abs(max(v3) - 0.2590) < 1e-9)
    # 备选中间步差
    chk("alt_intermediate_gap_0.0534", abs((0.2478 - 0.1944) - 0.0534) < 1e-9
        and abs((0.1918 - 0.1384) - 0.0534) < 1e-9)
    # 篡改样本仍被拦: 删字段 / 删prorata / 改对称列
    t = copy.deepcopy(LAYER1903); del t["alt_intermediate"]
    chk("tamper_missing_field_rejected", len(validate_appendix(t)) > 0)
    t = copy.deepcopy(LAYER1903); t["conventions"] = [c for c in t["conventions"] if "prorata" not in c[0]]
    chk("tamper_missing_prorata_rejected", any("missing_convention" in e for e in validate_appendix(t)))
    t = copy.deepcopy(LAYER1903); t["steps"][1] = (t["steps"][1][0], t["steps"][1][1], t["steps"][1][2], 0.2000, t["steps"][1][4])
    chk("tamper_open_identity_rejected", len(validate_appendix(t)) > 0)
    # 两层总对称差 = 公布舍入0.0001
    chk("cross_layer_total_gap_0.0001_rounding",
        abs(LAYER1903["total"][3] - LAYER1908["total"][3] - 0.0001) < 1e-9)

    print(f"CHECK1923 all {sum(checks)}/{len(checks)} checks passed")
    print("GAP1923 1918校验 symmetric_not_2min 假设每步对称列=2min(L,U); 1908代理步U=0.0000<L=0.0163, "
          "主账对称列为绑定端2L=0.0326而自有min=0.0000, 两者差即交叉配对残差0.0326pp. "
          "模板修订建议(只设计): 字段3对称列须声明口径(绑定端2L vs 自有min 2min)双列并列, "
          "校验改为 主账对称=2*L_binding 且 自有min列=2min(L,U), 步端点异号/为零时残差行强制单列; 不改任何判定")
    print("TRIALS1923 design_only=1 layers=2 (1908来源层/1903路径层) template_fields=13 conventions_required=5; "
          "numbers transcribed from 1908/1903 output.txt, derived shares/prorata/convention-complements "
          "computed in-script from transcribed constants with stated formulas; no new data, no upstream code "
          "executed; new_param_search=0; does not change any pass/fail judgment, no threshold scan; "
          "industry口径未核实; descriptive only, no pass claim")


if __name__ == "__main__":
    main()
