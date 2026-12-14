#!/usr/bin/env python3
"""2693 isST公告路线小闭环验证（诊断非回测，不改面板）。

承2687路线2（公告重构逐日isST）小闭环：
 1) 读两例公告PDF定生效日：603778实施其他风险警示（2026-12-08公告）、
    002305撤销退市风险警示及继续实施其他风险警示（2026-12-12公告）。
 2) 名称集差集样本（实为全集）：面板2026-12-07..14并集符号，基线=每股
    <=2026-12-08最后已知isST；当前名称ST集=新浪hq批量名称（串行限速）；
    差集（新增/消失）逐只列出，并用巨潮2026-12-08~14四关键词事件重构集对照，
    未解释差集计数。
 3) 全量成本：巨潮四窄关键词+宽词「风险警示」在2025全年/2026年内/延段窗的
    totalRecordNum，估列表分页+PDF逐条读取的请求数与串行时长（假设明示）。
网络串行间隔>=1.0s；403/429/412立即停该通道并记录，不绕过。
依赖：pdftotext（poppler）抽PDF文本；缺失时生效日标未核实。
写 output.txt / results.json。不改面板、不改HELPER_TODO。
"""
import csv, gzip, json, os, re, shutil, subprocess, time
import urllib.request, urllib.error, urllib.parse
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
CASES = [
    ("603778", "sh603778", "实施其他风险警示", "finalpage/2026-12-08/1225712843.PDF"),
    ("002305", "sz002305", "撤销退市风险警示及继续实施其他风险警示",
     "finalpage/2026-12-12/1225722908.PDF"),
]
KEYWORDS = ["实施退市风险警示", "撤销退市风险警示", "实施其他风险警示", "撤销其他风险警示"]
res = {"formal_pass": 0, "trials": 1, "network_calls": 0, "stopped": []}
log = []
def say(s=""):
    print(s, flush=True); log.append(s)

_last = [0.0]
def fetch(req, timeout=20):
    """串行限速>=1.0s；403/429/412抛StopChannel。返回(status, bytes)。"""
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

# ---------- 1. 本地面板：基线isST集 + 两例行 ----------
say("== 本地面板基线（<=2026-12-08最后已知isST）与延段漏斗 ==")
funnel = defaultdict(lambda: [0, 0, 0])
last_known = {}          # sym -> (date,isST) <=2026-12-08, 2026-11-01起
union_syms = set()       # 2026-12-07..14有行
case_rows = defaultdict(list)
with gzip.open(PANEL, "rt") as f:
    for row in csv.DictReader(f):
        d, sym = row["date"], row["symbol"]
        if d >= "2026-12-07":
            k = funnel[d]; k[0] += 1; k[1] += row["isST"] != ""; k[2] += row["isST"] == "1"
            union_syms.add(sym)
            if sym in ("sh603778", "sz002305"):
                case_rows[sym].append([d, row["close"], row["isST"]])
        if "2026-11-01" <= d <= "2026-12-08" and row["isST"] != "":
            if sym not in last_known or d > last_known[sym][0]:
                last_known[sym] = (d, row["isST"])
for d in sorted(funnel):
    k = funnel[d]
    say(f"{d} rows={k[0]} isST_nonnull={k[1]} isST1={k[2]}")
baseline_st = {s for s, (d, v) in last_known.items() if v == "1"}
say(f"union_syms(12-07..14有行)={len(union_syms)} last_known_cover={len(last_known)} "
    f"baseline_ST(<=12-08最后已知=1)={len(baseline_st)}")
say(f"union中无基线isST={sorted(union_syms - set(last_known))}")
for sym in ("sh603778", "sz002305"):
    say(f"{sym} panel_rows={case_rows[sym]} last_known={last_known.get(sym)}")
res["panel"] = {"funnel": {d: funnel[d] for d in sorted(funnel)},
                "union_n": len(union_syms), "baseline_st_n": len(baseline_st),
                "case_rows": dict(case_rows),
                "case_last_known": {s: last_known.get(s) for s in ("sh603778", "sz002305")}}

