def act(existing,new):
    d,a=new
    if a=="next_edition_new":
        return "ALLOW" if d not in existing and d>max(existing) else "REJECT"
    if a in ("backfill_supplement","rejudge_same_day","edit_trigger","manual_patch"):
        return "REJECT"
    if a=="preserve_invalid":
        return "ALLOW" if existing.get(d)=="INVALID" else "REJECT"
    if a=="trigger_mismatch_record":
        return "ALLOW" if existing.get(d)=="INVALID" else "REJECT"
    return "REJECT"
ex={"2026-12-21":"INVALID"}
cases=[("次版新行",act(ex,("2026-12-22","next_edition_new")),"ALLOW"),
("单边多出补登记回填",act(ex,("2026-12-21","backfill_supplement")),"REJECT"),
("trigger不一致只留痕",act(ex,("2026-12-21","trigger_mismatch_record")),"ALLOW"),
("改trigger改判",act(ex,("2026-12-21","edit_trigger")),"REJECT"),
("同日重判",act(ex,("2026-12-21","rejudge_same_day")),"REJECT"),
("手工补判",act(ex,("2026-12-21","manual_patch")),"REJECT"),
("INVALID原样留痕",act(ex,("2026-12-21","preserve_invalid")),"ALLOW"),
("过去版新行",act(ex,("2026-12-18","next_edition_new")),"REJECT")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
