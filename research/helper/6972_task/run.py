# 入账键 signal_date+code;未触发不入账;重复拒绝
ledger={}
def book(date,code,triggered):
    if not triggered: return "skip_untriggered"
    k=(date,code)
    if k in ledger: return "reject_duplicate"
    ledger[k]=1; return "booked"
cases=[("2026-12-21","000001",True,"booked"),("2026-12-21","000001",True,"reject_duplicate"),
("2026-12-21","000002",False,"skip_untriggered"),("2026-12-22","000001",True,"booked")]
for d,c,t,exp in cases:
    got=book(d,c,t); assert got==exp,(d,c,got,exp); print(d,c,t,got)
print(f"ledger_n={len(ledger)} key=signal_date+code synthetic=4/4 formal_pass=0")
