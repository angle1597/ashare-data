#!/usr/bin/env python3
"""2712 skip修正判别段盲验预注册（诊断非回测，只观察不改面板）。

背景：2701(2026-11)唯一漏检sz000820真实施标题含「提示性」被原skip词误杀，
提出修正=skip词表删「提示性/风险提示」；2706在2026-10段盲验修正与原规则
完全等价、newly_admitted=0、无判别样本，修正未被检验。

预注册选段规则（2026-12-14跑数前冻结；冻结时未看2026-01~09的公告标题、
面板isST变更或任何命中/误报结果，仅知2701/2706结论与面板覆盖区间）：
- 选段只按日历相邻性：取2706段(2026-10)紧邻之前的连续9个自然月
  2026-01~2026-09为已知判别段，整段全取、不挑月、不因判别样本多少
  或命中/误报结果增删月份；排除修正来源段2026-11(2701)与已验段
  2026-10(2706)。理由：整段连续长段事前固定，避免以结果选段；
  若本段判别样本仍为0，如实报0，不换段重跑回称盲验。
- 逐月独立基线（照2701/2706月度口径防基线陈旧累积）：每月基线=
  每股<=上月末最后交易日最后已知isST（回溯62天）；对账段=该月面板
  全部交易日；公告窗=基线日-10天~该月末最后交易日（巨潮宽词
  「风险警示」+四窄词分页全取）；候选读PDF抽生效日/变更后简称定
  目标状态；应用窗 基线日<eff<=月末最后交易日。
- 修正规则（主）：skip=(进展,叠加,可能被,申请,继续被实施,继续实施)；
  对照原规则：skip再加(提示性,风险提示)。其余分类照2706：
  skip命中=>skip_non_toggle；否则含实施+风险警示=>candidate_add，
  含撤销+风险警示=>candidate_remove，两者皆含=>candidate_both，
  否则skip_other。
- 判别样本定义事前定：主板公告中修正规则为candidate而原规则为
  skip的条目(newly_admitted，按adjunctUrl跨月去重计数)；其应用事件
  按(eff,sym,target)去重后与2026-01~09面板isST变更对账：命中=
  同股同方向且eff在(prev_date,trans_date]内；误报=应用事件无对应
  面板变更；eff缺失/窗外单列unresolved，不计命中也不计误报。
- 判定口径照2706：股日误差=有行股日FP+FN（逐月求和）；事件命中/
  误报同上。trials=1（一条预注册修正+原规则对照，零调参/零阈值扫描）。
- 网络串行>=1.0s；403/429/412立即停该通道不绕过、不重试。
依赖pdftotext；写output.txt/results.json。不改面板、不改HELPER_TODO。
"""
import csv, gzip, json, os, re, shutil, subprocess, time
import urllib.request, urllib.error, urllib.parse
from collections import defaultdict, Counter
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
MONTHS = [f"2026-{m:02d}" for m in range(1, 10)]
KEYWORDS = ["实施退市风险警示", "撤销退市风险警示", "实施其他风险警示", "撤销其他风险警示"]
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
SKIP_NEW = ("进展", "叠加", "可能被", "申请", "继续被实施", "继续实施")
SKIP_OLD = ("进展", "叠加", "可能被", "申请", "提示性", "风险提示", "继续被实施", "继续实施")
res = {"formal_pass": 0, "trials": 1, "network_calls": 0, "stopped": [],
       "skip_new": SKIP_NEW, "skip_old": SKIP_OLD, "months": MONTHS}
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

def dadd(ds, n):
    y, m, d = map(int, ds.split("-"))
    return (date(y, m, d) + timedelta(days=n)).isoformat()

# ---------- 1. 面板单遍：2025-11~2026-09逐日isST ----------
say("== 面板：2025-11-01~2026-09-30逐日isST（单遍） ==")
panel_day = {}
with gzip.open(PANEL, "rt") as f:
    for row in csv.DictReader(f):
        d = row["date"]
        if "2025-11-01" <= d <= "2026-09-30":
            panel_day.setdefault(d, {})[row["symbol"]] = row["isST"]
all_days = sorted(panel_day)
say(f"panel_days_202511_202609={len(all_days)} first={all_days[0]} last={all_days[-1]}")

