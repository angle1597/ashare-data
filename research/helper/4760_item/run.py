# HELPER 4760: channel inventory for disclosure-time / amount / share-ratio / stage
# fields for buyback+zengchi announcements. Local files & crawler scripts ONLY.
# No network, no return test, no parameter scan, no pickle.load (opcode strings only).
import collections, csv, glob, os, pickletools, re

HOME = os.path.expanduser("~")
WS = os.path.join(HOME, "workspace")
ANN_DIR = os.path.join(WS, "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
DATA_DIR = os.path.join(WS, "ashare-data/research/data")

def pct(a, b):
    return f"{a/b:.4%}" if b else "NA"

# ---------- 1. local announcement files ----------
raw = sorted(glob.glob(os.path.join(ANN_DIR, "data_raw/ann_raw_*.parquet")))
cls_pq = sorted(glob.glob(os.path.join(ANN_DIR, "classified/ann_classified_??????.parquet")))
cls_csv = sorted(glob.glob(os.path.join(ANN_DIR, "classified/ann_classified_????.csv")))
print(f"[files] ann_raw_parquet={len(raw)} range={os.path.basename(raw[0])}..{os.path.basename(raw[-1])}")
print(f"[files] ann_classified_month_parquet={len(cls_pq)} ann_classified_year_csv={len(cls_csv)}")
tmp_ann = sorted(glob.glob(os.path.join(WS, ".crawl-tmp/run/ann/data/ann_*.parquet")))
print(f"[files] crawl_tmp_ann_parquet={[os.path.basename(p) for p in tmp_ann]}")
try:
    import pyarrow  # noqa
    print("[env] pyarrow=available")
except Exception:
    print("[env] pyarrow=unavailable parquet_schema_direct=unverified (columns inferred from writer scripts + csv)")

# coverage table (raw rows per month, written by classify.py run)
cov = list(csv.DictReader(open(os.path.join(ANN_DIR, "classified/coverage_by_month.csv"), encoding="utf-8")))
print(f"[coverage] months={len(cov)} {cov[0]['year_month']}..{cov[-1]['year_month']} "
      f"raw_rows_sum={sum(int(r['raw_rows']) for r in cov)} classified_sum={sum(int(r['classified_rows']) for r in cov)} "
      f"buyback_sum={sum(int(r['buyback']) for r in cov)} increase_sum={sum(int(r['increase']) for r in cov)}")

# ---------- 2. classified CSV: disclosure time / stage / title-amount audit ----------
rows = []
for f in cls_csv:
    with open(f, encoding="utf-8") as fh:
        rows += list(csv.DictReader(fh))
print(f"[classified_csv] rows={len(rows)} columns={list(rows[0].keys())}")
sub = [r for r in rows if r["category"] in ("buyback", "increase")]
print(f"[classified_csv] buyback+increase rows={len(sub)} "
      f"buyback={sum(r['category']=='buyback' for r in sub)} increase={sum(r['category']=='increase' for r in sub)}")
for cat in ("buyback", "increase"):
    s = [r for r in sub if r["category"] == cat]
    tq = collections.Counter(r["time_quality"] for r in s)
    bk = collections.Counter(r["bucket"] for r in s)
    st = collections.Counter(r["stage"] for r in s)
    nonmid = sum(1 for r in s if r["disclose_ts"][11:19] not in ("00:00:00", ""))
    print(f"[{cat}] rows={len(s)} announce_range={min(r['announce_date'] for r in s)}..{max(r['announce_date'] for r in s)} "
          f"disclose_range={min(r['disclose_ts'] for r in s)}..{max(r['disclose_ts'] for r in s)}")
    print(f"[{cat}] time_quality={dict(tq)} bucket={dict(bk)} stage={dict(st)}")
    print(f"[{cat}] disclose_ts_non_midnight={nonmid}/{len(s)}={pct(nonmid,len(s))} "
          f"art_code_nonempty={sum(bool(r['art_code'].strip()) for r in s)}/{len(s)} "
          f"signal_date_nonempty={sum(bool(r['signal_date'].strip()) for r in s)}/{len(s)}")
    by_year = collections.Counter(r["announce_date"][:4] for r in s)
    print(f"[{cat}] by_announce_year={dict(sorted(by_year.items()))}")
    # amount / ratio / shares extractable from TITLE alone?
    amt = sum(1 for r in s if re.search(r"\d+(\.\d+)?\s*(亿|万)?元", r["title"]))
    ratio = sum(1 for r in s if re.search(r"\d+(\.\d+)?\s*%", r["title"]))
    shares = sum(1 for r in s if re.search(r"\d+(\.\d+)?\s*(亿|万)?股", r["title"]))
    print(f"[{cat}] title_has_amount_yuan={amt}/{len(s)}={pct(amt,len(s))} "
          f"title_has_percent={ratio}/{len(s)}={pct(ratio,len(s))} title_has_shares={shares}/{len(s)}={pct(shares,len(s))}")
    tn = collections.Counter(r["type_name"] for r in s)
    print(f"[{cat}] type_name_top8={tn.most_common(8)}")

# overlap of classified buyback/increase with post-gap window used in 4754 (counts only)
post = [r for r in sub if "2023-01-03" <= r["announce_date"] <= "2026-12-07"]
print(f"[classified_csv] buyback+increase announce 2023-01-03..2026-12-07 rows={len(post)} "
      f"code_dates={len(set((r['code'],r['announce_date']) for r in post))} "
      f"(4754 cache_events5 post merged code_dates=5370, different category definition)")

# ---------- 3. crawler / fetch scripts: endpoints & fields actually captured ----------
script_roots = [
    os.path.join(WS, "ashare-data/crawl"),
    os.path.join(WS, "ashare-data/research/crawl_draft"),
    ANN_DIR,
]
fetch_scripts = [os.path.join(WS, "ashare-data/research/scripts", n) for n in
                 ("fetch_ev.py", "fetch_events.py", "fetch5y.py", "fetch_gdhs.py",
                  "fetch_holders.py", "today_ev.py", "merge_ev.py")]
scripts = []
for root in script_roots:
    scripts += sorted(glob.glob(os.path.join(root, "*.py")))
scripts += [p for p in fetch_scripts if os.path.exists(p)]
print(f"\n[scripts] scanned={len(scripts)} roots=crawl,crawl_draft,04-ann,scripts/fetch*+today_ev+merge_ev")
KEYS = {
    "em_ann_api": r"np-anotice-stock\.eastmoney\.com",
    "cninfo_api": r"cninfo\.com\.cn/new/hisAnnouncement",
    "em_datacenter": r"datacenter-web\.eastmoney\.com|dc_all\(",
    "akshare_notice": r"stock_notice_report",
    "display_time": r"display_time",
    "ei_time": r"ei_?time|eiTime",
    "announcementTime": r"announcementTime",
    "art_code": r"art_code",
    "adjunct_or_pdf_url": r"adjunct|announcementContent|\.pdf|pdf_url|attach",
    "amount_field": r"amount|金额|回购金额|增持金额",
    "ratio_field": r"占.*股本|比例|ratio|percent",
    "progress_field": r"progress|实施进度|累计.*回购|已回购|已增持",
    "share_capital": r"总股本|流通股本|share_capital|total_share",
}
for k, pat in KEYS.items():
    hits = []
    for p in scripts:
        t = open(p, encoding="utf-8", errors="ignore").read()
        if re.search(pat, t):
            hits.append(os.path.relpath(p, WS))
    print(f"[script_kw] {k} files={len(hits)} {hits}")

# exact row-dict keys written by the two ann writers
for rel in ("ashare-data/crawl/ann.py",
            "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/backfill.py"):
    t = open(os.path.join(WS, rel), encoding="utf-8", errors="ignore").read()
    keys = sorted(set(re.findall(r"dict\((art_code=[^)]*)\)", t, re.S)[0].replace("\n", " ").split(","))) if "dict(art_code" in t else []
    fieldnames = sorted(set(re.findall(r"(\w+)=", " ".join(re.findall(r"rows\.append\(dict\((.*?)\)\)", t, re.S)))))
    print(f"[writer] {rel} row_fields={fieldnames}")

# holders.py datacenter reports actually configured locally
t = open(os.path.join(WS, "ashare-data/research/crawl_draft/holders.py"), encoding="utf-8").read()
print(f"[holders] datacenter_reports={sorted(set(re.findall(r'RPT_[A-Z_]+', t)))}")
try:
    import akshare  # noqa
    print("[env] akshare=available")
except Exception:
    print("[env] akshare=unavailable local_interface_list=unverified")

# ---------- 4. local data dir: file inventory + share-capital denominator clues ----------
print("\n[data_dir] files=" + ",".join(sorted(os.listdir(DATA_DIR))))
# pickle opcode string scan (no load): column-name-like strings in float/gdhs caches
for name in ("cache_float.pkl", "cache_gdhs_res.pkl", "cache_inst_res.pkl", "cache_events5.pkl"):
    p = os.path.join(DATA_DIR, name)
    strs = set()
    for op, arg, _ in pickletools.genops(open(p, "rb").read()):
        if isinstance(arg, str) and len(arg) <= 30 and re.search(r"股本|比例|金额|公告|日期|代码|名称|float|share|ratio|amount|date|code", arg, re.I):
            strs.add(arg)
    print(f"[pkl_strings] {name} size={os.path.getsize(p)} col_like_strings={sorted(strs)[:40]}")
# scripts referencing a total-share-capital column (denominator for ratio)
for rel in ("ashare-data/research/scripts/gdhs_bt2.py", "ashare-data/research/scripts/gdhs_bt.py"):
    t = open(os.path.join(WS, rel), encoding="utf-8", errors="ignore").read()
    cols = sorted(set(re.findall(r"g\['([^']+)'\]", t)))
    print(f"[share_capital_ref] {rel} cols={cols}")

# title-percent semantics + buyback stage=other composition (counts only)
inc_pct = [r for r in sub if r["category"] == "increase" and re.search(r"\d+(\.\d+)?\s*%", r["title"])]
print(f"\n[title_pct] increase_pct_titles={len(inc_pct)} "
      f"contains_持股5%以上={sum('持股5%以上' in r['title'] for r in inc_pct)} "
      f"contains_比例达到/变动达到={sum(('比例达到' in r['title'] or '变动达到' in r['title']) for r in inc_pct)}")
bb_other = [r for r in sub if r["category"] == "buyback" and r["stage"] == "other"]
print(f"[stage_other] buyback_other={len(bb_other)} type_name_top3={collections.Counter(r['type_name'] for r in bb_other).most_common(3)}")

print("\nreturns_tested=0 parameter_scan=0 network_calls=0 formal_pass=0")
