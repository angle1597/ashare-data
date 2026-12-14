#!/usr/bin/env python3
"""2686 Shenwan still-disconnected 76 second-round re-pull (2681 fail list, active74 first).
Interface identical to 2639/2644: webapi.cninfo.com.cn/api/stock/p_stock2110,
SW row F002V==Shenwan standard, sdate=2009-12-27 edate=2026-12-14.
Serial INTERVAL=1.0s timeout=15s one attempt/code, STOP on 403/429.
Resume fetch_cache.json. Baseline canonical after 2681: frame2846 mapped2277,
full panel 2877/3446=0.8349, unmapped569=disc76+empty251+other242, active_unmapped317.
Active proxy panel last-row (2678 caliber); true delisting unverified.
"""
import base64,csv,json,math,os,subprocess,time,urllib.parse,urllib.request,urllib.error
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.join(HERE,"fetch_cache.json")
INTERVAL=1.0; TIMEOUT=15
ACTIVE=['000008', '000030', '000156', '000567', '000710', '000716', '000776', '000802', '000862', '001979', '002050', '002168', '002169', '002266', '002298', '002316', '002352', '002360', '002363', '002364', '002415', '002425', '002437', '002458', '002485', '002488', '002498', '002540', '002545', '002583', '002591', '002602', '002667', '002670', '002698', '002736', '002757', '002765', '002849', '002867', '600061', '600084', '600381', '600477', '600500', '600602', '600654', '600734', '600854', '601116', '601118', '601127', '601608', '601717', '601880', '601890', '601952', '603066', '603081', '603098', '603100', '603112', '603197', '603300', '603456', '603565', '603601', '603638', '603663', '603738', '603817', '603933', '603977', '603985']
NONACTIVE=['000585', '000638']
RETRY=ACTIVE+NONACTIVE
assert len(ACTIVE)==74 and len(NONACTIVE)==2 and len(set(RETRY))==76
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
emit(f"FRAME disc76 active74_first nonactive2 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT} sdate=2009-12-27 edate=2026-12-14")
emit(f"ORDER first5={RETRY[:5]} active_last5={ACTIVE[-5:]} nonactive={NONACTIVE} prefix={dict(sorted(Counter(c[:3] for c in RETRY).items()))}")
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
        if e.code in (403,429): stopped=e.code; emit(f"STOP http={e.code} (403/429 rule)"); break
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
    if fetched%20==0 or fetched==len(todo): emit(f"PROGRESS {fetched}/{len(todo)} code={c} elapsed_s={time.time()-t0:.1f}")
    if i+1<len(todo): time.sleep(INTERVAL)
