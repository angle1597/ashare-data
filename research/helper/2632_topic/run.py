import json, math, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def wilson(k,n,z=1.959963984540054):
    if n==0: return [0,0]
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [round(max(0,(c-h)/d),4),round(min(1,(c+h)/d),4)]
def cov(k,n):
    return {"k":k,"n":n,"rate":round(k/n,4) if n else 0,"wilson95":wilson(k,n),
            "need_for_90pct":max(0,math.ceil(0.9*n-1e-9)-k),"pp_gap_to_90":round((0.9-k/n)*100,2)}
# 2627 cumulative (to 2614+2619) - research/helper/2627_topic/results.json cumulative{}
cum2627=dict(attempted=2200,http200=2040,with_sw=1672,still_disconnected=160,empty=191,other=177,
 active_attempted=2003,active_http200=1850,active_with=1672,nonactive_attempted=197,nonactive_http200=190,nonactive_with=0,
 gap=528,active_gap=331,active_still_disconnected=153,active_no_sw_of_http200=178,nonactive_gap=197,nonactive_still_disconnected=7)
# 2624 batch6, disjoint from attempted2200 (overlap=0 in 2624 report/results frame) - research/helper/2624_topic/results.json
b6=dict(attempted=500,http200=360,failed=140,with_sw=277,no_sw=83,empty=37,other=46,
 active_attempted=455,active_http200=323,active_with=277)
# derived batch6 splits (arithmetic only)
b6["nonactive_attempted"]=b6["attempted"]-b6["active_attempted"]          # 45
b6["nonactive_http200"]=b6["http200"]-b6["active_http200"]                  # 37
b6["nonactive_with"]=b6["with_sw"]-b6["active_with"]                         # 0
b6["still_disconnected"]=b6["failed"]                                        # 140
b6["gap"]=b6["attempted"]-b6["with_sw"]                                      # 223
b6["active_gap"]=b6["active_attempted"]-b6["active_with"]                    # 178
b6["active_still_disconnected"]=b6["active_attempted"]-b6["active_http200"]  # 132
b6["active_no_sw_of_http200"]=b6["active_http200"]-b6["active_with"]         # 46
b6["nonactive_gap"]=b6["nonactive_attempted"]-b6["nonactive_with"]           # 45
b6["nonactive_still_disconnected"]=b6["nonactive_attempted"]-b6["nonactive_http200"]  # 8
# identities in inputs
assert cum2627["with_sw"]+cum2627["empty"]+cum2627["other"]==cum2627["http200"]
assert cum2627["gap"]==cum2627["still_disconnected"]+cum2627["empty"]+cum2627["other"]==528
assert cum2627["active_with"]==cum2627["with_sw"] and cum2627["nonactive_with"]==0
assert b6["http200"]+b6["failed"]==b6["attempted"]==500
assert b6["with_sw"]+b6["empty"]+b6["other"]==b6["http200"] and b6["no_sw"]==b6["empty"]+b6["other"]
assert b6["active_with"]==b6["with_sw"]==277 and b6["nonactive_with"]==0
assert round(b6["active_with"]/b6["active_http200"],4)==0.8576
# merged cumulative: batch6 is new disjoint 500 (overlap_attempted2200=0), so attempted adds; 2629 retry NOT included (parallel, not delivered)
keys=["attempted","http200","with_sw","still_disconnected","empty","other",
 "active_attempted","active_http200","active_with","nonactive_attempted","nonactive_http200","nonactive_with"]
