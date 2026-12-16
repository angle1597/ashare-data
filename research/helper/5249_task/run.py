#!/usr/bin/env python3
"""5249 classify源拆分字段验收规格审计(续5244): source/time_quality(tq)拆分字段
存在性/取值域/缺失/类型判别 + 220/0 vs 0/216验收顺序与失败分支, 零容差.
只记录不改源不分类, formal_pass=0, 新增试验0.
锚数从5229/5234/5244本地文件正则读出并交叉断言; 纯算术+规格分支枚举
(合成向量只验判别逻辑, 非新数据/非策略试验). 不读源数据/源码, 不运行classify/finalize.
前提沿5244: 12月raw冻结16643行快照(em8340/cninfo8303); 快照变则全表作废须重算."""
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
def read(d, f): return (root / d / f).read_text(encoding="utf-8")
o5229, s5229 = read("5229_task", "output.txt"), read("5229_task", "run.py")
o5234, s5234 = read("5234_task", "output.txt"), read("5234_task", "run.py")
r5244, o5244 = read("5244_task", "report.md"), read("5244_task", "output.txt")

def grab(pat, text, name):
    m = re.search(pat, text)
    assert m, f"前置文件中未找到{name}: {pat}"
    return int(m.group(1).replace(",", ""))

# ---- 锚: 5229实测 + 5234常量 + 5244结论 ----
RAW = grab(r"DEC rows=(\d+) source=", o5229, "raw总数")
EM = grab(r"source=\{'em': (\d+),", o5229, "em源行数")
CN = grab(r"'cninfo': (\d+)\}", o5229, "cninfo源行数")
CL_ALL = grab(r"all_rows_classified=(\d+)", o5229, "classified总数")
CL_EM = grab(r"by_source=\{'em': (\d+), 'cninfo': \d+\} by_category", o5229, "classified em拆分")
CL_CN = grab(r"by_source=\{'em': \d+, 'cninfo': (\d+)\} by_category", o5229, "classified cn拆分")
TQ_EI = grab(r"time_quality=\{'ei_time': (\d+),", o5229, "tq ei_time")
TQ_DISP = grab(r"'display_time': (\d+)\} missing=", o5229, "tq display_time")
TQ_MISS = grab(r"\} missing=(\d+)", o5229, "tq missing")
EI_NULL_CN = grab(r"source=cninfo rows=\d+ ei_time_null=(\d+)", o5229, "cn ei_time空值")
EI_NULL_EM = grab(r"source=em rows=\d+ ei_time_null=(\d+)", o5229, "em ei_time空值")
DISP_NULL = [int(x) for x in re.findall(r"display_time_null=(\d+)", o5229)]
assert (RAW, EM, CN) == (16643, 8340, 8303) and EM + CN == RAW
assert (CL_ALL, CL_EM, CL_CN) == (436, 220, 216) and CL_EM + CL_CN == CL_ALL
assert (TQ_EI, TQ_DISP, TQ_MISS) == (8340, 8303, 0) and TQ_EI + TQ_DISP + TQ_MISS == RAW
assert EI_NULL_CN == CN and EI_NULL_EM == 0 and DISP_NULL == [0, 0]
assert "220/0 vs 0/216" in r5244 and "formal_pass=0" in o5244
# 字段出处证据等级: source/ei_time/display_time为5229实读列; time_quality仅日志名, tq仅变量名
assert "df.groupby('source')" in s5229 and "g.ei_time.isna()" in s5229 and "g.display_time.isna()" in s5229
assert "tq = pd.Series([parse_ts_guarded(r)[1]" in s5229
assert "time_quality={tq.value_counts().to_dict()}" in s5229
assert "TQ_EI, TQ_DISP, TQ_MISS = 8340, 8303, 0" in s5234
print(f"INPUT raw={RAW} source em={EM}/cninfo={CN}; classified={CL_ALL} em={CL_EM}/cninfo={CL_CN}; "
      f"守卫后time_quality ei_time={TQ_EI}/display_time={TQ_DISP}/missing={TQ_MISS}")