def month_setup(month):
    days = [d for d in all_days if d.startswith(month)]
    base_end = max(d for d in all_days if d < days[0])
    # 基线：回溯62天内每股最后已知
    lo = dadd(base_end, -62)
    lk = {}
    for d in all_days:
        if lo <= d <= base_end:
            for s, v in panel_day[d].items():
                if v != "":
                    lk[s] = (d, v)
    baseline_st = {s for s, (d, v) in lk.items() if v == "1"}
    union = set().union(*[set(panel_day[d]) for d in days])
    trans, cur = [], dict(lk)
    for d in days:
        for s, v in panel_day[d].items():
            if v == "":
                continue
            if s in cur and cur[s][1] != v:
                trans.append([s, cur[s][0], cur[s][1], d, v])
            cur[s] = (d, v)
    return days, base_end, lk, baseline_st, union, trans

# ---------- 2. 巨潮枚举（逐月） ----------
def cninfo_all(kw, ann_win):
    items, total, page = [], None, 1
    while True:
        data = urllib.parse.urlencode(
            {"pageNum": page, "pageSize": 30, "column": "szse", "tabName": "fulltext",
             "plate": "", "stock": "", "searchkey": kw, "secid": "", "category": "",
             "trade": "", "seDate": ann_win, "sortName": "", "sortType": "",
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

pdf_cache = {}   # url -> (eff, eff_line, post, post_line, http, bytes)
def cand_pdf(url):
    if url in pdf_cache:
        return pdf_cache[url]
    req = urllib.request.Request("https://static.cninfo.com.cn/" + url,
                                 headers={"User-Agent": "Mozilla/5.0",
                                          "Referer": "https://www.cninfo.com.cn/"})
    status, body = fetch(req)
    text = ""
    if status == 200 and body[:4] == b"%PDF" and shutil.which("pdftotext"):
        p = os.path.join(HERE, "_ann_tmp.pdf")
        with open(p, "wb") as fh:
            fh.write(body)
        out = subprocess.run(["pdftotext", "-layout", p, "-"],
                             capture_output=True, timeout=60)
        text = out.stdout.decode("utf-8", errors="replace")
        os.remove(p)
    eff, eff_line, post, post_line = extract(text)
    pdf_cache[url] = (eff, eff_line, post, post_line, status, len(body))
    return pdf_cache[url]

def score_month(days, baseline_st, trans, events, label):
    tot_sd = tot_fp = tot_fn = 0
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
        tot_sd += len(panel); tot_fp += len(fp); tot_fn += len(fn)
        for s in fp: err_stocks[s].append([d, "FP"])
        for s in fn: err_stocks[s].append([d, "FN"])
    distinct = sorted({(eff, sym, target) for eff, sym, target, code, title in events})
    hits = exact = 0
    missed, matched = [], set()
    for sym, prev_d, prev_v, trans_d, new_v in trans:
        want = "in" if new_v == "1" else "out"
        m = [e for e in distinct if e[1] == sym and e[2] == want and prev_d < e[0] <= trans_d]
        if m:
            hits += 1; matched.update(m)
            if any(e[0] == trans_d for e in m):
                exact += 1
        else:
            missed.append([sym, prev_d, prev_v, trans_d, new_v])
    false_ev = [list(e) for e in distinct if e not in matched]
    say(f"[{label}] stock_days={tot_sd} FP={tot_fp} FN={tot_fn} "
        f"err_rate={(tot_fp+tot_fn)/tot_sd:.6f} transitions={len(trans)} "
        f"distinct_events={len(distinct)} hits={hits} exact={exact} "
        f"false_events={len(false_ev)} missed={missed}")
    return {"stock_days": tot_sd, "fp": tot_fp, "fn": tot_fn,
            "err_rate": (tot_fp + tot_fn) / tot_sd if tot_sd else None,
            "distinct_events": [list(e) for e in distinct], "hits": hits,
            "exact": exact, "missed": missed, "false_events": false_ev,
            "err_stocks": {s: v for s, v in sorted(err_stocks.items())}}

# ---------- 3. 逐月盲验 ----------
agg = {k: {"stock_days": 0, "fp": 0, "fn": 0, "transitions": 0, "hits": 0,
           "exact": 0, "false": 0, "distinct": 0} for k in ("new", "old")}
all_trans, month_res = [], {}
disc_items = {}          # url -> entry（判别样本跨月去重）
hint_items = {}          # url -> entry（含提示性/风险提示主板条目去重）
main_items_all = {}      # url -> entry
stopped_early = False
for month in MONTHS:
    days, base_end, lk, baseline_st, union, trans = month_setup(month)
    all_trans += trans
    ann_win = f"{dadd(base_end, -10)}~{days[-1]}"
    say(f"\n== {month} days={len(days)} {days[0]}~{days[-1]} base_end={base_end} "
        f"baseline_ST={len(baseline_st)} union={len(union)} "
        f"union无基线={sorted(union - set(lk))} ann_win={ann_win} transitions={len(trans)} {trans} ==")
    all_items, by_kw = {}, {}
    try:
        for kw in KEYWORDS + ["风险警示"]:
            total, items = cninfo_all(kw, ann_win)
            by_kw[kw] = {"total": total, "fetched": len(items)}
            for it in items:
                if it[3] and it[3] not in all_items:
                    all_items[it[3]] = it + [kw]
        wide_only = [it for it in all_items.values() if it[4] == "风险警示"]
        say(f"dedup_items={len(all_items)} wide_first_seen_only={len(wide_only)}")
    except RuntimeError as e:
        say(f"巨潮通道 {e}（停，不绕过）"); res["cninfo_error"] = str(e)
        stopped_early = True
        month_res[month] = {"error": str(e)}
        break
    main_items = [it for it in all_items.values() if it[0] and it[0].startswith(MAIN)]
    say(f"main_board_items={len(main_items)} main_stocks={len({it[0] for it in main_items})}")
    cands, skipped = [], []
    for code, nm, title, url, src in sorted(main_items):
        cls_new, cls_old = classify(title, SKIP_NEW), classify(title, SKIP_OLD)
        rec = [code, nm, title, url, cls_new, cls_old]
        main_items_all.setdefault(url, rec)
        if "提示性" in title or "风险提示" in title:
            hint_items.setdefault(url, rec)
        if cls_new.startswith("candidate"):
            cands.append(rec)
            if not cls_old.startswith("candidate"):
                disc_items.setdefault(url, rec)
        else:
            skipped.append(rec)
    say(f"candidates_new={len(cands)} candidates_old={sum(1 for c in cands if c[5].startswith('candidate'))} "
        f"newly_admitted_month={sum(1 for c in cands if not c[5].startswith('candidate'))} "
        f"skipped_new={len(skipped)} skip_counts={dict(Counter(s[4] for s in skipped))}")
    for c in cands:
        if not c[5].startswith("candidate"):
            say(f"NEWLY_ADMITTED {month} {c[0]} {c[1]} [new={c[4]} old={c[5]}] {c[2]}")
    events_new, events_old, unresolved, cand_detail = [], [], [], []
    try:
        for code, nm, title, url, cls_new, cls_old in cands:
            eff, eff_line, post, post_line, http, nbytes = cand_pdf(url)
            if post:
                target = "in" if "ST" in post.upper() else "out"
            elif cls_new == "candidate_add":
                target = "in"
            elif cls_new == "candidate_remove":
                target = "out"
            else:
                target = None
            cand_detail.append({"code": code, "secName": nm, "title": title, "url": url,
                                "cls_new": cls_new, "cls_old": cls_old, "eff": eff,
                                "post": post, "target": target, "http": http})
            say(f"CAND {month} {code} {nm} [new={cls_new} old={cls_old}] eff={eff} "
                f"post={post} target={target} | {title}")
            if eff and target and base_end < eff <= days[-1]:
                events_new.append([eff, sym_of(code), target, code, title])
                if cls_old.startswith("candidate"):
                    events_old.append([eff, sym_of(code), target, code, title])
            else:
                unresolved.append([code, nm, title, cls_new, cls_old, eff, post, target,
                                   "eff_outside_window" if eff else "eff_missing"])
    except RuntimeError as e:
        say(f"PDF通道 {e}（停，不绕过）"); res["pdf_error"] = str(e)
        stopped_early = True
    say(f"applied_new={len(events_new)} applied_old={len(events_old)} unresolved={len(unresolved)}")
    for u in unresolved:
        say(f"UNRES {month} {u}")
    sc_new = score_month(days, baseline_st, trans, events_new, f"{month} 修正")
    sc_old = score_month(days, baseline_st, trans, events_old, f"{month} 原规则")
    for k, sc in (("new", sc_new), ("old", sc_old)):
        a = agg[k]
        a["stock_days"] += sc["stock_days"]; a["fp"] += sc["fp"]; a["fn"] += sc["fn"]
        a["transitions"] += len(trans); a["hits"] += sc["hits"]; a["exact"] += sc["exact"]
        a["false"] += len(sc["false_events"]); a["distinct"] += len(sc["distinct_events"])
    month_res[month] = {"days": days, "base_end": base_end, "ann_win": ann_win,
                        "baseline_st_n": len(baseline_st), "union_n": len(union),
                        "transitions": trans, "by_kw": by_kw,
                        "dedup_n": len(all_items), "main_n": len(main_items),
                        "candidates": cand_detail, "unresolved": unresolved,
                        "score_new": sc_new, "score_old": sc_old}
    if stopped_early:
        break

# ---------- 4. 判别样本汇总（跨月去重 + 全段事件对账） ----------
say("\n== 判别样本汇总（newly_admitted，adjunctUrl跨月去重） ==")
say(f"main_items_dedup={len(main_items_all)} hint_title_items_dedup={len(hint_items)} "
    f"discriminating_items={len(disc_items)} "
    f"discriminating_stocks={len({v[0] for v in disc_items.values()})}")
disc_events, disc_unres = [], []
for url, (code, nm, title, u, cls_new, cls_old) in sorted(disc_items.items()):
    eff, eff_line, post, post_line, http, nbytes = pdf_cache.get(url, (None,) * 6)
    if post:
        target = "in" if "ST" in post.upper() else "out"
    elif cls_new == "candidate_add":
        target = "in"
    elif cls_new == "candidate_remove":
        target = "out"
    else:
        target = None
    say(f"DISC {code} {nm} [new={cls_new} old={cls_old}] eff={eff} post={post} "
        f"target={target} http={http} | {title}")
    say(f"     eff_line={eff_line} post_line={post_line}")
    if eff and target and "2025-12-31" < eff <= "2026-09-30":
        disc_events.append([eff, sym_of(code), target, code, title])
    else:
        disc_unres.append([code, nm, title, eff, post, target,
                           "eff_outside_2026Q1Q3" if eff else "eff_missing"])
distinct_disc = sorted({(e[0], e[1], e[2]) for e in disc_events})
disc_hits = disc_exact = 0
matched = set()
for sym, prev_d, prev_v, trans_d, new_v in all_trans:
    want = "in" if new_v == "1" else "out"
    m = [e for e in distinct_disc if e[1] == sym and e[2] == want and prev_d < e[0] <= trans_d]
    if m:
        disc_hits += 1; matched.update(m)
        if any(e[0] == trans_d for e in m):
            disc_exact += 1
disc_false = [list(e) for e in distinct_disc if e not in matched]
say(f"disc_applied_items={len(disc_events)} disc_distinct_events={len(distinct_disc)} "
    f"{[list(e) for e in distinct_disc]}")
say(f"disc_event_hits={disc_hits} disc_exact_day_hits={disc_exact} "
    f"disc_false_events={len(disc_false)} {disc_false}")
say(f"disc_unresolved={len(disc_unres)} {disc_unres}")

say("\n== 全段汇总（逐月求和） ==")
for k in ("new", "old"):
    a = agg[k]
    err = (a["fp"] + a["fn"]) / a["stock_days"] if a["stock_days"] else None
    say(f"[{k}] stock_days={a['stock_days']} FP={a['fp']} FN={a['fn']} err_rate={err:.6f} "
        f"transitions={a['transitions']} distinct_events={a['distinct']} hits={a['hits']} "
        f"exact={a['exact']} false_events={a['false']}")
say(f"months_done={len(month_res)} stopped_early={stopped_early} "
    f"network_calls={res['network_calls']} stopped={res['stopped']} formal_pass=0")
res.update({"agg": agg, "month_res": month_res, "all_transitions": all_trans,
            "main_items_dedup": len(main_items_all), "hint_items_dedup": len(hint_items),
            "disc_items": {k: v for k, v in disc_items.items()},
            "disc_events": disc_events, "disc_distinct": [list(e) for e in distinct_disc],
            "disc_hits": disc_hits, "disc_exact": disc_exact,
            "disc_false": disc_false, "disc_unresolved": disc_unres,
            "stopped_early": stopped_early})
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as f:
    f.write("\n".join(log) + "\n")
say("WROTE output.txt results.json")
