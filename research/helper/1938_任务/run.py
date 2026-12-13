#!/usr/bin/env python3
# 1938: template citation drill - backfill ONE new layer into v1933 template.
# New layer: via-E1 path M1->E1->E2 (not backfilled in 1933: 1908/1903-via-M2/1913).
# Source numbers transcribed verbatim below from ~/workspace/1903_task/output.txt
# (DECOMP1903 M1_to_E1 / E1_to_E2 / M1_to_E2) and ~/workspace/1913_task/output.txt
# (PATH1913 via_E1, first-step gap 0.0534). No data read, no upstream code executed.
# Design only: no judgment change, no pass claim. Industry口径未核实.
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

# Verbatim source lines (1903_task/output.txt; 1913 PATH line repeats same steps)
SOURCE_LINES = [
"DECOMP1903 M1_to_E1 L_lower_pp=0.0972 U_upper_pp=0.1035 width_change_pp=0.2007 mid_shift_pp=+0.0032 symmetric_2min_pp=0.1944 asym_excess_pp=0.0063 asym_share_of_width_change=0.0314",
"DECOMP1903 E1_to_E2 L_lower_pp=0.0959 U_upper_pp=0.1317 width_change_pp=0.2276 mid_shift_pp=+0.0179 symmetric_2min_pp=0.1918 asym_excess_pp=0.0358 asym_share_of_width_change=0.1573",
"DECOMP1903 M1_to_E2 L_lower_pp=0.1931 U_upper_pp=0.2352 width_change_pp=0.4283 mid_shift_pp=+0.0210 symmetric_2min_pp=0.3862 asym_excess_pp=0.0421 asym_share_of_width_change=0.0983",
"PATH1913 via_E1 step1 lower_pp=0.0972 upper_pp=0.1035 sym_2L_pp=0.1944; step2 lower_pp=0.0959 upper_pp=0.1317 sym_2L_pp=0.1918; total sym_2L_pp=0.3862",
"PATH1913 first_step_symmetric_gap_viaM2_minus_viaE1_pp=+0.0534 (total-endpoint paths incl. proxy moves; bias-only alternative intermediate not computed, 未核实; step allocation is intermediate-dependent, cf. 1893 alt-book drift gap 0.0856pp at width level)",
]

FILLED = """【双列附表回填 v1933模板 / 1938新层：经E1中间步 M1->E1->E2】
双列声明（原文，沿1928）：绑定端主账 (预声明; 禁止事后换约定救结论); 双列并列: 主账对称=2*L_binding, 自有min对称=2min(L,U), 份额只按主账列计。两列必须并列出现，缺自有min列即报错；禁止只报一列而不声明口径。
字段1 主张与端点 claim_endpoints：M1->E2对称部按经E1两步拆分；起点M1 -> 终点E2，对称部0.3862pp（公布锚点，1903 DECOMP1903 M1_to_E2）。
字段2 中间构造 intermediate：E1（1898五构造之一、1903预设路径I中间步，非事后挑选作主账；备选M2见字段10）。
字段3 逐步双列 steps_dual：步1 M1->E1 L=0.0972 U=0.1035 主账对称=0.1944 自有min对称=0.1944 双列差=0.0000 宽=0.2007 非对称=0.0063 份额=50.34%；步2 E1->E2 L=0.0959 U=0.1317 主账对称=0.1918 自有min对称=0.1918 双列差=0.0000 宽=0.2276 非对称=0.0358 份额=49.66%（pp/笔，份额除外）。
字段4 总计恒等 total_identity：L和0.1931=总L0.1931、U和0.2352=总U0.2352、主账和0.3862=总主账0.3862，自有min和0.3862＋交叉配对残差0.0000=总主账0.3862（容差0.0002pp）。
字段5 绑定端 binding_end：下端（总L0.1931<总U0.2352）；两步自身min均在下端、与总计绑定端一致，双列重合为同侧绑定数值结果（两步L<U），非结构保证的一般结论。
字段6 约定集 conventions：own_min 0.1944/0.1918；seq_step1_first 0.1944/0.1918；seq_step2_first 0.1944/0.1918；shapley 0.1944/0.1918；binding_primary 0.1944/0.1918；prorata 0.1810/0.2052（按步宽比例分总主账，本脚本实算）。
字段7 约定全距 convention_range：步1 0.1810..0.1944pp（宽0.0134pp）、步2 0.1918..0.2052pp（宽0.0134pp）；主账值均在全距内。
字段8 主约定预声明 primary_predeclared：绑定端主账（预声明；禁止事后换约定救结论）；双列并列口径同顶部双列声明原文。
字段9 交叉配对残差 cross_pairing_residual：残差=总主账0.3862−自有min和0.3862=0.0000pp；双列重合仍列残差值0.0000pp（容差0.0002pp内，非强制单列情形）。
字段10 备选中间步 alt_intermediate：换M2中间步步1主账0.2478pp、步2主账0.1384pp（1933已回填1903层）；第一步差 viaM2−viaE1=+0.0534pp（1913 PATH1913）。
字段11 标签纯度 label_purity：步1/步2均捆绑代理移动与偏差侧成分（total-endpoint路径，含proxy moves，1913明示），非纯来源，禁止因果措辞；偏差侧单独备选中间步未计算=未核实。
字段12 外推标记 extrapolation：偏差标定于有标签234笔（全2015年前IPO）、套用于无标签351笔（95.16%≥2016年IPO），纯算术外推；行业口径未核实（无真行业核实前此标记不得删除）。
字段13 判定防火墙 judgment_firewall：附表只描述分配不唯一性；不改变任何过线/不过线判定，不扫阈值，不挑构造，不换分半，不宣称过线。
强制引用句：「经E1中间步、绑定端主账(双列: 主账对称/自有min对称): M1->E1 0.1944/0.1944pp(50.34%)、E1->E2 0.1918/0.1918pp(49.66%); 约定全距步1 0.1810..0.1944pp; 交叉配对残差0.0000pp双列重合仍列; 换中间步敏感性见附表; 行业口径未核实」"""

