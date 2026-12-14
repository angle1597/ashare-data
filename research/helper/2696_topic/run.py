#!/usr/bin/env python3
"""2696 isST公告重构延段试算（观察非回测，不改面板）。

按2693方法：12-08基线ST集（每股<=2026-12-08最后已知isST）+ 公告事件
（巨潮宽词「风险警示」+四窄关键词，窗2026-12-08~14；另查2026-12-01~07
宽词标题，防窗前公告延段内生效）重构2026-12-09/10/11/14逐日isST集，
逐日与当前名称ST集（新浪hq全集，历史逐日名称集不可得、只作当前锚）
及面板当日行集对账；主板事件逐只读PDF定生效日与变更后简称。
网络串行间隔>=1.0s；403/429/412立即停该通道并记录，不绕过。
依赖pdftotext；写output.txt/results.json。不改面板、不改HELPER_TODO。
"""
import csv, gzip, json, os, re, shutil, subprocess, time
import urllib.request, urllib.error, urllib.parse
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
DAYS = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
KEYWORDS = ["实施退市风险警示", "撤销退市风险警示", "实施其他风险警示", "撤销其他风险警示"]
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
res = {"formal_pass": 0, "trials": 1, "network_calls": 0, "stopped": []}
log = []
def say(s=""):
    print(s, flush=True); log.append(s)

_last = [0.0]
def fetch(req, timeout=20):
    wait = 1.0 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            _last[0] = time.time(); res["network_calls"] += 1
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        _last[0] = time.time(); res["network_calls"] += 1
        if e.code in (403, 429, 412):
            res["stopped"].append([req.full_url[:80], e.code])
            raise RuntimeError(f"STOP http={e.code} {req.full_url[:80]}")
        return e.code, b""

# ---------- 1. 面板：基线 + 逐日行集/字段漏斗 ----------
say("== 面板基线（<=2026-12-08最后已知isST）与逐日漏斗 ==")
funnel = defaultdict(lambda: [0, 0, 0, 0, 0])  # rows,isST非空,isST1,amount非空,turnover非空
rows_by_day = defaultdict(set)
last_known = {}
union_syms = set()
with gzip.open(PANEL, "rt") as f:
    for row in csv.DictReader(f):
        d, sym = row["date"], row["symbol"]
        if d >= "2026-12-07":
            k = funnel[d]
            k[0] += 1; k[1] += row["isST"] != ""; k[2] += row["isST"] == "1"
            k[3] += row.get("amount", "") != ""; k[4] += row.get("turnover", "") != ""
            rows_by_day[d].add(sym); union_syms.add(sym)
        if "2026-11-01" <= d <= "2026-12-08" and row["isST"] != "":
            if sym not in last_known or d > last_known[sym][0]:
                last_known[sym] = (d, row["isST"])
for d in sorted(funnel):
    k = funnel[d]
    say(f"{d} rows={k[0]} isST_nonnull={k[1]} isST1={k[2]} amount_nonnull={k[3]} turnover_nonnull={k[4]}")
baseline_st = {s for s, (d, v) in last_known.items() if v == "1"}
say(f"union_syms(12-07..14有行)={len(union_syms)} last_known_cover={len(last_known)} "
    f"baseline_ST={len(baseline_st)} union中无基线={sorted(union_syms - set(last_known))}")
prev = None
for d in sorted(rows_by_day):
    if prev:
        say(f"行集变化 {prev}->{d} 新增行={sorted(rows_by_day[d]-rows_by_day[prev])} "
            f"消失行={sorted(rows_by_day[prev]-rows_by_day[d])}")
    prev = d
res["panel"] = {"funnel": {d: funnel[d] for d in sorted(funnel)},
                "union_n": len(union_syms), "baseline_st_n": len(baseline_st),
                "baseline_st": sorted(baseline_st)}

# ---------- 2. 巨潮事件枚举：延段窗四窄+宽词，窗前一周宽词 ----------
say("\n== 巨潮hisAnnouncement事件枚举 ==")
def cninfo(kw, sedate, page_size=30, page=1):
    data = urllib.parse.urlencode(
        {"pageNum": page, "pageSize": page_size, "column": "szse", "tabName": "fulltext",
         "plate": "", "stock": "", "searchkey": kw, "secid": "", "category": "",
         "trade": "", "seDate": sedate, "sortName": "", "sortType": "",
         "isHLtitle": "true"}).encode()
    req = urllib.request.Request(
        "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data,
        headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/",
                 "Content-Type": "application/x-www-form-urlencoded"})
    status, body = fetch(req)
    if status != 200:
        return status, None, []
    payload = json.loads(body.decode("utf-8", errors="replace"))
    items = [[a.get("secCode"), a.get("secName"),
              (a.get("announcementTitle") or "").replace("<em>", "").replace("</em>", ""),
              a.get("adjunctUrl")] for a in (payload.get("announcements") or [])]
    return status, payload.get("totalRecordNum"), items

