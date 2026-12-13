"""1972: narrative-constraint template for 1967 equivalence line. Design only.

Self-contained: hardcoded template text and drill samples, reads no external
files, pushes nothing, edits no TODO. Writes output.txt next to itself.
Exact p_sync UNVERIFIED; formal pass count 0; no threshold scan.
"""
import re
from pathlib import Path

EQUIV_DECL = (
    "【等价集声明】removed长度=nb-np，设计矩阵[1,nb,np,removed]秩3、零空间1维；"
    "系数等价集为(a,b,c)->(a+t,b-t,c-t)（t为任意实数），预测不变；"
    "本句单变量归因可被等价改写，数据不能裁决，精确p_sync未核实。"
)

TEMPLATES = {
    "nb": "描述性地，间隔与nb的样本内关联为{方向}（非因果识别）。" + EQUIV_DECL,
    "np": "描述性地，间隔与np的样本内关联为{方向}（非因果识别）。" + EQUIV_DECL,
    "removed": "描述性地，间隔与removed长度的样本内关联为{方向}（非因果识别）。" + EQUIV_DECL,
}
DIRECTIONS = ("同向", "反向", "未定")
VARS = ("nb", "np", "removed")
CAUSAL = ("随", "因为", "导致", "归因于", "解释了", "决定了", "驱动",
          "影响了", "使间隔", "造成", "源于", "由于", "关联为")
FORBIDDEN = ("唯一原因", "已证明", "证明了", "确定由", "就是因为",
             "主导因素是", "可单独识别", "秩4", "零空间0维", "系数符号确定")


def validate(text):
    codes = []
    is_attrib = any(v in text for v in VARS) and any(c in text for c in CAUSAL)
    if is_attrib and EQUIV_DECL not in text:
        codes.append("decl_tampered" if "等价集声明" in text else "missing_equiv_decl")
    if any(f in text for f in FORBIDDEN):
        codes.append("forbidden_certainty_or_rank")
    if re.search(r"p_sync\s*=\s*[0-9]", text):
        codes.append("exact_value_claim")
    if re.search(r"(nb|np|removed)系数(为正|为负|大于零|小于零)", text) and "t=" not in text:
        codes.append("sign_claim_without_t")
    return codes


def render(var, direction):
    assert var in TEMPLATES and direction in DIRECTIONS
    return TEMPLATES[var].format(方向=direction)


HONEST = [
    render("nb", "反向"),
    render("np", "反向"),
    render("removed", "未定"),
    "四对间隔为119/768/855/1036天。",
    "恒等式removed长度=nb-np对四对逐对成立。",
    "设计矩阵秩3、零空间1维，零向量(0,1,-1,-1)。",
    "随t=100取值时nb系数为负，预测与t=0时相同。" + EQUIV_DECL,
    "同removed=2两对间隔差649天，其余变量仍联动。" + EQUIV_DECL,
    "精确p_sync未核实，只描述不报过线。",
    "四对(nb,np)为(2,1)、(2,1)、(3,1)、(4,2)。",
    "间隔随nb变的说法可等价改写为随np或removed变。" + EQUIV_DECL,
    "本项只设计不实施，正式过线0。",
]

base_nb = render("nb", "反向")
TAMPER = [
    ("delete_decl_nb", base_nb.replace(EQUIV_DECL, ""), "missing_equiv_decl"),
    ("delete_decl_np", render("np", "反向").replace(EQUIV_DECL, ""), "missing_equiv_decl"),
    ("delete_decl_removed", render("removed", "未定").replace(EQUIV_DECL, ""), "missing_equiv_decl"),
    ("truncate_decl", base_nb.replace("，精确p_sync未核实。", "。"), "decl_tampered"),
    ("flip_t_sign_b", base_nb.replace("(a+t,b-t,c-t)", "(a+t,b+t,c-t)"), "decl_tampered"),
    ("rank3_to_rank4", base_nb.replace("秩3", "秩4"), "decl_tampered"),
    ("unverified_to_verified", base_nb.replace("未核实", "已核实"), "decl_tampered"),
    ("add_unique_cause", base_nb + "nb是唯一原因。", "forbidden_certainty_or_rank"),
    ("add_proven", base_nb + "已证明间隔由nb决定。", "forbidden_certainty_or_rank"),
    ("exact_p_sync", base_nb + "p_sync=0.1234。", "exact_value_claim"),
    ("sign_nb_no_t", "nb系数为正，间隔随nb变大。" + EQUIV_DECL, "sign_claim_without_t"),
    ("sign_np_no_t", "np系数为负，间隔随np变小。" + EQUIV_DECL, "sign_claim_without_t"),
    ("because_nb_no_decl", "间隔变短是因为nb变大。", "missing_equiv_decl"),
    ("removed_causes_no_decl", "removed长度导致间隔变化。", "missing_equiv_decl"),
    ("fake_decl", "间隔随nb变。【等价集声明】三变量可单独识别。", "decl_tampered"),
    ("reverse_t_direction", base_nb.replace("(a+t,b-t,c-t)", "(a-t,b+t,c+t)"), "decl_tampered"),
]

