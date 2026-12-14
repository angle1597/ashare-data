#!/usr/bin/env python3
"""2701 isST公告重构历史段验证（诊断非回测，只观察不改面板）。

2696方法在面板已知段2026-11验证：月初基线（每股<=2026-10-30最后已知isST）
+ 公告事件（巨潮宽词「风险警示」+四窄关键词，公告窗2026-10-20~11-30，
分页全取，防窗前公告11月内生效）重构2026-11逐日isST集，与面板逐日isST对账。
重构规则预注册、盲于11月面板变更：标题分类（进展/叠加/可能/申请/提示不toggle；
实施->入集候选，撤销->出集候选），候选逐只读PDF抽生效日与变更后简称，
以变更后简称是否含ST定目标成员状态、生效日起应用；抽不出者不toggle并记未决。
误差=有行股日上的FP/FN。网络串行>=1.0s；403/429/412立即停该通道不绕过。
依赖pdftotext；写output.txt/results.json。不改面板、不改HELPER_TODO。
"""
import csv, gzip, json, os, re, shutil, subprocess, time
import urllib.request, urllib.error, urllib.parse
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
BASE_END, WIN = "2026-10-30", ("2026-11-02", "2026-11-30")
ANN_WIN = "2026-10-20~2026-11-30"
KEYWORDS = ["实施退市风险警示", "撤销退市风险警示", "实施其他风险警示", "撤销其他风险警示"]
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
res = {"formal_pass": 0, "trials": 1, "network_calls": 0, "stopped": []}
log = []
def say(s=""):
    print(s, flush=True); log.append(s)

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

# ---------- 1. 面板：月初基线 + 11月逐日已知集 ----------
say("== 面板：基线(<=2026-10-30最后已知)与2026-11逐日漏斗 ==")
funnel = defaultdict(lambda: [0, 0, 0])
panel_day = {}          # date -> {sym: isST}
last_known = {}
with gzip.open(PANEL, "rt") as f:
    for row in csv.DictReader(f):
        d, sym, v = row["date"], row["symbol"], row["isST"]
        if "2026-09-01" <= d <= BASE_END and v != "":
            if sym not in last_known or d > last_known[sym][0]:
                last_known[sym] = (d, v)
        if WIN[0] <= d <= WIN[1]:
            k = funnel[d]; k[0] += 1; k[1] += v != ""; k[2] += v == "1"
            panel_day.setdefault(d, {})[sym] = v
days = sorted(panel_day)
for d in days:
    k = funnel[d]
    say(f"{d} rows={k[0]} isST_nonnull={k[1]} isST1={k[2]}")
baseline_st = {s for s, (d, v) in last_known.items() if v == "1"}
union_nov = set().union(*[set(panel_day[d]) for d in days])
say(f"nov_days={len(days)} union_nov={len(union_nov)} last_known_cover={len(last_known)} "
    f"baseline_ST={len(baseline_st)} union中无基线={sorted(union_nov - set(last_known))}")
# 面板11月变更（仅对账用，不参与重构规则）
trans, lk = [], dict(last_known)
for d in days:
    for s, v in panel_day[d].items():
        if v == "":
            continue
        if s in lk and lk[s][1] != v:
            trans.append([s, lk[s][0], lk[s][1], d, v])
        lk[s] = (d, v)
say(f"panel_transitions_nov={len(trans)} {trans}")
res["panel"] = {"days": days, "funnel": {d: funnel[d] for d in days},
                "union_n": len(union_nov), "baseline_st_n": len(baseline_st),
                "baseline_st": sorted(baseline_st), "transitions": trans}

# ---------- 2. 巨潮事件枚举（宽词+四窄，分页全取） ----------
say("\n== 巨潮hisAnnouncement事件枚举（公告窗2026-10-20~11-30） ==")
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
            say(f"{kw} page={page} http={status} 停"); break
        payload = json.loads(body.decode("utf-8", errors="replace"))
        total = payload.get("totalRecordNum")
        batch = [[a.get("secCode"), a.get("secName"),
                  (a.get("announcementTitle") or "").replace("<em>", "").replace("</em>", ""),
                  a.get("adjunctUrl")] for a in (payload.get("announcements") or [])]
        items += batch
        if not batch or (total is not None and len(items) >= total):
            break
        page += 1
    say(f"{kw} total={total} fetched={len(items)} pages={page}")
    return total, items