events, wide_items, pre_items = {}, [], []
try:
    for kw in KEYWORDS:
        st, total, items = cninfo(kw, "2026-12-08~2026-12-14")
        events[kw] = {"http": st, "total": total, "items": items}
        say(f"延段窗 {kw} http={st} total={total} items={items}")
    st, total, wide_items = cninfo("风险警示", "2026-12-08~2026-12-14")
    narrow_urls = {it[3] for kw in KEYWORDS for it in events[kw]["items"]}
    wide_only = [it for it in wide_items if it[3] not in narrow_urls]
    say(f"延段窗 宽词风险警示 http={st} total={total} 页内{len(wide_items)}条 宽词独有={wide_only}")
    st, total, pre_items = cninfo("风险警示", "2026-12-01~2026-12-07")
    pre_main = [it for it in pre_items if it[0] and it[0].startswith(MAIN)]
    say(f"窗前周12-01~07 宽词 http={st} total={total} 页内{len(pre_items)}条 主板条目={pre_main}")
    res["cninfo"] = {"events": events, "wide_total": total, "wide_only": wide_only,
                     "pre_week_items": pre_items, "pre_week_main": pre_main}
except RuntimeError as e:
    say(f"巨潮通道 {e}（停，不绕过）"); res["cninfo_error"] = str(e)

# 主板事件去重（按adjunctUrl）
main_events = {}
for kw in KEYWORDS:
    for code, nm, title, url in events.get(kw, {}).get("items", []):
        if code and code.startswith(MAIN) and url not in main_events:
            main_events[url] = [code, nm, title, url]
for code, nm, title, url in wide_items:
    if code and code.startswith(MAIN) and url not in main_events:
        main_events[url] = [code, nm, title, url]
say(f"延段窗主板事件去重={len(main_events)} {sorted(main_events.values())}")

# ---------- 3. 主板事件逐只读PDF：生效日/变更后简称 ----------
say("\n== 主板事件PDF（生效日与变更后简称） ==")
KEY = re.compile(r"(实施起始日|撤销.*起始|自20\d\d年|停牌|复牌|简称由|变更为|实施后|继续实施|叠加实施|进展)")
pdf_res = {}
for code, nm, title, url in sorted(main_events.values()):
    entry = {"secName": nm, "title": title, "adjunctUrl": url}
    try:
        req = urllib.request.Request("https://static.cninfo.com.cn/" + url,
                                     headers={"User-Agent": "Mozilla/5.0",
                                              "Referer": "https://www.cninfo.com.cn/"})
        status, body = fetch(req)
        entry["http"] = status; entry["bytes"] = len(body)
        text = ""
        if status == 200 and body[:4] == b"%PDF" and shutil.which("pdftotext"):
            p = os.path.join(HERE, f"ann_{code}.pdf")
            with open(p, "wb") as fh:
                fh.write(body)
            out = subprocess.run(["pdftotext", "-layout", p, "-"],
                                 capture_output=True, timeout=60)
            text = out.stdout.decode("utf-8", errors="replace")
            os.remove(p)
        lines = [re.sub(r"\s+", "", ln) for ln in text.splitlines()]
        lines = [ln for ln in lines if ln]
        hits = [ln for ln in lines if KEY.search(ln)][:25]
        entry["key_lines"] = hits
        say(f"{code} {title} http={status} bytes={len(body)}")
        for ln in hits:
            say(f"  {code}| {ln}")
    except RuntimeError as e:
        entry["error"] = str(e); say(f"{code} {e}（停，不绕过）")
    except Exception as e:
        entry["error"] = f"{type(e).__name__}:{e}"; say(f"{code} 失败 {entry['error']}")
    pdf_res[code] = entry
res["pdfs"] = pdf_res

