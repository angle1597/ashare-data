def link(review, nxt):
    # review: dict trigger/defer_to or None; nxt: (date, status)
    if review is None: return "REJECT_NO_REVIEW"
    d,st=nxt
    if review.get("trigger") is not True: return "REJECT_TRIGGER"
    if review.get("defer_to")!=d: return "REJECT_DEFER"
    if st not in ("present","missing"): return "REJECT_STATUS"
    return "ALLOW"
r={"trigger":True,"defer_to":"2026-12-22"}
cases=[("次版在册衔接",link(r,("2026-12-22","present")),"ALLOW"),
("次版缺版衔接",link(r,("2026-12-22","missing")),"ALLOW"),
("缺复核行",link(None,("2026-12-22","present")),"REJECT_NO_REVIEW"),
("trigger未触发顺延",link({"trigger":False,"defer_to":"2026-12-22"},("2026-12-22","present")),"REJECT_TRIGGER"),
("顺延时点错位",link(r,("2026-12-23","present")),"REJECT_DEFER"),
("次版状态未知",link(r,("2026-12-22","unknown")),"REJECT_STATUS"),
("顺延早于次版",link({"trigger":True,"defer_to":"2026-12-21"},("2026-12-22","missing")),"REJECT_DEFER"),
("复核行空字段",link({},("2026-12-22","present")),"REJECT_TRIGGER")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