all_items, by_kw = {}, {}
try:
    for kw in KEYWORDS + ["风险警示"]:
        total, items = cninfo_all(kw)
        by_kw[kw] = {"total": total, "fetched": len(items)}
        for it in items:
            if it[3] and it[3] not in all_items:
                all_items[it[3]] = it + [kw]
    narrow_urls = set()
    # 宽词独有 = 宽词取到但四窄未取到（以首次来源近似：重查来源标记）
    wide_only = [it for it in all_items.values() if it[4] == "风险警示"]
    say(f"dedup_items={len(all_items)} wide_first_seen_only={len(wide_only)} {sorted(wide_only)}")
except RuntimeError as e:
    say(f"巨潮通道 {e}（停，不绕过）"); res["cninfo_error"] = str(e)
    wide_only = []
main_items = [it for it in all_items.values() if it[0] and it[0].startswith(MAIN)]
say(f"main_board_items={len(main_items)} main_stocks={len({it[0] for it in main_items})}")
res["cninfo"] = {"by_kw": by_kw, "dedup_n": len(all_items),
                 "wide_only_n": len(wide_only), "main_n": len(main_items)}

# ---------- 3. 标题分类（预注册）+ 候选PDF抽生效日/变更后简称 ----------
say("\n== 标题分类与候选PDF ==")
SKIP = ("进展", "叠加", "可能被", "申请", "提示性", "风险提示", "继续被实施", "继续实施")
def classify(title):
    if any(w in title for w in SKIP):
        return "skip_non_toggle"
    has_add = "实施" in title and "风险警示" in title
    has_rm = "撤销" in title and "风险警示" in title
    if has_add and has_rm:
        return "candidate_both"
    if has_add:
        return "candidate_add"
    if has_rm:
        return "candidate_remove"
    return "skip_other"

