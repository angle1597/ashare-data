#!/usr/bin/env python3
"""2692 Shenwan still-disconnected 30 third-round re-pull + closing decision.
Interface identical to 2639/2644/2681/2686: webapi.cninfo.com.cn/api/stock/p_stock2110,
SW row F002V==Shenwan standard, sdate=2009-12-27 edate=2026-12-14.
Serial INTERVAL=1.0s timeout=15s one attempt/code, STOP on 403/429, no retry.
Baseline canonical after 2686: frame2846 mapped2321, full panel 2921/3446=0.8476,
unmapped525=disc30+empty253+other242, active_unmapped273. All 30 active (panel proxy).
Closing (2686 pre-registered): stop same-interface repull if ANY of
 remaining_disc<=10 OR expected_next_rescue<5 OR this-round rescue_rate<0.2.
 expected_next_rescue = remaining_disc * this-round rescue rate (attempted basis);
 also report expected using 2686 rate 0.5789 for reference. Independence unverified.
"""
import base64,csv,json,math,os,subprocess,time,urllib.parse,urllib.request,urllib.error
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.join(HERE,"fetch_cache.json")
INTERVAL=1.0; TIMEOUT=15
RETRY=['000008','000567','000716','000802','000862','001979','002050','002168','002352','002364','002458','002485','002488','002498','002540','002545','002602','002698','002765','600602','600654','601116','601118','601127','601717','601880','601952','603663','603738','603817']
assert len(RETRY)==30 and len(set(RETRY))==30
def enckey():
    key=b"1234567887654321"
    p=subprocess.run(["openssl","enc","-aes-128-cbc","-K",key.hex(),"-iv",key.hex()],input=str(int(time.time())).encode(),capture_output=True)
    return base64.b64encode(p.stdout).decode()
def wilson(k,n):
    if not n: return [None,None]
    p=k/n; d=1+1.96**2/n; c=(p+1.96**2/(2*n))/d
    h=1.96*math.sqrt(p*(1-p)/n+1.96**2/(4*n*n))/d
    return [round(max(0,c-h),4),round(min(1,c+h),4)]
def rate(k,n): return dict(k=k,n=n,rate=round(k/n,4) if n else None,wilson95=wilson(k,n))
cache=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
lines=[]
def emit(s=''): lines.append(s); print(s,flush=True)
emit(f"FRAME disc30 all_active cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT} sdate=2009-12-27 edate=2026-12-14")
emit(f"ORDER codes={RETRY} prefix={dict(sorted(Counter(c[:3] for c in RETRY).items()))}")
todo=[c for c in RETRY if c not in cache]; emit(f"TODO fetch={len(todo)}")
stopped=None; fetched=0; t0=time.time()
for i,c in enumerate(todo):
    url="https://webapi.cninfo.com.cn/api/stock/p_stock2110?"+urllib.parse.urlencode({"scode":c,"sdate":"2009-12-27","edate":"2026-12-14"})
    req=urllib.request.Request(url,data=b"",headers={"Accept-Enckey":enckey(),"Referer":"https://webapi.cninfo.com.cn/","Origin":"https://webapi.cninfo.com.cn","User-Agent":"Mozilla/5.0","X-Requested-With":"XMLHttpRequest"})
    ts=time.time()
    try:
        with urllib.request.urlopen(req,timeout=TIMEOUT) as resp: body=resp.read(); status=resp.status
    except urllib.error.HTTPError as e:
        lat=time.time()-ts; emit(f"HTTPERR http={e.code} code={c} lat_s={lat:.3f}")
        cache[c]=dict(http=e.code,latency_s=round(lat,3),err=f"HTTPError:{e.code}")
        json.dump(cache,open(CACHE,"w"),ensure_ascii=False); fetched+=1
        if e.code in (403,429): stopped=e.code; emit(f"STOP http={e.code} (403/429 rule, no retry)"); break
        if i+1<len(todo): time.sleep(INTERVAL)
        continue
    except Exception as e:
        lat=time.time()-ts; emit(f"ERR code={c} {type(e).__name__}:{e} lat_s={lat:.3f}")
        cache[c]=dict(http="ERR",latency_s=round(lat,3),err=f"{type(e).__name__}:{e}")
        json.dump(cache,open(CACHE,"w"),ensure_ascii=False); fetched+=1
        if i+1<len(todo): time.sleep(INTERVAL)
        continue
    lat=time.time()-ts
    try: recs=json.loads(body).get("records") or []
    except Exception as e: recs=[]; emit(f"PARSE_ERR code={c} {e} bytes={len(body)}")
    sw=sorted([x for x in recs if x.get("F002V")=="申银万国行业分类标准"],key=lambda x:x.get("VARYDATE") or "")
    cache[c]=dict(http=status,latency_s=round(lat,3),bytes=len(body),records=len(recs),
        standards=dict(Counter(x.get("F002V") or "" for x in recs)),
        sw_rows=[dict(VARYDATE=x.get("VARYDATE") or "",F004V=x.get("F004V") or "",F005V=x.get("F005V") or "",F006V=x.get("F006V") or "",F007V=x.get("F007V") or "") for x in sw])
    json.dump(cache,open(CACHE,"w"),ensure_ascii=False); fetched+=1
    emit(f"OK {fetched}/{len(todo)} code={c} records={len(recs)} sw_rows={len(sw)} lat_s={lat:.3f}")
    if i+1<len(todo): time.sleep(INTERVAL)
