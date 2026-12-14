#!/usr/bin/env python3
"""2716 退市整理排除态重构试接（诊断非回测，只观察不改面板）。

承2711：sz002731 isST 1->0不是摘帽，是终止上市进退市整理期（简称冠「退」，
面板记0），2706「风险警示」词族结构性盲区。本项把2711建议的排除态试接到
isST重构本地副本上验证，不改面板/不改规则上线。

预注册口径（跑数前冻结，词族只取2711已坐实的标题形态，不据本段结果调词）：
- 已知段：2026-01-01~2026-12-08（本地面板2026-12-09起isST为空、不可对账，
  空值行单列计数并排除；不按当前名称删史，面板逐日isST为对账真值）。
- 基底：已知段内以面板isST为ST集真值代理（2712已验公告重构ST集，本项只测
  新增的退市整理排除层，不重跑ST公告重构）；旧逻辑 state=ST/CLEAN 二态，
  isST 1->0即读作摘帽放行。
- 新逻辑三态：ST / EXCLUDED_DELIST（排除态）/ CLEAN。排除态事件来自巨潮
  公告窗2026-01-01~2026-12-08两词分页全取（终止上市/退市整理），主板过滤，
  标题分类（顺序判定）：
  ENTRY  = 含「进入退市整理期」或「退市整理期交易首日」或「退市整理期首日」；
  DECISION= 含「终止上市」且含「决定」，且不含事先告知/可能/申请/听证/复核/进展；
  其余（可能被终止上市/事先告知/风险提示/进展/申请等预警类）= WARN，不置态。
  ENTRY逐份读PDF抽进入退市整理期日期（eff门：抽不到日期不应用、单列unresolved，
  不用公告日冒充）；DECISION以公告日（adjunctUrl日期）置EXCLUDED_PENDING，
  若其后有ENTRY则以ENTRY eff日为排除态交易起始，两者都使该股不再读作CLEAN。
- 验证：(1)002731逐日：旧逻辑误读CLEAN股日 vs 新逻辑EXCLUDED股日；
  (2)2026已知段全部ENTRY样本：entry eff与面板isST 1->0变更日对齐
  （eff在(prev_row_date, trans_date]内）、entry后面板行数/isST集、末行日；
  (3)误伤核：ENTRY股中entry后仍交易>=30行或已知段末日仍有行者（疑似误排除）；
  2026全部isST 1->0变更按「有ENTRY对齐/无ENTRY」分类，无ENTRY者不逐条核公告、
  只记为非退市整理路径（摘帽等，未核实逐条），验排除层不吞正常出集；
  (4)DECISION无ENTRY股单列（停牌待进整理期等，未核实后续）。
串行>=1.0s，403/429/412立即停不重试。trials=2（见修正注），零阈值调参。
修正注（首跑后）：v1对每股全部ENTRY公告PDF取eff最小值，11只全对齐、误读
165股日全转排除态，但eff与面板变更日逐只全等仅9/11（600421取更正公告
杂散日期2026-05-30、605081取整理期风险提示杂散日期2026-06-06，各早2天，
因长停牌无行未影响股日计数）。修正：每股只读最早一篇ENTRY公告抽eff
（入期公告在入期前发布、明示入期日；整理期内重复风险提示不再覆盖），
并加「已知段内已结束股」审计（末行<2026-12-01者按ENTRY/DECISION/皆无分类，
查词族漏检）；secName剥<em>标签。修正后重跑，v1数字在report中留痕。
"""
import gzip, json, os, re, subprocess, tempfile, time
import urllib.request, urllib.error, urllib.parse
from collections import defaultdict

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
SEG = ("2026-01-01", "2026-12-08")
ANN_WIN = "2026-01-01~2026-12-08"
KEYWORDS = ["终止上市", "退市整理"]
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
res = {"formal_pass": 0, "trials": 2, "network_calls": 0, "stopped": []}
_last = [0.0]

