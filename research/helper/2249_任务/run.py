def judge(ts,src):
    if src not in ("system","exchange","signed_log"): return "REJECT_SOURCE_UNVERIFIED"
    return "ACCEPT_IN_TIME" if ts<="08:30:00" else "REJECT_LATE_KEEP_NOT_LANDED"
cases=[("08:29:59","signed_log"),("08:30:00","signed_log"),("08:30:01","signed_log"),("08:30:00","manual_claim"),("08:30:00","system")]
for ts,src in cases: print(ts,src,judge(ts,src))
checks=[judge("08:30:00","signed_log")=="ACCEPT_IN_TIME",judge("08:30:01","signed_log").startswith("REJECT_LATE"),judge("08:29:59","manual_claim").startswith("REJECT_SOURCE")]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 恰08:30:00且时戳来源可核才采信，08:30:01逾期本轮不采信维持未落地；当前真实签字未核实，按未落地。")
