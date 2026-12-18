"""合成守卫校验，只打印，不碰真账/真源。"""

def judge(reg, rows):
    keys=[(r["line"],r["review_date"]) for r in rows]
    if len(keys)!=len(set(keys)): return "REJECT_DUP_ROW"
    if len(reg)!=len(set(reg)): return "REJECT_DUP_REG"
    if set(keys)-set(reg): return "INVALID_NO_REG"
    if set(reg)-set(keys): return "INVALID_ORPHAN_REG"
    return "VALID"
r=lambda d: {"line":"auc96","review_date":d}
k=lambda d: ("auc96",d)
cases=[
 ("单行已登记", judge([k("2026-12-18")],[r("2026-12-18")]), "VALID"),
 ("两日各一行", judge([k("2026-12-18"),k("2026-12-21")],[r("2026-12-18"),r("2026-12-21")]), "VALID"),
 ("重复登记", judge([k("2026-12-18")]*2,[r("2026-12-18")]), "REJECT_DUP_REG"),
 ("双复核行", judge([k("2026-12-18")],[r("2026-12-18")]*2), "REJECT_DUP_ROW"),
 ("复核缺登记", judge([],[r("2026-12-18")]), "INVALID_NO_REG"),
 ("登记孤行", judge([k("2026-12-18")],[]), "INVALID_ORPHAN_REG"),
 ("日期错位", judge([k("2026-12-21")],[r("2026-12-18")]), "INVALID_NO_REG"),
 ("双空", judge([],[]), "VALID"),
]

ok=0
for name,got,want in cases:
    passed = got==want; ok+=passed
    print(f"{name}|got={got}|want={want}|{'PASS' if passed else 'FAIL'}")
print(f"cases={ok}/{len(cases)} formal_pass=0")
assert ok==len(cases)
