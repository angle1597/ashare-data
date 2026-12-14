import json, math, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def wilson(k,n,z=1.959963984540054):
    if n==0: return [0,0]
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [round(max(0,(c-h)/d),4),round(min(1,(c+h)/d),4)]
def cov(k,n):
    return {"k":k,"n":n,"rate":round(k/n,4) if n else 0,"wilson95":wilson(k,n),
            "need_for_90pct":max(0,math.ceil(0.9*n-1e-9)-k),"pp_gap_to_90":round((0.9-k/n)*100,2)}
# 2622 cumulative (merged to 2614, excl 2619) - helper2622/results.json
base=dict(attempted=2200,http200=1947,with_sw=1595,still_disconnected=253,empty=187,other=165,
 active_attempted=2003,active_http200=1761,active_with=1595,nonactive_attempted=197,nonactive_http200=186,nonactive_with=0)
# 2619 retry of 2614's 137 disconnected - helper2619/results.json retry{}
retry=dict(attempted=137,http200=93,failed=44,with_sw=77,no_sw=16,empty=4,other=12,
 active_in137=131,active_http200=89,active_with=77)
# identities in inputs
assert base["with_sw"]+base["empty"]+base["other"]==base["http200"]
assert base["attempted"]-base["with_sw"]==605==base["still_disconnected"]+base["empty"]+base["other"]
assert retry["http200"]+retry["failed"]==retry["attempted"]==137
assert retry["with_sw"]+retry["empty"]+retry["other"]==retry["http200"]
assert retry["active_with"]==retry["with_sw"]  # all new with_sw active; nonactive http200=93-89=4, with=0
# cross-check 2619 merged_batch5 vs 2622 batch5_2614 + retry
b5=dict(attempted=500,http200=363,with_sw=287,still_disconnected=137,empty=40,other=36,active_attempted=454,active_http200=323,active_with=287)
assert b5["http200"]+retry["http200"]==456 and b5["with_sw"]+retry["with_sw"]==364
assert b5["empty"]+retry["empty"]==44 and b5["other"]+retry["other"]==48
assert b5["active_http200"]+retry["active_http200"]==412
# merged cumulative: retry same stocks, attempted unique unchanged
c=dict(attempted=base["attempted"],http200=base["http200"]+retry["http200"],with_sw=base["with_sw"]+retry["with_sw"],
 still_disconnected=base["still_disconnected"]-retry["http200"],empty=base["empty"]+retry["empty"],other=base["other"]+retry["other"],
 active_attempted=base["active_attempted"],active_http200=base["active_http200"]+retry["active_http200"],active_with=base["active_with"]+retry["active_with"],
 nonactive_attempted=base["nonactive_attempted"],nonactive_http200=base["nonactive_http200"]+(retry["http200"]-retry["active_http200"]),nonactive_with=0)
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
coverage={"with_of_attempted":cov(c["with_sw"],c["attempted"]),"with_of_http200":cov(c["with_sw"],c["http200"]),
 "with_of_active_attempted":cov(c["active_with"],c["active_attempted"]),"with_of_active_http200":cov(c["active_with"],c["active_http200"]),
 "with_of_nonactive_http200":cov(0,c["nonactive_http200"]),"http200_of_attempted":cov(c["http200"],c["attempted"])}
remaining={"panel":3446,"attempted_cumulative":2200,"done600_excluded":600,"not_in_cumulative":1246,
 "arithmetic_untouched":646,"task_caliber":846,
 "note":"task_caliber=算术未触及646+试点200重复计数(承2607/2612/2617/2622纠正口径); not_in含done600其覆盖未核实; 2619重试同批股票不改变剩余"}
assert remaining["panel"]-remaining["attempted_cumulative"]==1246
assert remaining["panel"]-600-2200==646 and 646+200==846
upper={"attempted_if_all_still_rescued_with":round((c["with_sw"]+c["still_disconnected"])/c["attempted"],4),
 "active_attempted_if_all_still_rescued_with":round((c["active_with"]+c["active_still_disconnected"])/c["active_attempted"],4),
 "http200_if_all_still_rescued_with":round((c["with_sw"]+c["still_disconnected"])/(c["http200"]+c["still_disconnected"]),4),
 "active_need_share_of_active_still":round(coverage["with_of_active_attempted"]["need_for_90pct"]/c["active_still_disconnected"],4)}
res={"base2622_cumulative":base,"retry2619":retry,"cumulative":c,"coverage":coverage,
 "gap_shares":{k:round(c[k]/c["gap"],4) for k in ("still_disconnected","empty","other")},
 "structural_gap_empty_other":c["empty"]+c["other"],
 "delta_vs2622":{"http200":retry["http200"],"with_sw":retry["with_sw"],"still_disconnected":-retry["http200"],"gap":-retry["with_sw"]},
 "remaining":remaining,"upper_bounds":upper,"formal_pass":0,
 "kind":"申万累计覆盖更新含2619重试(合并至2614+2619)诊断, 非回测","trials":"configs=1 backtest=0 params=0"}
lines=[f"cumulative={c}",f"coverage={json.dumps(coverage,ensure_ascii=False)}",
 f"gap_shares={res['gap_shares']} structural={res['structural_gap_empty_other']}",
 f"remaining={remaining}",f"upper_bounds={upper}","formal_pass=0 trials=configs=1 backtest=0 params=0"]
open("output.txt","w").write("\n".join(lines)+"\n")
json.dump(res,open("results.json","w"),ensure_ascii=False,indent=1)
print("\n".join(lines))
