#!/usr/bin/env python3
# 1933: finalize citable template = 1918/1928 13 fields + 1928 dual-column declaration.
# Design only: no judgment change, no pass claim. Numbers transcribed from 1928 output.txt.
# Industry口径未核实. No data read, no upstream code executed.
import copy, os, re

TEMPLATE = """【双列附表模板 v1933（13字段＋双列声明，可直接引用；<…>为回填占位）】
双列声明（原文，沿1928）：绑定端主账 (预声明; 禁止事后换约定救结论); 双列并列: 主账对称=2*L_binding, 自有min对称=2min(L,U), 份额只按主账列计。两列必须并列出现，缺自有min列即报错；禁止只报一列而不声明口径。
字段1 主张与端点 claim_endpoints：<拆分主张一句>；起点<构造名> -> 终点<构造名>，对称部<值>pp（注明精确/公布锚点及舍入差）。
字段2 中间构造 intermediate：<中间构造名或「无中间构造，端点恒等式逐端拆」>；预设/事后挑选须明示，事后挑选禁止作主账。
字段3 逐步双列 steps_dual：每步一行列 L／U／主账对称（2×L_binding，份额只按此列计）／自有min对称（2min(L,U)）／双列差（主账−自有min）／宽L+U／非对称U−L／份额%，单位pp/笔（份额除外）。
字段4 总计恒等 total_identity：恒等分三账——L和=总L、U和=总U、主账和=总主账，且自有min和＋交叉配对残差=总主账（容差0.0002pp，沿1918/1928）。
字段5 绑定端 binding_end：<下端/上端>（总计L与U大小关系）；逐步自身min所在端与总计绑定端不一致时须逐歩明示，双列重合须注明是同侧绑定数值巧合还是结构保证。
字段6 约定集 conventions：五约定＋prorata共六行——own_min／seq_step1_first／seq_step2_first／shapley／binding_primary／prorata，每行列各步主账值，缺任一约定即报错。
字段7 约定全距 convention_range：每步列约定集内主账最小..最大pp及宽；主账值必须落在全距内（容差0.0002pp）。
字段8 主约定预声明 primary_predeclared：绑定端主账（预声明；禁止事后换约定救结论）；双列并列口径同顶部双列声明原文。
字段9 交叉配对残差 cross_pairing_residual：残差=总主账−自有min和；任一步双列差≠0或端点为零/异号时强制单列一行、不许摊入任一来源；双列重合时仍列残差值（0.0000或舍入量级并明示容差）。
字段10 备选中间步 alt_intermediate：<换中间步后各步主账值与差pp>；未计算的备选写「未计算=未核实」，不许省略。
字段11 标签纯度 label_purity：每步捆绑成分逐项列明（如代理移动/段间漂移/已弃权重），非纯成分禁止因果措辞。
字段12 外推标记 extrapolation：标定样本与套用样本的笔数/年份构成明示；纯算术外推须写明；行业口径未核实（无真行业核实前此标记不得删除）。
字段13 判定防火墙 judgment_firewall：附表只描述分配不唯一性；不改变任何过线/不过线判定，不扫阈值，不挑构造，不换分半，不宣称过线。
回填校验规则：字段数=13且编号1..13顺序齐全；主账列验「=2×L_binding」、自有min列验「=2min(L,U)」，各验其定义（1918的symmetric_not_2min单列规则已删除，不得复活）；字段4三账恒等与字段9残差公式容差0.0002pp；份额和=100（容差0.02）；字段6六约定齐全；字段7全距包含主账；字段12含「未核实」、字段8含「预声明」；删自有min列/两列互换/残差清零/删prorata/改主账数值任一篡改必须被拦。
强制引用句格式：「经<中间构造或端点恒等式逐端拆>、绑定端主账(双列: 主账对称/自有min对称): <步名><主账>/<自有min>pp(<份额>%)、…; 约定全距步1 <下限>..<上限>pp; 交叉配对残差<值>pp<单列/舍入注明>; 换中间步敏感性见附表; 行业口径未核实」
适用边界：三步以上顺序约定、双列差逐歩归属与残差定义未核实；上端绑定（binding=upper）无实例验证，未核实；模板只定报告口径，不验拆分本身对不对。"""

