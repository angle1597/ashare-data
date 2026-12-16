#!/usr/bin/env python3
"""5239 classify误诊锚判别表审计(续5234): 436/250/216/91416四锚两两可分性
与验收失败定位顺序. 只记录不改源不分类, formal_pass=0, 新增试验0.
锚数从5234本地文件(report.md/output.txt/run.py)正则读出并断言互洽,
再纯算术复算两两差/比/可分性、次级判别量、条件期望表、定位顺序决策树.
不读源数据/源码, 不运行classify/finalize, 不改HELPER_TODO.
前提沿5234: 12月raw冻结16643行快照; 快照变则四锚全失效须重算."""
import itertools, re
from pathlib import Path

base = Path(__file__).resolve().parent.parent / "5234_task"
rep = (base / "report.md").read_text(encoding="utf-8")
out = (base / "output.txt").read_text(encoding="utf-8")
src = (base / "run.py").read_text(encoding="utf-8")

def grab(pat, text, name):
    m = re.search(pat, text)
    assert m, f"5234文件中未找到{name}: {pat}"
    return int(m.group(1).replace(",", ""))

# ---- 从5234文件读锚数(三处交叉) ----
CL_ALL = grab(r"CL_ALL, CL_EM, CL_CN = (\d+),", src, "CL_ALL")          # 436
CL_EM  = grab(r"CL_ALL, CL_EM, CL_CN = \d+, (\d+),", src, "CL_EM")     # 220 正确A
CL_CN  = grab(r"CL_ALL, CL_EM, CL_CN = \d+, \d+, (\d+)", src, "CL_CN") # 216
B_CL   = grab(r"B_CL, B_CONTRACT, B_INCREASE = (\d+),", src, "B_CL")   # 250
RAW    = grab(r"RAW, EM, CN = (\d+),", src, "RAW")
MONTHLY = grab(r"MONTHLY_ROWS, YEARLY_ROWS = (\d+),", src, "MONTHLY_ROWS")  # 45598
CONCAT_BAD = grab(r"concat=(\d+) vs月合计45818", out, "91416")          # finalize未修
CONCAT_OK  = grab(r"concat=(\d+) 年分片合计=45818", out, "45818")
SPILL_1217 = grab(r"DEC_SPILL_1217, DEC_GAP_1201_06 = (\d+),", src, "12-17行数")
CONTRACT = {  # contract/increase/other 次级判别量(5234明细②)
    "A220": (grab(r"CONTRACT_EM, CONTRACT_CN = (\d+),", src, "contract_em"),
             grab(r"INCREASE_EM, INCREASE_CN = (\d+),", src, "increase_em")),
    "cn216": (grab(r"CONTRACT_EM, CONTRACT_CN = \d+, (\d+)", src, "contract_cn"),
              grab(r"INCREASE_EM, INCREASE_CN = \d+, (\d+)", src, "increase_cn")),
    "B250": (grab(r"B_CL, B_CONTRACT, B_INCREASE = \d+, (\d+),", src, "B_contract"),
             grab(r"B_CL, B_CONTRACT, B_INCREASE = \d+, \d+, (\d+)", src, "B_increase")),
    "C436": (grab(r"contract=(\d+)", src, "C_contract"), grab(r"increase=(\d+)", src, "C_increase")),
}
# 5234 report.md中四锚字面出现(交叉核对, 缺一即停)
for tok in ("436", "250", "216", "91,416"):
    assert tok in rep, f"5234 report缺锚{tok}"
assert (CL_ALL, CL_EM, CL_CN, B_CL, CONCAT_BAD, CONCAT_OK) == (436, 220, 216, 250, 91416, 45818)
assert CL_EM + CL_CN == CL_ALL and CONCAT_BAD == (MONTHLY + CL_EM) + MONTHLY
assert CONCAT_OK == MONTHLY + CL_EM and SPILL_1217 == B_CL  # 250同数异义, 见下
print(f"INPUT 5234读数 raw={RAW} A正确={CL_EM} 四误诊锚 C双源全留={CL_ALL} B跨源去重={B_CL} "
      f"只留cninfo={CL_CN} finalize未修concat={CONCAT_BAD} (正确concat/年合计={CONCAT_OK}, 月合计旧={MONTHLY})")
