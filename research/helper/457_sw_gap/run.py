#!/usr/bin/env python3
"""457: classify 27 SW-coverage gaps from local 452 assets; one read-only alt-source check.
No repo push, no trading. 403/429 -> stop immediately, record, no bypass/retry.
Alt source: SW official historical classification file (URL via web search snippet /
akshare stock_industry_clf_hist_sw filename noted in 447). Byte-presence of a code in
the .xls is NOT row-level verification -> labelled UNVERIFIED."""
import csv, collections, hashlib, pathlib, statistics, sys
import urllib.request, urllib.error

HERE = pathlib.Path(__file__).resolve().parent
BASE452 = HERE.parents[1] / "helper-20261212-0707" / "452_sw_signal_map"
SW_URL = "https://www.swsresearch.com/swindex/pdf/SwClass2021/StockClassifyUse_stock.xls"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    for f in ("sw_signal_map.csv", "signals_pit.csv", "report.md", "output.txt"):
        p = BASE452 / f
        print(f"MANIFEST {p} sha256={sha(p)} bytes={p.stat().st_size}")
    rows = list(csv.DictReader(open(BASE452 / "sw_signal_map.csv", encoding="utf-8-sig")))
    sigs = list(csv.DictReader(open(BASE452 / "signals_pit.csv", encoding="utf-8-sig")))
    assert len(rows) == 231 and len(sigs) == 247, (len(rows), len(sigs))
    unc = [r for r in rows if int(r["sw_rows"]) == 0]
    cov = [r for r in rows if int(r["sw_rows"]) > 0]
    assert len(unc) == 27 and len(cov) == 204
    print(f"FUNNEL stocks=231 covered={len(cov)} uncovered={len(unc)} "
          f"stock_cov={len(cov)}/231={len(cov)/231:.4f} signal_cov=220/247={220/247:.4f} strict_pit=211/247={211/247:.4f}")

    # --- classification of the 27 (local fields only; records composition not in 452 csv) ---
    cats = {}
    for r in unc:
        if r["delisted_outDate"]:
            c = "A_delisted_records0" if int(r["records"]) == 0 else "A2_delisted_records_gt0"
        elif int(r["records"]) == 4:
            c = "B_active_records4"
        else:
            c = "C_active_records5_6"
        cats.setdefault(c, []).append(r)
    for c in sorted(cats):
        g = cats[c]
        print(f"CATEGORY {c} n={len(g)} signals={sum(int(r['n_signals']) for r in g)} "
              f"sina_mapped={sum(int(r['sina_mapped']) for r in g)}/{len(g)} "
              f"records_dist={dict(sorted(collections.Counter(r['records'] for r in g).items()))} "
              f"codes={','.join(r['code'] for r in g)}")
    act = [r for r in unc if not r["delisted_outDate"]]
    deli = [r for r in unc if r["delisted_outDate"]]
    print(f"ACTIVE_UNC n={len(act)} sina_mapped={sum(int(r['sina_mapped']) for r in act)}/{len(act)} "
          f"records_median={statistics.median(int(r['records']) for r in act):.1f} "
          f"records_range={min(int(r['records']) for r in act)}-{max(int(r['records']) for r in act)} "
          f"entry_years={dict(sorted(collections.Counter(r['first_entry'][:4] for r in act).items()))} "
          f"board_prefix={dict(sorted(collections.Counter(r['code'][:3] for r in act).items()))}")
    print(f"COVERED records_median={statistics.median(int(r['records']) for r in cov):.1f} "
          f"sina_mapped={sum(int(r['sina_mapped']) for r in cov)}/{len(cov)}")
    print(f"DELISTED_UNC n={len(deli)} sina_mapped={sum(int(r['sina_mapped']) for r in deli)}/{len(deli)} "
          f"outDates={','.join(r['code']+':'+r['delisted_outDate'] for r in deli)}")
    # cross-tab sina x delisted for uncovered vs all
    for label, pool in (("ALL", rows), ("UNCOVERED", unc)):
        ct = collections.Counter((bool(r["delisted_outDate"]), r["sina_mapped"]) for r in pool)
        print(f"CROSSTAB {label} delisted_sina1={ct[(True,'1')]} delisted_sina0={ct[(True,'0')]} "
              f"active_sina1={ct[(False,'1')]} active_sina0={ct[(False,'0')]}")
    print("CAUSE active20_records_composition=UNVERIFIED (452 csv keeps only records count, "
          "not F002V standard names; cannot tell CSRC-only vs other standards vs cninfo gap)")
    print("CAUSE delisted7=cninfo records empty for all 7 (452) and 0/20 in 447 pilot; "
          "whether cninfo drops delisted by policy = UNVERIFIED")

    # hypothetical arithmetic only (not verified fills)
    for label, add in (("fill_delisted7_only", 7), ("fill_active20_only", 20), ("fill_all27", 27)):
        print(f"HYPOTHETICAL {label} stock_cov={204+add}/231={(204+add)/231:.4f} "
              f"signal_cov={220+add}/247={(220+add)/247:.4f} (arithmetic only, PIT validity UNVERIFIED)")

    # write gap csv
    with open(HERE / "sw_gap27.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["code", "category", "n_signals", "first_entry", "sina_mapped",
                    "delisted_outDate", "records", "sw_rows", "cause", "alt_source_byte_presence"])
        cat_of = {r["code"]: c for c, g in cats.items() for r in g}
        for r in unc:
            w.writerow([r["code"], cat_of[r["code"]], r["n_signals"], r["first_entry"],
                        r["sina_mapped"], r["delisted_outDate"], r["records"], r["sw_rows"],
                        "UNVERIFIED", "see_output_ALT_SOURCE"])
    print(f"WROTE {HERE/'sw_gap27.csv'} rows=27")

    # --- alt source: ONE read-only GET, stop on 403/429, no retry/bypass ---
    print(f"ALT_SOURCE url={SW_URL} attempts=1")
    try:
        req = urllib.request.Request(SW_URL, headers={"User-Agent": "Mozilla/5.0 (research; read-only)"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            status = resp.status
            ctype = resp.headers.get("Content-Type", "")
            body = resp.read()
        print(f"ALT_SOURCE http={status} content_type={ctype} bytes={len(body)} "
              f"sha256={hashlib.sha256(body).hexdigest()} magic={body[:4].hex()}")
        if status in (403, 429):
            print("ALT_SOURCE STOPPED http_block_no_bypass_no_retry gap=UNVERIFIED"); return
        # byte-presence only (ascii + utf-16le); NOT row/semantics verification
        for r in unc:
            code = r["code"]
            present = (code.encode() in body) or (code.encode("utf-16-le") in body)
            print(f"ALT_BYTE_PRESENCE {code} category={cat_of[code]} present={int(present)} "
                  f"row_level=UNVERIFIED")
        n_d = sum(1 for r in deli if r["code"].encode() in body or r["code"].encode("utf-16-le") in body)
        n_a = sum(1 for r in act if r["code"].encode() in body or r["code"].encode("utf-16-le") in body)
        print(f"ALT_BYTE_PRESENCE_SUMMARY delisted={n_d}/7 active={n_a}/20 "
              f"note=byte presence in xls only; industry code/date/PIT semantics UNVERIFIED (no xlrd locally)")
    except urllib.error.HTTPError as e:
        print(f"ALT_SOURCE http={e.code} error={e.reason} STOPPED_no_bypass_no_retry gap=UNVERIFIED")
    except Exception as e:
        print(f"ALT_SOURCE http=NONE error={type(e).__name__}: {e} gap=UNVERIFIED")
    print("RULE coverage<90% (stock 0.8831 / signal 0.8907 / strict PIT 0.8543) => no industry conclusion")
    print("NOTE paper only; local only; no repo push; HELPER_TODO untouched")

if __name__ == "__main__":
    main()
