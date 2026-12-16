#!/usr/bin/env python3
"""5244 classify216脆弱点源行数核对规格审计(续5239): em8340/cn8303源行数
与216/220判别组合表. 只记录不改源不分类, formal_pass=0, 新增试验0.
锚数从5229/5234/5239本地文件正则读出并交叉断言, 纯算术复算:
源行数判别力/四情景判别向量/参与行x classified组合矩阵/raw_rows歧义/
漂移容差阈值/最小核对规格. 不读源数据/源码, 不运行classify/finalize.
前提沿5234: 12月raw冻结16643行快照; 快照变则全表作废须重算."""
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
def read(d, f): return (root / d / f).read_text(encoding="utf-8")
r5229, o5229, s5229 = read("5229_task", "report.md"), read("5229_task", "output.txt"), read("5229_task", "run.py")
r5234, o5234, s5234 = read("5234_task", "report.md"), read("5234_task", "output.txt"), read("5234_task", "run.py")
r5239, o5239 = read("5239_task", "report.md"), read("5239_task", "output.txt")

def grab(pat, text, name):
    m = re.search(pat, text)
    assert m, f"前置文件中未找到{name}: {pat}"
    return int(m.group(1).replace(",", ""))

# ---- 锚: 5229实测源行数/分类源拆分 + 5234常量 + 5239脆弱点结论 ----
EM = grab(r"source=\{'em': (\d+),", o5229, "em源行数")
CN = grab(r"'cninfo': (\d+)\}", o5229, "cninfo源行数")
CL_EM_SRC = grab(r"by_source=\{'em': (\d+), 'cninfo': \d+\} by_category", o5229, "classified em拆分")
CL_CN_SRC = grab(r"by_source=\{'em': \d+, 'cninfo': (\d+)\} by_category", o5229, "classified cn拆分")
RAW, EM34, CN34 = (grab(r"RAW, EM, CN = (\d+),", s5234, "RAW"),
                   grab(r"RAW, EM, CN = \d+, (\d+),", s5234, "EM34"),
                   grab(r"RAW, EM, CN = \d+, \d+, (\d+)", s5234, "CN34"))
CL_ALL, CL_EM, CL_CN = (grab(r"CL_ALL, CL_EM, CL_CN = (\d+),", s5234, "CL_ALL"),
                        grab(r"CL_ALL, CL_EM, CL_CN = \d+, (\d+),", s5234, "CL_EM"),
                        grab(r"CL_ALL, CL_EM, CL_CN = \d+, \d+, (\d+)", s5234, "CL_CN"))
B_KEEP = grab(r"B_KEEP, B_REMOVED, B_EM, B_CN = (\d+),", s5234, "B保留行")
B_EM = grab(r"B_KEEP, B_REMOVED, B_EM, B_CN = \d+, \d+, (\d+),", s5234, "B_em")
B_CN = grab(r"B_KEEP, B_REMOVED, B_EM, B_CN = \d+, \d+, \d+, (\d+)", s5234, "B_cn")
B_CL = grab(r"B_CL, B_CONTRACT, B_INCREASE = (\d+),", s5234, "B_CL")
CON_EM = grab(r"CONTRACT_EM, CONTRACT_CN = (\d+),", s5234, "contract_em")
CON_CN = grab(r"CONTRACT_EM, CONTRACT_CN = \d+, (\d+)", s5234, "contract_cn")
INC_EM = grab(r"INCREASE_EM, INCREASE_CN = (\d+),", s5234, "increase_em")
INC_CN = grab(r"INCREASE_EM, INCREASE_CN = \d+, (\d+)", s5234, "increase_cn")
# 源标记字段名: 5229 run.py实测用df.source分组(5239标未核实, 本项以5229代码为据纠正)
assert "df.groupby('source')" in s5229 and "df.source.value_counts()" in s5229
assert "未核实字段名" in o5239 and "216" in r5239 and "220" in r5239
assert (EM, CN, RAW) == (8340, 8303, 16643) and EM + CN == RAW == EM34 + CN34
assert (CL_EM_SRC, CL_CN_SRC) == (CL_EM, CL_CN) == (220, 216) and CL_EM + CL_CN == CL_ALL == 436
assert B_KEEP == 9561 == B_EM + B_CN and (B_EM, B_CN, B_CL) == (8332, 1229, 250)
assert (CON_EM, CON_CN, INC_EM, INC_CN) == (34, 34, 35, 35)
print(f"INPUT 5229实测 source字段 em={EM} cninfo={CN} raw={RAW}; classified源拆分 em={CL_EM_SRC} cninfo={CL_CN_SRC} "
      f"合计={CL_ALL}; B保留={B_KEEP}(em{B_EM}+cn{B_CN}) classified={B_CL}")
