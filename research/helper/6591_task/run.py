
# 6591: 6586 conflict row (date+code) vs 6581 three-line dedup (line,code,signal_date)
def validate(line_rows, conflict_rows):
    keys=[(l,c,d) for l,c,d in line_rows]
    if len(keys)!=len(set(keys)): return "REJECT dup line key"
    groups={}
    for l,c,d in line_rows: groups.setdefault((d,c),set()).add(l)
    need={k:v for k,v in groups.items() if len(v)>=2}
    ckeys=[(d,c) for d,c,_ in conflict_rows]
    if len(ckeys)!=len(set(ckeys)): return "REJECT dup conflict date+code"
    if set(ckeys)!=set(need): return "INVALID merged stats: conflict rows mismatch"
    for d,c,lines in conflict_rows:
        if set(lines)!=need[(d,c)]: return "INVALID conflict lines mismatch"
    return "PASS"
D="2027-04-15"
cases=[
 ("two-line hit + conflict row", [("548","SYN1",D),("632","SYN1",D)], [(D,"SYN1",("548","632"))], "PASS"),
 ("three-line hit + conflict row", [("62","SYN1",D),("548","SYN1",D),("632","SYN1",D)], [(D,"SYN1",("62","548","632"))], "PASS"),
 ("missing conflict row invalidates merge", [("548","SYN1",D),("632","SYN1",D)], [], "INVALID"),
 ("single line no conflict row", [("62","SYN1",D)], [], "PASS"),
 ("dup line key rejected", [("62","SYN1",D),("62","SYN1",D)], [], "REJECT"),
 ("spurious conflict row invalid", [("62","SYN1",D)], [(D,"SYN1",("62","548"))], "INVALID"),
 ("different dates no conflict", [("548","SYN1",D),("632","SYN1","2027-04-16")], [], "PASS"),
]
ok=0
for name,lr,cr,exp in cases:
    got=validate(lr,cr); good=got.startswith(exp); ok+=good
    print(f"{'PASS' if good else 'FAIL'} {name}: {got}")
print(f"6591 conflict-line dedup linkage {ok}/{len(cases)}")
print("formal_pass=0")
