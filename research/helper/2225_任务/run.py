# 2225 2222 STOP解除判据（只判据不下单）
# 2222污染面:五列命中 终态28/一致17/分母10/宣告8/时刻3, direct GO误判22, potential4, no_upward5
cols={"时刻":3,"宣告":8,"终态":28,"分母":10,"与干跑一致":17}
slots={f"COL_{c}_cleared":False for c in cols}
slots["DIRECT22_all_reject_rerun"]=False
slots["POTENTIAL4_resolved"]=False
def verdict(s): return "STOP_LIFTABLE_REJUDGE" if all(s.values()) else "STOP_MAINTAINED"
checks=[]
def ck(n,c): checks.append(bool(c)); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")
print("COL_HITS",cols,"total",sum(cols.values()))
for k,v in slots.items(): print(f"SLOT {k} present={v}")
print("CURRENT",verdict(slots))
ck("hits_total_66", sum(cols.values())==66)
ck("current_stop", verdict(slots)=="STOP_MAINTAINED")
for k in slots:
    s=dict.fromkeys(slots,True); s[k]=False
    ck(f"missing_only_{k}", verdict(s)=="STOP_MAINTAINED")
ck("all_present_liftable_rejudge_only", verdict(dict.fromkeys(slots,True))=="STOP_LIFTABLE_REJUDGE")
p=sum(checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p==len(checks)
