# 6693_task 评分榜次版对账INVALID处置合成演练（合成副本，只打印，真账未碰）

def reconcile(reg_dates, ledger_dates):
    if reg_dates==ledger_dates: return "VALID"
    return "INVALID_ONLY_TRACE"
def backfill(date, invalid_dates):
    return "REJECT_BACKFILL" if date in invalid_dates else "OK_NEW"
inv={"2026-12-18"}
cases=[
 ("登记账本一致VALID", reconcile({"2026-12-16","2026-12-18"},{"2026-12-16","2026-12-18"}), "VALID"),
 ("登记单边多出INVALID只留痕", reconcile({"2026-12-16","2026-12-18","2026-12-21"},{"2026-12-16","2026-12-18"}), "INVALID_ONLY_TRACE"),
 ("账本单边多出INVALID只留痕", reconcile({"2026-12-16"},{"2026-12-16","2026-12-18"}), "INVALID_ONLY_TRACE"),
 ("INVALID日补登记回填拒绝", backfill("2026-12-18",inv), "REJECT_BACKFILL"),
 ("次版新日新行合法", backfill("2026-12-21",inv), "OK_NEW"),
 ("空对空VALID", reconcile(set(),set()), "VALID"),
 ("单边差集可定位", sorted({"2026-12-21"}-{"2026-12-18"}), ["2026-12-21"]),
 ("INVALID不自动改账本", reconcile({"2026-12-18"},{"2026-12-16"}), "INVALID_ONLY_TRACE"),
]

ok=0
for name,got,want in cases:
    passed = got==want
    ok+=passed
    print(f"{name}|got={got}|want={want}|{'PASS' if passed else 'FAIL'}")
print(f"synthetic={ok}/{len(cases)}")
print("formal_pass=0")