elapsed=time.time()-t0
emit(f"FETCH this_run={fetched} stopped_http={stopped} elapsed_s={elapsed:.2f}")
att=[c for c in RETRY if c in cache]; ok=[c for c in att if cache[c].get("http")==200]
fail=[c for c in att if cache[c].get("http")!=200]; notf=[c for c in RETRY if c not in cache]
with_sw=[c for c in ok if cache[c].get("sw_rows")]; no_sw=[c for c in ok if not cache[c].get("sw_rows")]
empty=[c for c in ok if cache[c].get("records")==0]; other=[c for c in no_sw if cache[c].get("records",0)>0]
lats=sorted(cache[c]["latency_s"] for c in ok)
def q(a,p): return round(a[min(len(a)-1,int(p*len(a)))],3) if a else None
lat_mean=round(sum(lats)/len(lats),3) if lats else None
rows=sum(len(cache[c]["sw_rows"]) for c in with_sw)
frame_mapped=2321+len(with_sw); panel_mapped=2921+len(with_sw)
remaining_disc=len(fail)+len(notf); unmapped=525-len(with_sw)
empty_total=253+len(empty); other_total=242+len(other)
rescue_rate=len(with_sw)/len(att) if att else 0
exp_next=remaining_disc*rescue_rate
exp_next_prior=remaining_disc*0.5789
cond_le10=remaining_disc<=10; cond_exp=exp_next<5; cond_rate=rescue_rate<0.2
# if stopped by 403/429 or incomplete, closing decision is forced-stop regardless; flag separately
stop_repull=bool(cond_le10 or cond_exp or cond_rate or stopped is not None)
emit(f"REPULL attempted={len(att)}/30 http200={len(ok)} fail={len(fail)} not_fetched={len(notf)} stopped_http={stopped}")
emit(f"RESCUE with_sw={len(with_sw)} rescue_rate_attempted={rate(len(with_sw),len(att))} rescue_rate_30={rate(len(with_sw),30)} http_rate={rate(len(ok),len(att))}")
emit(f"NO_SW empty={len(empty)} other={len(other)} empty_codes={empty} other_codes={other}")
emit(f"STILL_FAIL n={len(fail)} kinds={dict(Counter(cache[c].get('err','')[:60] for c in fail))} codes={fail}")
emit(f"NOT_FETCHED n={len(notf)} codes={notf}")
emit(f"SW_ROWS total={rows} codes={len(with_sw)} with_codes={with_sw}")
emit(f"LATENCY ok_mean={lat_mean} median={q(lats,.5)} p90={q(lats,.9)} max={max(lats) if lats else None} per_stock_wall_s={round(lat_mean+INTERVAL,3) if lat_mean else None}")
emit(f"CANONICAL_UPDATED frame2846 mapped={frame_mapped}/2846={frame_mapped/2846:.4f} full_panel mapped={panel_mapped}/3446={panel_mapped/3446:.4f} unmapped={unmapped} (disc_remaining={remaining_disc}+empty={empty_total}+other={other_total}) check={remaining_disc+empty_total+other_total==unmapped}")
emit(f"CLOSING remaining_disc={remaining_disc} cond_le10={cond_le10} rescue_rate={rescue_rate:.4f} cond_rate_lt0.2={cond_rate} expected_next_rescue={exp_next:.2f} cond_exp_lt5={cond_exp} expected_next_prior2686rate={exp_next_prior:.2f} stopped_http={stopped} STOP_REPULL={stop_repull}")
emit(f"GAP structural_empty_other={empty_total+other_total} active_unmapped={273-len(with_sw)} upper_full_if_all_disc_rescued={(panel_mapped+remaining_disc)/3446:.4f} cumulative_rescued_of_orig203={161+len(with_sw)}/203={(161+len(with_sw))/203:.4f} formal_pass=0")
res=dict(frame=dict(n=30,active=30,nonactive=0,source="2686 results.json repull.fail_codes",interval_s=INTERVAL,timeout_s=TIMEOUT,stop_403_429=True,retry_codes=RETRY),
 repull=dict(attempted=len(att),http200=len(ok),failed=len(fail),fail_codes=fail,fail_kinds=dict(Counter(cache[c].get('err','') for c in fail)),not_fetched=len(notf),not_fetched_codes=notf,stopped_http=stopped,fetched_this_run=fetched,elapsed_this_run_s=round(elapsed,2),latency_s=dict(mean=lat_mean,median=q(lats,.5),p90=q(lats,.9),max=max(lats) if lats else None)),
 rescue=dict(with_sw=len(with_sw),with_codes=with_sw,sw_rows_total=rows,rate_attempted=rate(len(with_sw),len(att)),rate_30=rate(len(with_sw),30),http_rate=rate(len(ok),len(att)),empty=len(empty),empty_codes=empty,other=len(other),other_codes=other,
   prior_2686=dict(k=44,n=76,rate=0.5789,wilson95=[0.4668,0.6835]),prior_2681=dict(k=117,n=203,rate=0.5764,wilson95=[0.5076,0.6423]),
   cumulative_of_orig203=dict(k=161+len(with_sw),n=203,rate=round((161+len(with_sw))/203,4))),
 canonical_updated=dict(frame2846_mapped=frame_mapped,frame2846_rate=round(frame_mapped/2846,4),panel3446_mapped=panel_mapped,panel3446_rate=round(panel_mapped/3446,4),unmapped=unmapped,disc_remaining=remaining_disc,empty_total=empty_total,other_total=other_total,active_unmapped=273-len(with_sw),baseline="after 2686 canonical 2921/3446=0.8476 frame2321/2846 unmapped525=disc30+empty253+other242 active_unmapped273"),
 closing=dict(remaining_disc=remaining_disc,cond_remaining_le10=cond_le10,rescue_rate=round(rescue_rate,4),cond_rate_lt_0p2=cond_rate,expected_next_rescue=round(exp_next,2),cond_expected_lt5=cond_exp,expected_next_prior2686rate=round(exp_next_prior,2),stopped_http=stopped,stop_repull=stop_repull,
   rule="2686: stop if remaining<=10 OR expected_next<5 OR rescue_rate<0.2 (any); 403/429 immediate stop"),
 formal_pass=0,kind="shenwan disconnected repull round3 + closing decision, data diagnostic, not backtest",trials="configs=1 backtest=0 params=0")
with open(os.path.join(HERE,"sw_rows_2692.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["code","VARYDATE","F004V","F005V","F006V","F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]: w.writerow([c,r["VARYDATE"],r["F004V"],r["F005V"],r["F006V"],r["F007V"]])
json.dump(res,open(os.path.join(HERE,"results.json"),"w"),ensure_ascii=False,indent=1)
emit("DONE formal_pass=0")
open(os.path.join(HERE,"output.txt"),"w").write("\n".join(lines)+"\n")
