#!/usr/bin/env python3
"""2709 2704 unknown2 公告清零尝试。

逐例读 2704 的两例 unknown_unverified 公告 PDF 原文，抽生效日/变更后简称：
  000877 天山股份 2026-12-03 关于公司股票将被实施其他风险警示暨停复牌的公告
  000698 ST沈化   2026-12-02 关于公司股票交易撤销其他风险警示暨停复牌的公告
方法：复跑 2704 同窗（2026-12-01~12-14）巨潮宽词「风险警示」扫描定位候选，
对全部 4 候选 PDF 同时跑「2704 旧抽取」与「扩句式新抽取」对照，定位旧正则卡点；
新抽取只扩句式变体（起始日前缀/简称字段式/空格/星期标注），不硬编码日期，
抽不出仍写未核实不猜。分类 asof=2026-12-14（承 2704），据此更新待生效清单
完备性判定。串行间隔>=1.0s；403/429/412 立即停该通道并记录，不绕过、不重试。
依赖 pdftotext。只读公开源，不改 HELPER_TODO/面板。formal_pass=0。
"""
import json, os, re, shutil, subprocess, time
import urllib.request, urllib.error, urllib.parse

ASOF = "2026-12-14"
WIN = "2026-12-01~2026-12-14"
MAIN_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")
TARGETS = {"000877", "000698"}  # 2704 unknown2
res = {"formal_pass": 0, "trials": 1, "network_calls": 0, "stopped": []}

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
        ts = a.get("announcementTime")
        adate = ""
        if isinstance(ts, (int, float)):
            adate = time.strftime("%Y-%m-%d", time.gmtime(ts / 1000 + 8 * 3600))
        items.append({"code": a.get("secCode"), "name": a.get("secName"),
                      "title": title, "adjunct": a.get("adjunctUrl"), "ann_date": adate})
    return status, p.get("totalRecordNum"), items

DATE = r"(20\d\d)年(\d{1,2})月(\d{1,2})日"
def _d(m, base=1):
    return f"{m.group(base)}-{int(m.group(base+1)):02d}-{int(m.group(base+2)):02d}"

def extract_old(text):
    """2704 旧抽取（原样逻辑节录）：只认「(实施|撤销)起始日」与
    「简称由A变更为B / (实施后|撤销后|变更后)简称：B / 自X起…简称由…」。"""
    flat = re.sub(r"（星期.）", "", re.sub(r"\s+", "", text))
    eff = name_after = None
    m = re.search(r"自" + DATE + r"(?:开市起|起)[^。]{0,80}?简称由[\"“]([^\"”]+)[\"”]变更为[\"“]([^\"”]+)[\"”]", flat)
    if m:
        eff, name_after = _d(m), m.group(5)
    if eff is None:
        m = re.search(r"(?:实施|撤销)起始日[:：]?" + DATE, flat)
        if m:
            eff = _d(m)
    if name_after is None:
        m = re.search(r"(?:实施后|撤销后|变更后)(?:A股)?简称[:：][\"“]?([^\"”，,。；;]{2,12})", flat)
        if m:
            name_after = m.group(1)
    if name_after is None:
        m = re.search(r"简称由[\"“]([^\"”]+)[\"”]变更为[\"“]([^\"”]+)[\"”]", flat)
        if m:
            name_after = m.group(2)
    if eff is None:
        m = re.search(r"自" + DATE + r"(?:开市起|起)(?:撤销|实施)", flat)
        if m:
            eff = _d(m)
    if name_after is None:
        m = re.search(r"简称变更为[\"“]([^\"”]+)[\"”]", flat)
        if m:
            name_after = m.group(1)
    if eff is None:
        m = re.search(r"将于" + DATE + r"停牌[^。]{0,40}?于" + DATE + r"(?:开市起)?复牌", flat)
        if m:
            eff = _d(m, 4)
    return eff, name_after

