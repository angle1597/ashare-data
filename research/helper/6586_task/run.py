
from fractions import Fraction
FIELDS=["date","code","lines","attribution","position","rule_version"]
LINES={"62","548","632"}
def validate(row,seen):
    if list(row)!=FIELDS: return "REJECT fields"
    ls=row["lines"]
    if len(ls)<2 or len(set(ls))!=len(ls) or not set(ls)<=LINES: return "REJECT lines"
    if ls!=sorted(ls,key=lambda x:["62","548","632"].index(x)): return "REJECT order"
    exp={l:Fraction(1,len(ls)) for l in ls}
    if row["attribution"]!=exp: return "REJECT attribution not equal-split"
    if sum(row["attribution"].values())!=1: return "REJECT sum!=1"
    if row["position"]!=1.0: return "REJECT position!=1.0"
    if row["rule_version"]!="conflict-attr-v1": return "REJECT version"
    key=(row["date"],row["code"])
    if key in seen: return "REJECT duplicate"
    seen.add(key); return "ACCEPT"
def row(lines,attr=None,pos=1.0,code="SYN001"):
    return {"date":"2026-12-18","code":code,"lines":lines,
            "attribution":attr if attr is not None else {l:Fraction(1,len(lines)) for l in lines},
            "position":pos,"rule_version":"conflict-attr-v1"}
seen=set(); cases=[(row(["548","632"]),"ACCEPT"),(row(["62","548","632"],code="SYN002"),"ACCEPT"),
  (row(["62"],code="SYN003"),"REJECT"),(row(["548","632"],attr={"548":Fraction(2,3),"632":Fraction(1,3)},code="SYN004"),"REJECT"),
  (row(["548","632"],pos=2.0,code="SYN005"),"REJECT"),(row(["548","632"]),"REJECT")]
ok=0
for r,exp in cases:
    got=validate(r,seen); p=got.startswith(exp); ok+=p
    print(f"[{'PASS' if p else 'FAIL'}] lines={r['lines']} pos={r['position']} -> {got}")
print("fields=date,code,lines,attribution,position,rule_version=conflict-attr-v1 dedup=date+code")
print(f"6586 冲突归因行格式合成校验 {ok}/{len(cases)}，只定格式不跑收益")
print("formal_pass=0"); assert ok==len(cases)
