# 6606 合成校验: 登记键 date+账本哈希前缀, 未到16:40不预判
def check(registry, row, backfill=False):
    key=(row["date"], row["hash_prefix"])
    if backfill: return "REJECT_BACKFILL"
    if key in registry: return "REJECT_REPLAY"
    if not row.get("registered"): return "INVALID_NO_REGISTRY"
    if len(row["hash_prefix"])<8: return "INVALID_HASH_PREFIX"
    if row["result"] not in ("PASS","FAIL"): return "INVALID_RESULT"
    return "VALID"
reg={("2026-12-17","abcd1234")}
base={"date":"2026-12-18","hash_prefix":"efgh5678","registered":True,"result":"PASS"}
cases=[(dict(base),False,"VALID"),(dict(base,result="FAIL"),False,"VALID"),
 ({"date":"2026-12-17","hash_prefix":"abcd1234","registered":True,"result":"PASS"},False,"REJECT_REPLAY"),
 (dict(base,registered=False),False,"INVALID_NO_REGISTRY"),
 (dict(base),True,"REJECT_BACKFILL"),
 (dict(base,hash_prefix="efgh"),False,"INVALID_HASH_PREFIX"),
 (dict(base,result="UNKNOWN"),False,"INVALID_RESULT"),
 (dict(base,date="2026-12-19"),False,"VALID")]
ok=sum(check(reg,r,b)==e for r,b,e in cases)
for i,(r,b,e) in enumerate(cases,1): print(f"case{i}|expect={e}|got={check(reg,r,b)}")
print(f"synthetic={ok}/{len(cases)} registry_key=date+hash_prefix replay_backfill_rejected=1 not_yet_1640_no_prejudge=1")
print("formal_pass=0")
assert ok==len(cases)