# ---------- 4. 当前名称ST集（新浪hq全集） ----------
say("\n== 当前名称集（新浪hq批量，union全集串行） ==")
names = {}
syms_sorted = sorted(union_syms)
try:
    for i in range(0, len(syms_sorted), 150):
        batch = syms_sorted[i:i + 150]
        req = urllib.request.Request("https://hq.sinajs.cn/list=" + ",".join(batch),
                                     headers={"Referer": "https://finance.sina.com.cn",
                                              "User-Agent": "Mozilla/5.0"})
        status, body = fetch(req)
        if status != 200:
            say(f"batch{i//150} http={status} 停名称通道"); break
        for line in body.decode("gbk", errors="replace").strip().splitlines():
            if "hq_str_" not in line or '"' not in line:
                continue
            sym = line.split("hq_str_")[1].split("=")[0]
            nm = line.split('"')[1].split(",")[0]
            if nm:
                names[sym] = nm
    say(f"names_got={len(names)}/{len(syms_sorted)} missing={sorted(union_syms-set(names))}")
except RuntimeError as e:
    say(f"名称通道 {e}（停，不绕过）")
name_st = {s for s, nm in names.items() if "ST" in nm.upper()}
say(f"name_ST_n={len(name_st)} added_vs_baseline={[(s, names[s]) for s in sorted(name_st-baseline_st)]} "
    f"removed_vs_baseline={[(s, names[s]) for s in sorted((baseline_st & set(names))-name_st)]}")

# ---------- 5. 逐日重构 + 逐日对账 ----------
# 事件生效表（据上节PDF明示，2693已核两例；进展/叠加无成员变化）：
#  sh603778 实施其他 生效2026-12-09 入集；sz002305 撤销退市+继续其他 生效2026-12-15（窗外）仍1；
#  sh600735 进展、sh600818 叠加：本已在基线集，成员不变（脚本断言基线成员身份）。
say("\n== 窗前周候选生效核（防窗前公告延段内生效） ==")
# 窗前周主板条目中非进展/非叠加的状态变更候选：000877将被实施(12-03)、
# 000698撤销其他暨停复牌(12-02)；核其是否已被12-08基线吸收。
for s in ("sz000877", "sz000698"):
    say(f"窗前候选 {s} in_baseline_ST={s in baseline_st} last_known={last_known.get(s)} "
        f"name={names.get(s)} in_name_ST={s in name_st}")
res["pre_week_candidates"] = {s: [s in baseline_st, last_known.get(s), names.get(s)]
                              for s in ("sz000877", "sz000698")}

say("\n== 逐日重构（基线140 + 生效事件）与对账 ==")
for s in ("sh600735", "sh600818", "sz002305"):
    say(f"基线成员核 {s} in_baseline_ST={s in baseline_st} last_known={last_known.get(s)} name={names.get(s)}")
say(f"基线成员核 sh603778 in_baseline_ST={'sh603778' in baseline_st} "
    f"last_known={last_known.get('sh603778')} name={names.get('sh603778')}")
EFFECTIVE = [("2026-12-09", "sh603778", "add", "实施其他风险警示生效（PDF实施起始日2026-12-09）")]
daily = {}
for d in DAYS:
    recon = set(baseline_st)
    applied = []
    for eff, sym, act, note in EFFECTIVE:
        if eff <= d:
            (recon.add if act == "add" else recon.discard)(sym)
            applied.append([eff, sym, act])
    rows = rows_by_day[d]
    unexpl_add = sorted(name_st - recon)
    unexpl_rm = sorted((recon & set(names)) - name_st)
    no_row = sorted(recon - rows)
    say(f"{d} recon_ST_n={len(recon)} applied={applied} vs_baseline新增={sorted(recon-baseline_st)} "
        f"消失={sorted(baseline_st-recon)}")
    say(f"{d} vs当前名称集 name_ST_n={len(name_st)} 未解释新增={[(s, names.get(s)) for s in unexpl_add]} "
        f"未解释消失={[(s, names.get(s)) for s in unexpl_rm]}")
    say(f"{d} 面板行 rows={len(rows)} recon中有行={len(recon & rows)} recon无行(停牌等)={[(s, names.get(s)) for s in no_row]} "
        f"name_ST无行={sorted(name_st - rows)}")
    daily[d] = {"recon_st_n": len(recon), "recon_st": sorted(recon), "applied": applied,
                "unexplained_added": unexpl_add, "unexplained_removed": unexpl_rm,
                "recon_no_row": no_row, "rows": len(rows)}
res["daily"] = daily
res["name_diff"] = {"names_got": len(names), "name_st_n": len(name_st),
                    "name_st": sorted(name_st)}

say(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} formal_pass=0")
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as f:
    f.write("\n".join(log) + "\n")
say("WROTE output.txt results.json")