c={k:cum2627[k]+b6[k] for k in keys}
c["gap"]=c["attempted"]-c["with_sw"]; c["active_gap"]=c["active_attempted"]-c["active_with"]
c["active_still_disconnected"]=c["active_attempted"]-c["active_http200"]
c["active_no_sw_of_http200"]=c["active_http200"]-c["active_with"]
c["nonactive_gap"]=c["nonactive_attempted"]-c["nonactive_with"]
c["nonactive_still_disconnected"]=c["nonactive_attempted"]-c["nonactive_http200"]
assert c["with_sw"]+c["empty"]+c["other"]==c["http200"]
assert c["gap"]==c["still_disconnected"]+c["empty"]+c["other"]
assert c["active_gap"]==c["active_still_disconnected"]+c["active_no_sw_of_http200"]
assert c["active_gap"]+c["nonactive_gap"]==c["gap"]
assert c["active_still_disconnected"]+c["nonactive_still_disconnected"]==c["still_disconnected"]
assert c["http200"]+c["still_disconnected"]==c["attempted"]
assert c["gap"]==cum2627["gap"]+b6["gap"]
coverage={"with_of_attempted":cov(c["with_sw"],c["attempted"]),"with_of_http200":cov(c["with_sw"],c["http200"]),
 "with_of_active_attempted":cov(c["active_with"],c["active_attempted"]),"with_of_active_http200":cov(c["active_with"],c["active_http200"]),
 "with_of_nonactive_http200":cov(0,c["nonactive_http200"]),"http200_of_attempted":cov(c["http200"],c["attempted"])}
remaining={"panel":3446,"attempted_cumulative":c["attempted"],"done600_excluded":600,
 "not_in_cumulative":3446-c["attempted"],"arithmetic_untouched":3446-600-c["attempted"],
 "task_caliber":3446-600-c["attempted"]+200,
 "note":"task_caliber=算术未触及146+试点200重复计数(承2622/2624/2627口径); not_in含done600其覆盖未核实; 不含2629重试(并行未交)"}
assert remaining["not_in_cumulative"]==746 and remaining["arithmetic_untouched"]==146 and remaining["task_caliber"]==346
upper={"attempted_if_all_still_rescued_with":round((c["with_sw"]+c["still_disconnected"])/c["attempted"],4),
 "active_attempted_if_all_still_rescued_with":round((c["active_with"]+c["active_still_disconnected"])/c["active_attempted"],4),
 "http200_if_all_still_rescued_with":round((c["with_sw"]+c["still_disconnected"])/(c["http200"]+c["still_disconnected"]),4),
 "active_need_share_of_active_still":round(coverage["with_of_active_attempted"]["need_for_90pct"]/c["active_still_disconnected"],4)}
res={"cum2627":cum2627,"batch6_2624":b6,"cumulative":c,"coverage":coverage,
 "gap_shares":{k:round(c[k]/c["gap"],4) for k in ("still_disconnected","empty","other")},
 "structural_gap_empty_other":c["empty"]+c["other"],
 "structural_share_of_gap":round((c["empty"]+c["other"])/c["gap"],4),
 "active_unmapped_share_of_active_http200":round(c["active_no_sw_of_http200"]/c["active_http200"],4),
 "delta_vs2627":{"attempted":500,"http200":360,"with_sw":277,"gap":223,
   "active_success_rate_2627":0.9038,"active_success_rate_now":coverage["with_of_active_http200"]["rate"]},
 "remaining":remaining,"upper_bounds":upper,"formal_pass":0,
 "excluded":"2629重试并行未交,未纳入",
 "kind":"申万累计覆盖更新含第6批(合并2627累计+2624第6批)诊断, 非回测","trials":"configs=1 backtest=0 params=0"}
lines=[f"cumulative={c}",f"coverage={json.dumps(coverage,ensure_ascii=False)}",
 f"gap_shares={res['gap_shares']} structural={res['structural_gap_empty_other']} structural_share={res['structural_share_of_gap']}",
 f"active_unmapped_share={res['active_unmapped_share_of_active_http200']} delta_vs2627={res['delta_vs2627']}",
 f"remaining={remaining}",f"upper_bounds={upper}","formal_pass=0 trials=configs=1 backtest=0 params=0 excluded=2629重试未纳入"]
open("output.txt","w").write("\n".join(lines)+"\n")
json.dump(res,open("results.json","w"),ensure_ascii=False,indent=1)
print("\n".join(lines))
