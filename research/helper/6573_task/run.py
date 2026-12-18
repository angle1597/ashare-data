V="548-disclosure-template-v1"
def check(header,row):
    if not row: return "REJECT空版本"
    if row!=header: return "REJECT版本不一致不计数不改写"
    return "ACCEPT"
assert check(V,V)=="ACCEPT"; print("[PASS] 版本一致可记")
assert check(V,"548-disclosure-template-v0").startswith("REJECT"); print("[PASS] 旧版行拒绝计数不回填改写")
assert check(V,"").startswith("REJECT"); print("[PASS] 空版本fail-closed")
assert check(V,"unknown").startswith("REJECT"); print("[PASS] 未知版本fail-closed")
print("6573 548版本号衔接合成校验 4/4，未接源纸面0/30\nformal_pass=0")