def extract_new(text):
    """扩句式抽取：在旧规则上补两类实测变体，仍只认 PDF 明示字段。
    新增①「(实施|撤销)(其他|退市)?风险警示的?起始日：X」
         ②「(股票|证券)?简称：由A变更为B」字段式。
    空格（含「2026 年 12 月 3 日」「ST 沈化」）与星期标注先剥离。"""
    flat = re.sub(r"（星期.）", "", re.sub(r"\s+", "", text))
    eff, name_after = extract_old(text)
    ev = []
    if eff is None:
        m = re.search(r"(?:实施|撤销)(?:其他风险警示|退市风险警示|风险警示)?的?起始日[:：]?" + DATE, flat)
        if m:
            eff = _d(m); ev.append(m.group(0))
    if name_after is None:
        m = re.search(r"(?:股票|证券)?简称[:：]由[\"“]([^\"”]+)[\"”]变更为[\"“]([^\"”]+)[\"”]", flat)
        if m:
            name_after = m.group(2); ev.append(m.group(0))
    # 证据句：无论新旧命中，回捞含生效日/简称的明示片段供人工复核
    if eff:
        y, mo, d = eff.split("-")
        pat = rf"{y}年{int(mo)}月{int(d)}日"
        for m in re.finditer(pat, flat):
            seg = flat[max(0, m.start()-30):m.end()+40]
            if any(k in seg for k in ("起始日", "复牌", "开市起")) and seg not in ev:
                ev.append(seg)
                if len(ev) >= 3:
                    break
    if name_after:
        m = re.search(r"简称[:：]?由[\"“][^\"”]+[\"”]变更为[\"“]" + re.escape(name_after) + r"[\"”]", flat)
        if m and m.group(0) not in ev:
            ev.append(m.group(0))
    return eff, name_after, ev

def classify(eff, asof=ASOF):
    if eff is None:
        return "unknown_unverified"
    return "pending" if eff > asof else "effective"

# ---------- 1. 同窗宽词扫描，定位候选（承 2704 漏斗口径） ----------
print(f"== 2709 2704 unknown2清零尝试 asof={ASOF} scan_window={WIN} ==")
items_all, total = [], None
try:
    page = 1
    while True:
        st, total, items = cninfo_page("风险警示", WIN, page)
        print(f"cninfo wide page={page} http={st} totalRecordNum={total} page_items={len(items)}")
        if st != 200 or not items:
            break
        items_all += items
        if total is not None and len(items_all) >= total:
            break
        page += 1
        if page > 20:
            print("page_cap=20 reached, stop paging (recorded)"); break
except RuntimeError as e:
    print(f"cninfo {e}（停，不绕过）")
print(f"funnel_stage1 wide_items={len(items_all)} totalRecordNum={total}")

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
            marked.append(it)
        else:
            cand.append(it)
print(f"funnel_stage2 dedup={len(dedup)} mainboard={len(main)} "
      f"candidates={len(cand)} marked={len(marked)}")
for it in cand:
    tag = "TARGET_unknown" if it["code"] in TARGETS else "control_2704known"
    print(f"  CAND {it['ann_date']} {it['code']} {it['name']} {tag} adjunct={it['adjunct']} title={it['title']}")

# ---------- 2. 候选 PDF：旧抽取 vs 新抽取逐例对照 ----------
print("\n== 候选PDF双字段抽取：2704旧正则 vs 扩句式新正则 ==")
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
            tmp = "/tmp/ann2709.pdf"
            with open(tmp, "wb") as fh:
                fh.write(body)
            out = subprocess.run(["pdftotext", "-layout", tmp, "-"],
                                 capture_output=True, timeout=60)
            text = out.stdout.decode("utf-8", errors="replace")
            os.remove(tmp)
        row["pdf_chars"] = len(text)
        old_eff, old_name = extract_old(text)
        eff, name_after, ev = extract_new(text)
        row.update(old_effective=old_eff, old_name_after=old_name,
                   effective=eff, name_after=name_after, evidence=ev,
                   isST_after=(1 if (name_after and "ST" in name_after.upper()) else
                               0 if name_after else None))
        # 原文关键行（人工逐例读的落盘证据，只印目标两例）
        if it["code"] in TARGETS:
            print(f"  -- {it['code']} PDF原文关键行 --")
            for line in text.splitlines():
                s = line.strip()
                if s and any(k in s for k in ("简称：由", "简称:由", "起始日", "开市起复牌", "复牌并撤销", "被实施其他风险警示；")):
                    print(f"     | {s[:160]}")
    except RuntimeError as e:
        row["error"] = str(e); print(f"  {it['code']} {e}（停，不绕过）")
        row["class"] = classify(row["effective"]); rows.append(row); break
    except Exception as e:
        row["error"] = f"{type(e).__name__}:{e}"
    row["class"] = classify(row["effective"])
    rows.append(row)
    print(f"  {row['ann_date']} {row['code']} {row['name']} pdf_http={row.get('pdf_http')} "
          f"bytes={row.get('pdf_bytes')} chars={row.get('pdf_chars')}")
    print(f"    old2704 effective={row.get('old_effective')} name_after={row.get('old_name_after')}")
    print(f"    new     effective={row['effective']} name_after={row['name_after']} "
          f"isST_after={row['isST_after']} class={row['class']}")
    print(f"    evidence={row['evidence']}")

