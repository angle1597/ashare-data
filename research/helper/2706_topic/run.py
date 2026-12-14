#!/usr/bin/env python3
"""2706 isST重构skip词修正盲验：2026-10已知段（诊断非回测，只观察不改面板）。

预注册（跑2026-10对账前写定，修正仅源于2701的2026-11漏检，未看2026-10
面板变更/公告结果，仅核过交易日历与行数）：
- 修正规则（主规则）：标题skip词表由2701的
  (进展,叠加,可能被,申请,提示性,风险提示,继续被实施,继续实施)
  改为 (进展,叠加,可能被,申请,继续被实施,继续实施)，
  即删「提示性」「风险提示」两词。理由（事前）：真实施/撤销公告可带
  「提示性公告」后缀（2701 sz000820）；而仅预警类标题通常另含
  可能被/进展/申请/叠加，仍被其余skip词挡住。此规则与2701候选修正
  「提示性且含进展/可能才skip」在分类上等价（进展/可能被本就是skip词）。
- 对照规则：2701原skip词表，其余完全相同，同段并行打分（对照非调参）。
- 其余方法照2701：基线=每股<=2026-09-30最后已知isST（2026-08-01起回溯）；
  重构/对账段2026-10-08~10-30（17个交易日）；公告窗2026-09-25~10-30
  （巨潮宽词「风险警示」+四窄词分页全取）；候选（修正规则候选为原规则
  候选的超集，PDF只抓一遍）逐只读PDF抽生效日与变更后简称，以简称是否
  含ST定目标状态（无简称时按候选类别），生效日起应用；应用窗为
  2026-09-30<eff<=2026-10-30（含国庆假期内生效、10-08起体现）。
- 判定口径事前定：股日误差=有行股日FP+FN；事件命中=面板isST变更
  (prev_date,trans_date]内有同股、同方向重构事件（去重eff/sym/target）；
  误报事件=应用事件无对应面板变更。trials=1（一条预注册修正+原规则对照，
  零阈值扫描、不因10月结果改规则回称盲验）。
- 网络串行>=1.0s；403/429/412立即停该通道不绕过、不重试风暴。
依赖pdftotext；写output.txt/results.json。不改面板、不改HELPER_TODO。
"""
import csv, gzip, json, os, re, shutil, subprocess, time
import urllib.request, urllib.error, urllib.parse
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
BASE_END, WIN = "2026-09-30", ("2026-10-08", "2026-10-30")
ANN_WIN = "2026-09-25~2026-10-30"
KEYWORDS = ["实施退市风险警示", "撤销退市风险警示", "实施其他风险警示", "撤销其他风险警示"]
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
SKIP_NEW = ("进展", "叠加", "可能被", "申请", "继续被实施", "继续实施")
SKIP_OLD = ("进展", "叠加", "可能被", "申请", "提示性", "风险提示", "继续被实施", "继续实施")
res = {"formal_pass": 0, "trials": 1, "network_calls": 0, "stopped": [],
       "skip_new": SKIP_NEW, "skip_old": SKIP_OLD}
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

# ---------- 1. 面板：基线 + 10月逐日 ----------
say("== 面板：基线(<=2026-09-30最后已知)与2026-10逐日漏斗 ==")
funnel = defaultdict(lambda: [0, 0, 0])
panel_day, last_known = {}, {}
with gzip.open(PANEL, "rt") as f:
    for row in csv.DictReader(f):
        d, sym, v = row["date"], row["symbol"], row["isST"]
        if "2026-08-01" <= d <= BASE_END and v != "":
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
union_oct = set().union(*[set(panel_day[d]) for d in days])
say(f"oct_days={len(days)} union_oct={len(union_oct)} last_known_cover={len(last_known)} "
    f"baseline_ST={len(baseline_st)} union中无基线={sorted(union_oct - set(last_known))}")
trans, lk = [], dict(last_known)
for d in days:
    for s, v in panel_day[d].items():
        if v == "":
            continue
        if s in lk and lk[s][1] != v:
            trans.append([s, lk[s][0], lk[s][1], d, v])
        lk[s] = (d, v)
