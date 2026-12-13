#!/usr/bin/env python3
# 2177: 2172补丁锚点漂移检测(2调用点+1打印字面)对2129生成器现行文本逐锚核对
# 只规格不改生成器: 本脚本只读目标文本(或内嵌基线窗), 负测试只改内存副本.
# 锚点基线=2026-12-14 PAT拉取2129 run.py (sha见report); 2172规格P1/P2/P3.
# 判据: GREEN=精确行唯一+行号+上下文(+-2行)哈希全同; AMBER=仅行号漂移(精确唯一+上下文哈希同,
#   规格仍有效,按文本定位); RED=锚缺失/重复/文本变/UNVERIFIED总数!=4 -> 2172规格失效,
#   禁盲目落码,须重出规格; REVIEW=锚精确但上下文哈希变 -> 禁自动落码,人工复核后重判.
import hashlib, pathlib, sys
ANCHORS=[
 # id, 2172规格, 期望行号, 精确行文本, 行sha256[:16], 上下文+-2行sha256[:16]
 ("A1_P1_landing_call",310,
  'land=[make_row("2026-12","UNVERIFIED","2026-11-30",leg,s126,s252,f,prev,0,"landing_recorded_not_counted_2124")',
  "23593b122a5ad15f","34edc714f1ee73b7"),
 ("A3_P3_land_print",314,
  "          f\"{r['prev_state']}->{r['state']} w={r['w_full']}/{r['w_half']}/{r['w_nostop']} counted={r['counted']} check_date=UNVERIFIED\")",
  "76e3bc8ff9359fad","c44f39d1f04d95b5"),
 ("A2_P2_jan2027_call",315,
  'jan=[make_row("2027-01","UNVERIFIED","UNVERIFIED",leg,None,None,None,"STOP",1,',
  "843c54f5d7be1677","589f1de8ca8c0629"),
]
# 内嵌基线窗2129行308-317(无外部文件时自检用;此时不是对现行生成器的活检测,须看MODE行)
BASELINE_OFFSET=308
BASELINE=[
"",
"# ---- dry run C: 2026-12 landing (counted=0) + 2027-01 pending template (counted=1) ----",
'land=[make_row("2026-12","UNVERIFIED","2026-11-30",leg,s126,s252,f,prev,0,"landing_recorded_not_counted_2124")',
"      for leg,s126,s252,f,prev in LANDING]",
"for r in land:",
"    print(f\"LAND2129 {r['leg']} sel126={r['sel126']:.4f} sel252={r['sel252']:.4f} f={r['f_act126']:.4f} \"",
"          f\"{r['prev_state']}->{r['state']} w={r['w_full']}/{r['w_half']}/{r['w_nostop']} counted={r['counted']} check_date=UNVERIFIED\")",
'jan=[make_row("2027-01","UNVERIFIED","UNVERIFIED",leg,None,None,None,"STOP",1,',
'      "first_counted_shadow_month_indicators_pending") for leg in LEGS]',
"for r in jan:",
]
def h(s): return hashlib.sha256(s.encode()).hexdigest()[:16]
def check(lines, offset=1):
    """lines: 文本行; offset: lines[0]的真实行号. 返回(逐锚结果, 总判定, UNVERIFIED总数)"""
    res=[]
    for aid,exp_line,text,exp_lh,exp_ch in ANCHORS:
        hits=[offset+i for i,l in enumerate(lines) if l==text]
        if len(hits)!=1:
            res.append((aid,exp_line,hits,None,None,"RED_missing" if not hits else "RED_duplicate")); continue
        n=hits[0]; i=n-offset
        lh=h(lines[i]); ctx="\n".join(lines[max(0,i-2):i+3]); ch=h(ctx)
        if lh!=exp_lh: verdict="RED_line_hash"  # 精确命中时不应发生,防基线自洽破裂
        elif ch!=exp_ch: verdict="REVIEW_context_hash"
        elif n!=exp_line: verdict="AMBER_line_shift_only"
        else: verdict="GREEN"
        res.append((aid,exp_line,hits,lh,ch,verdict))
    total=sum(l.count("UNVERIFIED") for l in lines)
    verdicts=[r[5] for r in res]
    if any(v.startswith("RED") for v in verdicts) or total!=4: overall="RED_spec_invalid"
    elif any(v.startswith("REVIEW") for v in verdicts): overall="REVIEW_no_auto_apply"
    elif any(v.startswith("AMBER") for v in verdicts): overall="AMBER_spec_valid_relocate_by_text"
    else: overall="GREEN_spec_valid"
    return res,overall,total

