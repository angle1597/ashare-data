from itertools import product
# 2261: 原文哈希基准须先冻结(生成时刻/生成人/原文逐字核对),基准未冻结回执不采信
GATES=("baseline_frozen_before_send","generator_recorded","verbatim_match","receipt_ts_le_0900","recipient_recorded")
def judge(mask, verified=True):
    if not verified: return "KEEP_FAIL_CLOSED_UNVERIFIED"
    if mask!="11111": return "KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED"
    return "RECEIPT_ACCEPTED_NOT_AUTO_GO"
rows={}
for bits in product("01",repeat=5):
    m="".join(bits); rows[m]=judge(m)
    print(m,"missing="+(",".join(GATES[i] for i,b in enumerate(m) if b=="0") or "-"),rows[m])
print(("11111",False),judge("11111",False))
checks=[len(rows)==32,[m for m,s in rows.items() if s.startswith("RECEIPT_ACCEPTED")]==["11111"],
 sum(s.startswith("KEEP") for s in rows.values())==31,
 all(rows["1"*i+"0"+"1"*(4-i)].startswith("KEEP") for i in range(5)),
 judge("11111",False).startswith("KEEP"),
 all(s.endswith("NOT_AUTO_GO") or s.startswith("KEEP") for s in rows.values())]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 哈希基准须照发前冻结且生成人/逐字相符/回执<=09:00:00/接收人五门齐备回执才采信,基准未冻结或任一缺失维持fail-closed,真实回执未核实按不采信、不下单。")