elapsed=time.time()-t0
emit(f"FETCH this_run={fetched} stopped_http={stopped} elapsed_s={elapsed:.2f}")
att=[c for c in RETRY if c in cache]; ok=[c for c in att if cache[c].get("http")==200]
fail=[c for c in att if cache[c].get("http")!=200]; notf=[c for c in RETRY if c not in cache]
with_sw=[c for c in ok if cache[c].get("sw_rows")]; no_sw=[c for c in ok if not cache[c].get("sw_rows")]
empty=[c for c in ok if cache[c].get("records")==0]; other=[c for c in no_sw if cache[c].get("records",0)>0]
def sub(codes,pool): return [c for c in codes if c in set(pool)]
act_att,act_ok,act_with=sub(att,ACTIVE),sub(ok,ACTIVE),sub(with_sw,ACTIVE)
non_att,non_ok,non_with=sub(att,NONACTIVE),sub(ok,NONACTIVE),sub(with_sw,NONACTIVE)
lats=sorted(cache[c]["latency_s"] for c in ok)
def q(a,p): return round(a[min(len(a)-1,int(p*len(a)))],3) if a else None
lat_mean=round(sum(lats)/len(lats),3) if lats else None
rows=sum(len(cache[c]["sw_rows"]) for c in with_sw)
# canonical update: baseline after 2681
frame_mapped=2277+len(with_sw); panel_mapped=2877+len(with_sw)
remaining_disc=len(fail)+len(notf); unmapped=569-len(with_sw)
emit(f"REPULL attempted={len(att)}/76 http200={len(ok)} fail={len(fail)} not_fetched={len(notf)} stopped_http={stopped}")
emit(f"RESCUE with_sw={len(with_sw)} rescue_rate_attempted={rate(len(with_sw),len(att))} rescue_rate_76={rate(len(with_sw),76)} http_rate={rate(len(ok),len(att))}")
emit(f"RESCUE_ACTIVE attempted={len(act_att)}/74 http200={len(act_ok)} with_sw={len(act_with)} rate={rate(len(act_with),len(act_att))}")
emit(f"RESCUE_NONACTIVE attempted={len(non_att)}/2 http200={len(non_ok)} with_sw={len(non_with)} codes_with={non_with}")
emit(f"NO_SW empty={len(empty)} other={len(other)} empty_codes={empty} other_codes={other}")
emit(f"STILL_FAIL n={len(fail)} kinds={dict(Counter(cache[c].get('err','')[:60] for c in fail))} codes={fail}")
emit(f"NOT_FETCHED n={len(notf)} codes={notf}")
emit(f"SW_ROWS total={rows} codes={len(with_sw)} with_codes={with_sw}")
emit(f"LATENCY ok_mean={lat_mean} median={q(lats,.5)} p90={q(lats,.9)} max={max(lats) if lats else None} per_stock_wall_s={round(lat_mean+INTERVAL,3) if lat_mean else None}")
emit(f"CANONICAL_UPDATED frame2846 mapped={frame_mapped}/2846={frame_mapped/2846:.4f} full_panel mapped={panel_mapped}/3446={panel_mapped/3446:.4f} unmapped={unmapped} (disc_remaining={remaining_disc}+empty={251+len(empty)}+other={242+len(other)}) check={remaining_disc+251+len(empty)+242+len(other)==unmapped}")
emit(f"GAP remaining_disc={remaining_disc} structural_empty_other={251+len(empty)+242+len(other)} active_unmapped={317-len(act_with)} upper_full_if_all_disc_rescued={(panel_mapped+remaining_disc)/3446:.4f} marginal_vs_2681_rate={(len(with_sw)/len(att)/0.5764) if att else None} formal_pass=0")
res=dict(frame=dict(n=76,active=74,nonactive=2,source="2681 results.json repull.fail_codes, active-first by panel proxy",interval_s=INTERVAL,timeout_s=TIMEOUT,stop_403_429=True,retry_codes=RETRY,active_codes=ACTIVE,nonactive_codes=NONACTIVE),
 repull=dict(attempted=len(att),http200=len(ok),failed=len(fail),fail_codes=fail,fail_kinds=dict(Counter(cache[c].get('err','') for c in fail)),not_fetched=len(notf),not_fetched_codes=notf,stopped_http=stopped,fetched_this_run=fetched,elapsed_this_run_s=round(elapsed,2),latency_s=dict(mean=lat_mean,median=q(lats,.5),p90=q(lats,.9),max=max(lats) if lats else None)),
 rescue=dict(with_sw=len(with_sw),with_codes=with_sw,sw_rows_total=rows,rate_attempted=rate(len(with_sw),len(att)),rate_76=rate(len(with_sw),76),http_rate=rate(len(ok),len(att)),empty=len(empty),empty_codes=empty,other=len(other),other_codes=other,
   active=dict(attempted=len(act_att),http200=len(act_ok),with_sw=len(act_with),rate=rate(len(act_with),len(act_att))),
   nonactive=dict(attempted=len(non_att),http200=len(non_ok),with_sw=len(non_with),with_codes=non_with),
   prior_2681=dict(k=117,n=203,rate=0.5764,wilson95=[0.5076,0.6423]),prior_pooled_2678=dict(k=31,n=51,rate=0.6078,wilson95=[0.4708,0.7297])),
 canonical_updated=dict(frame2846_mapped=frame_mapped,frame2846_rate=round(frame_mapped/2846,4),panel3446_mapped=panel_mapped,panel3446_rate=round(panel_mapped/3446,4),unmapped=unmapped,disc_remaining=remaining_disc,empty_total=251+len(empty),other_total=242+len(other),active_unmapped=317-len(act_with),baseline="after 2681 canonical 2877/3446=0.8349 frame2277/2846 unmapped569=disc76+empty251+other242 active_unmapped317"),
 formal_pass=0,kind="shenwan disconnected repull data diagnostic, not backtest",trials="configs=1 backtest=0 params=0")
with open(os.path.join(HERE,"sw_rows_2686.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["code","VARYDATE","F004V","F005V","F006V","F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]: w.writerow([c,r["VARYDATE"],r["F004V"],r["F005V"],r["F006V"],r["F007V"]])
json.dump(res,open(os.path.join(HERE,"results.json"),"w"),ensure_ascii=False,indent=1)
emit("DONE formal_pass=0")
open(os.path.join(HERE,"output.txt"),"w").write("\n".join(lines)+"\n")
