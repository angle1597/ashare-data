import json, math, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def wilson(k,n,z=1.959963984540054):
    if n==0: return [0,0]
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [round(max(0,(c-h)/d),4),round(min(1,(c+h)/d),4)]
def cov(k,n):
    return {"k":k,"n":n,"rate":round(k/n,4) if n else 0,"wilson95":wilson(k,n),
            "need_for_90pct":max(0,math.ceil(0.9*n-1e-9)-k),"pp_gap_to_90":round((0.9-k/n)*100,2)}
# 2637 cumulative (2632+2629 retry, attempted2700 excl done600) - helper2637/results.json cumulative{}
cum2637=dict(attempted=2700,http200=2502,with_sw=2037,still_disconnected=198,empty=235,other=230,
 active_attempted=2458,active_http200=2268,active_with=2037,nonactive_attempted=242,nonactive_http200=234,nonactive_with=0)
# 2634 batch7 last146 (disjoint from 2700 and done600) - helper2634/results.json
b7=dict(attempted=146,http200=107,with_sw=92,still_disconnected=39,empty=9,other=6,
 active_attempted=135,active_http200=98,active_with=92)
b7["nonactive_attempted"]=b7["attempted"]-b7["active_attempted"]   #11
b7["nonactive_http200"]=b7["http200"]-b7["active_http200"]          #9
b7["nonactive_with"]=b7["with_sw"]-b7["active_with"]                #0
b7_fail_codes=["000025","000616","000685","000712","000799","001287","002056","002103","002210","002406","002424","002443","002486","002578","002640","002723","002826","002859","003007","003816","600026","600072","600099","600333","600438","600500","600617","600637","600759","600856","600905","601339","603189","603266","603516","603668","603788","603933","605599"]
assert len(b7_fail_codes)==39
for d in (cum2637,b7):
    assert d["with_sw"]+d["empty"]+d["other"]==d["http200"]
    assert d["http200"]+d["still_disconnected"]==d["attempted"]
    assert d["active_attempted"]+d["nonactive_attempted"]==d["attempted"]
    assert d["active_http200"]+d["nonactive_http200"]==d["http200"]
    assert d["active_with"]+d["nonactive_with"]==d["with_sw"] and d["nonactive_with"]==0
# merged disjoint: 2700+146=2846 (excl done600); 2639 retry not found locally -> NOT included
c={k:cum2637[k]+b7[k] for k in cum2637}
c["gap"]=c["attempted"]-c["with_sw"]; c["active_gap"]=c["active_attempted"]-c["active_with"]
c["active_still_disconnected"]=c["active_attempted"]-c["active_http200"]
c["active_no_sw_of_http200"]=c["active_http200"]-c["active_with"]
c["nonactive_gap"]=c["nonactive_attempted"]-c["nonactive_with"]
c["nonactive_still_disconnected"]=c["nonactive_attempted"]-c["nonactive_http200"]
assert c["attempted"]==2846 and c["attempted"]+600==3446
assert c["with_sw"]+c["empty"]+c["other"]==c["http200"]
assert c["gap"]==c["still_disconnected"]+c["empty"]+c["other"]
assert c["active_gap"]==c["active_still_disconnected"]+c["active_no_sw_of_http200"]
assert c["active_gap"]+c["nonactive_gap"]==c["gap"]
assert c["active_still_disconnected"]+c["nonactive_still_disconnected"]==c["still_disconnected"]
assert c["http200"]+c["still_disconnected"]==c["attempted"]
coverage={"with_of_attempted2846":cov(c["with_sw"],c["attempted"]),"with_of_http200":cov(c["with_sw"],c["http200"]),
 "with_of_active_attempted":cov(c["active_with"],c["active_attempted"]),"with_of_active_http200":cov(c["active_with"],c["active_http200"]),
 "with_of_nonactive_http200":cov(0,c["nonactive_http200"]),"http200_of_attempted":cov(c["http200"],c["attempted"])}
# full panel 3446: done600 with_sw unverified -> bounds only
panel={"panel":3446,"attempted_excl_done600":c["attempted"],"done600":600,"attempted_incl_done600":3446,
 "arithmetic_untouched":3446-600-c["attempted"],"task_caliber_after":200,
 "with_sw_known":c["with_sw"],"with_of_panel_lower_done600_none":round(c["with_sw"]/3446,4),
 "with_of_panel_upper_done600_all":round((c["with_sw"]+600)/3446,4),
 "done600_coverage":"unverified","active_in_done600":"unverified"}
assert panel["arithmetic_untouched"]==0
upper={"attempted2846_if_all_still_rescued_with":round((c["with_sw"]+c["still_disconnected"])/c["attempted"],4),
 "active_attempted_if_all_still_rescued_with":round((c["active_with"]+c["active_still_disconnected"])/c["active_attempted"],4),
 "active_need_share_of_active_still":round(coverage["with_of_active_attempted"]["need_for_90pct"]/c["active_still_disconnected"],4)}
retry={"still_disconnected_total":c["still_disconnected"],"active":c["active_still_disconnected"],
 "nonactive":c["nonactive_still_disconnected"],"batch7_known_codes":b7_fail_codes,
 "batch6_still_known_n":38,"earlier_batches_n":c["still_disconnected"]-39-38,
 "earlier_codes":"unverified in this merge (not in 2637/2634 results.json)",
 "structural_empty_other":c["empty"]+c["other"]}
assert retry["earlier_batches_n"]==160 and 39+38+160==c["still_disconnected"]
res={"cum2637":cum2637,"batch7_2634":b7,"cumulative2846":c,"coverage":coverage,"panel3446":panel,
 "gap_shares":{k:round(c[k]/c["gap"],4) for k in ("still_disconnected","empty","other")},
 "structural_gap_empty_other":c["empty"]+c["other"],"structural_share_of_gap":round((c["empty"]+c["other"])/c["gap"],4),
 "active_unmapped_share_of_active_http200":round(c["active_no_sw_of_http200"]/c["active_http200"],4),
 "upper_bounds":upper,"retry_list":retry,"retry2639_included":False,
 "retry2639_note":"helper2639 not found locally at run time; if 2639 retry completes later this merge must be redone",
 "formal_pass":0,"kind":"申万全面板累计覆盖收官版(2637累计+2634末批146)诊断, 非回测","trials":"configs=1 backtest=0 params=0"}
lines=[f"cumulative2846={c}",f"coverage={json.dumps(coverage,ensure_ascii=False)}",f"panel3446={panel}",
 f"gap_shares={res['gap_shares']} structural={res['structural_gap_empty_other']} structural_share={res['structural_share_of_gap']}",
 f"active_unmapped_share={res['active_unmapped_share_of_active_http200']} upper_bounds={upper}",
 f"retry still={retry['still_disconnected_total']} active={retry['active']} nonactive={retry['nonactive']} batch7=39 batch6=38 earlier=160 structural_empty_other={retry['structural_empty_other']}",
 "retry2639_included=False (helper2639 not found locally)","formal_pass=0 trials=configs=1 backtest=0 params=0"]
open("output.txt","w").write("\n".join(lines)+"\n")
json.dump(res,open("results.json","w"),ensure_ascii=False,indent=1)
print("\n".join(lines))
