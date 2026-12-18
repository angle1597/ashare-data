def act(existing, new):
    # existing: dict date->status ; new:(date,action)
    d,a=new
    if a=="next_day_new":
        return "ALLOW" if d not in existing and d>max(existing) else "REJECT"
    if a in ("replay_same_day","backfill_rejudge","manual_supplement","edit_invalid"):
        return "REJECT" if d in existing else "REJECT"
    if a=="preserve_invalid":
        return "ALLOW" if existing.get(d)=="INVALID" else "REJECT"
    if a=="past_date_new":
        return "REJECT"
    return "REJECT"
ex={"2026-12-18":"INVALID"}
cases=[("次日新行",act(ex,("2026-12-21","next_day_new")),"ALLOW"),
("同日重放对账",act(ex,("2026-12-18","replay_same_day")),"REJECT"),
("回填改判",act(ex,("2026-12-18","backfill_rejudge")),"REJECT"),
("手工补登记",act(ex,("2026-12-18","manual_supplement")),"REJECT"),
("改写INVALID行",act(ex,("2026-12-18","edit_invalid")),"REJECT"),
("INVALID原样留痕",act(ex,("2026-12-18","preserve_invalid")),"ALLOW"),
("过去日新行",act(ex,("2026-12-17","next_day_new")),"REJECT"),
("次日同键重放",act({**ex,"2026-12-21":"VALID"},("2026-12-21","next_day_new")),"REJECT")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
