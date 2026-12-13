#!/usr/bin/env python3
"""2153 首日判停入账模板：2137判停表 + 2144计数口径 -> 12-14空白入账模板 + 构造填例干跑验收。
只模板不真抓取、不下单、不改判别线。trials=0。"""
import json

LEGS = ["62冷门", "W4", "恐慌", "正式09:32"]
MILESTONES = {30: (23, None), 43: (34, 43), 97: (81, 94), 385: (334, 359)}  # 2137定版: 判停成功<=, 达标成功>=
TERMINAL = ["FILLED", "PRECHECK_FAIL", "ATTEMPT_UNFILLED", "NOT_ISSUED"]  # 2144唯一终类
DAY_KINDS = ["NORMAL", "A_无信号有心跳证据", "B_全事前失败", "C1_发出未知", "C2a_核查记录缺失", "C2b_填充记录缺失"]

TEMPLATE_FIELDS = [
    ("date", "str", True, "入账日,首日=2026-12-14"),
    ("leg", "enum:" + "/".join(LEGS), True, "分腿判定,合并仅描述"),
    ("day_kind", "enum:" + "/".join(DAY_KINDS), True, "2143空账归属;无证据无信号改记C1"),
    ("heartbeat_evidence", "bool", True, "A类必填True,否则C1"),
    ("issued", "int>=0|null", True, "发出数;仅C1可为null(不编分母)"),
    ("precheck_fail", "int>=0", True, "事前失败(含isST留空ISST_BLANK_1209_1211),双失败事前优先单计"),
    ("attempts", "int>=0", True, "尝试=可执行;填充分母"),
    ("filled", "int>=0", True, "填充数"),
    ("not_issued", "int>=0", False, "gate关未发出,不计任何分母"),
    ("executable_rate", "float|null", False, "attempts/issued;0/0记null(NA)永不记0%"),
    ("fill_rate", "float|null", False, "filled/attempts;attempts=0记null"),
    ("cum_issued", "int>=0", True, "累计发出(可执行率里程碑分母)"),
    ("cum_attempts", "int>=0", True, "累计尝试(填充率里程碑分母)"),
    ("cum_executable_success", "int>=0", True, "累计可执行成功=累计attempts"),
    ("cum_fill_success", "int>=0", True, "累计填充成功=累计filled"),
    ("stop_check_executable", "enum:NA/未达里程碑/判停/达标/未判定", True, "2137里程碑30/43/97/385,各率自身分母"),
    ("stop_check_fill", "enum:NA/未达里程碑/判停/达标/未判定", True, "填充里程碑须等尝试=M,里程碑间不偷看"),
    ("zero_days", "int>=0", True, "A类累计"),
    ("missing_days", "int>=0", True, "C1累计;缺失日10%/30%线沿2143不动"),
    ("slippage_p95", "float|null", False, "滑点线0.15%沿2117;无填充样本n=0记null"),
    ("notes", "str", False, "原因码/证据链接;事后信息不回改"),
]

def stop_verdict(n, success):
    if n == 0:
        return "NA"
    if n not in MILESTONES:
        return "未达里程碑"
    stop_le, pass_ge = MILESTONES[n]
    if success <= stop_le:
        return "判停"
    if pass_ge is not None and success >= pass_ge:
        return "达标"
    return "未判定"

def blank_template():
    return {f[0]: None for f in TEMPLATE_FIELDS}

def fill(row):
    """按2144口径由计数派生率与判停检查位;返回违规列表。"""
    errs = []
    for name, typ, req, _ in TEMPLATE_FIELDS:
        if req and name not in ("stop_check_executable", "stop_check_fill") and row.get(name) is None and not (name == "issued" and str(row.get("day_kind", "")).startswith("C1")):
            errs.append(f"必填缺失:{name}")
    iss, pre, att, fil = row.get("issued"), row.get("precheck_fail"), row.get("attempts"), row.get("filled")
    if None not in (iss, pre, att, fil):
        if not (fil <= att <= iss):
            errs.append("分区不变量破:filled<=attempts=executable<=issued")
        if iss != pre + att:
            errs.append("守恒破:issued!=precheck_fail+attempts")
        row["executable_rate"] = (att / iss) if iss else None
        row["fill_rate"] = (fil / att) if att else None
    if str(row.get("day_kind", "")).startswith("A") and not row.get("heartbeat_evidence"):
        errs.append("A类无心跳证据应改记C1")
    if str(row.get("day_kind", "")).startswith("B") and not (iss and att == 0):
        errs.append("B类须issued>0且attempts=0")
    row["stop_check_executable"] = stop_verdict(row.get("cum_issued") or 0, row.get("cum_executable_success") or 0)
    row["stop_check_fill"] = stop_verdict(row.get("cum_attempts") or 0, row.get("cum_fill_success") or 0)
    return errs

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

