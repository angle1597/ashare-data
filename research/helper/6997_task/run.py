def accept(date_stamp,rows,manifest_rows,lt60_declared,lt60_recount):
    if date_stamp!="2026-12-21": return "HOLD stale整版排除线不执行"
    if rows!=manifest_rows: return "HOLD 行数与清单不一致整版排除线不执行"
    if lt60_declared!=lt60_recount: return "HOLD <60复算不一致整版排除线不执行"
    return "RUN 验收三项全对"
cases=[(("2026-12-21",50,50,42,41),"HOLD"),(("2026-12-21",50,50,42,42),"RUN"),
       (("2026-12-21",49,50,42,42),"HOLD"),(("2026-12-18",50,50,42,42),"HOLD")]
ok=sum(accept(*a).startswith(e) for a,e in cases)
for a,e in cases: print(a,accept(*a))
print(f"synthetic {ok}/{len(cases)} formal_pass=0")
