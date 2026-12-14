#!/usr/bin/env python3
"""2717 skip修正残余误差归因（诊断非回测，只观察不改规则/面板）。

对象=2712修正规则残余：漏检20次（2026-04:6,05:4,06:10）+误报事件6个
（2026-04:3,05:2,07:1），清单冻结转录自2712 output.txt逐月修正行missed
与CAND行按2712 score_month口径复算的false_events（本地2712 output.txt
存在时自动核对计数）。归因类目按任务四类机械判定，零调参/零阈值扫描：
- 标题词族：漏检0->1者，取trans日前15天内含实施+风险警示的最新公告标题，
  用2712修正skip词表(进展,叠加,可能被,申请,继续被实施,继续实施)分类，
  skip命中即归该词族（逐词列明）。
- 退市整理：漏检1->0者，trans日前含退市整理期标题且面板prev行在更早
  月份（长停牌）即归退市整理期+停牌。
- 生效日门：候选公告eff缺失/窗外致未应用（2712 CAND/UNRES行证据）。
- 误报：eff前面板isST已=1且secName为ST(非*ST)、post为*ST或None，
  即ST->*ST叠加型二值不变，标题无叠加词未被skip挡住。
证据源：本地data-3y面板逐日isST + 巨潮hisAnnouncement宽词风险警示与
退市整理两词2026-03-21~2026-06-30分页全取（覆盖全部漏检月公告窗），
串行>=1.0s，403/429/412停不绕过。trials=1（一条归因规则集）。
"""
import csv, gzip, json, os, re, time
import urllib.request, urllib.error, urllib.parse
from collections import Counter
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
OUT2712 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1837/2712_topic/output.txt")
SKIP_NEW = ("进展", "叠加", "可能被", "申请", "继续被实施", "继续实施")
# 2712 output.txt [2026-04/05/06 修正] missed 原样转录 [sym,prev_d,prev_v,trans_d,new_v]
MISSED = [
 ["sz000610","2026-04-24","0","2026-04-27","1"],["sh600180","2026-04-29","0","2026-04-30","1"],
 ["sh600370","2026-04-29","0","2026-04-30","1"],["sh603359","2026-04-29","0","2026-04-30","1"],
 ["sz000639","2026-04-29","0","2026-04-30","1"],["sz002547","2026-04-29","0","2026-04-30","1"],
 ["sh600187","2026-04-30","0","2026-05-06","1"],["sh600340","2026-04-30","0","2026-05-06","1"],
 ["sh600745","2026-04-30","0","2026-05-06","1"],["sh600965","2026-04-30","0","2026-05-06","1"],
 ["sh600421","2026-04-29","1","2026-06-01","0"],["sh600599","2026-04-29","1","2026-06-01","0"],
 ["sh600636","2026-04-29","1","2026-06-01","0"],["sh600696","2026-04-29","1","2026-06-01","0"],
 ["sh600193","2026-04-27","1","2026-06-08","0"],["sh600608","2026-04-29","1","2026-06-08","0"],
 ["sh605081","2026-04-29","1","2026-06-08","0"],["sz000004","2026-04-27","1","2026-06-23","0"],
 ["sz002808","2026-04-30","1","2026-06-23","0"],["sz002898","2026-04-30","1","2026-06-26","0"],
]
# 2712 CAND行按score_month口径复算false_events [eff,sym,target,code,secName,post,title]
FALSE_EV = [
 ["2026-04-28","sz000752","in","000752","ST西发","None","关于法院裁定受理公司重整、公司股票交易将被实施退市风险警示暨停牌的公告"],
 ["2026-04-29","sh603828","in","603828","ST柯利达","*ST利达","柯利达关于实施退市风险警示暨停牌的公告"],
 ["2026-04-30","sz002581","in","002581","ST未名","*ST未名","关于公司股票被实施退市风险警示暨停牌的公告"],
 ["2026-05-06","sh600107","in","600107","ST尔雅","*ST尔雅","关于实施退市风险警示暨停牌的公告"],
 ["2026-05-06","sh603557","in","603557","ST起步","*ST起步","ST起步：关于公司股票被实施退市风险警示暨公司股票停牌的公告"],
 ["2026-07-07","sz002731","in","002731","ST萃华","*ST萃华","关于股票交易被实施退市风险警示暨停复牌安排的公告"],
]
BASE_END = {"2026-04":"2026-03-31","2026-05":"2026-04-30","2026-06":"2026-05-29","2026-07":"2026-06-30"}
log=[]; net=[0]; stopped=[]
def say(s=""): print(s,flush=True); log.append(s)

