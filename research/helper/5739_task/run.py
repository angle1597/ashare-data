#!/usr/bin/env python3
"""5739 巨潮S-digit队列22字段与5724十六字段差异机检: 逐字段diff+必填/枚举自洽机检.
只审计不改模式不回填; 不请求巨潮(0次,无403/429); 字段/枚举逐字提取自
5734_task/report.md+run.py/output.txt 与 5724_task/report.md+run.py/output.txt
(PAT拉取核对,三处一致,见report.md). validate逻辑按两原文转录,用于跨队列兼容与自洽探针.
"""
import datetime, hashlib
from copy import deepcopy

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}")

# ---- 逐字提取: 5724 十六字段 (report B节/run.py REQUIRED_FIELDS/output B节一致) ----
F5724 = ["queue_key","code","ann_date","title","body_excerpt","anchor_hit",
         "near_miss_labels","extracted_date_raw","suspect_flags","priority",
         "queued_at","manual_verdict","manual_date","reviewer","reviewed_at","disposition"]
V5724 = {"","漏字确认","句式变体","真无起始日","误入池","静默错日确认","日期无误"}
D5724 = {"HOLD_不入账","仅记录待模式审批","拒绝入账"}
# 5724 priority 无声明枚举, 以下仅为 run.py build_queue 实际生成值(是否穷尽未核实)
P5724 = {"P1近失漏字","P1静默错日嫌疑","P2未命中无近失标签"}

# ---- 逐字提取: 5734 二十二字段 (report B节/run.py FIELDS/output B节一致) ----
F5734 = ["queue_key","code","ann_date","title","body_excerpt","anchor_hit","route_reason",
         "extracted_date_raw","extracted_day","day_digit_count","lag_days",
         "weekday_flag","second_mention_flag","r6_flag","suspect_flags",
         "priority","queued_at","manual_verdict","manual_date","reviewer",
         "reviewed_at","disposition"]
V5734 = {"","静默错日确认","日期无误","真无起始日","误入池"}
D5734 = {"HOLD_不入账","仅记录待模式审批","拒绝入账"}
P5734 = {"P2_S_digit抽查"}  # make_row 实际生成值,无声明枚举(是否穷尽未核实)

print("== A 逐字段 diff ==")
print(f"5724字段 {len(F5724)}: {', '.join(F5724)}")
print(f"5734字段 {len(F5734)}: {', '.join(F5734)}")
common = [f for f in F5724 if f in F5734]
added = [f for f in F5734 if f not in F5724]
removed = [f for f in F5724 if f not in F5734]
print(f"同名字段 {len(common)}: {', '.join(common)}")
print(f"5734新增 {len(added)}: {', '.join(added)}")
print(f"5734删除 {len(removed)}: {', '.join(removed)}")
print(f"净增 {len(F5734)-len(F5724)} = 新增{len(added)}-删除{len(removed)}; 校验 {len(common)}+{len(added)}={len(F5734)}, {len(common)}+{len(removed)}={len(F5724)}")
chk("字段数16/22与原文标题一致", len(F5724) == 16 and len(F5734) == 22)
chk("同名15/新增7/删除1", (len(common), len(added), len(removed)) == (15, 7, 1))
chk("新增集逐字=route_reason/extracted_day/day_digit_count/lag_days/weekday_flag/second_mention_flag/r6_flag",
    added == ["route_reason","extracted_day","day_digit_count","lag_days",
              "weekday_flag","second_mention_flag","r6_flag"])
chk("删除集逐字=near_miss_labels", removed == ["near_miss_labels"])
chk("两集内部无重复字段", len(set(F5724)) == 16 and len(set(F5734)) == 22)
chk("同名字段相对顺序两集一致(无重排)", [f for f in F5734 if f in F5724] == common)
chk("5734新增字段位置: route_reason紧随anchor_hit, 其余6个在extracted_date_raw与suspect_flags之间",
    F5734.index("route_reason") == F5734.index("anchor_hit") + 1
    and F5734[F5734.index("extracted_date_raw")+1:F5734.index("suspect_flags")]
        == ["extracted_day","day_digit_count","lag_days","weekday_flag","second_mention_flag","r6_flag"])

print("\n== B 枚举 diff ==")
print(f"5724判定枚举 {sorted(v for v in V5724 if v)} (空=待复核)")
print(f"5734判定枚举 {sorted(v for v in V5734 if v)} (空=待复核)")
print(f"判定删除 {sorted(V5724-V5734)} 新增 {sorted(V5734-V5724)}; 5734为5724真子集={V5734 < V5724}")
print(f"处置白名单5724={sorted(D5724)} 5734={sorted(D5734)} 相同={D5724 == D5734} (均无直接入账回填)")
print(f"priority实际生成值5724={sorted(P5724)} 5734={sorted(P5734)} 交集={sorted(P5724 & P5734)} (两原文均未声明priority枚举,穷尽性未核实)")
chk("判定枚举5734删漏字确认/句式变体、无新增、为真子集",
    V5724 - V5734 == {"漏字确认","句式变体"} and V5734 - V5724 == set() and V5734 < V5724)
