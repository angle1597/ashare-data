#!/usr/bin/env python3
"""2586: merge 2565+2582 (700 attempted) Shenwan coverage, active vs incl-delisted caliber.
Downloads prior results.json from repo raw; local panel for active proxy (2571 caliber).
Diagnostic only, no backtest. formal_pass=0."""
import json, math, os, urllib.request
import numpy as np

BASE="https://raw.githubusercontent.com/angle1597/ashare-data/main/research/helper/{}_topic/results.json"
HERE=os.path.dirname(os.path.abspath(__file__))
PANEL_CANDS=[os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz"),
             os.path.expanduser("~/workspace/18w-work/cache_full5_v2.npz")]
BS_CANDS=[os.path.expanduser("~/workspace/18w-work/bs_aligned_v2.npz")]

def load(n):
    p=os.path.join(HERE,"prior",f"{n}_results.json")
    if os.path.exists(p):
        return json.load(open(p))
    with urllib.request.urlopen(BASE.format(n),timeout=30) as r:
        return json.load(r)

def wilson(k,n,z=1.959964):
    if n==0: return [None,None]
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(max(0,c-h),4),round(min(1,c+h),4)]

def rate(k,n): return round(k/n,4) if n else None

def main():
    d65,d82,d71=load(2565),load(2582),load(2571)
    batches={}
    groups={"fail":[],"empty":[],"other_nosw":[],"with_sw":[]}
    for name,d in [("2565",d65),("2582",d82)]:
        fail=list(d["fetch"]["fail_codes"]); empty=list(d["coverage"]["empty_codes"])
        nosw=list(d["coverage"]["no_sw_codes"]); other=[c for c in nosw if c not in set(empty)]
        sample=list(d["frame"]["sample_codes"])
        with_sw=[c for c in sample if c not in set(fail) and c not in set(nosw)]
        assert len(sample)==len(fail)+len(nosw)+len(with_sw), name
        assert len(with_sw)==d["coverage"]["with_sw"] and len(fail)==d["fetch"]["failed"]
        batches[name]={"attempted":len(sample),"http200":d["fetch"]["http200"],"failed":len(fail),
            "with_sw":len(with_sw),"no_sw":len(nosw),"empty":len(empty),"other_nosw":len(other),
            "with_sw_rate_of_ok":rate(len(with_sw),d["fetch"]["http200"]),
            "fail_kinds":sorted(set(d["fetch"]["fail_detail"].values()))}
        groups["fail"]+=fail; groups["empty"]+=empty; groups["other_nosw"]+=other; groups["with_sw"]+=with_sw
    all_codes=sum(groups.values(),[])
    assert len(all_codes)==700 and len(set(all_codes))==700, (len(all_codes),len(set(all_codes)))
    nosw=groups["empty"]+groups["other_nosw"]; ok=groups["with_sw"]+nosw
    # active proxy from local panel, 2571 caliber: active_end = last RAW obs at panel end (stale_td==0)
    panel_path=next((p for p in PANEL_CANDS if os.path.exists(p)),None)
    bs_path=next((p for p in BS_CANDS if os.path.exists(p)),None)
    per={}
    if panel_path:
        z=np.load(panel_path,allow_pickle=True); C=z["C"]; days=[str(x) for x in z["days"]]
        syms=[str(s)[-6:] for s in z["syms"]]; idx={s:i for i,s in enumerate(syms)}
        isST=None
        if bs_path:
            b=np.load(bs_path,allow_pickle=True)
            if [str(s)[-6:] for s in b["syms"]]==syms: isST=b["isST"]
        T=C.shape[0]
        for code in all_codes:
            j=idx.get(code)
            if j is None: per[code]={"in_panel":False}; continue
            col=C[:,j]; obs=np.where(~np.isnan(col))[0]
            if len(obs)==0:
                per[code]={"in_panel":True,"zero_obs":True,"active_end":False,"stale_td":None,
                           "ever_st":bool(isST[:,j].any()) if isST is not None else None,"last_px":None}
            else:
                last=int(obs[-1]); stale=T-1-last
                per[code]={"in_panel":True,"zero_obs":False,"active_end":stale==0,"stale_td":stale,
                    "stale_gt60":stale>60,"stale_gt250":stale>250,"last_date":days[last],
                    "ever_st":bool(isST[:,j].any()) if isST is not None else None,
                    "last_st":bool(isST[last,j]) if isST is not None else None,
                    "last_px":round(float(col[last]),3)}
        panel_meta={"path":panel_path,"T":int(T),"N":int(C.shape[1]),"start":days[0],"end":days[-1],
                    "bs_path":bs_path,"active_def":"stale_td==0 (last RAW obs at panel end), 2571 caliber; delist proxy unverified"}
    else:
        panel_meta={"path":None,"note":"panel missing: active caliber unverified"}
    def gstat(codes):
        s={"n":len(codes)}
        if per:
            s.update({"active_end":sum(per[c].get("active_end",False) for c in codes),
                "stale_gt60":sum(per[c].get("stale_gt60",False) or per[c].get("zero_obs",False) for c in codes),
                "stale_gt250":sum(per[c].get("stale_gt250",False) or per[c].get("zero_obs",False) for c in codes),
                "zero_obs":sum(per[c].get("zero_obs",False) for c in codes),
                "ever_st":sum(per[c].get("ever_st") is True for c in codes),
                "last_lt3":sum((per[c].get("last_px") or 99)<3 for c in codes)})
            s["active_rate"]=rate(s["active_end"],s["n"]); s["ever_st_rate"]=rate(s["ever_st"],s["n"])
        return s
    g={k:gstat(v) for k,v in groups.items()}; g["nosw89"]=gstat(nosw); g["ok541"]=gstat(ok); g["all700"]=gstat(all_codes)
    # validate against 2571 (2565 subset)
    val={}
    if per:
        m65={"fail41":list(d65["fetch"]["fail_codes"]),"nosw30":list(d65["coverage"]["no_sw_codes"]),
             "empty18":list(d65["coverage"]["empty_codes"]),
             "other12":[c for c in d65["coverage"]["no_sw_codes"] if c not in set(d65["coverage"]["empty_codes"])],
             "with129":[c for c in d65["frame"]["sample_codes"] if c not in set(d65["fetch"]["fail_codes"]) and c not in set(d65["coverage"]["no_sw_codes"])]}
        for k,codes in m65.items():
            mine=gstat(codes); ref=d71["summary"][k]
            val[k]={"active_end":[mine["active_end"],ref["active_end"]],"zero_obs":[mine["zero_obs"],ref["zero_obs"]],
                    "ever_st":[mine["ever_st"],ref["ever_st"]],"match":mine["active_end"]==ref["active_end"] and mine["zero_obs"]==ref["zero_obs"] and mine["ever_st"]==ref["ever_st"]}
    cov={}
    cov["with_of_attempted700"]={"k":452,"n":700,"rate":rate(452,700),"wilson95":wilson(452,700)}
    cov["with_of_http200_541"]={"k":452,"n":541,"rate":rate(452,541),"wilson95":wilson(452,541)}
    cov["http200_of_attempted"]={"k":541,"n":700,"rate":rate(541,700),"wilson95":wilson(541,700)}
    if per:
        act=[c for c in all_codes if per[c].get("active_end")]
        act_ok=[c for c in ok if per[c].get("active_end")]; act_with=[c for c in groups["with_sw"] if per[c].get("active_end")]
        inact=[c for c in all_codes if not per[c].get("active_end")]
        inact_ok=[c for c in ok if not per[c].get("active_end")]; inact_with=[c for c in groups["with_sw"] if not per[c].get("active_end")]
        stale60=[c for c in all_codes if per[c].get("stale_gt60") or per[c].get("zero_obs")]
        stale60_ok=[c for c in ok if c in set(stale60)]; stale60_with=[c for c in groups["with_sw"] if c in set(stale60)]
        for key,(k,n) in {"with_of_active_attempted":(len(act_with),len(act)),
                          "with_of_active_http200":(len(act_with),len(act_ok)),
                          "with_of_inactive_attempted":(len(inact_with),len(inact)),
                          "with_of_inactive_http200":(len(inact_with),len(inact_ok)),
                          "with_of_stale60_or_zero_http200":(len(stale60_with),len(stale60_ok)),
                          "active_share_of_attempted":(len(act),700)}.items():
            cov[key]={"k":k,"n":n,"rate":rate(k,n),"wilson95":wilson(k,n)}
    # failure attribution shares of 700 / of gap248
    gap=700-452
    attrib={"gap_total":gap,"fail_disconnect":len(groups["fail"]),"empty_records":len(groups["empty"]),
            "other_nosw":len(groups["other_nosw"]),
            "shares_of_gap":{"fail":rate(len(groups["fail"]),gap),"empty":rate(len(groups["empty"]),gap),
                             "other_nosw":rate(len(groups["other_nosw"]),gap)},
            "fail_kinds":sorted(set(batches["2565"]["fail_kinds"]+batches["2582"]["fail_kinds"]))}
    # extrapolate to 3446 panel (derived, sampling systematic excl done600; done600 excluded)
    extrap={"panel":3446,"done600_excluded":True,
      "expected_with_if_retry_to_success_rate_of_ok":round(3446*452/541),
      "expected_with_no_retry_attempted_rate":round(3446*452/700),
      "note":"derived from 700 systematic sample excl done600; independence/retry success unverified"}
    if per:
        extrap["expected_active_with_of_panel_active_unverified"]=None
    res={"batches":batches,"groups":g,"coverage":cov,"attribution":attrib,"extrapolate":extrap,
         "panel":panel_meta,"validate_vs_2571":val,"formal_pass":0,
         "kind":"coverage caliber update diagnostic, not backtest","trials":"configs=1 backtest=0 params=0",
         "note":"active=stale_td==0 proxy, true delist/ST announcement status unverified; done600 excluded from 700"}
    with open(os.path.join(HERE,"results.json"),"w") as f: json.dump(res,f,ensure_ascii=False,indent=1)
    lines=["2586 merge 2565+2582 Shenwan coverage caliber update","batches="+json.dumps(batches,ensure_ascii=False),
           "groups="+json.dumps(g,ensure_ascii=False),"coverage="+json.dumps(cov,ensure_ascii=False),
           "attribution="+json.dumps(attrib,ensure_ascii=False),"extrapolate="+json.dumps(extrap,ensure_ascii=False),
           "panel="+json.dumps(panel_meta,ensure_ascii=False),"validate_vs_2571="+json.dumps(val,ensure_ascii=False),
           "formal_pass=0"]
    out="\n".join(lines)+"\n"
    open(os.path.join(HERE,"output.txt"),"w").write(out); print(out)

if __name__=="__main__": main()
