# 6597: scoreboard 12-21 judgement row vs accumulation ledger + silent-review (synthetic)
def validate(ledger, review, judged_at):
    if judged_at < "2026-12-21T15:00": return "REJECT before judgement point"
    if ledger["date"]!="2026-12-21" or review["line"]!="scoreboard": return "INVALID date/line mismatch"
    if ledger["status"]=="present":
        if ledger["rows"] is None or ledger["lt60_main"] is None: return "INVALID present without counts"
        if review["trigger_present"]!="yes" or review["postponed_to"]!="": return "INVALID present but review not triggered"
    elif ledger["status"]=="missing":
        if ledger["rows"] is not None or not ledger["basis"]: return "INVALID missing needs empty counts + basis"
        if review["trigger_present"]!="no" or review["postponed_to"]!="2026-12-22T15:00": return "INVALID missing review postponement"
    else: return "REJECT status"
    return "PASS"
present={"date":"2026-12-21","status":"present","rows":50,"lt60_main":36,"basis":""}
missing={"date":"2026-12-21","status":"missing","rows":None,"lt60_main":None,"basis":"no edition by 15:00 (synthetic)"}
rev_yes={"line":"scoreboard","trigger_present":"yes","postponed_to":""}
rev_no={"line":"scoreboard","trigger_present":"no","postponed_to":"2026-12-22T15:00"}
cases=[
 ("present consistent",present,rev_yes,"2026-12-21T15:00","PASS"),
 ("missing consistent",missing,rev_no,"2026-12-21T15:05","PASS"),
 ("before judgement point",present,rev_yes,"2026-12-21T14:59","REJECT"),
 ("present counts missing",{**present,"lt60_main":None},rev_yes,"2026-12-21T15:00","INVALID"),
 ("missing but review triggered",missing,rev_yes,"2026-12-21T15:00","INVALID"),
 ("present but review postponed",present,rev_no,"2026-12-21T15:00","INVALID"),
 ("wrong ledger date",{**present,"date":"2026-12-18"},rev_yes,"2026-12-21T15:00","INVALID"),
]
ok=0
for name,led,rev,at,exp in cases:
    got=validate(led,rev,at); good=got.startswith(exp); ok+=good
    print(f"{'PASS' if good else 'FAIL'} {name}: {got}")
print(f"6597 scoreboard judgement-ledger linkage {ok}/{len(cases)}")
print("formal_pass=0")