# ---------- 2. 两例公告PDF定生效日 ----------
say("\n== 两例公告PDF（巨潮static，公开源） ==")
KEY = re.compile(r"(实施|撤销|停牌|复牌|简称|涨跌幅|风险警示|生效|自20|起|变更为)")
pdf_res = {}
for code, sym, tag, adjunct in CASES:
    entry = {"tag": tag, "adjunctUrl": adjunct}
    try:
        req = urllib.request.Request("https://static.cninfo.com.cn/" + adjunct,
                                     headers={"User-Agent": "Mozilla/5.0",
                                              "Referer": "https://www.cninfo.com.cn/"})
        status, body = fetch(req)
        entry["http"] = status; entry["bytes"] = len(body)
        say(f"{code} http={status} bytes={len(body)} head={body[:5]!r}")
        text = ""
        if status == 200 and body[:4] == b"%PDF" and shutil.which("pdftotext"):
            p = os.path.join(HERE, f"ann_{code}.pdf")
            with open(p, "wb") as fh:
                fh.write(body)
            out = subprocess.run(["pdftotext", "-layout", p, "-"],
                                 capture_output=True, timeout=60)
            text = out.stdout.decode("utf-8", errors="replace")
            os.remove(p)
        entry["text_chars"] = len(text)
        lines = [re.sub(r"\s+", "", ln) for ln in text.splitlines()]
        lines = [ln for ln in lines if ln]
        hits = [ln for ln in lines if KEY.search(ln) and
                re.search(r"(20\d\d年|停牌|复牌|简称|涨跌幅限制|实施|撤销)", ln)]
        entry["key_lines"] = hits[:40]
        for ln in hits[:40]:
            say(f"  {code}| {ln}")
        entry["full_text_head"] = "".join(lines)[:600]
    except RuntimeError as e:
        entry["error"] = str(e); say(f"{code} {e}（停，不绕过）")
    except Exception as e:
        entry["error"] = f"{type(e).__name__}:{e}"; say(f"{code} 失败 {entry['error']}")
    pdf_res[code] = entry
res["announcements"] = pdf_res

# ---------- 3. 当前名称ST集（新浪hq批量，union全集） ----------
say("\n== 当前名称集（新浪hq批量，union全集串行） ==")
names = {}
syms_sorted = sorted(union_syms)
BATCH = 150
try:
    for i in range(0, len(syms_sorted), BATCH):
        batch = syms_sorted[i:i + BATCH]
        req = urllib.request.Request("https://hq.sinajs.cn/list=" + ",".join(batch),
                                     headers={"Referer": "https://finance.sina.com.cn",
                                              "User-Agent": "Mozilla/5.0"})
        status, body = fetch(req)
        if status != 200:
            say(f"batch{i//BATCH} http={status} 停名称通道"); break
        for line in body.decode("gbk", errors="replace").strip().splitlines():
            if "hq_str_" not in line or '"' not in line:
                continue
            sym = line.split("hq_str_")[1].split("=")[0]
            nm = line.split('"')[1].split(",")[0]
            if nm:
                names[sym] = nm
        say(f"batch{i//BATCH} http=200 cum_names={len(names)}/{len(syms_sorted)}")
except RuntimeError as e:
    say(f"名称通道 {e}（停，不绕过）")
name_st = {s for s, nm in names.items() if "ST" in nm.upper()}
missing_names = sorted(union_syms - set(names))
added = sorted(name_st - baseline_st)                    # 基线非ST/未知 -> 现名ST
removed = sorted((baseline_st & set(names)) - name_st)   # 基线ST -> 现名非ST
say(f"names_got={len(names)} missing={len(missing_names)} {missing_names[:20]}")
say(f"name_ST_n={len(name_st)} baseline_ST_n={len(baseline_st)}")
say(f"added(现ST基线非ST)={[(s, names[s], last_known.get(s)) for s in added]}")
say(f"removed(基线ST现非ST)={[(s, names[s], last_known.get(s)) for s in removed]}")
say(f"baseline_ST无当前名称={sorted(baseline_st - set(names))}")
res["name_diff"] = {"names_got": len(names), "missing": missing_names,
                    "name_st_n": len(name_st),
                    "added": [[s, names[s], last_known.get(s)] for s in added],
                    "removed": [[s, names[s], last_known.get(s)] for s in removed],
                    "baseline_st_no_name": sorted(baseline_st - set(names))}

