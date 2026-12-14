#!/usr/bin/env python3
"""2681 Shenwan disconnected 203 re-pull (2678 list, active195 first).
Interface identical to 2639/2644: webapi.cninfo.com.cn/api/stock/p_stock2110,
SW row F002V==Shenwan standard, sdate=2009-12-27 edate=2026-12-14.
Serial INTERVAL=1.0s timeout=15s one attempt/code, STOP on 403/429.
Resume fetch_cache.json. Baseline canonical2672: frame2846 mapped2160,
full panel 2760/3446, unmapped686=disc203+empty246+other237.
Active proxy panel last-row (2678 caliber); true delisting unverified.
"""
import base64,csv,json,math,os,subprocess,time,urllib.parse,urllib.request,urllib.error
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.join(HERE,"fetch_cache.json")
INTERVAL=1.0; TIMEOUT=15
ACTIVE=['000008', '000025', '000030', '000068', '000156', '000488', '000545', '000567', '000651', '000710', '000716', '000776', '000791', '000795', '000802', '000818', '000825', '000833', '000862', '000878', '000915', '000921', '000965', '000967', '000968', '001266', '001270', '001289', '001979', '002050', '002102', '002168', '002169', '002240', '002266', '002298', '002301', '002316', '002335', '002352', '002360', '002363', '002364', '002372', '002385', '002400', '002415', '002425', '002437', '002438', '002446', '002452', '002457', '002458', '002470', '002471', '002475', '002485', '002488', '002495', '002498', '002515', '002534', '002537', '002539', '002540', '002545', '002548', '002560', '002583', '002591', '002594', '002598', '002602', '002623', '002627', '002663', '002667', '002670', '002692', '002698', '002723', '002725', '002736', '002756', '002757', '002758', '002759', '002763', '002765', '002773', '002787', '002816', '002826', '002849', '002867', '002906', '002956', '002992', '003035', '600012', '600061', '600084', '600116', '600176', '600284', '600293', '600323', '600345', '600381', '600477', '600488', '600500', '600501', '600602', '600610', '600654', '600660', '600706', '600734', '600738', '600770', '600854', '600982', '600998', '601026', '601106', '601116', '601117', '601118', '601127', '601168', '601188', '601226', '601326', '601518', '601608', '601611', '601665', '601669', '601700', '601717', '601865', '601880', '601881', '601890', '601901', '601952', '601963', '603008', '603031', '603053', '603066', '603081', '603098', '603100', '603112', '603126', '603127', '603136', '603169', '603194', '603197', '603198', '603231', '603300', '603322', '603333', '603336', '603378', '603390', '603456', '603486', '603536', '603565', '603596', '603598', '603601', '603629', '603638', '603656', '603662', '603663', '603667', '603738', '603806', '603817', '603877', '603919', '603933', '603960', '603977', '603985', '605108', '605117']
NONACTIVE=['000005', '000585', '000638', '000982', '000996', '002013', '600193', '603778']
RETRY=ACTIVE+NONACTIVE
assert len(ACTIVE)==195 and len(NONACTIVE)==8 and len(set(RETRY))==203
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
emit(f"FRAME disc203 active195_first nonactive8 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT} sdate=2009-12-27 edate=2026-12-14")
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
# canonical update: baseline 2672/2678
frame_mapped=2160+len(with_sw); panel_mapped=2760+len(with_sw)
remaining_disc=len(fail)+len(notf); unmapped=686-len(with_sw)
emit(f"REPULL attempted={len(att)}/203 http200={len(ok)} fail={len(fail)} not_fetched={len(notf)} stopped_http={stopped}")
emit(f"RESCUE with_sw={len(with_sw)} rescue_rate_attempted={rate(len(with_sw),len(att))} rescue_rate_203={rate(len(with_sw),203)} http_rate={rate(len(ok),len(att))}")
emit(f"RESCUE_ACTIVE attempted={len(act_att)}/195 http200={len(act_ok)} with_sw={len(act_with)} rate={rate(len(act_with),len(act_att))}")
emit(f"RESCUE_NONACTIVE attempted={len(non_att)}/8 http200={len(non_ok)} with_sw={len(non_with)} codes_with={non_with}")
emit(f"NO_SW empty={len(empty)} other={len(other)} empty_codes={empty} other_codes={other}")
emit(f"STILL_FAIL n={len(fail)} kinds={dict(Counter(cache[c].get('err','')[:60] for c in fail))} codes={fail}")
emit(f"NOT_FETCHED n={len(notf)} codes={notf}")
emit(f"SW_ROWS total={rows} codes={len(with_sw)} with_codes={with_sw}")
emit(f"LATENCY ok_mean={lat_mean} median={q(lats,.5)} p90={q(lats,.9)} max={max(lats) if lats else None} per_stock_wall_s={round(lat_mean+INTERVAL,3) if lat_mean else None}")
emit(f"CANONICAL_UPDATED frame2846 mapped={frame_mapped}/2846={frame_mapped/2846:.4f} full_panel mapped={panel_mapped}/3446={panel_mapped/3446:.4f} unmapped={unmapped} (disc_remaining={remaining_disc}+empty={246+len(empty)}+other={237+len(other)}) check={remaining_disc+246+len(empty)+237+len(other)==unmapped}")
emit(f"GAP remaining_disc={remaining_disc} structural_empty_other={246+len(empty)+237+len(other)} active_unmapped={433-len(act_with)} formal_pass=0")
res=dict(frame=dict(n=203,active=195,nonactive=8,source="2678 results.json disc_codes, active-first by panel proxy",interval_s=INTERVAL,timeout_s=TIMEOUT,stop_403_429=True,retry_codes=RETRY,active_codes=ACTIVE,nonactive_codes=NONACTIVE),
 repull=dict(attempted=len(att),http200=len(ok),failed=len(fail),fail_codes=fail,fail_kinds=dict(Counter(cache[c].get('err','') for c in fail)),not_fetched=len(notf),not_fetched_codes=notf,stopped_http=stopped,fetched_this_run=fetched,elapsed_this_run_s=round(elapsed,2),latency_s=dict(mean=lat_mean,median=q(lats,.5),p90=q(lats,.9),max=max(lats) if lats else None)),
 rescue=dict(with_sw=len(with_sw),with_codes=with_sw,sw_rows_total=rows,rate_attempted=rate(len(with_sw),len(att)),rate_203=rate(len(with_sw),203),http_rate=rate(len(ok),len(att)),empty=len(empty),empty_codes=empty,other=len(other),other_codes=other,
   active=dict(attempted=len(act_att),http200=len(act_ok),with_sw=len(act_with),rate=rate(len(act_with),len(act_att))),
   nonactive=dict(attempted=len(non_att),http200=len(non_ok),with_sw=len(non_with),with_codes=non_with),
   prior_pooled_2678=dict(k=31,n=51,rate=0.6078,wilson95=[0.4708,0.7297])),
 canonical_updated=dict(frame2846_mapped=frame_mapped,frame2846_rate=round(frame_mapped/2846,4),panel3446_mapped=panel_mapped,panel3446_rate=round(panel_mapped/3446,4),unmapped=unmapped,disc_remaining=remaining_disc,empty_total=246+len(empty),other_total=237+len(other),active_unmapped=433-len(act_with),baseline="2672 canonical 2760/3446, 2678 unmapped686=disc203+empty246+other237"),
 formal_pass=0,kind="shenwan disconnected repull data diagnostic, not backtest",trials="configs=1 backtest=0 params=0")
with open(os.path.join(HERE,"sw_rows_2681.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["code","VARYDATE","F004V","F005V","F006V","F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]: w.writerow([c,r["VARYDATE"],r["F004V"],r["F005V"],r["F006V"],r["F007V"]])
json.dump(res,open(os.path.join(HERE,"results.json"),"w"),ensure_ascii=False,indent=1)
emit("DONE formal_pass=0")
open(os.path.join(HERE,"output.txt"),"w").write("\n".join(lines)+"\n")