print("ANCHOR 三文件交叉断言通过(436=220+216; 91416=(45598+220)+45598; 45818=45598+220)")

anchors = {"436_C双源": CL_ALL, "250_B去重": B_CL, "216_cnonly": CL_CN, "91416_finalize未修": CONCAT_BAD}
print("\n== PAIR 四锚两两可分性(差=|a-b|, 比=max/min, 半间隙=容差上限, 超此两锚判别区间重叠) ==")
for (na, a), (nb, b) in itertools.combinations(anchors.items(), 2):
    print(f"PAIR {na} vs {nb}: 差={abs(a-b)} 比={max(a,b)/min(a,b):.4f}x 半间隙={abs(a-b)/2:.1f} "
          f"相对差={abs(a-b)/min(a,b)*100:.2f}%")
print("PAIR 读法: 436/250/216同为12月classified量级(百位), 两两差34~220; 91416为全期concat量级(万位), "
      "与前三差>=90980/比>=209x, 数值上不可能混淆, 唯一风险是字段串位(把concat当classified或反之), 故定位第0步先核字段出处")

print("\n== VS正确值 可分性(验收真正要分的是误诊锚 vs 正确值, 非锚间互分) ==")
for name, v, ok in [("436_C", CL_ALL, CL_EM), ("250_B", B_CL, CL_EM), ("216_cn", CL_CN, CL_EM),
                    ("91416_finalize", CONCAT_BAD, CONCAT_OK)]:
    print(f"VS {name}={v} vs正确{ok}: 差={v-ok:+d} 比={v/ok:.4f}x 半间隙={abs(v-ok)/2:.1f} "
          f"相对差={abs(v-ok)/ok*100:.2f}%")
print("VS 结论: 最脆弱=216 vs 220仅差4(1.82%, 半间隙2): 验收容差只要>=2行或raw快照漂移出>=4行分类差, "
      "216与220即不可分; 次脆弱250 vs 220差30(半间隙15); 436差216、91416差45598最稳. 故验收必须整数精确零容差(沿5234)")

print("\n== SECOND 次级判别量 contract/increase/other(主锚撞值/近值时靠什么分) ==")
tot = {"A220": CL_EM, "cn216": CL_CN, "B250": B_CL, "C436": CL_ALL}
for k, (c, i) in CONTRACT.items():
    print(f"SECOND {k}: classified={tot[k]} contract={c} increase={i} other={tot[k]-c-i}")
assert CONTRACT["A220"] == CONTRACT["cn216"] == (34, 35)
print("SECOND 关键: A220与cn216的contract/increase同为34/35完全相同, 仅other 151 vs 147差4; "
      "即次级量救不了216/220之分, 只能靠classified总数精确值+参与分类源标记(em8340/cn8303行, 未核实字段名)定位")
print("SECOND B250靠contract 38(≠34)+other177可与A双重确认; C436靠contract68/increase70双倍最易确认; "
      "increase仅C异常(70), 对A/cn/B三者无判别力(同35)")

print("\n== ALIAS 同数异义/近邻撞值(误诊的误诊) ==")
print(f"ALIAS 250同数异义: B方案classified=250 与 12-17单日raw行数={SPILL_1217} 同值; "
      "看到250先核字段是classified计数还是notice_date=12-17行数, 否则会把缺口溢出误判成误用B")
print(f"ALIAS 436-216={CL_ALL-CL_CN}恰为正确A值; 250-216={B_CL-CL_CN}恰为contract值: "
      "差值本身撞正确数, 禁止拿差值当计数读")
