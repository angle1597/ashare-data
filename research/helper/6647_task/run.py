def act(existing, new):
    d,a=new
    if a=="next_day_new":
        return "ALLOW" if existing and d not in existing and d>max(existing) else "REJECT"
    if a in ("replay_reconcile","backfill_fix","edit_counts","manual_recount"):
        return "REJECT"
    if a in ("preserve_invalid","mismatch_record"):
        return "ALLOW" if existing.get(d)=="INVALID" else "REJECT"
    return "REJECT"
ex={"2026-12-18":"INVALID"}
cases=[("次日新行",act(ex,("2026-12-21","next_day_new")),"ALLOW"),
("单边多出回填改判",act(ex,("2026-12-18","backfill_fix")),"REJECT"),
("重放对账",act(ex,("2026-12-18","replay_reconcile")),"REJECT"),
("改写valid/invalid数",act(ex,("2026-12-18","edit_counts")),"REJECT"),
("手工重数",act(ex,("2026-12-18","manual_recount")),"REJECT"),
("INVALID原样留痕",act(ex,("2026-12-18","preserve_invalid")),"ALLOW"),
("单边多出只留痕",act(ex,("2026-12-18","mismatch_record")),"ALLOW"),
("过去日新行",act(ex,("2026-12-17","next_day_new")),"REJECT")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