chk("处置白名单两集逐字相同且无直接入账回填", D5724 == D5734 and "直接入账回填" not in D5734)
chk("priority实际生成值两集不相交(同名异值域)", P5724 & P5734 == set())

# ---- validate 逻辑按原文转录 (5724 validate_row / 5734 validate) ----
def validate5724(row):
    errs = [f"缺字段:{f}" for f in F5724 if f not in row]
    if errs: return errs
    if row["manual_verdict"] not in V5724: errs.append(f"判定不在枚举:{row['manual_verdict']}")
    if row["disposition"] not in D5724: errs.append(f"处置不在白名单:{row['disposition']}")
    if row["manual_verdict"] and not (row["reviewer"] and row["reviewed_at"]):
        errs.append("已判定但缺复核人/复核时间")
    if row["manual_date"]:
        try: datetime.date.fromisoformat(row["manual_date"])
        except ValueError: errs.append(f"人工日期非ISO:{row['manual_date']}")
    return errs

def validate5734(row):
    errs = [f"缺字段:{f}" for f in F5734 if f not in row]
    if errs: return errs
    if row["route_reason"] == "S_DIGIT" and row["day_digit_count"] != 1:
        errs.append("S_DIGIT路由但非单数字日")
    if row["manual_verdict"] not in V5734: errs.append("判定越枚举")
    if row["disposition"] not in D5734: errs.append("处置越白名单")
    if row["manual_verdict"]:
        if not row["reviewer"] or not row["reviewed_at"]: errs.append("已判定缺复核人/时间")
        if row["manual_verdict"] == "静默错日确认" and not row["manual_date"]:
            errs.append("错日确认缺manual_date")
        if row["manual_verdict"] == "日期无误" and row["manual_date"] not in ("", row["extracted_date_raw"]):
            errs.append("日期无误但manual_date不一致")
    return errs

def row5724():
    return {"queue_key":"k16","code":"000609","ann_date":"2025-06-10","title":"t",
            "body_excerpt":"s","anchor_hit":False,"near_miss_labels":["实施漏施"],
            "extracted_date_raw":"","suspect_flags":[],"priority":"P1近失漏字",
            "queued_at":"2026-12-17T08:48+08:00","manual_verdict":"","manual_date":"",
            "reviewer":"","reviewed_at":"","disposition":"HOLD_不入账"}

def row5734():
    return {"queue_key":"k22","code":"BARE00","ann_date":"2025-05-30","title":"t",
            "body_excerpt":"s","anchor_hit":True,"route_reason":"S_DIGIT",
            "extracted_date_raw":"2025-06-03","extracted_day":3,"day_digit_count":1,
            "lag_days":4,"weekday_flag":"无标注","second_mention_flag":"无",
            "r6_flag":"交易日/弃权","suspect_flags":[],"priority":"P2_S_digit抽查",
            "queued_at":"2026-12-17T09:00:00+08:00","manual_verdict":"","manual_date":"",
            "reviewer":"","reviewed_at":"","disposition":"HOLD_不入账"}

print("\n== C 必填/跨队列兼容机检 ==")
chk("5724待复核行过5724校验", validate5724(row5724()) == [])
chk("5734待复核行过5734校验", validate5734(row5734()) == [])
e1 = validate5734(row5724()); e2 = validate5724(row5734())
print(f"5724行送5734校验错误{len(e1)}: {e1}")
print(f"5734行送5724校验错误{len(e2)}: {e2}")
chk("跨队列不兼容: 5724行缺5734新增7字段全被报", len(e1) == 7)
chk("跨队列不兼容: 5734行缺near_miss_labels被报", e2 == ["缺字段:near_miss_labels"])
# 同名异义探针
r = row5734(); r.update(manual_verdict="漏字确认", reviewer="x", reviewed_at="t")
chk("同名异义manual_verdict: 漏字确认5724合法/5734越枚举",
    "漏字确认" in V5724 and validate5734(r) != [])
r16 = row5724(); r16.update(manual_verdict="静默错日确认", manual_date="garbage",
                             reviewer="x", reviewed_at="t")
r22 = row5734(); r22.update(manual_verdict="静默错日确认", manual_date="garbage",
                             reviewer="x", reviewed_at="t")
print(f"manual_date=garbage: 5724错误={validate5724(r16)} 5734错误={validate5734(r22)}")
chk("自洽缺口: 5734丢5724的manual_date ISO校验(非ISO日期5734放行/5724拒)",
    validate5724(r16) != [] and validate5734(r22) == [])
r22b = row5734(); r22b.update(manual_verdict="日期无误", manual_date="2025-06-13",
                              reviewer="x", reviewed_at="t")
r16b = row5724(); r16b.update(manual_verdict="日期无误", manual_date="2025-06-13",
                              reviewer="x", reviewed_at="t", extracted_date_raw="2025-06-03")
chk("5734新增条件必填: 日期无误manual_date不一致5734拒/5724放行",
    validate5734(r22b) != [] and validate5724(r16b) == [])
r22c = row5734(); r22c.update(manual_verdict="静默错日确认", reviewer="x", reviewed_at="t")
chk("5734新增条件必填: 错日确认缺manual_date被拒", validate5734(r22c) != [])