print("ANCHOR 5229/5234/5244交叉断言通过(8340+8303=16643; 220+216=436; 8340+8303+0=16643; "
      "cn ei_time空8303/em空0/display双源空0)")

print("\n== FIELD 字段存在性: 已证/未证分级(缺字段!=0, 禁止以总数反推拆分) ==")
print("FIELD 已证(raw层,5229实读): 列source/ei_time/display_time存在; source值{'em','cninfo'}; "
      "ei_time cninfo全空8303/em空0; display_time双源空0")
print("FIELD 已证(派生层,5229模拟): time_quality是日志标签、tq是脚本变量名, 值=parse_ts_guarded第二返回值; "
      "二者均未证为raw/classified的列名, 验收禁止按列名'tq'找字段、禁止把日志标签当产物列")
print("FIELD 未核实: classified产物parquet是否保留source列、是否落time_quality列(5244三代文件均未记录); "
      "dtype(source/ei_time/display_time的parquet/pandas类型)三代文件均未记录")
print("FIELD 规格: 验收先查列存在性并记录列名+dtype+空值数; classified产物无source/time_quality列时"
      "拆分只能取classify落盘前计数/运行日志, 事后仅凭coverage总数220/216结论写未核实, 不判220/0或0/216")
print("FIELD 推论(算术,非直测): 5229 value_counts()默认dropna=True, 但em+cninfo=16643=raw总数、"
      "classified em+cninfo=436=classified总数, 故两层source空值/域外值均为0; tq同理ei+display+missing=16643")

print("\n== DOMAIN 取值域/缺失/类型判别(精确字符串, 零容差, 禁止归一化救活) ==")
print("DOMAIN source允许域={'em','cninfo'}(小写精确); 'EM'/' em'/'em '/'cn'/''/'nan'/'None'字符串/None/NaN/NaT一律域外或缺失, "
      "禁止strip/lower/别名映射后计数(归一化会把字段污染洗成220/0)")
print("DOMAIN time_quality代码全域(5229 parse_ts_guarded)={'ei_time','ei_time_date_only','display_time',"
      "'display_time_date_only','notice_date_only','missing'}共6值; 快照实测仅ei_time8340/display_time8303/missing0, "
      "其余3值=0(由两键和=16643推出); 5244简写ei/display不是字段值, 验收按全名计数")
print("DOMAIN tq任一date_only/notice_date_only/missing>0 => 时间字段形态已变(只有日期/回退notice/全缺), "
      "停在字段层查ei_time/display_time, 禁止并入ei_time/display_time凑220/0或0/216")
print("DOMAIN 缺失分型计数(不得合并成一个missing): None/NaN/NaT(pd.isna) vs ''/纯空白 vs 字面'nan'/'None'字符串; "
      "守卫对三者路径不同(isna跳过、''跳过、'nan'字符串正则不匹配后回退下一列), 合并计数会掩盖守卫回归")
print("DOMAIN 类型判别: ei_time cninfo为None落盘成NaN(float)是5229崩溃根源, 验收须记dtype+isna数; "
      "em ei_time非空且原parse成功8340行证其为可strip的日期时间字符串; cninfo display_time非空且守卫解析成功8303行证其形态可解析; "
      "em display_time仅证非空(ei_time优先, 从未被parse走到)其格式未核实; 数值型时间戳str()后不匹配日期正则会静默回退, 须以dtype拦截")
print("DOMAIN 计数法: value_counts(dropna=False)+isna单列; 默认dropna=True会藏匿空值使拆分和<总数, "
      "拆分和!=总数即停(见BRANCH), 禁止只报em/cninfo两数不报和")