# ---------- 4. 巨潮事件窗重构对照 + 宽词漏检样本 + 年度计数（成本） ----------
say("\n== 巨潮hisAnnouncement：延段窗事件/宽词样本/年度计数 ==")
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

events = {}
try:
    for kw in KEYWORDS:
        st, total, items = cninfo(kw, "2026-12-08~2026-12-14")
        events[kw] = {"http": st, "total": total, "items": items}
        say(f"延段窗 {kw} http={st} total={total} items={items}")
    st, total, items = cninfo("风险警示", "2026-12-08~2026-12-14")
    narrow_titles = {it[3] for kw in KEYWORDS for it in events[kw]["items"]}
    wide_only = [it for it in items if it[3] not in narrow_titles]
    say(f"延段窗 宽词风险警示 http={st} total={total} 页内{len(items)}条 "
        f"宽词独有(窄词未命中)={wide_only}")
    res["cninfo_ext_window"] = {"events": events, "wide_total": total,
                                "wide_items": items, "wide_only": wide_only}
    counts = {}
    for label, sedate in [("2025全年", "2025-01-01~2025-12-31"),
                          ("2026年内至12-14", "2026-01-01~2026-12-14")]:
        counts[label] = {}
        for kw in KEYWORDS + ["风险警示"]:
            st, total, _ = cninfo(kw, sedate, page_size=1)
            counts[label][kw] = total
            say(f"{label} {kw} http={st} totalRecordNum={total}")
    res["cninfo_counts"] = counts
except RuntimeError as e:
    say(f"巨潮通道 {e}（停，不绕过）"); res["cninfo_error"] = str(e)

# 重构对照：基线 + 延段窗主板事件（实施->入集/撤销其他->出集；撤销退市但继续其他->仍在集）
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
def sym_of(code):
    return ("sh" if code[0] == "6" else "sz") + code
recon = set(baseline_st)
recon_notes = []
if "cninfo_ext_window" in res:
    seen = set()
    for kw in KEYWORDS:
        for code, nm, title, url in events[kw]["items"]:
            if not code.startswith(MAIN) or url in seen:
                continue
            seen.add(url)
            s = sym_of(code)
            if "撤销" in title and "继续实施其他风险警示" in title:
                recon_notes.append([s, title, "撤销退市+继续其他->仍isST=1(集不变)"])
            elif kw.startswith("实施"):
                recon.add(s); recon_notes.append([s, title, "实施->入集"])
            elif kw.startswith("撤销"):
                recon.discard(s); recon_notes.append([s, title, "撤销->出集(须PDF核是否全摘)"])
    for n in recon_notes:
        say(f"重构事件 {n}")
    unexplained_add = sorted(name_st - recon)
    unexplained_rm = sorted((recon & set(names)) - name_st)
    say(f"recon_ST_n={len(recon)} name_ST_n={len(name_st)} "
        f"未解释新增(现名ST不在重构集)={[(s, names.get(s)) for s in unexplained_add]} "
        f"未解释消失(重构集现名非ST)={[(s, names.get(s)) for s in unexplained_rm]}")
    res["recon"] = {"recon_st_n": len(recon), "notes": recon_notes,
                    "unexplained_added": unexplained_add,
                    "unexplained_removed": unexplained_rm}

say(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} formal_pass=0")
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as f:
    f.write("\n".join(log) + "\n")
say("WROTE output.txt results.json")