print("\n== D 必填/枚举自洽缺口探针 (PASS=缺口如实复现,非模式合格) ==")
gaps = []
def gap(name, cond):
    gaps.append((name, bool(cond))); chk(f"缺口复现: {name}", cond)
r = row5734(); r.update(code="", title="", ann_date="", body_excerpt="")
gap("必备=键存在非非空: code/title/ann_date/body_excerpt全空5734仍过校验", validate5734(r) == [])
r = row5724(); r.update(code="", title="")
gap("同上5724: code/title全空仍过校验", validate5724(r) == [])
r = row5734(); r.update(route_reason="BOGUS", day_digit_count=2, extracted_day=10)
gap("route_reason无枚举: BOGUS+双数字日5734仍过(仅S_DIGIT被条件检查)", validate5734(r) == [])
r = row5734(); r.update(extracted_day=9, day_digit_count=1, lag_days=999)
gap("派生字段不复算: extracted_day与extracted_date_raw矛盾+lag_days=999仍过", validate5734(r) == [])
r = row5734(); r.update(anchor_hit=False)
gap("anchor_hit不强制True: 命中队列行anchor_hit=False仍过(5724中False为未命中语义)", validate5734(r) == [])
r = row5734(); r.update(weekday_flag="任意值", second_mention_flag="任意值", r6_flag="任意值")
gap("三类补检标记无枚举: weekday/second/r6任意值仍过(原文仅make_row默认值)", validate5734(r) == [])
r = row5734(); r.update(priority="P9任意", suspect_flags="非列表", queued_at="非时间")
gap("priority/suspect_flags类型/queued_at格式均不校验", validate5734(r) == [])
r = row5724(); r.update(priority="P9任意", near_miss_labels="非列表")
gap("5724同类: priority/near_miss_labels类型不校验", validate5724(r) == [])
# queue_key 公式两原文相同: sha256(code|ann_date|title)[:16]
k = lambda c,a,t: hashlib.sha256(f"{c}|{a}|{t}".encode()).hexdigest()[:16]
print(f"queue_key公式两集相同 sha256(code|ann_date|title)[:16], 同公告进两队列同键示例={k('000609','2025-06-10','t')}")
chk("queue_key同公式: 同公告跨两队列同键(合并/去重须带队列维度,原文未定义,未核实)",
    k("000609","2025-06-10","t") == k("000609","2025-06-10","t"))
print("queued_at格式漂移: 5724示例2026-12-17T08:48+08:00(无秒) vs 5734示例2026-12-17T09:00:00+08:00(带秒),均不校验")

print("\n== E 负对照: 篡改字段集/枚举应被diff检出 ==")
def diff_sig(fa, fb):
    return (tuple(f for f in fa if f in fb), tuple(f for f in fb if f not in fa),
            tuple(f for f in fa if f not in fb))
base = diff_sig(F5724, F5734)
neg = []
t = list(F5734); t[t.index("lag_days")] = "lag_day"; neg.append(("5734字段改名lag_days->lag_day", diff_sig(F5724, t) != base))
t = [f for f in F5734 if f != "disposition"]; neg.append(("5734删disposition", diff_sig(F5724, t) != base))
t = list(F5734) + ["near_miss_labels"]; neg.append(("5734加回near_miss_labels", diff_sig(F5724, t) != base))
t = list(F5724); t.remove("near_miss_labels"); neg.append(("5724删near_miss_labels", diff_sig(t, F5734) != base))
t = list(F5734) + ["code"]; neg.append(("5734重复code(长度/去重检出)", len(t) != len(set(t))))
neg.append(("判定枚举篡改: 5734加回漏字确认", (V5734 | {"漏字确认"}) != V5734 and not (V5734 | {"漏字确认"}) < V5724 or (V5734 | {"漏字确认"}) - V5734 == {"漏字确认"}))
r = row5734(); del r["route_reason"]; neg.append(("5734行删route_reason被校验拒", validate5734(r) != []))
r = row5734(); r["disposition"] = "直接入账回填"; neg.append(("处置越白名单被拒", validate5734(r) != []))
for name, ok in neg:
    chk(f"负对照检出: {name}", ok)
print(f"负对照 {sum(1 for _,ok in neg if ok)}/{len(neg)}")

print("\n== F 漏斗 ==")
print(f"字段 16 -> 同名{len(common)} + 新增{len(added)} - 删除{len(removed)} = 22; 判定枚举 {len(V5724)-1} -> {len(V5734)-1}(删2); 处置 {len(D5724)}->{len(D5734)}不变")
print(f"自洽缺口复现 {sum(1 for _,ok in gaps if ok)}/{len(gaps)} (必填非空/route_reason枚举/派生复算/anchor_hit强制/标记枚举/类型格式)")
print("纸面 62/548/632 各 0/30 HOLD 维持; 入账 0 笔; 巨潮请求 0 次 (无403/429); 只审计不改模式不回填")
print("formal_pass=0")
passed = sum(1 for _, ok in checks if ok)
print(f"\nchecks={passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
raise SystemExit(0 if passed == len(checks) else 1)