TOL = 0.0002
CONVS = ["own_min", "seq_step1_first", "seq_step2_first", "shapley", "binding_primary", "prorata"]

def parse_source():
    def grab(pat):
        m = re.search(pat, "\n".join(SOURCE_LINES)); assert m, pat
        return float(m.group(1))
    steps = [("M1->E1", grab(r"M1_to_E1 L_lower_pp=([\d.]+)"), grab(r"M1_to_E1 .*U_upper_pp=([\d.]+)")),
             ("E1->E2", grab(r"E1_to_E2 L_lower_pp=([\d.]+)"), grab(r"E1_to_E2 .*U_upper_pp=([\d.]+)"))]
    total = (grab(r"M1_to_E2 L_lower_pp=([\d.]+)"), grab(r"M1_to_E2 .*U_upper_pp=([\d.]+)"),
             grab(r"M1_to_E2 .*symmetric_2min_pp=([\d.]+)"))
    gap = grab(r"first_step_symmetric_gap_viaM2_minus_viaE1_pp=\+([\d.]+)")
    return steps, total, gap

def build_layer():
    steps, total, gap = parse_source()
    tM = total[2]; rows = []
    for name, L, U in steps:
        main = round(2 * L, 4); own = round(2 * min(L, U), 4)
        rows.append(dict(name=name, L=L, U=U, main=main, own=own,
                         share=round(100 * main / tM, 2), width=round(L + U, 4)))
    widths = [r["width"] for r in rows]
    prorata = [round(tM * w / sum(widths), 4) for w in widths]
    conv = {c: [r["main"] for r in rows] for c in CONVS[:-1]}
    conv["prorata"] = prorata
    rng = [(min(conv[c][i] for c in CONVS), max(conv[c][i] for c in CONVS)) for i in range(2)]
    return dict(rows=rows, total=total, binding="lower", conv=conv, rng=rng,
                claimed_resid=0.0, alt_gap=gap)

def validate(d):
    e = []
    for s in d["rows"]:
        if s["own"] is None:
            e.append("missing_ownmin_column:" + s["name"]); continue
        bind = s["L"] if d["binding"] == "lower" else s["U"]
        if abs(s["main"] - 2 * bind) > TOL: e.append("main_not_2Lbinding:" + s["name"])
        if abs(s["own"] - 2 * min(s["L"], s["U"])) > TOL: e.append("ownmin_not_2min:" + s["name"])
    tL, tU, tM = d["total"]
    if abs(sum(s["L"] for s in d["rows"]) - tL) > TOL: e.append("identity_L_open")
    if abs(sum(s["U"] for s in d["rows"]) - tU) > TOL: e.append("identity_U_open")
    if abs(sum(s["main"] for s in d["rows"]) - tM) > TOL: e.append("identity_main_open")
    resid = round(tM - sum(s["own"] or 0 for s in d["rows"]), 4)
    if abs(d["claimed_resid"] - resid) > TOL: e.append("claimed_residual_mismatch")
    if abs(sum(s["share"] for s in d["rows"]) - 100) > 0.02: e.append("share_sum_not_100")
    for c in CONVS:
        if c not in d["conv"]: e.append("missing_convention:" + c)
    for i, s in enumerate(d["rows"]):
        if not (d["rng"][i][0] - TOL <= s["main"] <= d["rng"][i][1] + TOL):
            e.append("main_outside_range_step%d" % (i + 1))
    return e, resid

def filled_errors(text):
    e = []
    if [int(m) for m in re.findall(r"^字段(\d+) ", text, flags=re.M)] != list(range(1, 14)):
        e.append("fields_not_13_in_order")
    for s in ["主账对称=2*L_binding", "自有min对称=2min(L,U)", "份额只按主账列计", "预声明", "行业口径未核实"]:
        if s not in text: e.append("missing:" + s)
    return e