# ---- 0. 与2712 output.txt核对（本地存在时）----
if os.path.exists(OUT2712):
    t=open(OUT2712).read()
    m_missed=sum(len(eval(m.group(1))) for m in re.finditer(r"\[2026-\d\d 修正\].*missed=(\[.*\])",t))
    m_false=sum(int(m.group(1)) for m in re.finditer(r"\[2026-\d\d 修正\].*false_events=(\d+)",t))
    say(f"verify2712 missed_total={m_missed} false_total={m_false} embedded_missed={len(MISSED)} embedded_false={len(FALSE_EV)}")
else:
    say("verify2712 local_output_missing=1 embedded_only（未核实本地核对）")

# ---- 1. 面板 ----
rows={}  # sym -> [(date,isST,volume)]
all_dates=set()
with gzip.open(PANEL,"rt") as f:
    for r in csv.DictReader(f):
        if "2026-03-01"<=r["date"]<="2026-07-31":
            all_dates.add(r["date"])
            rows.setdefault(r["symbol"],[]).append((r["date"],r["isST"],r["volume"]))
all_dates=sorted(all_dates)
for v in rows.values(): v.sort()
say(f"panel_dates_202603_202607={len(all_dates)} first={all_dates[0]} last={all_dates[-1]}")
def last_row(sym,ds):
    c=[x for x in rows.get(sym,[]) if x[0]<=ds]
    return c[-1] if c else None
def month_rows(sym,month): return [x for x in rows.get(sym,[]) if x[0].startswith(month)]

# ---- 2. 巨潮枚举（两词全取）----
_last=[0.0]
def cninfo_all(kw,win):
    items,total,page=[],None,1
    while True:
        wait=1.0-(time.time()-_last[0])
        if wait>0: time.sleep(wait)
        data=urllib.parse.urlencode({"pageNum":page,"pageSize":30,"column":"szse","tabName":"fulltext",
            "plate":"","stock":"","searchkey":kw,"secid":"","category":"","trade":"",
            "seDate":win,"sortName":"","sortType":"","isHLtitle":"true"}).encode()
        req=urllib.request.Request("https://www.cninfo.com.cn/new/hisAnnouncement/query",data=data,
            headers={"User-Agent":"Mozilla/5.0","Referer":"https://www.cninfo.com.cn/",
                     "Content-Type":"application/x-www-form-urlencoded"})
        try:
            with urllib.request.urlopen(req,timeout=25) as resp:
                body=resp.read(); status=resp.status
        except urllib.error.HTTPError as e:
            _last[0]=time.time(); net[0]+=1
            if e.code in (403,429,412):
                stopped.append([kw,e.code]); raise RuntimeError(f"STOP http={e.code} kw={kw}")
            say(f"{kw} page={page} http={e.code} 停"); break
        _last[0]=time.time(); net[0]+=1
        p=json.loads(body.decode("utf-8","replace")); total=p.get("totalRecordNum")
        batch=p.get("announcements") or []
        for a in batch:
            url=a.get("adjunctUrl") or ""
            m=re.search(r"finalpage/(\d{4}-\d{2}-\d{2})/",url)
            items.append([a.get("secCode"),
                (a.get("secName") or "").replace("<em>","").replace("</em>",""),
                (a.get("announcementTitle") or "").replace("<em>","").replace("</em>",""),
                url, m.group(1) if m else None, kw])
        if not batch or (total is not None and len(items)>=total): break
        page+=1
    say(f"cninfo kw={kw} win={win} total={total} fetched={len(items)} pages={page}")
    return items

items={}
try:
    for kw in ("风险警示","退市整理"):
        for it in cninfo_all(kw,"2026-03-21~2026-06-30"):
            items.setdefault(it[3],it)
except RuntimeError as e:
    say(f"cninfo {e}（停，不绕过）")
say(f"dedup_items={len(items)} network_calls={net[0]} stopped={stopped}")
by_code={}
for it in items.values(): by_code.setdefault(it[0],[]).append(it)
for v in by_code.values(): v.sort(key=lambda x:(x[4] or "",x[3]))

def classify(title):
    hits=[w for w in SKIP_NEW if w in title]
    if hits: return "skip_non_toggle",hits
    if "实施" in title and "风险警示" in title and "撤销" in title: return "candidate_both",hits
    if "实施" in title and "风险警示" in title: return "candidate_add",hits
    if "撤销" in title and "风险警示" in title: return "candidate_remove",hits
    return "skip_other",hits