def fetch(req, timeout=25):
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

# ---------- 1. 面板（已知段） ----------
print(f"== 面板 已知段 {SEG[0]}~{SEG[1]} ==")
by = defaultdict(list)   # sym -> [(date,isST,close)]
blank_isst = 0; total_rows = 0
with gzip.open(PANEL, "rt") as f:
    header = f.readline().strip().split(",")
    di, si, ci, ii = (header.index("date"), header.index("symbol"),
                      header.index("close"), header.index("isST"))
    for line in f:
        p = line.rstrip("\n").split(",")
        if p[di] < "2025-12-01":
            continue
        total_rows += 1
        if p[ii] not in ("0", "1"):
            blank_isst += 1
            continue
        if p[di] <= SEG[1]:
            by[p[si]].append((p[di], p[ii], p[ci]))
for sym in by:
    by[sym].sort()
print(f"panel_rows_from2025-12={total_rows} blank_isST_rows_excluded={blank_isst} "
      f"symbols={len(by)}")
seg_rows = {s: [r for r in rs if SEG[0] <= r[0] <= SEG[1]] for s, rs in by.items()}
trans10 = []  # (trans_date,sym,prev_date)
for sym, rs in by.items():
    for a, b in zip(rs, rs[1:]):
        if a[1] == "1" and b[1] == "0" and SEG[0] <= b[0] <= SEG[1]:
            trans10.append((b[0], sym, a[0]))
trans10.sort()
print(f"isST_1to0_transitions_2026known={len(trans10)} stocks={len({t[1] for t in trans10})}")

# ---------- 2. 巨潮枚举两词 ----------
print(f"\n== 巨潮hisAnnouncement枚举 窗={ANN_WIN} ==")
def cninfo_all(kw):
    items, total, page = [], None, 1
    while True:
        data = urllib.parse.urlencode(
            {"pageNum": page, "pageSize": 30, "column": "szse", "tabName": "fulltext",
             "plate": "", "stock": "", "searchkey": kw, "secid": "", "category": "",
             "trade": "", "seDate": ANN_WIN, "sortName": "", "sortType": "",
             "isHLtitle": "true"}).encode()
        req = urllib.request.Request(
            "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data,
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/",
                     "Content-Type": "application/x-www-form-urlencoded"})
        status, body = fetch(req)
        if status != 200:
            print(f"kw={kw} page={page} http={status} 停"); break
        payload = json.loads(body.decode("utf-8", errors="replace"))
        total = payload.get("totalRecordNum")
        batch = [[a.get("secCode"), (a.get("secName") or "").replace("<em>", "").replace("</em>", ""),
                  (a.get("announcementTitle") or "").replace("<em>", "").replace("</em>", ""),
                  a.get("adjunctUrl")] for a in (payload.get("announcements") or [])]
        items += batch
        if not batch or (total is not None and len(items) >= total):
            break
        page += 1
        if page > 80:
            print(f"kw={kw} page_cap=80 停（未取齐，标注未核实）"); break
    print(f"kw={kw} total={total} fetched={len(items)} pages={page}")
    return items

all_items = {}
try:
    for kw in KEYWORDS:
        for it in cninfo_all(kw):
            if it[3]:
                all_items[it[3]] = it
except RuntimeError as e:
    print(f"巨潮通道 {e}（停，不绕过）"); res["cninfo_error"] = str(e)
main_items = [it for it in all_items.values() if it[0] and it[0][:3] in MAIN]
print(f"dedup_items={len(all_items)} main_board_items={len(main_items)} "
      f"main_stocks={len({it[0] for it in main_items})}")

def ann_date(url):
    m = re.search(r"/(\d{4}-\d{2}-\d{2})/", url or "")
    return m.group(1) if m else None