print("TEMPLATE_FIELDS", len(TEMPLATE_FIELDS))
for f in TEMPLATE_FIELDS:
    print("FIELD", *f)
print("MILESTONES", MILESTONES)
print("BLANK", json.dumps(blank_template(), ensure_ascii=False))

# 构造填例1: 正常日(沿2144四腿合并量级构造,非真实)
r1 = blank_template(); r1.update(date="2026-12-14", leg="62冷门", day_kind="NORMAL", heartbeat_evidence=True,
    issued=3, precheck_fail=1, attempts=2, filled=1, not_issued=0,
    cum_issued=3, cum_attempts=2, cum_executable_success=2, cum_fill_success=1, zero_days=0, missing_days=0)
e1 = fill(r1); print("FILL1", json.dumps(r1, ensure_ascii=False), "errs", e1)
chk("填例1无违规", e1 == [])
chk("填例1可执行率2/3", abs(r1["executable_rate"] - 2/3) < 1e-9)
chk("填例1填充率1/2", r1["fill_rate"] == 0.5)
chk("填例1未达里程碑不判停", r1["stop_check_executable"] == "未达里程碑" and r1["stop_check_fill"] == "未达里程碑")

# 填例2: B全事前失败 -> 填充率NA非0%
r2 = blank_template(); r2.update(date="2026-12-14", leg="W4", day_kind="B_全事前失败", heartbeat_evidence=True,
    issued=2, precheck_fail=2, attempts=0, filled=0, cum_issued=2, cum_attempts=0,
    cum_executable_success=0, cum_fill_success=0, zero_days=0, missing_days=0)
e2 = fill(r2); print("FILL2", json.dumps(r2, ensure_ascii=False), "errs", e2)
chk("填例2无违规", e2 == [])
chk("填例2可执行率0/2=0", r2["executable_rate"] == 0.0)
chk("填例2填充率NA非0%", r2["fill_rate"] is None)

# 填例3: 里程碑边界(2137): n=97成功81判停/82未判定/94达标; n=30成功30未判定(达标不可能)
chk("里程碑97/81判停", stop_verdict(97, 81) == "判停")
chk("里程碑97/82未判定", stop_verdict(97, 82) == "未判定")
chk("里程碑97/94达标", stop_verdict(97, 94) == "达标")
chk("里程碑30/23判停", stop_verdict(30, 23) == "判停")
chk("里程碑30/30未判定达标不可能", stop_verdict(30, 30) == "未判定")
chk("里程碑43/43达标", stop_verdict(43, 43) == "达标")
chk("里程碑385/334判停", stop_verdict(385, 334) == "判停")
chk("0/0记NA", stop_verdict(0, 0) == "NA")

# 负测试: 破不变量/A无证据/必填缺失须捕获
r3 = dict(r1); r3["filled"] = 5
chk("负测试filled>attempts捕获", any("不变量" in e for e in fill(dict(r3))))
r4 = blank_template(); r4.update(date="2026-12-14", leg="恐慌", day_kind="A_无信号有心跳证据", heartbeat_evidence=False,
    issued=0, precheck_fail=0, attempts=0, filled=0, cum_issued=0, cum_attempts=0,
    cum_executable_success=0, cum_fill_success=0, zero_days=1, missing_days=0)
chk("负测试A无证据捕获", any("C1" in e for e in fill(r4)))
chk("负测试空白模板必填缺失捕获", len(fill(blank_template())) >= 10)

p = sum(1 for _, ok in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
assert p == len(checks)
