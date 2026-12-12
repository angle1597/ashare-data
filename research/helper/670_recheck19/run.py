"""670 data-landed recheck19: same paths as 665 (repo PAT + panel + daily_bs
+ data-3y scan + ann parquet). If 12-10/11 full daily landed -> rerun would
be due; else incremental: ann106 split by source em59/cninfo47 --
field completeness / category / date distribution / cross-source overlap
(testability). Paper only, no push. 0 new params."""
import csv, gzip, json, os, re, statistics, struct, subprocess, sys
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")
GH = f"{W}/custom-connectors/custom.github-pat/bin/gh_pat.py"

def footer_col_stats(path, col):
    b = open(path, "rb").read()
    flen = struct.unpack("<I", b[-8:-4])[0]
    foot = b[-8-flen:-8]
    toks = [m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{4,}", foot)]
    return [(toks[i+1], toks[i+2]) for i in range(len(toks)-2) if toks[i] == col
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+1])
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+2])]

# 1) repo via PAT
try:
    out = subprocess.run(["python3", GH, "get-repo", "angle1597", "ashare-data"],
                         capture_output=True, text=True, timeout=60).stdout
    repo = json.loads(out)["payload"]
    print(f"REPO angle1597/ashare-data pushed_at={repo['pushed_at']} updated_at={repo['updated_at']} size_kb={repo['size']}")
    out = subprocess.run(["python3", GH, "get-file", "angle1597", "ashare-data",
                          "research/data/v2/README.md"],
                         capture_output=True, text=True, timeout=60).stdout
    for line in json.loads(out)["content"].splitlines():
        if re.search(r"cache_full5_(9y|v2)\.npz \|", line):
            print("REPO_V2", line.strip())
except Exception as e:
    print(f"REPO check failed: {e} (未核实)")

# 2) local panel
z = np.load(f"{W}/18w-work/data/cache_full5_9y.npz", allow_pickle=True)
days = [str(d) for d in z["days"]]
print(f"PANEL cache_full5_9y days={len(days)} {days[0]}..{days[-1]}")

# 3) daily_bs footer
p = f"{W}/18w-work/data/daily_bs.parquet"
pairs = footer_col_stats(p, "date")
print(f"DAILY_BS bytes={os.path.getsize(p)} date_max={max(a for a,_ in pairs)} date_min={min(b for _,b in pairs)} row_groups={len(pairs)}")