def main():
    print("===1938 TEMPLATE_CITATION_DRILL (v1933 template, new via-E1 layer backfill; design only)===")
    print("SOURCE1938 1903_task/output.txt DECOMP1903 M1_to_E1/E1_to_E2/M1_to_E2 + 1913_task/output.txt PATH1913 (transcribed verbatim in SOURCE_LINES)")
    for l in SOURCE_LINES: print("SRC1938 " + l)
    d = build_layer(); errs, resid = validate(d)
    gaps = [round(r["main"] - r["own"], 4) for r in d["rows"]]
    print(f"BACKFILL1938[viaE1] steps={[(r['name'], r['L'], r['U'], r['main'], r['own'], r['share']) for r in d['rows']]} total={d['total']} dual_gaps_pp={gaps} residual_pp={resid:.4f} prorata={d['conv']['prorata']} range={d['rng']} alt_gap_pp={d['alt_gap']} errors={errs}")
    print("FILLED1938_BEGIN"); print(FILLED); print("FILLED1938_END")
    checks = []
    checks.append(("template_fields_13_in_order",
                   [int(m) for m in re.findall(r"^字段(\d+) ", TEMPLATE, flags=re.M)] == list(range(1, 14))))
    checks.append(("template_dual_declaration_complete",
                   all(s in TEMPLATE for s in ["主账对称=2*L_binding", "自有min对称=2min(L,U)", "份额只按主账列计", "缺自有min列即报错"])))
    checks.append(("filled_fields_13_and_markers", filled_errors(FILLED) == []))
    checks.append(("source_steps_parsed_0.0972_0.1035_0.0959_0.1317",
                   [(r["L"], r["U"]) for r in d["rows"]] == [(0.0972, 0.1035), (0.0959, 0.1317)]))
    checks.append(("layer_validate_errors_empty", errs == []))
    checks.append(("dual_gaps_zero_residual_zero", gaps == [0.0, 0.0] and resid == 0.0))
    checks.append(("shares_50.34_49.66_sum100", [r["share"] for r in d["rows"]] == [50.34, 49.66]))
    checks.append(("conventions_six_prorata_0.1810_0.2052",
                   list(d["conv"]) == CONVS and d["conv"]["prorata"] == [0.181, 0.2052]))
    checks.append(("range_step1_0.1810_0.1944_contains_main", d["rng"][0] == (0.181, 0.1944)))
    checks.append(("alt_intermediate_gap_0.0534", abs(d["alt_gap"] - 0.0534) < 1e-9
                   and abs((0.2478 - d["rows"][0]["main"]) - 0.0534) < 1e-9))
    checks.append(("filled_numbers_match_computed",
                   all(s in FILLED for s in ["0.1944/0.1944pp(50.34%)", "0.1918/0.1918pp(49.66%)",
                                             "0.1810..0.1944pp", "残差0.0000pp", "+0.0534pp"])))
    checks.append(("industry_unverified_in_filled_twice", FILLED.count("行业口径未核实") >= 2))
    rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
    rep = open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
    print(f"VALIDATE1938[report] template_verbatim={TEMPLATE in rep} filled_verbatim={FILLED in rep}")
    checks.append(("report_embeds_template_verbatim", TEMPLATE in rep))
    checks.append(("report_embeds_filled_verbatim", FILLED in rep))
    t = copy.deepcopy(d); t["rows"][0]["own"] = None
    checks.append(("tamper_missing_ownmin_rejected", any("missing_ownmin" in x for x in validate(t)[0])))
    t = copy.deepcopy(d); t["rows"][0]["main"] = 0.2044
    checks.append(("tamper_main_altered_rejected", len(validate(t)[0]) > 0))
    t = copy.deepcopy(d); t["claimed_resid"] = 0.0326
    checks.append(("tamper_residual_falsified_rejected", any("claimed_residual" in x for x in validate(t)[0])))
    t = copy.deepcopy(d); del t["conv"]["prorata"]
    checks.append(("tamper_missing_prorata_rejected", any("missing_convention:prorata" in x for x in validate(t)[0])))
    broken = "\n".join(l for l in FILLED.splitlines() if not l.startswith("字段9 "))
    checks.append(("tamper_filled_field9_removed_detected", len(filled_errors(broken)) > 0))
    checks.append(("tamper_industry_marker_removed_detected",
                   len(filled_errors(FILLED.replace("行业口径未核实", "行业口径已核"))) > 0))
    print("NOTE1938 main/own columns coincide this layer (both steps L<U), so a pure column-swap is numerically undetectable here; swap drill not claimed (未核实边界, 沿1933适用边界)")
    for name, ok in checks: print(f"CHECK1938 {name} {'ok' if ok else 'FAIL'}")
    print(f"CHECK1938 all {sum(ok for _, ok in checks)}/{len(checks)} checks passed")
    assert all(ok for _, ok in checks)
    print("TRIALS1938 design_only=1 template=v1933 new_layers_backfilled=1 (viaE1 M1->E1->E2, source 1903/1913 output.txt transcribed); no new data, no upstream code executed; new_param_search=0; does not change any pass/fail judgment, no threshold scan, no split-half change; industry口径未核实; descriptive only, no pass claim")

if __name__ == "__main__":
    main()