DATE_RE = re.compile(r"(20\d\d)年(\d{1,2})月(\d{1,2})日")
def extract(text):
    lines = [re.sub(r"\s+", "", ln) for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    eff, eff_line = None, None
    # 优先：起始日/起始日期行内的日期；其次 自X日起...实施/撤销 行
    for pat in (r"起始日", r"起始日期", r"自20\d\d年\d{1,2}月\d{1,2}日[^。]{0,12}(实施|撤销)"):
        for ln in lines:
            if re.search(pat, ln):
                m = DATE_RE.search(ln)
                if m:
                    eff = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
                    eff_line = ln
                    break
        if eff:
            break
    post, post_line = None, None
    for pat in (r"变更为[“\"]([^”\"]+)[”\"]", r"实施后[^，。；]{0,6}简称[：:]([^\s，。；]+)",
                r"简称仍为[“\"]([^”\"]+)[”\"]", r"撤销后[^，。；]{0,6}简称[：:]([^\s，。；]+)"):
        for ln in lines:
            m = re.search(pat, ln)
            if m:
                post, post_line = m.group(1), ln
                break
        if post:
            break
    return eff, eff_line, post, post_line

def sym_of(code):
    return ("sh" if code.startswith("6") else "sz") + code

cands, skipped = [], []
for code, nm, title, url, src in sorted(main_items):
    cls = classify(title)
    (cands if cls.startswith("candidate") else skipped).append([code, nm, title, url, cls])
say(f"candidates={len(cands)} skipped={len(skipped)}")
from collections import Counter
say(f"skip_class_counts={dict(Counter(s[4] for s in skipped))}")
for s in skipped:
    say(f"SKIP {s[0]} {s[1]} [{s[4]}] {s[2]}")

events, unresolved = [], []
for code, nm, title, url, cls in cands:
    entry = {"code": code, "secName": nm, "title": title, "adjunctUrl": url, "cls": cls}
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
        eff, eff_line, post, post_line = extract(text)
        entry.update({"eff": eff, "eff_line": eff_line, "post": post, "post_line": post_line})
        if post:
            target = "in" if "ST" in post.upper() else "out"
        elif cls == "candidate_add":
            target = "in"
        elif cls == "candidate_remove":
            target = "out"
        else:
            target = None
        entry["target"] = target
        say(f"CAND {code} {nm} [{cls}] eff={eff} post={post} target={target} | {title}")
        say(f"     eff_line={eff_line} post_line={post_line}")
        if eff and target and WIN[0] <= eff <= WIN[1]:
            events.append([eff, sym_of(code), target, code, title])
        else:
            unresolved.append([code, nm, title, cls, eff, post, target,
                               "eff_outside_nov" if eff else "eff_missing"])
    except RuntimeError as e:
        entry["error"] = str(e); say(f"{code} {e}（停，不绕过）")
        unresolved.append([code, nm, title, cls, None, None, None, "fetch_stop"])
        break
    except Exception as e:
        entry["error"] = f"{type(e).__name__}:{e}"
        say(f"{code} 失败 {entry['error']}")
        unresolved.append([code, nm, title, cls, None, None, None, "fetch_fail"])
    res.setdefault("candidates", []).append(entry)
events.sort()
say(f"applied_events_nov={len(events)} {events}")
say(f"unresolved_or_outside={len(unresolved)}")
for u in unresolved:
    say(f"UNRES {u}")
res["events"] = events; res["unresolved"] = unresolved
res["skipped"] = skipped

# ---------- 4. 逐日重构与对账 ----------
say("\n== 逐日重构（基线+生效事件）vs 面板已知isST ==")
daily, tot_stock_days, tot_fp, tot_fn = {}, 0, 0, 0
err_stocks = defaultdict(list)
for d in days:
    recon = set(baseline_st)
    for eff, sym, target, code, title in events:
        if eff <= d:
            (recon.add if target == "in" else recon.discard)(sym)
    panel = panel_day[d]
    panel_st = {s for s, v in panel.items() if v == "1"}
    fp = sorted(s for s in recon if panel.get(s) == "0")   # 重构入集、面板0
    fn = sorted(s for s in panel_st if s not in recon)     # 面板1、重构出集
    no_row = sorted(recon - set(panel))
    tot_stock_days += len(panel); tot_fp += len(fp); tot_fn += len(fn)
    for s in fp: err_stocks[s].append([d, "FP"])
    for s in fn: err_stocks[s].append([d, "FN"])
    say(f"{d} recon_ST_n={len(recon)} panel_ST_n={len(panel_st)} rows={len(panel)} "
        f"FP={fp} FN={fn} recon_no_row={no_row}")
    daily[d] = {"recon_st_n": len(recon), "panel_st_n": len(panel_st),
                "fp": fp, "fn": fn, "recon_no_row": no_row, "rows": len(panel)}
err_rate = (tot_fp + tot_fn) / tot_stock_days if tot_stock_days else None
say(f"stock_days={tot_stock_days} FP_stock_days={tot_fp} FN_stock_days={tot_fn} "
    f"err_stock_days={tot_fp + tot_fn} err_rate={err_rate:.6f}" if err_rate is not None else "no stock days")
say(f"err_stocks={ {s: v for s, v in sorted(err_stocks.items())} }")
# 事件层：面板变更 vs 重构事件
ev_by_sym = defaultdict(list)
for eff, sym, target, code, title in events:
    ev_by_sym[sym].append([eff, target])
say(f"recon_event_stocks={ {s: v for s, v in sorted(ev_by_sym.items())} }")
res["daily"] = daily
res["score"] = {"stock_days": tot_stock_days, "fp": tot_fp, "fn": tot_fn,
                "err_rate": err_rate, "err_stocks": {s: v for s, v in err_stocks.items()}}

# ---------- 5. 误差股公告构成（漏检分类素材） ----------
say("\n== 误差股在公告窗内的全部主板条目 ==")
for s in sorted(err_stocks):
    code = s[2:]
    mine = [it for it in main_items if it[0] == code]
    say(f"{s} errs={err_stocks[s]} baseline_in={s in baseline_st} ann_items={mine}")
    cand_mine = [c for c in res.get("candidates", []) if c["code"] == code]
    say(f"   candidates_detail={cand_mine}")

say(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} formal_pass=0")
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as f:
    f.write("\n".join(log) + "\n")
say("WROTE output.txt results.json")