def classify(title):
    if any(w in title for w in ("进入退市整理期", "退市整理期交易首日", "退市整理期首日")):
        return "ENTRY"
    if "终止上市" in title and "决定" in title and not any(
            w in title for w in ("事先告知", "可能", "申请", "听证", "复核", "进展")):
        return "DECISION"
    return "WARN"

cls = defaultdict(list)
for code, nm, title, url in main_items:
    cls[classify(title)].append((code, nm, title, url, ann_date(url)))
for k in ("ENTRY", "DECISION", "WARN"):
    print(f"class={k} items={len(cls[k])} stocks={len({x[0] for x in cls[k]})}")
print("\n-- ENTRY标题逐条 --")
for code, nm, title, url, ad in sorted(cls["ENTRY"], key=lambda x: (x[4] or "", x[0])):
    print(f"ENTRY {ad} {code} {nm} | {title} | {url}")
print("\n-- DECISION标题逐条 --")
for code, nm, title, url, ad in sorted(cls["DECISION"], key=lambda x: (x[4] or "", x[0])):
    print(f"DECISION {ad} {code} {nm} | {title} | {url}")

# ---------- 3. ENTRY PDF抽eff日 ----------
print("\n== ENTRY PDF抽进入退市整理期日期（eff门） ==")
EFF_PATS = [
    re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日[^。；]{0,30}?(?:复牌并)?进入退市整理期"),
    re.compile(r"进入退市整理期[^。；]{0,30}?(\d{4})年(\d{1,2})月(\d{1,2})日"),
    re.compile(r"退市整理期(?:起始日|首日|交易首日)[^。；]{0,20}?(\d{4})年(\d{1,2})月(\d{1,2})日"),
]
def pdf_text(url):
    req = urllib.request.Request("https://static.cninfo.com.cn/" + url,
                                 headers={"User-Agent": "Mozilla/5.0",
                                          "Referer": "https://www.cninfo.com.cn/"})
    status, body = fetch(req)
    if status != 200:
        return None
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
        tf.write(body); pdf = tf.name
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"],
                         capture_output=True, text=True).stdout
    os.unlink(pdf)
    return re.sub(r"\s+", "", txt)

entry_events = {}   # code -> (eff, ann_date, name, title)
unresolved = []
earliest_entry = {}
for it in cls["ENTRY"]:
    if it[0] not in earliest_entry or (it[4] or "") < (earliest_entry[it[0]][4] or ""):
        earliest_entry[it[0]] = it
print(f"earliest_entry_announcements={len(earliest_entry)}")
for code, nm, title, url, ad in sorted(earliest_entry.values(), key=lambda x: (x[4] or "", x[0])):
    try:
        txt = pdf_text(url)
    except RuntimeError as e:
        print(f"  {e}（停）"); break
    eff = None
    if txt:
        for pat in EFF_PATS:
            m = pat.search(txt)
            if m:
                eff = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
                break
    print(f"ENTRY_PDF {code} {nm} ann={ad} eff={eff} | {title}")
    if eff is None:
        unresolved.append((code, ad, title))
    else:
        entry_events[code] = (eff, ad, nm, title)
print(f"entry_events_applied={len(entry_events)} entry_unresolved={len(unresolved)} "
      f"unresolved={unresolved}")

decision_first = {}
for code, nm, title, url, ad in cls["DECISION"]:
    if ad and (code not in decision_first or ad < decision_first[code][0]):
        decision_first[code] = (ad, nm, title)
print(f"decision_stocks={len(decision_first)} "
      f"decision_without_entry={sorted(set(decision_first) - set(entry_events))}")

# ---------- 4. 三态本地副本验证 ----------
print("\n== 三态验证（旧二态误读 vs 新排除态） ==")
def sym_of(code):
    return ("sh" if code[0] == "6" else "sz") + code