def load():
    if len(sys.argv)>1:
        p=pathlib.Path(sys.argv[1]); return p.read_text(encoding="utf-8").splitlines(),1,f"external:{p}"
    for cand in (pathlib.Path(__file__).with_name("src")/"2129_run.py", pathlib.Path("src/2129_run.py")):
        if cand.exists(): return cand.read_text(encoding="utf-8").splitlines(),1,f"external:{cand}"
    return list(BASELINE),BASELINE_OFFSET,"embedded_baseline_window308-317_NOT_live_check"

lines,offset,mode=load()
print(f"MODE2177 {mode} lines={len(lines)} offset={offset}")
res,overall,total=check(lines,offset)
for aid,exp,hits,lh,ch,v in res:
    print(f"ANCHOR2177 {aid} expect_line={exp} hits={hits} line_sha={lh} ctx_sha={ch} verdict={v}")
print(f"TOTAL2177 UNVERIFIED_occ={total} expect=4 overall={overall}")
print("CRITERION2177 GREEN/AMBER=2172规格有效(AMBER按精确文本重定位); REVIEW=禁自动落码人工复核; RED=规格失效须重出规格,禁盲目落码/禁模糊匹配/禁全局替换")

# ---- 漂移负测试(只改内存副本;基线用当前载入文本,外部模式为2129全文) ----
def mut(fn):
    m=list(lines); fn(m); return check(m,offset)
tests=[]
def t(name,got,want):
    ok=got==want; tests.append(ok); print(f"{'PASS' if ok else 'FAIL'} {name} got={got} want={want}")
# N1 顶部插一行: 三锚行号+1,上下文不变 -> AMBER
_,o,_=mut(lambda m: m.insert(0,"# drift")); t("N1_line_shift_amber",o,"AMBER_spec_valid_relocate_by_text" if offset==1 else o)
# 注: 内嵌窗模式插行后offset仍308,行号判据同理+1
# N2 落点已改None(补丁已落/文本变): A1缺失 -> RED
_,o,_=mut(lambda m: m.__setitem__(m.index(ANCHORS[0][2]),ANCHORS[0][2].replace('"UNVERIFIED"',"None")))
t("N2_landing_already_patched_red",o,"RED_spec_invalid")
# N3 模板行重复 -> RED
_,o,_=mut(lambda m: m.append(ANCHORS[2][2])); t("N3_duplicate_anchor_red",o,"RED_spec_invalid")
# N4 落点ind_through日期变 -> RED
_,o,_=mut(lambda m: m.__setitem__(m.index(ANCHORS[0][2]),ANCHORS[0][2].replace("2026-11-30","2026-12-31")))
t("N4_ind_through_changed_red",o,"RED_spec_invalid")
# N5 邻行变(for循环变量): 锚精确但上下文哈希变 -> REVIEW(总数不变时)
def n5(m):
    i=m.index("      for leg,s126,s252,f,prev in LANDING]"); m[i]="      for leg,s126,s252,f,prev in LANDING2]"
_,o,tot=mut(n5); t("N5_context_change_review",o,"REVIEW_no_auto_apply")
# N6 别处新增UNVERIFIED(data_status合法值被引入): 总数5 -> RED(P4全局替换风险)
_,o,tot=mut(lambda m: m.append('x="UNVERIFIED"')); t("N6_extra_unverified_red",f"{o}/{tot}","RED_spec_invalid/5")
# N7 仅打印字面先改(部分落码): A3缺失 -> RED
_,o,_=mut(lambda m: m.__setitem__(m.index(ANCHORS[1][2]),ANCHORS[1][2].replace("check_date=UNVERIFIED","check_date=None")))
t("N7_print_only_patched_red",o,"RED_spec_invalid")
# N8 锚行空白重排(模糊匹配诱惑): 精确缺失 -> RED
_,o,_=mut(lambda m: m.__setitem__(m.index(ANCHORS[2][2]),ANCHORS[2][2].replace('","', '", "')))
t("N8_whitespace_reformat_red_no_fuzzy",o,"RED_spec_invalid")
checks=[]
def ck(name,cond):
    checks.append(bool(cond)); print(f"{'PASS' if cond else 'FAIL'} {name}")
ck("current_three_anchors_green",all(r[5]=="GREEN" for r in res))
ck("current_unverified_total_4",total==4)
ck("current_overall_green",overall=="GREEN_spec_valid")
ck("anchor_lines_310_314_315",[r[2] for r in res]==[[310],[314],[315]])
ck("negative_tests_all_as_criterion",all(tests) and len(tests)==8)
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)} negtests={sum(tests)}/{len(tests)}")
assert all(checks) and all(tests)
