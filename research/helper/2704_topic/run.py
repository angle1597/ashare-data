#!/usr/bin/env python3
"""2704 isST变更事件前瞻监测方案（只方案：不接cron、不改面板、不改HELPER_TODO）。

本脚本是方案的最小可跑验证（非生产管线）：
 1) 巨潮宽词「风险警示」扫描 2026-12-01~2026-12-14（asof=2026-12-14），
    分页拉全 -> 主板前缀过滤 -> 标题含实施/撤销的风险警示公告为候选
    （进展/叠加/提示性单独标记，不直接toggle）；
 2) 候选逐条读PDF，抽「生效/起始日 + 变更后简称」两字段（承2693可行规则：
    isST_after = 变更后简称含ST；生效日=PDF明示起始日，抽不出=未核实不猜）；
 3) 按生效日与asof分类：pending(生效>asof)/effective(<=asof)/unknown(未核实)，
    输出已公告待生效清单（002305等）；
 4) 候选当前名称（新浪hq单批）与pending简称对照，演示名称集对账的
    「待生效不进当前名称集、生效日后才进差集」时点规则；
 5) 离线断言：分类/toggle陷阱/对账时点逻辑自检。
网络串行间隔>=1.0s；403/429/412立即停该通道并记录，不绕过、不重试。
依赖 pdftotext。写 output.txt（由调用方重定向）。formal_pass=0。
"""
import json, os, re, shutil, subprocess, time
import urllib.request, urllib.error, urllib.parse

ASOF = "2026-12-14"
WIN = "2026-12-01~2026-12-14"
MAIN_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")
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

def cninfo_page(kw, sedate, page, page_size=30):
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
    p = json.loads(body.decode("utf-8", errors="replace"))
    items = []
    for a in (p.get("announcements") or []):
        title = re.sub(r"</?em>", "", a.get("announcementTitle") or "")
        # announcementTime: ms epoch -> date (Asia/Shanghai approx via +8h)
        ts = a.get("announcementTime")
        adate = ""
        if isinstance(ts, (int, float)):
            adate = time.strftime("%Y-%m-%d", time.gmtime(ts / 1000 + 8 * 3600))
        items.append({"code": a.get("secCode"), "name": a.get("secName"),
                      "title": title, "adjunct": a.get("adjunctUrl"), "ann_date": adate})
    return status, p.get("totalRecordNum"), items

# ---------- 生效日/简称抽取（方案字段规则） ----------
DATE = r"(20\d\d)年(\d{1,2})月(\d{1,2})日"
def _d(m):
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
def extract(text):
    """返回 (effective_date, name_after, evidence_lines)。抽不出=None(未核实)。
    优先级：①「自X开市起…简称由A变更为B」同句；②「实施/撤销起始日：X」+简称字段；
    ③「将于X停牌…Y复牌」复牌日+简称字段。公告日永不作生效日。"""
    flat = re.sub(r"\s+", "", text)
    flat = re.sub(r"（星期.）", "", flat)  # 去星期标注再匹配日期句式
    eff = name_after = None
    ev = []
    m = re.search(r"自" + DATE + r"(?:开市起|起)[^。]{0,80}?简称由[\"“]([^\"”]+)[\"”]变更为[\"“]([^\"”]+)[\"”]", flat)
    if m:
        eff, name_after = _d(m), m.group(5); ev.append(m.group(0)[:120])
    if eff is None:
        m = re.search(r"(?:实施|撤销)起始日[:：]?" + DATE, flat)
        if m:
            eff = _d(m); ev.append(m.group(0))
    if name_after is None:
        m = re.search(r"(?:实施后|撤销后|变更后)(?:A股)?简称[:：][\"“]?([^\"”，,。；;]{2,12})", flat)
        if m:
            name_after = m.group(1); ev.append(m.group(0))
    if name_after is None:
        m = re.search(r"简称由[\"“]([^\"”]+)[\"”]变更为[\"“]([^\"”]+)[\"”]", flat)
        if m:
            name_after = m.group(2); ev.append(m.group(0)[:120])
    if eff is None:
        m = re.search(r"自" + DATE + r"(?:开市起|起)(?:撤销|实施)", flat)
        if m:
            eff = _d(m); ev.append(m.group(0))
    if name_after is None:
        m = re.search(r"简称变更为[\"“]([^\"”]+)[\"”]", flat)
        if m:
            name_after = m.group(1); ev.append(m.group(0))
    if eff is None:
        m = re.search(r"将于" + DATE + r"停牌[^。]{0,40}?于" + DATE + r"(?:开市起)?复牌", flat)
        if m:
            eff = f"{m.group(4)}-{int(m.group(5)):02d}-{int(m.group(6)):02d}"
            ev.append(m.group(0)[:120])
    return eff, name_after, ev

