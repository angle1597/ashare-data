import json, math, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def wilson(k,n,z=1.959963984540054):
    if n==0: return [0,0]
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [round(max(0,(c-h)/d),4),round(min(1,(c+h)/d),4)]
def cov(k,n):
    return {"k":k,"n":n,"rate":round(k/n,4) if n else 0,"wilson95":wilson(k,n),
            "need_for_90pct":max(0,math.ceil(0.9*n-1e-9)-k),"pp_gap_to_90":round((0.9-k/n)*100,2)}
# 2632 cumulative (2627 cum + 2624 batch6, excl 2629 retry) - research/helper/2632_topic/results.json cumulative{}
cum2632=dict(attempted=2700,http200=2400,with_sw=1949,still_disconnected=300,empty=228,other=223,
 active_attempted=2458,active_http200=2173,active_with=1949,nonactive_attempted=242,nonactive_http200=227,nonactive_with=0,
 gap=751,active_gap=509,active_still_disconnected=285,active_no_sw_of_http200=224,nonactive_gap=242,nonactive_still_disconnected=15)
# 2629 retry of batch6 disconnected140 (same stocks, no new attempted) - research/helper/2629_topic/results.json
retry2629=dict(attempted=140,http200=102,failed=38,with_sw=88,no_sw=14,empty=7,other=7,
 active_in140=132,active_http200=95,active_with=88)
retry2629["nonactive_in140"]=retry2629["attempted"]-retry2629["active_in140"]        # 8
retry2629["nonactive_http200"]=retry2629["http200"]-retry2629["active_http200"]      # 7
retry2629["nonactive_with"]=retry2629["with_sw"]-retry2629["active_with"]             # 0
retry2629["active_failed"]=retry2629["active_in140"]-retry2629["active_http200"]     # 37
retry2629["nonactive_failed"]=retry2629["nonactive_in140"]-retry2629["nonactive_http200"]  # 1
# merged batch6 from 2629 (cross-check path)
merged_b6=dict(attempted=500,http200=462,with_sw=365,still_fail=38,empty=44,other=53,
 active_attempted=455,active_http200=418,active_with=365)
cum2627=dict(attempted=2200,http200=2040,with_sw=1672,still_disconnected=160,empty=191,other=177,
 active_attempted=2003,active_http200=1850,active_with=1672)
assert cum2632["with_sw"]+cum2632["empty"]+cum2632["other"]==cum2632["http200"]
assert retry2629["http200"]+retry2629["failed"]==retry2629["attempted"]==140
assert retry2629["with_sw"]+retry2629["empty"]+retry2629["other"]==retry2629["http200"]
assert retry2629["active_with"]==retry2629["with_sw"]==88 and retry2629["nonactive_with"]==0
assert round(merged_b6["active_with"]/merged_b6["active_http200"],4)==0.8732
# merged cumulative: retry updates status only, attempted unchanged
c=dict(cum2632)
c["http200"]+=retry2629["http200"]; c["with_sw"]+=retry2629["with_sw"]
c["still_disconnected"]-=retry2629["http200"]; c["empty"]+=retry2629["empty"]; c["other"]+=retry2629["other"]
c["active_http200"]+=retry2629["active_http200"]; c["active_with"]+=retry2629["active_with"]
c["nonactive_http200"]+=retry2629["nonactive_http200"]
c["gap"]=c["attempted"]-c["with_sw"]; c["active_gap"]=c["active_attempted"]-c["active_with"]
c["active_still_disconnected"]=c["active_attempted"]-c["active_http200"]
c["active_no_sw_of_http200"]=c["active_http200"]-c["active_with"]
c["nonactive_gap"]=c["nonactive_attempted"]-c["nonactive_with"]
c["nonactive_still_disconnected"]=c["nonactive_attempted"]-c["nonactive_http200"]
# cross-check via 2627 cum + 2629 merged batch6 (disjoint 500)
assert c["attempted"]==cum2627["attempted"]+merged_b6["attempted"]==2700
assert c["http200"]==cum2627["http200"]+merged_b6["http200"]
assert c["with_sw"]==cum2627["with_sw"]+merged_b6["with_sw"]
assert c["empty"]==cum2627["empty"]+merged_b6["empty"] and c["other"]==cum2627["other"]+merged_b6["other"]
assert c["active_http200"]==cum2627["active_http200"]+merged_b6["active_http200"]
assert c["still_disconnected"]==cum2627["still_disconnected"]+merged_b6["still_fail"]
assert c["with_sw"]+c["empty"]+c["other"]==c["http200"]
assert c["gap"]==c["still_disconnected"]+c["empty"]+c["other"]
assert c["active_gap"]==c["active_still_disconnected"]+c["active_no_sw_of_http200"]
assert c["active_gap"]+c["nonactive_gap"]==c["gap"]
assert c["active_still_disconnected"]+c["nonactive_still_disconnected"]==c["still_disconnected"]
assert c["http200"]+c["still_disconnected"]==c["attempted"]
coverage={"with_of_attempted":cov(c["with_sw"],c["attempted"]),"with_of_http200":cov(c["with_sw"],c["http200"]),
 "with_of_active_attempted":cov(c["active_with"],c["active_attempted"]),"with_of_active_http200":cov(c["active_with"],c["active_http200"]),
 "with_of_nonactive_http200":cov(0,c["nonactive_http200"]),"http200_of_attempted":cov(c["http200"],c["attempted"])}
