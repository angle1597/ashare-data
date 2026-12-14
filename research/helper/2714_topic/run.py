#!/usr/bin/env python3
"""2714 公告扫描层完备性核：2709候选层4/4后核三缺口样本。
缺口1 marked16：同窗(2026-12-01~12-14)宽词「风险警示」主板marked逐条读PDF，
  用2709扩句式抽取生效日/变更后简称，查是否藏pending(eff>asof)或已生效状态变更。
缺口2 标题变体：同窗扩搜变体词（简称变更/实行风险警示/解除风险警示/取消风险警示/
  退市风险/其他风险），主板且不在宽词集内者逐条列标题；宽词集内主板非候选非marked亦列。
缺口3 窗前公告：2026-11-01~11-30宽词扫描，候选逐条读PDF抽生效日，
  查eff>asof=2026-12-14的窗前pending漏检；marked只计数不读PDF（明示）。
抽不出写未核实不猜。串行>=1.0s；403/429/412停不绕过不重试。依赖pdftotext。
只读公开源，不改HELPER_TODO/面板。formal_pass=0。
"""
import json, os, re, shutil, subprocess, time
import urllib.request, urllib.error, urllib.parse

ASOF = "2026-12-14"
WIN = "2026-12-01~2026-12-14"
PRE = "2026-11-01~2026-11-30"
MAIN_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")
MARK_WORDS = ("进展", "叠加", "提示", "可能被实施", "可能被撤销", "申请", "受托")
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

def cninfo_all(kw, sedate):
    items_all, total, page = [], None, 1
    while True:
        data = urllib.parse.urlencode(
            {"pageNum": page, "pageSize": 30, "column": "szse", "tabName": "fulltext",
             "plate": "", "stock": "", "searchkey": kw, "secid": "", "category": "",
             "trade": "", "seDate": sedate, "sortName": "", "sortType": "",
             "isHLtitle": "true"}).encode()
        req = urllib.request.Request(
            "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data,
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/",
                     "Content-Type": "application/x-www-form-urlencoded"})
        status, body = fetch(req)
        if status != 200:
            print(f"  cninfo kw={kw} page={page} http={status}")
            break
        p = json.loads(body.decode("utf-8", errors="replace"))
        total = p.get("totalRecordNum")
        items = []
        for a in (p.get("announcements") or []):
            title = re.sub(r"</?em>", "", a.get("announcementTitle") or "")
            ts = a.get("announcementTime")
            adate = time.strftime("%Y-%m-%d", time.gmtime(ts / 1000 + 8 * 3600)) \
                if isinstance(ts, (int, float)) else ""
            items.append({"code": a.get("secCode"), "name": a.get("secName"),
                          "title": title, "adjunct": a.get("adjunctUrl"), "ann_date": adate})
        print(f"  cninfo kw={kw} win={sedate} page={page} http={status} "
              f"totalRecordNum={total} page_items={len(items)}")
        if not items:
            break
        items_all += items
        if total is not None and len(items_all) >= total:
            break
        page += 1
        if page > 20:
            print("  page_cap=20 reached (recorded)"); break
    seen, dedup = set(), []
    for it in items_all:
        k = (it["code"], it["title"], it["adjunct"])
        if k not in seen:
            seen.add(k); dedup.append(it)
    return total, dedup

DATE = r"(20\d\d)年(\d{1,2})月(\d{1,2})日"
def _d(m, base=1):
    return f"{m.group(base)}-{int(m.group(base+1)):02d}-{int(m.group(base+2)):02d}"

def extract_new(text):
    """2709扩句式抽取（原样移植）：只认PDF明示字段，抽不出None。"""
    flat = re.sub(r"（星期.）", "", re.sub(r"\s+", "", text))
    eff = name_after = None
    m = re.search(r"自" + DATE + r"(?:开市起|起)[^。]{0,80}?简称由[\"“]([^\"”]+)[\"”]变更为[\"“]([^\"”]+)[\"”]", flat)
    if m:
        eff, name_after = _d(m), m.group(5)
    if eff is None:
        m = re.search(r"(?:实施|撤销)(?:其他风险警示|退市风险警示|风险警示)?的?起始日[:：]?" + DATE, flat)
        if m:
            eff = _d(m)
    if name_after is None:
        m = re.search(r"(?:实施后|撤销后|变更后)(?:A股)?简称[:：][\"“]?([^\"”，,。；;]{2,12})", flat)
        if m:
            name_after = m.group(1)
    if name_after is None:
        m = re.search(r"(?:股票|证券)?简称[:：]?由[\"“]([^\"”]+)[\"”]变更为[\"“]([^\"”]+)[\"”]", flat)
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