print("\n== XTAB source x time_quality交叉表(对角自洽, 非对角>0停字段层) ==")
# 全raw: em全ei_time, cninfo全display_time(5229); 分类子集A/cn/C由5244向量
xtab = [
    ("全raw", EM, 0, 0, CN, RAW),
    ("A只留em classified", CL_EM, 0, 0, 0, CL_EM),
    ("只留cninfo classified", 0, 0, 0, CL_CN, CL_CN),
    ("C双源全留 classified", CL_EM, 0, 0, CL_CN, CL_ALL),
]
for name, ee, ed, ce, cd, tot in xtab:
    assert ee + ed + ce + cd == tot
    print(f"XTAB {name}: em×ei_time={ee} em×display_time={ed} cninfo×ei_time={ce} cninfo×display_time={cd} 合计={tot}")
print("XTAB 非对角读法: em×display_time>0=em行ei_time缺失/形态变(守卫回退), 不是cninfo混入; "
      "cninfo×ei_time>0=cninfo行ei_time被填/字段语义变, 不是em口径; 两者任一>0先停字段层, 不进入220/0判定")
print("XTAB B跨源去重classified源拆分/tq拆分未核实(5244推论em220/cn30不作验收数), 交叉表不列B")

print("\n== ORDER 220/0 vs 0/216验收顺序(逐层停, 不越层, 整数精确零容差) ==")
order = [
    "F0 存在性: raw有source/ei_time/display_time列; classified拆分来源明确(产物列或落盘前日志计数); 任一缺失=>未核实停, 不以总数216/220猜拆分",
    "F1 类型/缺失/域: 记dtype, source与tq均dropna=False计数; 空值>0或域外值>0或tq出现date_only/notice_date_only/missing>0=>停字段层, 不归一化不丢弃",
    "F2 和对账: 每层拆分和=该层总数(raw source和=16643、tq和=16643、参与source和=参与总数、classified source和=classified总数、tq子集和=classified总数); 和不等=>有隐藏类别/空值, 停",
    f"F3 快照: raw总数={RAW}且source em={EM}/cninfo={CN}且tq ei_time={TQ_EI}/display_time={TQ_DISP}/missing=0; 任一变=>快照漂移, 锚作废重算, 不判220/0",
    f"F4 参与拆分: em={EM}/cninfo=0=A过滤; em=0/cninfo={CN}=只留cninfo; 双源非零=C/B口径(16643/9561见5244); 只记参与总数不记拆分=规格不合格",
    f"F5 classified拆分: 总数{CL_EM}且em={CL_EM}/cninfo=0=A; 总数{CL_CN}且em=0/cninfo={CL_CN}=cn-only实锤; 总数对但双源非零=混合口径不判A/cn; 总数216/220而拆分缺失=未核实",
    f"F6 tq互证: 分类子集ei_time={CL_EM}/display_time=0与F5的A一致、ei_time=0/display_time={CL_CN}与cn-only一致; source与tq结论不一致=>停字段层查XTAB非对角, 不取其一放行",
    "F7 哨兵/coverage: contract34/increase35/other151(A)只作match回归哨兵零判别(5244); coverage classified_rows须=F5总数, raw_rows=16643零判别不可代替拆分",
    "F8 判定: F0-F7全符才判A口径计数链过; 任一层失败停在该层记录分支码, 禁止容差>=1行、禁止百分比/分类率、禁止contract凑判别",
]
for s in order:
    print(f"ORDER {s}")

print("\n== BRANCH 失败分支判别器(合成向量验逻辑, 零容差) ==")
def judge(total, split, allowed, a_vec, cn_vec):
    """split=None表示字段/拆分缺失; 返回分支码. a_vec/cn_vec为允许域顺序的期望向量."""
    if split is None:
        return "MISSING_FIELD未核实"
    if any(k not in allowed for k in split):
        return "DOMAIN_OUT停字段层"
    if sum(split.values()) != total:
        return "SUM_MISMATCH停(隐藏空值/类别)"
    vec = tuple(split.get(k, 0) for k in allowed)
    if vec == a_vec:
        return "OK_A(220/0)"
    if vec == cn_vec:
        return "OK_CN_ONLY(0/216)"
    if all(v > 0 for v in vec):
        return "MIXED双源非零不判A/cn"
    return "OTHER单源但数值不符(回归/漂移)"

