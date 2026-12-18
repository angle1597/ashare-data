rows=[]
def append(line,d,typ,code="",count=0):
    if any(r[0]==line and r[1]==d for r in rows): return "REJECT同line同date已存在"
    if typ=="gap_hold" and code: return "REJECT gap行code须空"
    rows.append((line,d,typ,code,count)); return "OK"
assert append("62","D0","gap_hold")=="OK"
assert append("62","D0","next_signal","SYN",1).startswith("REJECT"); print("[PASS] gap日回填拒绝")
assert append("62","D1","unblock_day",count=0)=="OK"; print("[PASS] 解封首日不计数")
assert append("62","D2","next_signal","SYN",1)=="OK"; print("[PASS] 次一信号日起计数")
for line in ["632","W4"]:
    assert append(line,"D1","unblock_day",count=0)=="OK"
print("[PASS] 三线格式一致 62/632/W4")
print("6572 账本行格式冻结合成校验全过，真源不存在HOLD不变\nformal_pass=0")
