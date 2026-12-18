LINES={"scoreboard","w4","auc96"}
def validate(r):
    if r["line"] not in LINES or r["state"] not in {"RUN","HOLD"} or not r["date"]:
        return "INVALID"
    if r["state"]=="HOLD" and not r["reason"].strip(): return "INVALID"
    if r["state"]=="RUN" and r["reason"].strip(): return "INVALID"
    return "OK"
cases=[
 ({"line":"w4","date":"2026-12-21","state":"RUN","reason":""},"OK"),
 ({"line":"scoreboard","date":"2026-12-21","state":"HOLD","reason":"stale_edition"},"OK"),
 ({"line":"auc96","date":"2026-12-21","state":"HOLD","reason":""},"INVALID"),
 ({"line":"w4","date":"2026-12-21","state":"RUN","reason":"missing_open"},"INVALID"),
 ({"line":"unknown","date":"2026-12-21","state":"RUN","reason":""},"INVALID"),
]
ok=0
for r,exp in cases:
    got=validate(r); ok+= got==exp
    print(r, "->", got, "expected", exp)
print(f"synthetic={ok}/{len(cases)} fields=line,date,state,reason formal_pass=0")
assert ok==len(cases)
