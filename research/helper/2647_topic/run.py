import csv, json, math, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def wilson(k,n,z=1.959963984540054):
    if n==0: return [0,0]
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [round(max(0,(c-h)/d),4),round(min(1,(c+h)/d),4)]
def cov(k,n):
    return {"k":k,"n":n,"rate":round(k/n,4) if n else 0,"wilson95":wilson(k,n),
            "need_for_90pct":max(0,math.ceil(0.9*n-1e-9)-k),"pp_gap_to_90":round((0.9-k/n)*100,2)}
# Embedded snapshots of raw inputs; if sibling local dirs exist, assert they match exactly.
base2642=dict(attempted=2846,http200=2609,with_sw=2129,still_disconnected=237,empty=244,other=236,
 active_attempted=2593,active_http200=2366,active_with=2129,nonactive_attempted=253,nonactive_http200=243,nonactive_with=0)
batch7_codes=["000025","000616","000685","000712","000799","001287","002056","002103","002210","002406","002424","002443","002486","002578","002640","002723","002826","002859","003007","003816","600026","600072","600099","600333","600438","600500","600617","600637","600759","600856","600905","601339","603189","603266","603516","603668","603788","603933","605599"]
r2639=dict(attempted=39,http200=27,failed=12,with_sw=24,empty=2,other=1,active_in39=37,active_http200=25,active_with=24)
fail12=["000025","000685","000712","001287","002486","002578","002723","002826","002859","600500","603189","603933"]
with24=["000799","002056","002103","002210","002406","002424","002443","002640","003007","003816","600026","600072","600099","600438","600617","600637","600759","600905","601339","603266","603516","603668","603788","605599"]
empty2=["000616","600856"]; other1=["600333"]
src_check="embedded_snapshot_only"
p42="../helper2642/results.json"; p39="../helper2639/results.json"; pcsv="../helper2639/sw_rows_2639.csv"
if os.path.exists(p42) and os.path.exists(p39):
    d42=json.load(open(p42)); d39=json.load(open(p39))
    for k,v in base2642.items(): assert d42["cumulative2846"][k]==v,(k,d42["cumulative2846"][k],v)
    assert d42["retry_list"]["batch7_known_codes"]==batch7_codes
    assert d42["retry2639_included"] is False
    assert d39["frame"]["retry_codes"]==batch7_codes
    assert d39["retry"]["attempted"]==39 and d39["retry"]["http200"]==27 and d39["retry"]["failed"]==12
    assert d39["retry"]["fail_codes"]==fail12
    rc=d39["retry_coverage"]
    assert rc["with_sw"]==24 and rc["with_sw_codes"]==with24
    assert rc["empty_codes"]==empty2 and rc["other_codes"]==other1 and rc["sw_rows_total"]==28
    assert rc["active"]["active_in39"]==37 and rc["active"]["active_http200"]==25 and rc["active"]["active_with"]==24
    assert d39["merged_batch7"]["with_sw"]==116 and d39["merged_batch7"]["http200"]==134 and d39["merged_batch7"]["still_fail"]==12
    src_check="verified_against_local_helper2642+helper2639_results.json"
    if os.path.exists(pcsv):
        rows=list(csv.DictReader(open(pcsv)))
        assert len(rows)==28 and sorted({r["code"] for r in rows})==sorted(with24)
        src_check+="+sw_rows_2639.csv(28rows/24codes)"
# set algebra: 2639 retried exactly batch7's 39 disconnected; partition into fail/with/empty/other
assert len(batch7_codes)==39 and len(set(batch7_codes))==39
assert sorted(fail12+with24+empty2+other1)==sorted(batch7_codes)
assert r2639["http200"]==r2639["with_sw"]+r2639["empty"]+r2639["other"]==27
assert r2639["attempted"]==r2639["http200"]+r2639["failed"]==39
# derived nonactive delta: 39-37=2 attempted, http200 27-25=2, with 24-24=0 (both empty/other, codes unverified which)
na=dict(attempted=39-37,http200=27-25,with_sw=24-24)
assert na==dict(attempted=2,http200=2,with_sw=0)
# merge: retry of already-attempted stocks -> attempted unchanged; only status migrates
c=dict(base2642)
c["http200"]+=27; c["with_sw"]+=24; c["still_disconnected"]-=27; c["empty"]+=2; c["other"]+=1
c["active_http200"]+=25; c["active_with"]+=24
c["nonactive_http200"]+=2  # nonactive_with stays 0
c["gap"]=c["attempted"]-c["with_sw"]; c["active_gap"]=c["active_attempted"]-c["active_with"]
c["active_still_disconnected"]=c["active_attempted"]-c["active_http200"]
c["active_no_sw_of_http200"]=c["active_http200"]-c["active_with"]
c["nonactive_gap"]=c["nonactive_attempted"]-c["nonactive_with"]
c["nonactive_still_disconnected"]=c["nonactive_attempted"]-c["nonactive_http200"]
assert c["attempted"]==2846 and c["attempted"]+600==3446
assert c["with_sw"]+c["empty"]+c["other"]==c["http200"]
assert c["http200"]+c["still_disconnected"]==c["attempted"]
assert c["gap"]==c["still_disconnected"]+c["empty"]+c["other"]
assert c["active_gap"]==c["active_still_disconnected"]+c["active_no_sw_of_http200"]
assert c["active_gap"]+c["nonactive_gap"]==c["gap"]
assert c["active_still_disconnected"]+c["nonactive_still_disconnected"]==c["still_disconnected"]
assert c["active_with"]+c["nonactive_with"]==c["with_sw"]
coverage={"with_of_attempted2846":cov(c["with_sw"],c["attempted"]),"with_of_http200":cov(c["with_sw"],c["http200"]),
 "with_of_active_attempted":cov(c["active_with"],c["active_attempted"]),"with_of_active_http200":cov(c["active_with"],c["active_http200"]),
 "with_of_nonactive_http200":cov(0,c["nonactive_http200"]),"http200_of_attempted":cov(c["http200"],c["attempted"])}