say(f"panel_transitions_oct={len(trans)} {trans}")
res["panel"] = {"days": days, "funnel": {d: funnel[d] for d in days},
                "union_n": len(union_oct), "baseline_st_n": len(baseline_st),
                "baseline_st": sorted(baseline_st), "transitions": trans}

# ---------- 2. 巨潮事件枚举 ----------
say("\n== 巨潮hisAnnouncement事件枚举（公告窗2026-09-25~10-30） ==")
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
    wide_only = [it for it in all_items.values() if it[4] == "风险警示"]
    say(f"dedup_items={len(all_items)} wide_first_seen_only={len(wide_only)} {sorted(wide_only)}")
except RuntimeError as e:
    say(f"巨潮通道 {e}（停，不绕过）"); res["cninfo_error"] = str(e)
    wide_only = []
main_items = [it for it in all_items.values() if it[0] and it[0].startswith(MAIN)]
say(f"main_board_items={len(main_items)} main_stocks={len({it[0] for it in main_items})}")
res["cninfo"] = {"by_kw": by_kw, "dedup_n": len(all_items),
                 "wide_only_n": len(wide_only), "main_n": len(main_items)}

# ---------- 3. 标题分类（修正主规则 + 原规则对照）+ 候选PDF ----------
say("\n== 标题分类（修正skip=删提示性/风险提示；对照=2701原skip）与候选PDF ==")
def classify(title, skip):
    if any(w in title for w in skip):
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
    cls_new, cls_old = classify(title, SKIP_NEW), classify(title, SKIP_OLD)
    if cls_new.startswith("candidate"):
        cands.append([code, nm, title, url, cls_new, cls_old])
    else:
        skipped.append([code, nm, title, url, cls_new, cls_old])
say(f"candidates_new={len(cands)} candidates_old={sum(1 for c in cands if c[5].startswith('candidate'))} "
    f"newly_admitted={sum(1 for c in cands if not c[5].startswith('candidate'))} skipped_new={len(skipped)}")
say(f"skip_class_counts_new={dict(Counter(s[4] for s in skipped))}")
for c in cands:
    if not c[5].startswith("candidate"):
        say(f"NEWLY_ADMITTED {c[0]} {c[1]} [new={c[4]} old={c[5]}] {c[2]}")
for s in skipped:
    say(f"SKIP {s[0]} {s[1]} [{s[4]}] {s[2]}")

events_new, events_old, unresolved = [], [], []
for code, nm, title, url, cls_new, cls_old in cands:
    entry = {"code": code, "secName": nm, "title": title, "adjunctUrl": url,
             "cls_new": cls_new, "cls_old": cls_old}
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
        elif cls_new == "candidate_add":
            target = "in"
        elif cls_new == "candidate_remove":
            target = "out"
        else:
            target = None
        entry["target"] = target
        say(f"CAND {code} {nm} [new={cls_new} old={cls_old}] eff={eff} post={post} target={target} | {title}")
        say(f"     eff_line={eff_line} post_line={post_line}")
        if eff and target and BASE_END < eff <= WIN[1]:
            events_new.append([eff, sym_of(code), target, code, title])
            if cls_old.startswith("candidate"):
                events_old.append([eff, sym_of(code), target, code, title])
        else:
            unresolved.append([code, nm, title, cls_new, cls_old, eff, post, target,
                               "eff_outside_oct" if eff else "eff_missing"])
    except RuntimeError as e:
        entry["error"] = str(e); say(f"{code} {e}（停，不绕过）")
        unresolved.append([code, nm, title, cls_new, cls_old, None, None, None, "fetch_stop"])
        res.setdefault("candidates", []).append(entry)
        break
    except Exception as e:
        entry["error"] = f"{type(e).__name__}:{e}"
        say(f"{code} 失败 {entry['error']}")
        unresolved.append([code, nm, title, cls_new, cls_old, None, None, None, "fetch_fail"])
    res.setdefault("candidates", []).append(entry)
events_new.sort(); events_old.sort()
say(f"applied_events_new={len(events_new)} {events_new}")
say(f"applied_events_old={len(events_old)} {events_old}")
say(f"unresolved_or_outside={len(unresolved)}")
for u in unresolved:
    say(f"UNRES {u}")