SRC = ("em", "cninfo")
cases = [
    ("classified字段缺失", CL_EM, None),
    ("classified空值藏匿(和219<220)", CL_EM, {"em": 219, "cninfo": 0}),
    ("classified域外值EM", CL_EM, {"em": 219, "EM": 1}),
    ("classified总数220但219/1混合", CL_EM, {"em": 219, "cninfo": 1}),
    ("classified总数216但4/212混合", CL_CN, {"em": 4, "cninfo": 212}),
    ("classified 220/0", CL_EM, {"em": CL_EM, "cninfo": 0}),
    ("classified 0/216", CL_CN, {"em": 0, "cninfo": CL_CN}),
    ("classified 216/0单源数值不符", CL_CN, {"em": CL_CN, "cninfo": 0}),
    ("classified总数221但220/0(和220!=221)", 221, {"em": CL_EM, "cninfo": 0}),
    ("classified总数220但0/216(和216!=220)", CL_EM, {"em": 0, "cninfo": CL_CN}),
]
expect = ["MISSING_FIELD未核实", "SUM_MISMATCH停(隐藏空值/类别)", "DOMAIN_OUT停字段层",
          "MIXED双源非零不判A/cn", "MIXED双源非零不判A/cn", "OK_A(220/0)",
          "OK_CN_ONLY(0/216)", "OTHER单源但数值不符(回归/漂移)",
          "SUM_MISMATCH停(隐藏空值/类别)", "SUM_MISMATCH停(隐藏空值/类别)"]
for (name, total, split), exp in zip(cases, expect):
    got = judge(total, split, SRC, (CL_EM, 0), (0, CL_CN))
    assert got == exp, (name, got, exp)
    print(f"BRANCH {name}: total={total} split={split} -> {got}")
print("BRANCH 关键: 总数对(220/216)而拆分混合/和不等/域外/缺失一律不判A/cn; "
      "220=219+1与216=4+212是最危险的凑数形态, 差4脆弱点(5244)下禁止容差放行")

print("\n== COMBO source拆分 x tq拆分四组合(分类子集, 两证据须一致) ==")
combos = [
    (f"source em{CL_EM}/cn0", f"tq ei_time{CL_EM}/display0", "一致=A口径"),
    (f"source em0/cn{CL_CN}", f"tq ei_time0/display{CL_CN}", "一致=cn-only"),
    (f"source em{CL_EM}/cn0", "tq含display_time>0", "不一致=em行ei_time缺失/守卫回退, 停字段层不判cn混入"),
    (f"source em0/cn{CL_CN}", "tq含ei_time>0", "不一致=cninfo行ei_time被填/语义变, 停字段层不判em口径"),
]
for a, b, v in combos:
    print(f"COMBO {a} + {b} -> {v}")
print("COMBO 注: tq由ei_time/display_time派生, 与source非完全独立证据; 一致只证字段链自洽, "
      "不证match正确、不证修复已执行(沿5244保留)")

print(f"\nSUMMARY formal_pass=0 source为raw实列(em{EM}/cninfo{CN})、time_quality为派生日志名(tq为变量名, "
      f"全域6值快照仅ei_time{TQ_EI}/display_time{TQ_DISP}/missing0), classified产物保留source/time_quality列与各字段dtype未核实; "
      f"验收F0存在性->F1类型/缺失/域->F2和对账->F3快照->F4参与拆分->F5 classified拆分(220/0 vs 0/216)->F6 tq互证->F7哨兵->F8判定, "
      "缺字段/域外/空值/和不等/混合拆分/source-tq不一致一律停层不凑数, 零容差, 632纸面0/30 HOLD 只记录不改源不分类")