for near, why in [(91196, "无12月时未修concat=2x45598"), (91636, "修后连跑叠层=2x45818"),
                  (137234, "未修第2跑concat=45818+91416")]:
    print(f"ALIAS 91416近邻 {near}({why}): 差={CONCAT_BAD-near:+d} 相对{abs(CONCAT_BAD-near)/near*100:.3f}% "
          f"-> 区分靠12月是否已入档+第几跑, 不能只看万位量级")

print("\n== COND 条件期望表: 上游classified错时下游concat锚随之平移(91416只在上游=220时成立) ==")
print("COND 行=12月classified情景, 列=finalize状态; 月合计=45598+x, 未修1跑=月合计+45598, 未修2跑=月合计+未修1跑")
for name, x in [("cn216", CL_CN), ("A220正确", CL_EM), ("B250", B_CL), ("C436", CL_ALL)]:
    m = MONTHLY + x; u1 = m + MONTHLY; u2 = m + u1
    print(f"COND {name} x={x}: 修后年合计={m} 未修1跑concat={u1} 未修2跑concat={u2}")
print("COND 读法: cn216+未修=91412与91416仅差4(同216/220脆弱性传导到下游); C436+未修=91632与2x45818=91636仅差4; "
      "故下游看到~91416/91636不能反推上游对错, 必须先定位上游classified再判finalize, 顺序不可逆")

print("\n== ORDER 验收失败定位顺序决策树(上游先行, 每步整数精确, 任一命中即停在该层修, 不越层猜) ==")
steps = [
    "0 字段+快照: 先核读的是哪个字段(classified月计数/concat年合计/单日行数, 防250同数异义与91416串位), "
    f"再核raw={RAW}(em8340+cn8303)冻结; raw已变=>四锚全作废, 按新快照重算(5234前提), 不判修复失败",
    "1 防崩层(①守卫): parse崩溃>0或missing>0或em行出现display_time => 停在①, 此时classified无产物/不可信, 不看436/250/216",
    "2 口径层(②过滤)看12月classified: =436=>C双源未过滤; =250=>误用B去重(先排除12-17行数字段); "
    "=216=>只留cninfo(与220仅差4, 必须同时核参与分类源行数em8340/cn8303, contract/increase同34/35帮不上忙); "
    "=220但contract!=34或increase!=35=>match/过滤回归; 皆非=>回第0步核快照, 仍非=>新回归, 记录不凑数",
    "3 入档层(③改名/coverage): classified对但coverage非72行/202612行非16643+220/出现'12.par'/历史71行diff!=0 "
    "=> 停在③; 月合计应=45818, 若=45814/45848/46034则其实是上游216/250/436传导, 回第2步",
    "4 finalize层(④glob): 前三层全对后看concat/年合计: =45818且2026年6347=>④过; =91416=>glob未修(1跑); "
    "=91196=>12月未入档就跑finalize; =91636=>修后口径下连跑叠层; =137234=>未修第2跑; "
    "≈91412/91632(差4)=>上游216/436+未修叠加, 回第2步先修上游再重判④",
    "5 幂等层: classify/finalize同快照各连跑2次diff=0; 第2跑数变(91636/137234)回第4步, 输入被upsert改动回第0步",
    "6 缺口层: 以上全过仍查notice 12-01..06=0行/missing止日2026-11-30/632纸面0/30 HOLD; 全过只证计数链, 不解除HOLD",
]
for s in steps:
    print(f"ORDER {s}")
print("ORDER 原则: 上游错会平移下游锚(COND表), 故严格0->6顺序、命中即停; 禁止从91416反推口径、"
      "禁止放宽容差救216/220、禁止换分半/扫阈值(报告门槛沿5234)")

print(f"\nSUMMARY formal_pass=0 四锚436/250/216/91416两两差34~91200, 与正确值220/45818差分别为+216/+30/-4/+45598, "
      "最脆弱216 vs 220差4且contract/increase同34/35无次级判别力, 250与12-17行数同数异义, "
      "91416仅上游=220时成立(上游216/436时平移为91412/91632), 定位顺序0字段快照->1防崩->2口径->3入档->4finalize->5幂等->6缺口, "
      "632纸面0/30 HOLD 只记录不改源不分类")
