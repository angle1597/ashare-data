# 6595: auc96 16:45 first-check execution pack (synthetic)
def decide(now, dates):
    if now < "2026-12-18T16:45": return "WAIT not due, no check no manual trigger"
    if dates is None: return "STOP fetch failed 403/429, record only"
    if "2026-12-17" not in dates: return "STOP history erased alert, no postponement"
    if "2026-12-18" in dates: return f"TRIGGER yes thickened {len(dates)}/20, silent-review row trigger=yes"
    return "TRIGGER no still 1/20, silent-review row postpone 2026-12-21T16:45 with basis"
cases=[
 ("before 16:45 wait","2026-12-18T12:07",{"2026-12-17"},"WAIT"),
 ("thickened to 2 days","2026-12-18T16:50",{"2026-12-17","2026-12-18"},"TRIGGER yes"),
 ("still 1 day postpone","2026-12-18T16:50",{"2026-12-17"},"TRIGGER no"),
 ("history erased stop","2026-12-18T16:50",{"2026-12-18"},"STOP"),
 ("fetch blocked stop","2026-12-18T16:50",None,"STOP"),
 ("exactly 16:45 due","2026-12-18T16:45",{"2026-12-17"},"TRIGGER no"),
 ("extra older dates kept","2026-12-18T17:00",{"2026-12-16","2026-12-17","2026-12-18"},"TRIGGER yes"),
]
ok=0
for name,now,dates,exp in cases:
    got=decide(now,dates); good=got.startswith(exp); ok+=good
    print(f"{'PASS' if good else 'FAIL'} {name}: {got}")
print(f"6595 auc96 firstcheck pack {ok}/{len(cases)}")
print("formal_pass=0")