def pdf_text(adjunct):
    req = urllib.request.Request("https://static.cninfo.com.cn/" + (adjunct or ""),
                                 headers={"User-Agent": "Mozilla/5.0",
                                          "Referer": "https://www.cninfo.com.cn/"})
    status, body = fetch(req)
    text = ""
    if status == 200 and body[:4] == b"%PDF" and shutil.which("pdftotext"):
        tmp = "/tmp/ann2714.pdf"
        with open(tmp, "wb") as fh:
            fh.write(body)
        out = subprocess.run(["pdftotext", "-layout", tmp, "-"],
                             capture_output=True, timeout=60)
        text = out.stdout.decode("utf-8", errors="replace")
        os.remove(tmp)
    return status, len(body), text

def split_main(items):
    main = [it for it in items if (it["code"] or "")[:3] in MAIN_PREFIX]
    cand, marked, other = [], [], []
    for it in main:
        t = it["title"]
        if ("实施" in t or "撤销" in t) and "风险警示" in t:
            (marked if any(w in t for w in MARK_WORDS) else cand).append(it)
        else:
            other.append(it)
    return main, cand, marked, other

def key_lines(text, limit=4):
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s and any(k in s for k in ("起始日", "简称：由", "简称:由", "简称由", "开市起复牌", "复牌并撤销")):
            if s[:160] not in out:
                out.append(s[:160])
            if len(out) >= limit:
                break
    return out

print(f"== 2714 扫描层完备性核 asof={ASOF} win={WIN} pre={PRE} ==")
all_codes = set()
try:
    # ---- 缺口1+2基线：同窗宽词 ----
    print("\n-- 同窗宽词「风险警示」 --")
    total, dedup = cninfo_all("风险警示", WIN)
    main, cand, marked, other = split_main(dedup)
    print(f"gap_base totalRecordNum={total} dedup={len(dedup)} mainboard={len(main)} "
          f"candidates={len(cand)} marked={len(marked)} main_other_title={len(other)}")
    for it in other:
        print(f"  MAIN_OTHER {it['ann_date']} {it['code']} {it['name']} title={it['title']}")
    wide_keys = {(it["code"], it["title"], it["adjunct"]) for it in dedup}

    print("\n-- 缺口1 marked逐条读PDF --")
    marked_rows = []
    for it in marked:
        all_codes.add(it["code"])
        st, nb, text = pdf_text(it["adjunct"])
        eff, name_after = extract_new(text)
        row = dict(it, pdf_http=st, pdf_bytes=nb, pdf_chars=len(text),
                   effective=eff, name_after=name_after,
                   isST_after=(1 if (name_after and "ST" in name_after.upper())
                               else 0 if name_after else None),
                   hidden_pending=bool(eff and eff > ASOF))
        marked_rows.append(row)
        print(f"  MARKED {it['ann_date']} {it['code']} {it['name']} pdf_http={st} chars={len(text)} "
              f"effective={eff} name_after={name_after} isST_after={row['isST_after']} "
              f"hidden_pending={row['hidden_pending']}")
        print(f"    title={it['title']}")
        for kl in key_lines(text):
            print(f"    | {kl}")
    mp = [r for r in marked_rows if r["hidden_pending"]]
    me = [r for r in marked_rows if r["effective"] and r["effective"] <= ASOF]
    mn = [r for r in marked_rows if r["effective"] is None]
    print(f"gap1_marked n={len(marked_rows)} hidden_pending={len(mp)} "
          f"extracted_effective_le_asof={len(me)} no_effective_extracted={len(mn)}")

    # ---- 缺口2 标题变体扩搜 ----
    print("\n-- 缺口2 标题变体扩搜（同窗） --")
    variant_new = []
    for kw in ("简称变更", "实行风险警示", "解除风险警示", "取消风险警示", "退市风险", "其他风险"):
        t2, d2 = cninfo_all(kw, WIN)
        m2 = [it for it in d2 if (it["code"] or "")[:3] in MAIN_PREFIX]
        new2 = [it for it in m2 if (it["code"], it["title"], it["adjunct"]) not in wide_keys]
        print(f"  variant kw={kw} totalRecordNum={t2} dedup={len(d2)} mainboard={len(m2)} "
              f"main_not_in_wide={len(new2)}")
        for it in new2:
            tag = "STATE_LIKE" if any(w in it["title"] for w in
                                      ("ST", "风险警示", "简称")) else "other"
            print(f"    VAR_NEW[{tag}] {it['ann_date']} {it['code']} {it['name']} title={it['title']}")
            variant_new.append(dict(it, kw=kw, tag=tag))
            all_codes.add(it["code"])
    sl = [v for v in variant_new if v["tag"] == "STATE_LIKE"]
    print(f"gap2_variant main_not_in_wide_total={len(variant_new)} state_like={len(sl)} "
          f"main_other_title_in_wide={len(other)}")

    # ---- 缺口3 窗前公告 ----
    print("\n-- 缺口3 窗前宽词（2026-11月） --")
    total3, dedup3 = cninfo_all("风险警示", PRE)
    main3, cand3, marked3, other3 = split_main(dedup3)
    print(f"gap3_base totalRecordNum={total3} dedup={len(dedup3)} mainboard={len(main3)} "
          f"candidates={len(cand3)} marked_count_only={len(marked3)} main_other_title={len(other3)}")
    pre_rows = []
    for it in cand3:
        all_codes.add(it["code"])
        st, nb, text = pdf_text(it["adjunct"])
        eff, name_after = extract_new(text)
        cls = "unknown_unverified" if eff is None else ("pending" if eff > ASOF else "effective")
        row = dict(it, pdf_http=st, pdf_chars=len(text), effective=eff,
                   name_after=name_after, cls=cls,
                   isST_after=(1 if (name_after and "ST" in name_after.upper())
                               else 0 if name_after else None))
        pre_rows.append(row)
        print(f"  PRE_CAND {it['ann_date']} {it['code']} {it['name']} pdf_http={st} chars={len(text)} "
              f"effective={eff} name_after={name_after} isST_after={row['isST_after']} class={cls}")
        print(f"    title={it['title']}")
    pp = [r for r in pre_rows if r["cls"] == "pending"]
    pu = [r for r in pre_rows if r["cls"] == "unknown_unverified"]
    lags = []
    for r in pre_rows:
        if r["effective"]:
            lags.append((time.mktime(time.strptime(r["effective"], "%Y-%m-%d")) -
                         time.mktime(time.strptime(r["ann_date"], "%Y-%m-%d"))) / 86400)
    print(f"gap3_pre candidates={len(pre_rows)} pending_eff_gt_asof={len(pp)} "
          f"unknown_unverified={len(pu)} eff_minus_ann_days_max={max(lags) if lags else None} "
          f"min={min(lags) if lags else None}")
    for r in pp:
        print(f"  PRE_PENDING {r['code']} ann={r['ann_date']} effective={r['effective']} name_after={r['name_after']}")
    for r in pu:
        print(f"  PRE_UNKNOWN {r['code']} ann={r['ann_date']} name_after={r['name_after']} title={r['title']}")