print("ANCHOR 三代文件交叉断言通过(8340+8303=16643; 220+216=436; 8332+1229=9561; "
      "源标记字段名=source, 5229 run.py df.groupby('source')实测, 纠5239未核实标注)")

print("\n== SRC 源行数本身的判别力(em8340 vs cn8303) ==")
d_src, d_cl = EM - CN, CL_EM - CL_CN
print(f"SRC 参与行差={d_src} 比={EM/CN:.4f}x 相对差={d_src/CN*100:.2f}% 半间隙={d_src/2:.1f}; "
      f"classified差={d_cl} 相对差={d_cl/CL_CN*100:.2f}% 半间隙={d_cl/2:.1f}")
print(f"SRC 分类率 em={CL_EM}/{EM}={CL_EM/EM*100:.4f}% cn={CL_CN}/{CN}={CL_CN/CN*100:.4f}% "
      f"差={CL_EM/EM*100-CL_CN/CN*100:.4f}pp 比={(CL_EM/EM)/(CL_CN/CN):.4f}x -> 分类率几乎重合, 禁止用率代替计数判别")
print(f"SRC 容差阈值: classified容差>={d_cl/2:.0f}行两区间重叠(5239); 参与行容差>={d_src/2:.1f}行(整数>=19)才重叠; "
      f"快照漂移撞值所需 em-{d_src}/cn+{d_src}行 vs classified仅{d_cl}行 -> 源行数维度比classified维度稳{d_src/d_cl:.2f}倍(差值口径)")
print("SRC 但源行数只证过滤对象、不证match正确: 参与8340而classified!=220仍可能是match/过滤回归, 必须与classified联判(见MATRIX)")

print("\n== VEC 四情景判别向量(参与行/源拆分/classified/源拆分/contract/increase/other/time_quality) ==")
# tq: em全ei_time/cn全display_time(5229守卫模拟); B的classified源拆分/tq拆分5229/5234未记录, 只给算术推论并标未核实
vec = [
    ("A只留em(正确)", EM, f"em{EM}/cn0", CL_EM, f"em{CL_EM}/cn0", CON_EM, INC_EM, CL_EM-CON_EM-INC_EM, f"ei{CL_EM}/disp0"),
    ("只留cninfo(216脆弱点)", CN, f"em0/cn{CN}", CL_CN, f"em0/cn{CL_CN}", CON_CN, INC_CN, CL_CN-CON_CN-INC_CN, f"ei0/disp{CL_CN}"),
    ("B跨源去重(误用)", B_KEEP, f"em{B_EM}/cn{B_CN}", B_CL, "未核实(推论em220/cn30)", 38, 35, B_CL-38-35, "未核实(推论ei220/disp30)"),
    ("C双源全留(未过滤)", RAW, f"em{EM}/cn{CN}", CL_ALL, f"em{CL_EM}/cn{CL_CN}", 68, 70, CL_ALL-68-70, f"ei{CL_EM}/disp{CL_CN}"),
]
for name, p, ps, cl, cls, c, i, o, tq in vec:
    print(f"VEC {name}: 参与={p}({ps}) classified={cl}({cls}) contract={c} increase={i} other={o} 分类子集tq={tq}")
print(f"VEC A vs cn逐维差: 参与{d_src}/classified{d_cl}/contract0/increase0/other{151-147}/"
      f"classified源拆分em维{CL_EM}/cn维{CL_CN}/tq ei维{CL_EM}/disp维{CL_CN}")
print("VEC 关键: contract/increase零判别(5239), classified差4最弱; classified源拆分与分类子集tq拆分差220/216最强"
      "(一侧为0), 参与行源拆分次之(8340/0 vs 0/8303); 故规格必须记拆分、不能只记总数")
print("VEC 未核实: classified产物parquet是否保留source/time_quality列5229/5234/5239均未记录; "
      "若不保留, 拆分只能在classify运行日志/落盘前计数留痕, 事后仅凭coverage总数不可复核拆分")

print("\n== MATRIX 参与行 x classified 组合表(对角=情景自洽, 非对角=不一致/新回归, 禁止凑数归类) ==")
parts = [(EM, "em-only"), (CN, "cn-only"), (B_KEEP, "B去重"), (RAW, "双源全留")]
cls_vals = [(CL_EM, "A"), (CL_CN, "cn"), (B_CL, "B"), (CL_ALL, "C")]
diag = {(EM, CL_EM): "A正确", (CN, CL_CN): "只留cninfo", (B_KEEP, B_CL): "误用B", (RAW, CL_ALL): "C未过滤"}
for p, pl in parts:
    cells = []
    for cl, _ in cls_vals:
        cells.append(f"{cl}={'✓'+diag[(p,cl)] if (p,cl) in diag else '✗不一致'}")
    print(f"MATRIX 参与={p}({pl}): " + " | ".join(cells))