remaining={"panel":3446,"attempted_cumulative":c["attempted"],"done600_excluded":600,
 "not_in_cumulative":3446-c["attempted"],"arithmetic_untouched":3446-600-c["attempted"],
 "task_caliber":3446-600-c["attempted"]+200,
 "note":"task_caliber=算术未触及146+试点200重复计数(承2622/2624/2627/2632口径); not_in含done600其覆盖未核实; 2629重试同批股票不改变剩余"}
assert remaining["not_in_cumulative"]==746 and remaining["arithmetic_untouched"]==146 and remaining["task_caliber"]==346
upper={"attempted_if_all_still_rescued_with":round((c["with_sw"]+c["still_disconnected"])/c["attempted"],4),
 "active_attempted_if_all_still_rescued_with":round((c["active_with"]+c["active_still_disconnected"])/c["active_attempted"],4),
 "http200_if_all_still_rescued_with":round((c["with_sw"]+c["still_disconnected"])/(c["http200"]+c["still_disconnected"]),4),
 "active_need_share_of_active_still":round(coverage["with_of_active_attempted"]["need_for_90pct"]/c["active_still_disconnected"],4) if c["active_still_disconnected"] else None}
res={"cum2632":cum2632,"retry2629":retry2629,"merged_batch6_2629":merged_b6,"cumulative":c,"coverage":coverage,
 "gap_shares":{k:round(c[k]/c["gap"],4) for k in ("still_disconnected","empty","other")},
 "structural_gap_empty_other":c["empty"]+c["other"],
 "structural_share_of_gap":round((c["empty"]+c["other"])/c["gap"],4),
 "active_unmapped_share_of_active_http200":round(c["active_no_sw_of_http200"]/c["active_http200"],4),
 "delta_vs2632":{"attempted":0,"http200":retry2629["http200"],"with_sw":retry2629["with_sw"],"gap":-retry2629["with_sw"],
   "active_success_rate_2632":0.8969,"active_success_rate_now":coverage["with_of_active_http200"]["rate"]},
 "remaining":remaining,"upper_bounds":upper,"formal_pass":0,
 "kind":"申万累计覆盖更新含2629重试(合并2632累计+2629重试)诊断, 非回测","trials":"configs=1 backtest=0 params=0"}
lines=[f"cumulative={c}",f"coverage={json.dumps(coverage,ensure_ascii=False)}",
 f"gap_shares={res['gap_shares']} structural={res['structural_gap_empty_other']} structural_share={res['structural_share_of_gap']}",
 f"active_unmapped_share={res['active_unmapped_share_of_active_http200']} delta_vs2632={res['delta_vs2632']}",
 f"remaining={remaining}",f"upper_bounds={upper}","formal_pass=0 trials=configs=1 backtest=0 params=0"]
open("output.txt","w").write("\n".join(lines)+"\n")
json.dump(res,open("results.json","w"),ensure_ascii=False,indent=1)
print("\n".join(lines))