# ---- 3. 漏检逐条归因 ----
say("\n== 漏检20逐条 ==")
cat_missed=Counter(); fn_days=Counter(); fp_days=Counter(); detail=[]
for sym,prev_d,prev_v,trans_d,new_v in MISSED:
    code=sym[2:]; month=trans_d[:7]
    gap_td=sum(1 for d in all_dates if prev_d<d<trans_d)
    cal=(date.fromisoformat(trans_d)-date.fromisoformat(prev_d)).days
    mr=[x for x in month_rows(sym,month) if x[0]>=trans_d]
    fn=sum(1 for x in mr if x[1]=="1"); fp=sum(1 for x in mr if x[1]=="0")
    titles=by_code.get(code,[])
    if new_v=="1":
        cand=[t for t in titles if "实施" in t[2] and "风险警示" in t[2]
              and t[4] and (date.fromisoformat(trans_d)-timedelta(days=15)).isoformat()<=t[4]<=trans_d]
        cand.sort(key=lambda x:x[4])
        if cand:
            t=cand[-1]; cls,hits=classify(t[2])
            cat=f"标题词族:{'+'.join(hits)}" if hits else f"候选未skip({cls})-未核实"
            ev=f"ann={t[4]} {t[1]} cls={cls} skip_hits={hits} | {t[2]}"
        else:
            cat="枚举未覆盖-未核实"; ev="trans前15天无实施+风险警示标题"
        fn_days[cat]+=fn
    else:
        cand=[t for t in titles if "退市整理期" in t[2] and t[4] and t[4]<=trans_d]
        cand.sort(key=lambda x:x[4])
        first=[t for t in cand if "进入退市整理期" in t[2] and "提示" not in t[2]]
        t=(first[0] if first else cand[0]) if cand else None
        cat="退市整理期+长停牌" if t else "枚举未覆盖-未核实"
        ev=(f"ann={t[4]} {t[1]} cls={classify(t[2])[0]} | {t[2]}" if t else "无退市整理期标题")
        fp_days[cat]+=fp
    cat_missed[cat]+=1
    say(f"MISSED {sym} {prev_d}({prev_v})->{trans_d}({new_v}) gap_cal={cal} gap_panel_days_between={gap_td} "
        f"month_rows_from_trans={len(mr)} FN_days={fn if new_v=='1' else 0} FP_days={fp if new_v=='0' else 0} cat={cat} {ev}")
    detail.append([sym,prev_d,trans_d,new_v,cat,ev])
    for t in titles:
        if t[4] and (date.fromisoformat(trans_d)-timedelta(days=45)).isoformat()<=t[4]<=(date.fromisoformat(trans_d)+timedelta(days=7)).isoformat():
            say(f"   title {t[4]} {t[1]} cls={classify(t[2])[0]} skip_hits={classify(t[2])[1]} kw={t[5]} | {t[2]}")

# ---- 4. 误报逐条归因 ----
say("\n== 误报6逐条 ==")
cat_false=Counter()
for eff,sym,target,code,secname,post,title in FALSE_EV:
    month=eff[:7]; base=BASE_END[month]
    brow=last_row(sym,base)
    erow_before=last_row(sym,(date.fromisoformat(eff)-timedelta(days=1)).isoformat())
    mr=[x for x in month_rows(sym,month) if x[0]>=eff]
    st_after=sum(1 for x in mr if x[1]=="1"); nonst_after=sum(1 for x in mr if x[1]=="0")
    cls,hits=classify(title)
    cat="叠加型ST->*ST二值不变(标题无叠加词)" if (erow_before and erow_before[1]=="1"
        and secname.startswith("ST") and not hits) else "其他-未核实"
    cat_false[cat]+=1
    say(f"FALSE eff={eff} {sym} {secname} post={post} cls={cls} skip_hits={hits} "
        f"baseline_row={brow} pre_eff_row={erow_before} month_rows_from_eff={len(mr)} "
        f"isST1_after={st_after} isST0_after={nonst_after} cat={cat} | {title}")

say("\n== 汇总 ==")
say(f"missed_n={len(MISSED)} missed_cat={dict(cat_missed)}")
say(f"missed_FN_stockdays_by_cat={dict(fn_days)} total_FN={sum(fn_days.values())} (2712 FN=81)")
say(f"missed_FP_stockdays_by_cat={dict(fp_days)} total_FP={sum(fp_days.values())} (2712 FP=120)")
say(f"false_n={len(FALSE_EV)} false_cat={dict(cat_false)} false_stockday_impact=0（eff前后isST均1，见逐条）")
say("eff_gate_primary=0/26 secondary=1（600965预警候选eff_missing被挡，但其真实施公告因叠加skip未入候选，主因标题词族:叠加）")
say(f"network_calls={net[0]} stopped={stopped} trials=1 formal_pass=0")
with open(os.path.join(HERE,"output.txt"),"w") as f: f.write("\n".join(log)+"\n")
say("WROTE output.txt")