pending = [r for r in rows if r.get("class") == "pending"]
effective = [r for r in rows if r.get("class") == "effective"]
unknown = [r for r in rows if r.get("class") == "unknown_unverified"]
targets = [r for r in rows if r["code"] in TARGETS]
resolved = [r for r in targets if r["effective"] and r["name_after"]]
print(f"\nfunnel_stage3 candidates={len(rows)} pending={len(pending)} "
      f"effective={len(effective)} unknown_unverified={len(unknown)}")
print(f"unknown_clearing targets={len(targets)} resolved_both_fields={len(resolved)} "
      f"unknown_before=2 unknown_after={len(unknown)}")
print("== 已公告待生效清单（effective>asof；本窗扫描口径） ==")
for r in sorted(pending, key=lambda x: (x["effective"], x["code"])):
    print(f"  PENDING {r['code']} {r['name']} ann={r['ann_date']} effective={r['effective']} "
          f"name_after={r['name_after']} isST_after={r['isST_after']} title={r['title']}")
if not pending:
    print("  PENDING none_in_window（未核实窗外更早公告）")
for r in unknown:
    print(f"  UNKNOWN {r['code']} {r['name']} ann={r['ann_date']} effective=未核实 name_after={r['name_after']}")

# ---------- 3. 当前名称对照（新浪 hq，候选单批） ----------
print("\n== 当前名称对照（新浪hq，候选单批） ==")
syms = sorted({("sh" if (r["code"] or "")[:1] == "6" else "sz") + (r["code"] or "") for r in rows})
names_now = {}
if syms:
    try:
        req = urllib.request.Request("https://hq.sinajs.cn/list=" + ",".join(syms),
                                     headers={"Referer": "https://finance.sina.com.cn",
                                              "User-Agent": "Mozilla/5.0"})
        status, body = fetch(req)
        print(f"sina_hq http={status} requested={len(syms)}")
        if status == 200:
            for line in body.decode("gbk", errors="replace").splitlines():
                if "hq_str_" in line and '"' in line:
                    s = line.split("hq_str_")[1].split("=")[0]
                    nm = line.split('"')[1].split(",")[0]
                    if nm:
                        names_now[s] = nm
    except RuntimeError as e:
        print(f"sina {e}（停，不绕过）")
for r in rows:
    sym = ("sh" if (r["code"] or "")[:1] == "6" else "sz") + (r["code"] or "")
    print(f"  {sym} name_now={names_now.get(sym)} class={r.get('class')} "
          f"name_after={r['name_after']} effective={r['effective']} "
          f"name_match={names_now.get(sym) == r['name_after']}")

# ---------- 4. 离线断言（句式变体与分类） ----------
print("\n== 离线断言 ==")
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); print(f"  {'PASS' if cond else 'FAIL'} {name}")
e, n, _ = extract_new("4、实施其他风险警示的起始日：2026年12月4日（星期五）；"
                      "2、股票简称：由“天山股份”变更为“ST天山”；")
chk("000877句式 effective=2026-12-04 name_after=ST天山 isST_after=1",
    e == "2026-12-04" and n == "ST天山" and "ST" in n)
chk("000877旧正则双字段全漏（卡点复现）",
    extract_old("实施其他风险警示的起始日：2026年12月4日；股票简称：由“天山股份”变更为“ST天山”") == (None, None))
e, n, _ = extract_new("5.撤销其他风险警示起始日：2026 年 12 月 3 日；"
                      "2.证券简称：由“ST 沈化”变更为“沈阳化工”；")
chk("000698句式(带空格) effective=2026-12-03 name_after=沈阳化工 isST_after=0",
    e == "2026-12-03" and n == "沈阳化工" and "ST" not in n)
chk("000698旧正则只中简称漏生效日（卡点复现）",
    extract_old("撤销其他风险警示起始日：2026年12月3日；证券简称由“ST沈化”变更为“沈阳化工”") == (None, "沈阳化工"))
chk("两例 asof=12-14 分类均为 effective（非pending）",
    classify("2026-12-04") == "effective" and classify("2026-12-03") == "effective")
chk("抽不出仍 unknown_unverified 不猜公告日",
    extract_new("关于可能被实施风险警示的提示性公告")[0] is None
    and classify(None) == "unknown_unverified")
print(f"assertions {sum(c for _, c in checks)}/{len(checks)} PASS")
print(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} "
      f"trials=1 formal_pass=0")