base_cov={"with_of_attempted2846":cov(2129,2846),"with_of_http200":cov(2129,2609),
 "with_of_active_attempted":cov(2129,2593),"with_of_active_http200":cov(2129,2366)}
delta_pp={k:round((coverage[k]["rate"]-base_cov[k]["rate"])*100,2) for k in base_cov}
panel={"panel":3446,"attempted_excl_done600":c["attempted"],"done600":600,"attempted_incl_done600":3446,
 "arithmetic_untouched":0,"with_sw_known":c["with_sw"],
 "with_of_panel_lower_done600_none":round(c["with_sw"]/3446,4),
 "with_of_panel_upper_done600_all":round((c["with_sw"]+600)/3446,4),
 "done600_coverage":"unverified","active_in_done600":"unverified"}
upper={"attempted2846_if_all_still_rescued_with":round((c["with_sw"]+c["still_disconnected"])/c["attempted"],4),
 "active_attempted_if_all_still_rescued_with":round((c["active_with"]+c["active_still_disconnected"])/c["active_attempted"],4),
 "active_need_share_of_active_still":round(coverage["with_of_active_attempted"]["need_for_90pct"]/c["active_still_disconnected"],4)}
retry={"still_disconnected_total":c["still_disconnected"],"active":c["active_still_disconnected"],
 "nonactive":c["nonactive_still_disconnected"],"batch7_still_codes":fail12,"batch7_still_n":12,
 "batch6_still_known_n":38,"earlier_batches_n":c["still_disconnected"]-12-38,
 "earlier_codes":"unverified in this merge","structural_empty_other":c["empty"]+c["other"],
 "change_vs_2642":"still 237->210 (-27 rescued to http200, of which with_sw +24, empty +2, other +1); batch7 39->12"}
assert retry["earlier_batches_n"]==160 and 12+38+160==c["still_disconnected"]
gate={"active_http200_point":coverage["with_of_active_http200"]["rate"],
 "active_http200_wilson95":coverage["with_of_active_http200"]["wilson95"],
 "point_pass_90":coverage["with_of_active_http200"]["rate"]>=0.9,
 "wilson_lower_pass_90":coverage["with_of_active_http200"]["wilson95"][0]>=0.9,
 "note":"2642 caliber: point estimate + Wilson lower; both must pass to claim gate passed"}
res={"base2642_cumulative2846":base2642,"retry2639_delta":r2639,"nonactive_delta_derived":na,
 "cumulative2846_after2639":c,"coverage":coverage,"base2642_coverage":base_cov,"delta_pp_vs_2642":delta_pp,
 "panel3446":panel,"gap_shares":{k:round(c[k]/c["gap"],4) for k in ("still_disconnected","empty","other")},
 "structural_gap_empty_other":c["empty"]+c["other"],"structural_share_of_gap":round((c["empty"]+c["other"])/c["gap"],4),
 "active_unmapped_share_of_active_http200":round(c["active_no_sw_of_http200"]/c["active_http200"],4),
 "upper_bounds":upper,"retry_list":retry,"gate90":gate,"source_check":src_check,
 "retry2644_included":False,"retry2644_note":"second-round retry (2644) explicitly excluded to avoid double counting",
 "formal_pass":0,"kind":"申万全面板累计覆盖含2639更新(2642收官版+2639重试)诊断, 非回测","trials":"configs=1 backtest=0 params=0"}
lines=[f"source_check={src_check}",
 f"cumulative2846_after2639={c}",
 f"coverage={json.dumps(coverage,ensure_ascii=False)}",
 f"delta_pp_vs_2642={delta_pp} base2642_active_http200={base_cov['with_of_active_http200']}",
 f"panel3446={panel}",
 f"gap_shares={res['gap_shares']} structural={res['structural_gap_empty_other']} structural_share={res['structural_share_of_gap']}",
 f"active_unmapped_share={res['active_unmapped_share_of_active_http200']} upper_bounds={upper}",
 f"retry still={retry['still_disconnected_total']} active={retry['active']} nonactive={retry['nonactive']} batch7=12 batch6=38 earlier=160 structural_empty_other={retry['structural_empty_other']}",
 f"gate90={gate}",
 "retry2644_included=False formal_pass=0 trials=configs=1 backtest=0 params=0"]
open("output.txt","w").write("\n".join(lines)+"\n")
json.dump(res,open("results.json","w"),ensure_ascii=False,indent=1)
print("\n".join(lines))
