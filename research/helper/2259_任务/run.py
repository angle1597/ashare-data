from itertools import product
# 2259: L1(system/exchange)/L2(signed_log)证据链断裂 -> 降至manual_claim(L3)不采信
SOURCES={"system":"L1","exchange":"L1","signed_log":"L2","manual_claim":"L3"}
CHAIN=("origin_id","timestamp","hash_link","signer")  # 四环缺一即断链
def judge(source, chain_mask, ts="08:30:00", verified=True):
    if not verified: return "KEEP_UNLANDED_UNVERIFIED"
    if SOURCES[source]=="L3": return "DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED"
    if chain_mask!="1111": return "DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED"
    if ts>"08:30:00": return "LATE_NOT_ACCEPTED_KEEP_UNLANDED"
    return "ACCEPTED_"+SOURCES[source]
rows={}
for src in SOURCES:
    for bits in product("01",repeat=4):
        m="".join(bits); s=judge(src,m); rows[(src,m)]=s
        broken=",".join(CHAIN[i] for i,b in enumerate(m) if b=="0") or "-"
        print(src,SOURCES[src],m,"broken="+broken,s)
extra=[("system","1111","08:30:01",True),("signed_log","1111","08:30:00",False),("exchange","1111","08:30:00",True)]
for c in extra: print(c,judge(*c))
acc=[k for k,v in rows.items() if v.startswith("ACCEPTED")]
checks=[len(rows)==64, sorted(acc)==[("exchange","1111"),("signed_log","1111"),("system","1111")],
 all(rows[("manual_claim",m)].startswith("DOWNGRADED") for m in ["".join(b) for b in product("01",repeat=4)]),
 all(not v.startswith("ACCEPTED") for (s,m),v in rows.items() if m!="1111"),
 judge("system","1111","08:30:01").startswith("LATE"),
 judge("signed_log","1111","08:30:00",False).startswith("KEEP"),
 all("KEEP_UNLANDED" in v or v.startswith("ACCEPTED") for v in rows.values())]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: L1/L2四环(origin_id/timestamp/hash_link/signer)任一断裂即降至manual_claim不采信维持未落地;仅三源整链且<=08:30:00且已核实才采信,真实证据未核实按未落地、不下单。")