TOL = 0.0002
# Transcribed from 1928 output.txt APPENDIX1928 lines: steps (name,L,U,main,share,own), total (L,U,main)
LAYERS = {
 "1908": dict(steps=[("代理选择(换代理)",0.0163,0.0000,0.0326,8.45,0.0000),
                     ("偏差侧(段间修正->全局极值)",0.1767,0.2352,0.3535,91.55,0.3535)],
              total=(0.1931,0.2352,0.3861), binding="lower",
              conv=["own_min","seq_step1_first","seq_step2_first","shapley","binding_primary","prorata"],
              rng1=(0.0000,0.0326)),
 "1903": dict(steps=[("塌缩为段均值包络步(M1->M2,含代理移动)",0.1239,0.1633,0.2478,64.16,0.2478),
                     ("弃段均值取极值步(M2->E2)",0.0692,0.0719,0.1384,35.84,0.1384)],
              total=(0.1931,0.2352,0.3862), binding="lower",
              conv=["own_min","seq_step1_first","seq_step2_first","shapley","binding_primary","prorata"],
              rng1=(0.2478,0.2590)),
 "1913": dict(steps=[("段间漂移修正步(M1->M2偏差部分)",0.1075,0.1633,0.2150,60.84,0.2150),
                     ("弃段均值取极值步(M2->E2)",0.0692,0.0719,0.1384,39.16,0.1384)],
              total=(0.1767,0.2352,0.3535), binding="lower",
              conv=["own_min","seq_step1_first","seq_step2_first","shapley","binding_primary","prorata"],
              rng1=(0.2150,0.2324)),
}

def parse_fields(text):
    return [int(m) for m in re.findall(r"^字段(\d+) ", text, flags=re.M)]

def template_errors(text):
    e = []
    if parse_fields(text) != list(range(1, 14)):
        e.append("fields_not_13_in_order")
    for s in ["主账对称=2*L_binding", "自有min对称=2min(L,U)", "份额只按主账列计",
              "缺自有min列即报错", "禁止只报一列而不声明口径"]:
        if s not in text:
            e.append("dual_declaration_missing:" + s)
    for s in ["恒等分三账", "自有min和＋交叉配对残差=总主账", "容差0.0002pp"]:
        if s not in text:
            e.append("identity_rule_missing:" + s)
    for s in ["强制单列一行", "不许摊入任一来源", "双列重合时仍列残差值"]:
        if s not in text:
            e.append("residual_rule_missing:" + s)
    for s in ["各验其定义", "symmetric_not_2min单列规则已删除", "份额和=100",
              "字段12含「未核实」", "字段8含「预声明」"]:
        if s not in text:
            e.append("validation_rule_missing:" + s)
    for s in ["强制引用句格式", "双列: 主账对称/自有min对称", "行业口径未核实"]:
        if s not in text:
            e.append("cite_template_missing:" + s)
    if "不改变任何过线/不过线判定" not in text:
        e.append("firewall_missing")
    return e

def validate_layer(d):
    e = []
    steps = [dict(name=n, L=L, U=U, main=m, share=sh, own=o) for n, L, U, m, sh, o in d["steps"]]
    for s in steps:
        if s["own"] is None:
            e.append("missing_ownmin_column:" + s["name"])
            continue
        bind = s["L"] if d["binding"] == "lower" else s["U"]
        if abs(s["main"] - 2 * bind) > TOL:
            e.append("main_not_2Lbinding:" + s["name"])
        if abs(s["own"] - 2 * min(s["L"], s["U"])) > TOL:
            e.append("ownmin_not_2min:" + s["name"])
    tL, tU, tM = d["total"]
    if abs(sum(s["L"] for s in steps) - tL) > TOL:
        e.append("identity_L_open")
    if abs(sum(s["U"] for s in steps) - tU) > TOL:
        e.append("identity_U_open")
    if abs(sum(s["main"] for s in steps) - tM) > TOL:
        e.append("identity_main_open")
    resid = round(tM - sum(s["own"] or 0 for s in steps), 4)
    if abs(sum(s["share"] for s in steps) - 100) > 0.02:
        e.append("share_sum_not_100")
    for c in ["own_min", "seq_step1_first", "seq_step2_first", "shapley", "binding_primary", "prorata"]:
        if c not in d["conv"]:
            e.append("missing_convention:" + c)
    if not (d["rng1"][0] - TOL <= steps[0]["main"] <= d["rng1"][1] + TOL):
        e.append("main_outside_range_step1")
    return e, resid