def classify(eff, asof=ASOF):
    if eff is None:
        return "unknown_unverified"
    return "pending" if eff > asof else "effective"

# ---------- 1. 宽词扫描漏斗 ----------
say(f"== 2704 isST前瞻监测方案验证 asof={ASOF} scan_window={WIN} ==")
say("funnel_stage0 scheme_only=1 cron_attached=0 panel_modified=0")
items_all, total = [], None
try:
    page = 1
    while True:
        st, total, items = cninfo_page("风险警示", WIN, page)
        say(f"cninfo wide page={page} http={st} totalRecordNum={total} page_items={len(items)}")
        if st != 200 or not items:
            break
        items_all += items
        if total is not None and len(items_all) >= total:
            break
        page += 1
        if page > 20:
            say("page_cap=20 reached, stop paging (recorded)"); break
except RuntimeError as e:
    say(f"cninfo {e}（停，不绕过）")
say(f"funnel_stage1 wide_items={len(items_all)} totalRecordNum={total}")

seen, dedup = set(), []
for it in items_all:
    k = (it["code"], it["title"], it["adjunct"])
    if k not in seen:
        seen.add(k); dedup.append(it)
main = [it for it in dedup if (it["code"] or "")[:3] in MAIN_PREFIX]
cand, marked = [], []
for it in main:
    t = it["title"]
    if ("实施" in t or "撤销" in t) and "风险警示" in t:
        if any(w in t for w in ("进展", "叠加", "提示", "可能被实施", "可能被撤销", "申请", "受托")):
            marked.append(it)   # 非新状态变更/未定：标记不toggle
        else:
            cand.append(it)
say(f"funnel_stage2 dedup={len(dedup)} mainboard={len(main)} "
    f"candidates_title_impl_or_revoke={len(cand)} marked_progress_overlay_hint={len(marked)}")
for it in marked:
    say(f"  MARKED {it['ann_date']} {it['code']} {it['name']} {it['title']}")

# ---------- 2. 候选PDF抽字段 + 分类 ----------
say("\n== 候选PDF字段抽取（生效日/变更后简称；抽不出=未核实） ==")
rows = []
for it in cand:
    row = dict(it, effective=None, name_after=None, isST_after=None, evidence=[])
    try:
        req = urllib.request.Request("https://static.cninfo.com.cn/" + (it["adjunct"] or ""),
                                     headers={"User-Agent": "Mozilla/5.0",
                                              "Referer": "https://www.cninfo.com.cn/"})
        status, body = fetch(req)
        row["pdf_http"] = status; row["pdf_bytes"] = len(body)
        text = ""
        if status == 200 and body[:4] == b"%PDF" and shutil.which("pdftotext"):
            tmp = "/tmp/ann2704.pdf"
            with open(tmp, "wb") as fh:
                fh.write(body)
            out = subprocess.run(["pdftotext", "-layout", tmp, "-"],
                                 capture_output=True, timeout=60)
            text = out.stdout.decode("utf-8", errors="replace")
            os.remove(tmp)
        eff, name_after, ev = extract(text)
        row.update(effective=eff, name_after=name_after, evidence=ev,
                   isST_after=(1 if (name_after and "ST" in name_after.upper()) else
                               0 if name_after else None))
    except RuntimeError as e:
        row["error"] = str(e); say(f"  {it['code']} {e}（停，不绕过）")
        rows.append(row); break
    except Exception as e:
        row["error"] = f"{type(e).__name__}:{e}"
    row["class"] = classify(row["effective"])
    rows.append(row)
    say(f"  {row['ann_date']} {row['code']} {row['name']} | {row['title']}")
    say(f"    pdf_http={row.get('pdf_http')} bytes={row.get('pdf_bytes')} "
        f"effective={row['effective']} name_after={row['name_after']} "
        f"isST_after={row['isST_after']} class={row['class']} evidence={row['evidence']}")

