#!/usr/bin/env python3
"""2719 公告未测变体与11月marked补核（承2714两项未核实）。
A 未测变体扩搜：2714明示未测的戴帽/摘帽口语词、退市整理期、重整/重组上市路径，
  取变体词6个（戴帽/摘帽/退市整理/终止上市/恢复上市/重整上市），在同窗
  2026-12-01~12-14 与窗前2026-11-01~11-30 两窗各搜一遍（巨潮fulltext），
  主板且不在对应窗宽词「风险警示」集内者逐条列标题并读PDF抽生效日/变更后简称，
  查hidden pending(eff>asof=2026-12-14)与isST相关状态变更。
B 11月marked33逐条读：2026-11月宽词主板marked（2714只计数33）逐条读PDF，
  2709扩句式+退市整理句式抽字段，查hidden pending/已生效状态变更，现名互证。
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
VARIANTS = ("戴帽", "摘帽", "退市整理", "终止上市", "恢复上市", "重整上市")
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
            print("  page_cap=20 reached truncated_unverified=1"); break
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
    """2709扩句式（2714原样移植）+退市整理期起始句式：只认PDF明示字段，抽不出None。"""
    flat = re.sub(r"（星期.）", "", re.sub(r"\s+", "", text))
    eff = name_after = None
    m = re.search(r"自" + DATE + r"(?:开市起|起)[^。]{0,80}?简称由[\"“]([^\"”]+)[\"”]变更为[\"“]([^\"”]+)[\"”]", flat)
    if m:
        eff, name_after = _d(m), m.group(5)
    if eff is None:
        m = re.search(r"(?:实施|撤销)(?:其他风险警示|退市风险警示|风险警示)?的?起始日[:：]?" + DATE, flat)
        if m:
            eff = _d(m)
    if eff is None:  # 本项新增：退市整理期起始/进入句式
        m = re.search(r"退市整理期(?:的)?起始日[:：]?" + DATE, flat) or \
            re.search(r"自" + DATE + r"(?:开市起|起)[^。]{0,40}?进入退市整理期", flat) or \
            re.search(DATE + r"(?:开市起|起)?进入退市整理期", flat)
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
        tmp = "/tmp/ann2719.pdf"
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
        if s and any(k in s for k in ("起始日", "简称：由", "简称:由", "简称由", "开市起复牌",
                                      "复牌并撤销", "进入退市整理期", "退市整理期起始")):
            if s[:160] not in out:
                out.append(s[:160])
            if len(out) >= limit:
                break
    return out

def read_pdf_row(it):
    st, nb, text = pdf_text(it["adjunct"])
    eff, name_after = extract_new(text)
    return dict(it, pdf_http=st, pdf_bytes=nb, pdf_chars=len(text), effective=eff,
                name_after=name_after,
                isST_after=(1 if (name_after and "ST" in name_after.upper())
                            else 0 if name_after else None),
                hidden_pending=bool(eff and eff > ASOF), _text=text)

print(f"== 2719 未测变体扩搜+11月marked补核 asof={ASOF} win={WIN} pre={PRE} ==")
all_codes = set()
try:
    # ---- 基线两窗宽词（与2714对账：35/73） ----
    print("\n-- 基线宽词「风险警示」两窗 --")
    wide = {}
    for label, sedate in (("win", WIN), ("pre", PRE)):
        total, dedup = cninfo_all("风险警示", sedate)
        main, cand, marked, other = split_main(dedup)
        wide[label] = {"total": total, "dedup": dedup, "main": main, "cand": cand,
                       "marked": marked, "other": other,
                       "keys": {(it["code"], it["title"], it["adjunct"]) for it in dedup}}
        print(f"base[{label}] totalRecordNum={total} dedup={len(dedup)} mainboard={len(main)} "
              f"candidates={len(cand)} marked={len(marked)} main_other_title={len(other)}")

    # ---- A 未测变体扩搜（两窗） ----
    print("\n-- A 未测变体扩搜（两窗，集外主板逐条读PDF） --")
    var_rows = []
    for label, sedate in (("win", WIN), ("pre", PRE)):
        for kw in VARIANTS:
            t2, d2 = cninfo_all(kw, sedate)
            m2 = [it for it in d2 if (it["code"] or "")[:3] in MAIN_PREFIX]
            new2 = [it for it in m2
                    if (it["code"], it["title"], it["adjunct"]) not in wide[label]["keys"]]
            print(f"  variant[{label}] kw={kw} totalRecordNum={t2} dedup={len(d2)} "
                  f"mainboard={len(m2)} main_not_in_wide={len(new2)}")
            for it in new2:
                all_codes.add(it["code"])
                row = read_pdf_row(it)
                row.update(kw=kw, win_label=label)
                var_rows.append(row)
                print(f"    VAR_NEW[{label}/{kw}] {it['ann_date']} {it['code']} {it['name']} "
                      f"pdf_http={row['pdf_http']} chars={row['pdf_chars']} "
                      f"effective={row['effective']} name_after={row['name_after']} "
                      f"isST_after={row['isST_after']} hidden_pending={row['hidden_pending']}")
                print(f"      title={it['title']}")
                for kl in key_lines(row["_text"]):
                    print(f"      | {kl}")
    # 集外去重（同一公告可被多个变体词命中）
    seen, var_uniq = set(), []
    for r in var_rows:
        k = (r["code"], r["title"], r["adjunct"])
        if k not in seen:
            seen.add(k); var_uniq.append(r)
    vp = [r for r in var_uniq if r["hidden_pending"]]
    ve = [r for r in var_uniq if r["effective"] and r["effective"] <= ASOF]
    vn = [r for r in var_uniq if r["effective"] is None]
    vst = [r for r in var_uniq if r["name_after"] and
           ("ST" in r["name_after"].upper() or r["name_after"].startswith("退市"))]
    print(f"gapA_variant rows={len(var_rows)} uniq_not_in_wide={len(var_uniq)} "
          f"hidden_pending={len(vp)} extracted_effective_le_asof={len(ve)} "
          f"no_effective_extracted={len(vn)} st_or_delist_name_after={len(vst)}")
    for r in vp + vst:
        print(f"  VAR_FLAG {r['win_label']}/{r['kw']} {r['ann_date']} {r['code']} {r['name']} "
              f"effective={r['effective']} name_after={r['name_after']} title={r['title']}")

    # ---- B 11月marked逐条读PDF ----
    print("\n-- B 11月marked逐条读PDF --")
    marked_rows = []
    for it in wide["pre"]["marked"]:
        all_codes.add(it["code"])
        row = read_pdf_row(it)
        marked_rows.append(row)
        print(f"  PRE_MARKED {it['ann_date']} {it['code']} {it['name']} pdf_http={row['pdf_http']} "
              f"chars={row['pdf_chars']} effective={row['effective']} "
              f"name_after={row['name_after']} isST_after={row['isST_after']} "
              f"hidden_pending={row['hidden_pending']}")
        print(f"    title={it['title']}")
        for kl in key_lines(row["_text"]):
            print(f"    | {kl}")
    mp = [r for r in marked_rows if r["hidden_pending"]]
    me = [r for r in marked_rows if r["effective"] and r["effective"] <= ASOF]
    mn = [r for r in marked_rows if r["effective"] is None]
    print(f"gapB_pre_marked n={len(marked_rows)} hidden_pending={len(mp)} "
          f"extracted_effective_le_asof={len(me)} no_effective_extracted={len(mn)}")
    for r in mp:
        print(f"  PRE_MARKED_PENDING {r['code']} ann={r['ann_date']} effective={r['effective']} "
              f"name_after={r['name_after']} title={r['title']}")
except RuntimeError as e:
    print(f"STOP {e}（停，不绕过不重试）")

# ---- 当前名称对照（变体集外+11月marked代码，新浪hq分批） ----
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
chk("退市整理期句式 effective/name_after",
    extract_new("公司股票自2026年12月16日开市起进入退市整理期，股票简称由“*ST示例”变更为“退市示例”")
    == ("2026-12-16", "退市示例"))
chk("进展公告无起始日字段抽不出不猜",
    extract_new("关于可能被实施退市风险警示的进展公告，公司正在自查。") == (None, None))
chk("pending判定 eff>asof", "2026-12-15" > ASOF and not ("2026-12-14" > ASOF))
print(f"assertions {sum(c for _, c in checks)}/{len(checks)} PASS")
print(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} trials=1 formal_pass=0")