def main():
    print("===1933 DUAL_COLUMN_APPENDIX_TEMPLATE_FINAL (13 fields + dual declaration, citable template; design only)===")
    print("TEMPLATE1933_BEGIN")
    print(TEMPLATE)
    print("TEMPLATE1933_END")
    checks = []
    terr = template_errors(TEMPLATE)
    print(f"VALIDATE1933[template] fields={parse_fields(TEMPLATE)} errors={terr}")
    checks.append(("template_field_count_13_in_order", parse_fields(TEMPLATE) == list(range(1, 14))))
    checks.append(("template_dual_declaration_complete", not any(x.startswith("dual_declaration") for x in terr)))
    checks.append(("template_identity_and_residual_rules_present",
                   not any(x.startswith(("identity_rule", "residual_rule")) for x in terr)))
    checks.append(("template_validation_rules_present", not any(x.startswith("validation_rule") for x in terr)))
    checks.append(("template_cite_format_and_industry_unverified",
                   not any(x.startswith("cite_template") for x in terr) and TEMPLATE.count("行业口径未核实") >= 2))
    checks.append(("template_judgment_firewall_present", "firewall_missing" not in terr))
    rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
    if os.path.exists(rp):
        embedded = TEMPLATE in open(rp, encoding="utf-8").read()
        print(f"VALIDATE1933[report] template_verbatim_embedded={embedded}")
        checks.append(("report_embeds_template_verbatim", embedded))
    else:
        print("VALIDATE1933[report] report.md not alongside script; verbatim check skipped (未核实)")
        checks.append(("report_embeds_template_verbatim", False))
    for k in ["1908", "1903", "1913"]:
        errs, resid = validate_layer(LAYERS[k])
        gaps = [round(m - o, 4) for _, _, _, m, _, o in LAYERS[k]["steps"]]
        print(f"BACKFILL1933[{k}] dual_gaps_pp={gaps} residual_pp={resid:.4f} errors={errs}")
        checks.append((f"layer{k}_backfill_valid_under_template", errs == []))
    _, resid08 = validate_layer(LAYERS["1908"])
    checks.append(("1908_dual_gap_eq_residual_0.0326", abs(resid08 - 0.0326) < 1e-9))
    broken = "\n".join(l for l in TEMPLATE.splitlines() if not l.startswith("字段9 "))
    checks.append(("tamper_template_field9_removed_detected", len(template_errors(broken)) > 0))
    broken2 = TEMPLATE.replace("自有min对称=2min(L,U)", "自有min对称（略）")
    checks.append(("tamper_dual_declaration_removed_detected", len(template_errors(broken2)) > 0))
    t = copy.deepcopy(LAYERS["1908"])
    t["steps"][0] = ("代理选择(换代理)", 0.0163, 0.0000, 0.0326, 8.45, None)
    checks.append(("tamper_missing_ownmin_rejected",
                   any("missing_ownmin" in x for x in validate_layer(t)[0])))
    t = copy.deepcopy(LAYERS["1908"])
    t["steps"][0] = ("代理选择(换代理)", 0.0163, 0.0000, 0.0000, 8.45, 0.0326)
    checks.append(("tamper_swapped_columns_rejected", len(validate_layer(t)[0]) > 0))
    t = copy.deepcopy(LAYERS["1913"])
    t["conv"].remove("prorata")
    checks.append(("tamper_missing_prorata_rejected",
                   any("missing_convention:prorata" in x for x in validate_layer(t)[0])))
    for name, ok in checks:
        print(f"CHECK1933 {name} {'ok' if ok else 'FAIL'}")
    print(f"CHECK1933 all {sum(ok for _, ok in checks)}/{len(checks)} checks passed")
    assert all(ok for _, ok in checks)
    print("TRIALS1933 design_only=1 template_fields=13 dual_columns=2 layers_backfilled=3 (1908/1903/1913, numbers transcribed from 1928 output.txt); no new data, no upstream code executed; new_param_search=0; does not change any pass/fail judgment, no threshold scan, no split-half change; industry口径未核实; descriptive only, no pass claim")

if __name__ == "__main__":
    main()