except RuntimeError as e:
    print(f"STOP {e}（停，不绕过不重试）")

# ---- 当前名称对照（marked+变体+窗前候选代码，新浪hq分批） ----
print("\n== 当前名称对照（新浪hq） ==")
syms = sorted({("sh" if (c or "")[:1] == "6" else "sz") + (c or "") for c in all_codes if c})
names_now = {}
for i in range(0, len(syms), 100):
    batch = syms[i:i+100]
    try:
        req = urllib.request.Request("https://hq.sinajs.cn/list=" + ",".join(batch),
                                     headers={"Referer": "https://finance.sina.com.cn",
                                              "User-Agent": "Mozilla/5.0"})
        status, body = fetch(req)
        print(f"sina_hq http={status} batch={len(batch)}")
        if status == 200:
            for line in body.decode("gbk", errors="replace").splitlines():
                if "hq_str_" in line and '"' in line:
                    s = line.split("hq_str_")[1].split("=")[0]
                    nm = line.split('"')[1].split(",")[0]
                    if nm:
                        names_now[s] = nm
    except RuntimeError as e:
        print(f"sina STOP {e}"); break
for s in syms:
    print(f"  {s} name_now={names_now.get(s)}")
print(f"names_got={len(names_now)}/{len(syms)}")

# ---- 离线断言 ----
print("\n== 离线断言 ==")
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); print(f"  {'PASS' if cond else 'FAIL'} {name}")
chk("2709句式移植 effective/name_after",
    extract_new("实施其他风险警示的起始日：2026年12月4日；股票简称：由“天山股份”变更为“ST天山”")
    == ("2026-12-04", "ST天山"))
chk("进展公告无起始日字段抽不出不猜",
    extract_new("关于可能被实施退市风险警示的进展公告，公司正在自查。") == (None, None))
chk("pending判定 eff>asof", "2026-12-15" > ASOF and not ("2026-12-14" > ASOF))
print(f"assertions {sum(c for _, c in checks)}/{len(checks)} PASS")
print(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} trials=1 formal_pass=0")