old_misread_days = new_excluded_days = 0
aligned = misaligned = 0
false_excl_suspects = []
for code, (eff, ad, nm, title) in sorted(entry_events.items(), key=lambda kv: kv[1][0]):
    sym = sym_of(code)
    rows = seg_rows.get(sym, [])
    after = [r for r in rows if r[0] >= eff]
    after_isst = sorted({r[1] for r in after})
    # 旧逻辑：eff后isST=0行读作CLEAN（误读）；新逻辑：同行读作EXCLUDED_DELIST
    misread = sum(1 for r in after if r[1] == "0")
    old_misread_days += misread
    new_excluded_days += len(after)
    tr = [(t[0], t[2]) for t in trans10 if t[1] == sym]
    hit = [t for t in tr if t[1] < eff <= t[0]]
    if hit:
        aligned += 1
    else:
        misaligned += 1
    last = rows[-1][0] if rows else None
    suspect = len(after) >= 30 or (rows and rows[-1][0] >= "2026-12-01")
    if suspect:
        false_excl_suspects.append(code)
    print(f"STOCK {sym} {nm} eff={eff} ann={ad} rows_after_eff={len(after)} "
          f"isST_after={after_isst} old_misread_clean_days={misread} "
          f"trans10={tr} aligned={bool(hit)} last_row_known={last} suspect={suspect}")
print(f"entry_stocks={len(entry_events)} aligned_1to0={aligned} misaligned={misaligned} "
      f"old_misread_clean_stock_days={old_misread_days} "
      f"new_excluded_stock_days={new_excluded_days} "
      f"false_exclusion_suspects={false_excl_suspects}")

# 002731逐日
print("\n-- sz002731逐日三态（2026-10-01~11-15） --")
eff731 = entry_events.get("002731", (None,))[0]
for d, isst, close in seg_rows.get("sz002731", []):
    if "2026-10-01" <= d <= "2026-11-15":
        old = "ST" if isst == "1" else "CLEAN"
        new = "EXCLUDED_DELIST" if eff731 and d >= eff731 else old
        print(f"DAY {d} isST={isst} close={close} old={old} new={new}")

# 全部1->0分类
entry_syms = {sym_of(c) for c in entry_events}
with_entry = [t for t in trans10 if t[1] in entry_syms]
without_entry = [t for t in trans10 if t[1] not in entry_syms]
print(f"\ntrans10_total={len(trans10)} with_entry_event={len(with_entry)} "
      f"without_entry_event={len(without_entry)}")
print(f"with_entry_list={with_entry}")

# DECISION无ENTRY逐股面板尾
print("\n-- DECISION无ENTRY股面板尾 --")
for code in sorted(set(decision_first) - set(entry_events)):
    sym = sym_of(code); rows = seg_rows.get(sym, [])
    print(f"PENDING {sym} {decision_first[code][1]} decision_ann={decision_first[code][0]} "
          f"last_row_known={rows[-1] if rows else None} "
          f"title={decision_first[code][2]}")

print("\n-- 已知段内已结束股审计（末行<2026-12-01） --")
ended = [(rs[-1][0], sym, rs[-1][1]) for sym, rs in seg_rows.items()
         if rs and rs[-1][0] < "2026-12-01"]
for last, sym, isst in sorted(ended):
    code = sym[2:]
    tag = "ENTRY" if code in entry_events else ("DECISION" if code in decision_first else "NEITHER")
    print(f"ENDED {sym} last={last} last_isST={isst} class={tag}")
print(f"ended_total={len(ended)} ended_entry={sum(1 for _,s,_ in ended if s[2:] in entry_events)} "
      f"ended_decision_only={sum(1 for _,s,_ in ended if s[2:] in decision_first and s[2:] not in entry_events)} "
      f"ended_neither={sum(1 for _,s,_ in ended if s[2:] not in entry_events and s[2:] not in decision_first)}")

print(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} "
      f"trials={res['trials']} formal_pass={res['formal_pass']}")
print("结论数据：见上（排除态是否消除1->0误读、是否误伤正常出集，由计数判定）")