res["events_new"], res["events_old"], res["unresolved"] = events_new, events_old, unresolved
res["skipped_new"] = skipped

# ---------- 4. 逐日重构与对账（双规则） ----------
def score(events, label):
    say(f"\n== 逐日重构[{label}] vs 面板已知isST ==")
    daily, tot_sd, tot_fp, tot_fn = {}, 0, 0, 0
    err_stocks = defaultdict(list)
    for d in days:
        recon = set(baseline_st)
        for eff, sym, target, code, title in events:
            if eff <= d:
                (recon.add if target == "in" else recon.discard)(sym)
        panel = panel_day[d]
        panel_st = {s for s, v in panel.items() if v == "1"}
        fp = sorted(s for s in recon if panel.get(s) == "0")
        fn = sorted(s for s in panel_st if s not in recon)
        no_row = sorted(recon - set(panel))
        tot_sd += len(panel); tot_fp += len(fp); tot_fn += len(fn)
        for s in fp: err_stocks[s].append([d, "FP"])
        for s in fn: err_stocks[s].append([d, "FN"])
        say(f"{d} recon_ST_n={len(recon)} panel_ST_n={len(panel_st)} rows={len(panel)} "
            f"FP={fp} FN={fn} recon_no_row={no_row}")
        daily[d] = {"recon_st_n": len(recon), "panel_st_n": len(panel_st),
                    "fp": fp, "fn": fn, "recon_no_row": no_row, "rows": len(panel)}
    err_rate = (tot_fp + tot_fn) / tot_sd if tot_sd else None
    say(f"[{label}] stock_days={tot_sd} FP_stock_days={tot_fp} FN_stock_days={tot_fn} "
        f"err_stock_days={tot_fp + tot_fn} err_rate={err_rate:.6f}")
    say(f"[{label}] err_stocks={ {s: v for s, v in sorted(err_stocks.items())} }")
    # 事件层
    distinct = sorted({(eff, sym, target) for eff, sym, target, code, title in events})
    hits, exact, missed = 0, 0, []
    matched_ev = set()
    for sym, prev_d, prev_v, trans_d, new_v in trans:
        want = "in" if new_v == "1" else "out"
        m = [e for e in distinct if e[1] == sym and e[2] == want and prev_d < e[0] <= trans_d]
        if m:
            hits += 1; matched_ev.update(m)
            if any(e[0] == trans_d for e in m):
                exact += 1
        else:
            missed.append([sym, prev_d, prev_v, trans_d, new_v])
    false_ev = [list(e) for e in distinct if e not in matched_ev]
    say(f"[{label}] distinct_events={len(distinct)} { [list(e) for e in distinct] }")
    say(f"[{label}] panel_transitions={len(trans)} event_hits={hits} exact_day_hits={exact} "
        f"missed={missed} false_events={len(false_ev)} {false_ev}")
    return {"daily": daily, "stock_days": tot_sd, "fp": tot_fp, "fn": tot_fn,
            "err_rate": err_rate, "err_stocks": {s: v for s, v in err_stocks.items()},
            "distinct_events": [list(e) for e in distinct], "hits": hits,
            "exact_day_hits": exact, "missed": missed, "false_events": false_ev}

res["score_new"] = score(events_new, "修正规则")
res["score_old"] = score(events_old, "原规则对照")

# ---------- 5. 误差股公告构成 ----------
say("\n== 误差股（修正规则）在公告窗内的全部主板条目 ==")
for s in sorted(res["score_new"]["err_stocks"]):
    code = s[2:]
    mine = [it for it in main_items if it[0] == code]
    say(f"{s} errs={res['score_new']['err_stocks'][s]} baseline_in={s in baseline_st} ann_items={mine}")
    say(f"   candidates_detail={[c for c in res.get('candidates', []) if c['code'] == code]}")
say("\n== 误差股（原规则对照） ==")
for s in sorted(res["score_old"]["err_stocks"]):
    code = s[2:]
    mine = [it for it in main_items if it[0] == code]
    say(f"{s} errs={res['score_old']['err_stocks'][s]} baseline_in={s in baseline_st} ann_items={mine}")

say(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} formal_pass=0")
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as f:
    f.write("\n".join(log) + "\n")
say("WROTE output.txt results.json")