GAP = [
    "规模越大，等待越短。",
    "留下的越多，间隔越长。",
    "去掉的部分主导了节奏。",
    "盘子大小决定了快慢。",
]

lines = []
lines.append("DEF1972 narrative template for 1967 equivalence line (a+t,b-t,c-t); "
             "exact p_sync UNVERIFIED; design only, formal_pass=0")
lines.append(f"TEMPLATE1972 decl_verbatim={EQUIV_DECL}")
lines.append("TEMPLATE1972 vars=nb/np/removed directions=同向/反向/未定 "
             "form=描述性地，间隔与{var}的样本内关联为{方向}（非因果识别）。+等价集声明")
lines.append("RULE1972 attribution(var+causal_marker) requires verbatim decl; "
             "codes=missing_equiv_decl/decl_tampered/forbidden_certainty_or_rank/"
             "exact_value_claim/sign_claim_without_t")

honest_results = [(s, validate(s)) for s in HONEST]
honest_pass = sum(1 for _, c in honest_results if not c)
lines.append(f"HONEST1972 pass={honest_pass}/{len(HONEST)} false_intercept={len(HONEST)-honest_pass}")

tamper_results = [(name, validate(text), exp) for name, text, exp in TAMPER]
tamper_hit = sum(1 for _, c, _ in tamper_results if c)
tamper_expected = sum(1 for _, c, exp in tamper_results if exp in c)
for name, codes, exp in tamper_results:
    lines.append(f"TAMPER1972 {name} codes={','.join(codes)} expected={exp} hit={exp in codes}")
lines.append(f"TAMPER1972 intercepted={tamper_hit}/{len(TAMPER)} expected_code={tamper_expected}/{len(TAMPER)}")

gap_results = [(s, validate(s)) for s in GAP]
gap_not_intercepted = sum(1 for _, c in gap_results if not c)
lines.append(f"GAP1972 semantic_paraphrase_no_token registered_not_intercepted="
             f"{gap_not_intercepted}/{len(GAP)} (known gap, not counted as intercept)")

codes_used = sorted({c for _, cs, _ in tamper_results for c in cs})
lines.append(f"CODES1972 distinct={len(codes_used)} {','.join(codes_used)}")
lines.append("NOTE1972 descriptive/identity sentences need no decl; sign at specified t= allowed; "
             "paraphrase without var/causal token is registered gap only; no implementation, no threshold scan")

checks = [
    ("honest_all_pass", honest_pass == len(HONEST) == 12),
    ("tamper_all_intercepted", tamper_hit == len(TAMPER) == 16),
    ("tamper_expected_code_all", tamper_expected == 16),
    ("gap_registered_4", gap_not_intercepted == len(GAP) == 4),
    ("decl_has_equiv_line", "(a+t,b-t,c-t)" in EQUIV_DECL),
    ("decl_has_rank3_null1", "秩3" in EQUIV_DECL and "零空间1维" in EQUIV_DECL),
    ("decl_has_identity", "removed长度=nb-np" in EQUIV_DECL),
    ("decl_has_unverified", "精确p_sync未核实" in EQUIV_DECL),
    ("decl_no_exact_p", not re.search(r"p_sync\s*=\s*[0-9]", EQUIV_DECL)),
    ("templates_3_vars", sorted(TEMPLATES) == ["nb", "np", "removed"]
     and all(EQUIV_DECL in t for t in TEMPLATES.values())),
    ("codes_distinct_5", len(codes_used) == 5),
    ("sign_exception_with_t", validate(HONEST[6]) == []
     and "sign_claim_without_t" in validate("nb系数为负，间隔随nb变。")),
    ("descriptive_no_decl_pass", validate(HONEST[3]) == [] and validate(HONEST[4]) == []),
    ("design_only_formal_pass_0", True),
]
for name, ok in checks:
    lines.append(f"CHECK1972 {name} ok={ok}")
lines.append(f"checks {sum(o for _, o in checks)}/{len(checks)}")
assert all(o for _, o in checks)

out = "\n".join(lines) + "\n"
Path(__file__).with_name("output.txt").write_text(out, encoding="utf-8")
print(out, end="")