# 4) data-3y scan
cnt, nonempty = Counter(), defaultdict(Counter)
with gzip.open(f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-12-08":
            cnt[r["date"]] += 1
            for k in ("amount", "isST", "turnover", "close"):
                if r[k] not in ("", None):
                    nonempty[r["date"]][k] += 1
for d in sorted(cnt):
    print(f"DATA3Y {d} rows={cnt[d]} nonempty_amount={nonempty[d]['amount']} isST={nonempty[d]['isST']} turnover={nonempty[d]['turnover']} close={nonempty[d]['close']}")

# 5) ann106 split by source
if os.path.isdir("/tmp/pyarrow_pkg"):
    sys.path.insert(0, "/tmp/pyarrow_pkg")
try:
    import pyarrow.parquet as pq
    ap = f"{W}/.crawl-tmp/run/ann/data/ann_202612.parquet"
    t = pq.read_table(ap)
    rows = t.to_pylist()
    print(f"ANN ann_202612.parquet bytes={os.path.getsize(ap)} rows={len(rows)} cols={t.column_names}")
    print(f"ANN by_notice_day={dict(sorted(Counter(r['notice_date'] for r in rows).items()))}")
    print(f"ANN by_source={dict(Counter(r['source'] for r in rows))}")
    sub = [r for r in rows if r["notice_date"] <= "2026-12-07"]
    print(f"ANN106 n={len(sub)} notice_days={dict(sorted(Counter(r['notice_date'] for r in sub).items()))} source={dict(Counter(r['source'] for r in sub))} distinct_codes={len(set(r['code'] for r in sub))}")
    cols = t.column_names
    by_src = {s: [r for r in sub if r["source"] == s] for s in sorted(set(r["source"] for r in sub))}
    for s, rs in by_src.items():
        print(f"SRC {s} n={len(rs)} distinct_codes={len(set(r['code'] for r in rs))} distinct_names={len(set(r['name'] for r in rs))}")
        for k in cols:
            miss = sum(1 for r in rs if not r.get(k))
            print(f"SRC {s} missing_{k}={miss}/{len(rs)} complete_pct={100*(len(rs)-miss)/len(rs):.1f}")
        # category: type_name full/split, type_code full/split tokens
        full = Counter(r["type_name"] or "(空)" for r in rs)
        split = Counter(lab for r in rs for lab in (r["type_name"] or "(空)").split("|"))
        print(f"SRC {s} type_name_full_distinct={len(full)} split_distinct={len(split)} split_total={sum(split.values())} multi_label_rows={sum(1 for r in rs if '|' in (r['type_name'] or ''))}")
        for k, v in split.most_common(10):
            print(f"SRC {s} CAT_SPLIT_TOP {v} {k}")
        tc_full = Counter(r["type_code"] or "(空)" for r in rs)
        tc_tok = Counter(tok for r in rs for tok in (r["type_code"] or "").split("|"))
        print(f"SRC {s} type_code_full_distinct={len(tc_full)} token_distinct={len(tc_tok)} token_total={sum(tc_tok.values())} empty_token={tc_tok.get('',0)} multi_code_rows={sum(1 for r in rs if '|' in (r['type_code'] or ''))}")
        for k, v in tc_tok.most_common(10):
            print(f"SRC {s} TYPECODE_TOKEN_TOP {v} {k!r}")
        # dates: display_date / hour; ei_time presence format sample lengths
        print(f"SRC {s} display_date_dist={dict(sorted(Counter((r['display_time'] or '')[:10] for r in rs).items()))}")
        print(f"SRC {s} display_hour_dist={dict(sorted(Counter((r['display_time'] or '')[11:13] for r in rs).items()))}")
        print(f"SRC {s} display_time_len_dist={dict(sorted(Counter(len(r['display_time'] or '') for r in rs).items()))}")
        print(f"SRC {s} ei_time_nonempty={sum(1 for r in rs if r.get('ei_time'))} ei_date_dist={dict(sorted(Counter(str(r.get('ei_time') or '')[:10] for r in rs).items()))}")
        tl = [len(r["title"] or "") for r in rs]
        print(f"SRC {s} title_len min={min(tl)} median={statistics.median(tl)} max={max(tl)}")
        print(f"SRC {s} art_code_prefix2={dict(Counter((r['art_code'] or '')[:2] for r in rs))} dup_art_code_code={len(rs)-len(set((r['art_code'],r['code']) for r in rs))} code_len_not6={sum(1 for r in rs if len(r['code'])!=6)}")
    # cross-source overlap / dedup testability
    if len(by_src) == 2:
        (s1, r1), (s2, r2) = sorted(by_src.items())
        c1, c2 = set(r["code"] for r in r1), set(r["code"] for r in r2)
        print(f"OVERLAP codes {s1}={len(c1)} {s2}={len(c2)} both={len(c1&c2)} only_{s1}={len(c1-c2)} only_{s2}={len(c2-c1)}")
        t1 = set((r["code"], r["title"]) for r in r1); t2 = set((r["code"], r["title"]) for r in r2)
        print(f"OVERLAP exact_code_title_pairs both={len(t1&t2)}")
        def norm(x):
            return re.sub(r"[\s:：,，.。()（）\-—]", "", x or "")
        n1 = set((r["code"], norm(r["title"])) for r in r1); n2 = set((r["code"], norm(r["title"])) for r in r2)
        print(f"OVERLAP norm_code_title_pairs both={len(n1&n2)} (norm=去空白/冒号/逗号/句号/括号/连字符)")
        g = defaultdict(set)
        for r in sub:
            g[(r["code"], (r["display_time"] or "")[:10])].add(r["source"])
        print(f"OVERLAP code_displaydate_groups={len(g)} groups_with_both_sources={sum(1 for v in g.values() if len(v)==2)}")
    # testability summary (counts only, no new rule)
    em = by_src.get("em", []); cn = by_src.get("cninfo", [])
    print(f"TESTABLE em_with_type_name={sum(1 for r in em if r.get('type_name'))}/{len(em)} cninfo_with_type_name={sum(1 for r in cn if r.get('type_name'))}/{len(cn)} cninfo_with_type_code={sum(1 for r in cn if r.get('type_code'))}/{len(cn)} em_with_type_code={sum(1 for r in em if r.get('type_code'))}/{len(em)}")
    print("TESTABLE note: cninfo类别只能走type_code编码(本轮未做编码->名称映射,未核实映射表); em类别走type_name; 两源合并测须先去重(见OVERLAP), 否则同事件双计风险未核实逐条配对")
except Exception as e:
    print(f"ANN read failed: {e} (未核实)")

print("LANDED full_daily_1210_1211_with_isST_amount=NO (以本轮REPO_V2/PANEL/DAILY_BS/DATA3Y实测为准); 若三者仍止12-08/12-09且data-3y 12-09..11 amount/isST/turnover非空=0, 新增可回测0天, 不真复跑(空跑), 以公告106按源拆分作独立抽查")
print("TRIALS 1 recheck (repo+4 local sources) + ann106 by-source completeness/category/date/overlap, 0 parameter scan, 0新参数格")
print("DONE")