print(f"MATRIX 非对角读法: 参与{EM}+classified{CL_CN}不是cn-only(cn参与应{CN}), 是em口径下少4行=match/过滤回归或快照漂移; "
      f"参与{CN}+classified{CL_EM}同理多4行; 参与{RAW}+classified{CL_EM}/{CL_CN}在已记录match下不可能(双源应{CL_ALL}), "
      "出现即另有未记录过滤/去重, 记新回归不归A/cn")
print(f"MATRIX 参与{B_KEEP}+classified{CL_EM}: B参与却只有A计数, 与B多30行cn独有分类(5234)矛盾, 查去重键/match, 不判A过")

print("\n== AMBIG raw_rows歧义: coverage原始行数不能代替参与行数 ==")
print(f"AMBIG A规格(5234): raw保留={RAW}参与={EM} coverage raw_rows={RAW}/classified={CL_EM}; "
      f"C: raw=参与={RAW} classified={CL_ALL} -> 两者coverage raw_rows同为{RAW}, raw_rows对A/C零判别, 靠classified差{CL_ALL-CL_EM}分")
print(f"AMBIG cn-only的coverage raw_rows未核实: 过滤在classify内且raw全量留档则={RAW}, 拷贝时删cn行则={CN}(5234明确禁止后者但误操作时会出现); "
      "故看到raw_rows=16643+classified=216不能反推过滤位置, 必须另记参与行源拆分")
print(f"AMBIG 同理参与总数{EM} vs {CN}只差{d_src}: 若日志只记参与总数不记源拆分, 容差/漂移{19}行起与对方重叠; "
      "记源拆分(em8340/cn0 vs em0/cn8303)则任一源非零即定性, 与总数漂移无关")

print("\n== SPEC 216/220最小核对规格(整数精确零容差, 任一不符停在该层, 沿5239定位顺序第0/2步) ==")
spec = [
    f"S1 快照: raw总数={RAW}且source拆分em={EM}/cninfo={CN}(字段名source); 任一变=>快照已漂移, 全表锚作废重算, 不判216/220",
    f"S2 参与: 参与总数={EM}且源拆分em={EM}/cninfo=0; =({CN},em0/cn{CN})=>只留cninfo; =({RAW},双源)=>C; =({B_KEEP},em{B_EM}/cn{B_CN})=>B; "
    "只记总数不记拆分=规格不合格(差37可漂移撞值)",
    f"S3 classified: 总数={CL_EM}且源拆分em={CL_EM}/cninfo=0; 总数{CL_CN}+拆分em0/cn{CL_CN}=>cn-only实锤(不靠差4猜); "
    f"总数对但拆分含cn>0=>口径已变, 不判A过",
    f"S4 类别: contract={CON_EM} increase={INC_EM} other={CL_EM-CON_EM-INC_EM}; 与cn情景contract/increase同值零判别, 只作match回归哨兵, 禁止用其救216/220",
    f"S5 tq: 全raw ei={EM}/display={CN}/missing=0, 分类子集ei={CL_EM}/display=0; 子集display>0即cn行混入分类(与S3互为独立证据), "
    "产物是否保留tq/source列未核实, 无列则运行日志留痕",
    f"S6 coverage: 202612行raw_rows={RAW}/classified_rows={CL_EM}; raw_rows对A/C同值零判别(AMBIG), 只核classified_rows与S3一致, 不以raw_rows推参与口径",
    "S7 判定: S1-S6全符才判A口径计数链过; classified=216时先查S2/S3拆分定性, 拆分缺失则结论只能写未核实, 禁止容差>=2行放行、禁止拿分类率/contract凑判别",
]
for s in spec:
    print(f"SPEC {s}")

print(f"\nSUMMARY formal_pass=0 em{EM}/cn{CN}源行数差{d_src}(半间隙{d_src/2:.1f})比classified差{d_cl}稳{d_src/d_cl:.2f}倍但分类率差仅"
      f"{CL_EM/EM*100-CL_CN/CN*100:.4f}pp不可用; 四情景向量与参与x classified矩阵对角自洽(A{EM}/{CL_EM}、cn{CN}/{CL_CN}、B{B_KEEP}/{B_CL}、C{RAW}/{CL_ALL}), "
      f"非对角=回归/漂移不凑数; 最强判别是classified源拆分与tq拆分(差{CL_EM}/{CL_CN}、一侧0), coverage raw_rows={RAW}对A/C零判别不可代替参与拆分, "
      "源字段名=source(5229实测), 产物保留source/tq列与否未核实, 632纸面0/30 HOLD 只记录不改源不分类")