pending = [r for r in rows if r.get("class") == "pending"]
effective = [r for r in rows if r.get("class") == "effective"]
unknown = [r for r in rows if r.get("class") == "unknown_unverified"]
say(f"\nfunnel_stage3 candidates={len(rows)} pending={len(pending)} "
    f"effective={len(effective)} unknown_unverified={len(unknown)}")
say("== 已公告待生效清单（effective>asof；本窗扫描口径） ==")
for r in sorted(pending, key=lambda x: (x["effective"], x["code"])):
    say(f"  PENDING {r['code']} {r['name']} ann={r['ann_date']} effective={r['effective']} "
        f"name_after={r['name_after']} isST_after={r['isST_after']} title={r['title']}")
if not pending:
    say("  PENDING none_in_window（未核实窗外更早公告）")
for r in unknown:
    say(f"  UNKNOWN {r['code']} {r['name']} ann={r['ann_date']} title={r['title']} "
        f"effective=未核实 name_after={r['name_after']}")

# ---------- 3. 当前名称对照（演示对账时点） ----------
say("\n== 当前名称对照（新浪hq，候选单批；待生效简称不应已出现在当前名） ==")
syms = []
for r in rows:
    c = r["code"] or ""
    syms.append(("sh" if c[:1] == "6" else "sz") + c)
names_now = {}
if syms:
    try:
        req = urllib.request.Request("https://hq.sinajs.cn/list=" + ",".join(sorted(set(syms))),
                                     headers={"Referer": "https://finance.sina.com.cn",
                                              "User-Agent": "Mozilla/5.0"})
        status, body = fetch(req)
        say(f"sina_hq http={status} requested={len(set(syms))}")
        if status == 200:
            for line in body.decode("gbk", errors="replace").splitlines():
                if "hq_str_" in line and '"' in line:
                    s = line.split("hq_str_")[1].split("=")[0]
                    nm = line.split('"')[1].split(",")[0]
                    if nm:
                        names_now[s] = nm
    except RuntimeError as e:
        say(f"sina {e}（停，不绕过）")
for r in rows:
    sym = ("sh" if (r["code"] or "")[:1] == "6" else "sz") + (r["code"] or "")
    say(f"  {sym} name_now={names_now.get(sym)} class={r.get('class')} "
        f"name_after={r['name_after']} effective={r['effective']}")

# ---------- 4. 离线断言（方案逻辑自检，合成+2693两例原文句式） ----------
say("\n== 离线断言 ==")
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); say(f"  {'PASS' if cond else 'FAIL'} {name}")
e1, n1, _ = extract("自2026年12月15日（星期二）开市起撤销退市风险警示，继续实施其他风险警示，"
                    "股票简称由\"*ST南置\"变更为\"ST南置\"")
chk("002305句式 effective=2026-12-15 name_after=ST南置 isST_after=1(撤销退市≠摘帽)",
    e1 == "2026-12-15" and n1 == "ST南置" and "ST" in n1)
chk("002305 asof=12-14 分类=pending（不进当前名称集差集）", classify(e1) == "pending")
chk("002305 生效日后分类=effective", classify(e1, "2026-12-15") == "effective")
e2, n2, _ = extract("实施起始日：2026年12月9日 实施后A股简称：ST国晟")
chk("603778句式 effective=2026-12-09 name_after=ST国晟", e2 == "2026-12-09" and n2 == "ST国晟")
chk("603778 asof=12-14 分类=effective（已进名称集，2693差集added）", classify(e2) == "effective")
e3, n3, _ = extract("关于可能被实施退市风险警示的提示性公告，无起始日无变更后简称")
chk("提示性公告抽不出 -> unknown_unverified不猜", e3 is None and classify(e3) == "unknown_unverified")
chk("公告日不作生效日：classify只吃effective字段", classify(None) == "unknown_unverified")
say(f"assertions {sum(c for _, c in checks)}/{len(checks)} PASS")
say(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} "
    f"trials=1 formal_pass=0 cron_attached=0 panel_modified=0")
