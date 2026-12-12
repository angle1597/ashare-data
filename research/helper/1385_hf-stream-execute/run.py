#!/usr/bin/env python3
"""1385 HF首批10只流式执行:按1379验收门真跑10只逐票流式。

名单/字节/股日承1374,期望日期集承1349 manifest_stockdays.csv(2026-12-13 PAT拉取,
逐票计数与1374一致合计116),六列承1365,验收门承1379(G0-G6/403429整批停源)。
逐票串行:HF resolve整文件流式下载计数->pyarrow分批读->只留信号股日六列
->留存parquet(retained/,本地不推大文件)->删源文件->登记csv。
403/429(及非200/超时):立即停整个批次,不重试不绕过,余票not_attempted。
依赖pyarrow:系统python无,本地/tmp/pylibs有17.0.0(前序装);无则如实停G0。
复跑: PYTHONPATH=/tmp/pylibs python3 -u run.py > output.txt 2>&1
"""
import csv, os, shutil, sys, time, urllib.error, urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEEP_COLS = ["datetime", "open", "high", "low", "close", "volume"]
HF_BASE = "https://huggingface.co/datasets/vessel888/china-a-share-1min-ohlcv/resolve/main/"
STOP_STATUSES = (403, 429)
TOTAL_BYTES, TOTAL_DAYS = 82622374, 116
RET_CAP_TOTAL = int(116 * 240 * 34.10 * 2)  # 1379:1.8987MB

# 1374:槽位,代码,交易所,层,股日,期望字节,hf_path
MANIFEST = [
    ("P01", "603353", "SH", "COLD+W4", 7, 4977493, "data/stock_1m/SH/603353.parquet"),
    ("P02", "002778", "SZ", "COLD+W4", 39, 7643045, "data/stock_1m/SZ/002778.parquet"),
    ("P03", "002231", "SZ", "W4", 3, 10724573, "data/stock_1m/SZ/002231.parquet"),
    ("P04", "600969", "SH", "W4", 3, 10808229, "data/stock_1m/SH/600969.parquet"),
    ("P05", "002246", "SZ", "W4", 6, 11151189, "data/stock_1m/SZ/002246.parquet"),
    ("P06", "603325", "SH", "COLD", 6, 2207771, "data/stock_1m/SH/603325.parquet"),
    ("P07", "002364", "SZ", "COLD", 4, 12021246, "data/stock_1m/SZ/002364.parquet"),
    ("P08", "603324", "SH", "COLD", 14, 4399015, "data/stock_1m/SH/603324.parquet"),
    ("P09", "002490", "SZ", "COLD", 16, 10808119, "data/stock_1m/SZ/002490.parquet"),
    ("P10", "603315", "SH", "COLD", 18, 7881694, "data/stock_1m/SH/603315.parquet"),
]
# 1349 manifest_stockdays.csv逐票日期集(2026-12-13拉取核对)
DATES = {
 "603353": "2022-06-02 2022-06-17 2025-05-28 2025-06-12 2026-07-01 2026-07-02 2026-07-03".split(),
 "002778": "2022-10-20 2022-10-21 2022-10-24 2023-11-09 2023-11-10 2023-11-16 2023-11-17 2023-11-20 2023-11-21 2023-11-22 2023-11-23 2023-11-24 2023-11-27 2023-11-30 2023-12-01 2023-12-04 2023-12-05 2023-12-06 2023-12-07 2023-12-08 2023-12-11 2024-03-15 2024-03-18 2024-03-19 2024-03-20 2024-03-21 2024-03-25 2024-03-29 2024-04-01 2024-04-02 2024-04-03 2024-04-08 2024-04-10 2024-05-21 2024-05-22 2024-06-04 2024-06-05 2025-05-15 2025-05-29".split(),
 "002231": "2022-09-28 2022-09-29 2022-09-30".split(),
 "600969": "2026-07-20 2026-07-21 2026-07-22".split(),
 "002246": "2024-08-12 2024-08-13 2024-08-14 2025-09-22 2025-09-23 2025-09-24".split(),
 "603325": "2024-08-12 2024-08-13 2024-08-14 2024-08-26 2024-08-27 2024-08-28".split(),
 "002364": "2022-06-06 2022-06-07 2022-06-20 2022-06-21".split(),
 "603324": "2023-02-03 2023-02-06 2023-02-07 2023-02-09 2023-02-10 2023-02-13 2023-02-14 2023-02-17 2023-02-20 2023-02-21 2023-02-23 2023-02-24 2023-02-27 2023-02-28".split(),
 "002490": "2022-05-20 2022-06-06 2024-03-14 2024-03-15 2024-03-18 2024-03-19 2024-03-20 2024-03-21 2024-03-22 2024-03-28 2024-03-29 2024-04-01 2024-04-02 2024-04-03 2024-04-08 2024-04-09".split(),
 "603315": "2023-01-05 2023-01-06 2023-01-18 2023-01-19 2023-01-20 2023-01-30 2023-02-08 2023-02-09 2023-02-10 2023-02-13 2023-06-05 2023-06-06 2023-06-19 2023-06-20 2024-08-01 2024-08-05 2024-08-15 2024-08-19".split(),
}
ALIASES = {"datetime": ["datetime", "timestamp", "date_time", "trade_time", "time_stamp", "ts"],
           "open": ["open"], "high": ["high"], "low": ["low"], "close": ["close"],
           "volume": ["volume", "vol"]}


def ret_cap(n):
    return int(n * 240 * 34.10 * 2)


def main():
    ts0 = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    print(f"START {ts0} manifest=10 bytes={sum(m[5] for m in MANIFEST)} "
          f"stockdays={sum(m[4] for m in MANIFEST)} dates_embedded={sum(len(v) for v in DATES.values())}")
    assert sum(m[5] for m in MANIFEST) == TOTAL_BYTES and sum(m[4] for m in MANIFEST) == TOTAL_DAYS
    for m in MANIFEST:
        assert len(DATES[m[1]]) == m[4], m
    # G0
    try:
        import pyarrow, pyarrow.parquet as pq
    except ImportError:
        if Path("/tmp/pylibs/pyarrow").exists():
            sys.path.insert(0, "/tmp/pylibs")
            import pyarrow, pyarrow.parquet as pq
        else:
            print("G0 FAIL pyarrow不可导入,停,不下载"); return 2
    free = shutil.disk_usage(HERE).free
    print(f"G0 pyarrow={pyarrow.__version__} disk_free_GB={free/1e9:.1f} "
          f"need_MB={(max(m[5] for m in MANIFEST)+RET_CAP_TOTAL)/1e6:.4f} serial=1")
    (HERE / "retained").mkdir(exist_ok=True)
    rows, stopped = [], False
    for slot, code, ex, layer, n_days, exp_bytes, hf_path in MANIFEST:
        base = dict(slot=slot, code=code, exchange=ex, layer=layer, stage="", http_status="",
                    expected_bytes=exp_bytes, got_bytes=0, expected_dates=n_days, found_dates=0,
                    kept_rows=0, retained_bytes=0, retained_file="", download_sec="",
                    decode_sec="", bars_per_day="", dup_datetimes="", ohlc_bad="",
                    neg_volume="", source_deleted="", verdict="", action="", ts="")
        if stopped:
            base.update(stage="not_attempted", verdict="NOT_ATTEMPTED",
                        action="stop_source_prior_ticket",
                        ts=datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"))
            rows.append(base); print(f"{slot} {code} NOT_ATTEMPTED"); continue
        want = set(DATES[code]); tmp = HERE / f".src_{code}.parquet"
        t0 = time.time(); status = None
        try:
            req = urllib.request.Request(HF_BASE + hf_path,
                                         headers={"User-Agent": "python-urllib/3.12"})
            with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
                status = r.status
                while True:
                    chunk = r.read(262144)
                    if not chunk:
                        break
                    f.write(chunk); base["got_bytes"] += len(chunk)
        except urllib.error.HTTPError as e:
            status = e.code
        except Exception as e:  # 超时/网络:按1379停批登记,不自动重试
            base.update(stage="download", http_status=status or "", verdict="STOP",
                        action=f"stop_batch_{type(e).__name__}:{e}"[:200],
                        download_sec=round(time.time() - t0, 2),
                        ts=datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"))
            tmp.unlink(missing_ok=True); rows.append(base); stopped = True
            print(f"{slot} {code} STOP download {type(e).__name__} {e} got={base['got_bytes']}")
            continue
        base["download_sec"] = round(time.time() - t0, 2); base["http_status"] = status
        if status in STOP_STATUSES or status != 200:
            base.update(stage="download", verdict="STOP",
                        action=f"http_{status}_stop_source_no_retry",
                        ts=datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"))
            tmp.unlink(missing_ok=True); rows.append(base); stopped = True
            print(f"{slot} {code} STOP http={status} got={base['got_bytes']} 整批停源不重试")
            continue
        # 解码:分批流式,只留目标股日六列
        t1 = time.time(); fails, warns = [], []
        if base["got_bytes"] != exp_bytes:
            fails.append(f"bytes_mismatch exp={exp_bytes} got={base['got_bytes']}")
        kept = {k: [] for k in KEEP_COLS}; seen_rows = 0; src_cols = []
        try:
            pf = pq.ParquetFile(tmp)
            src_cols = pf.schema_arrow.names
            low = {c.lower().strip(): c for c in src_cols}
            colmap = {}
            for k, alts in ALIASES.items():
                hit = next((low[a] for a in alts if a in low), None)
                if hit:
                    colmap[k] = hit
            date_col = low.get("date"); time_col = low.get("time")
            if "datetime" not in colmap and date_col:
                colmap["datetime"] = date_col  # date(+time)拼
            missing = [k for k in KEEP_COLS if k not in colmap]
            if missing:
                fails.append(f"src_cols_missing={missing} src_cols={src_cols}")
            else:
                read_cols = list(dict.fromkeys(list(colmap.values()) +
                                               ([time_col] if time_col and "datetime" in colmap
                                                and colmap["datetime"] == date_col else [])))
                for batch in pf.iter_batches(batch_size=65536, columns=read_cols):
                    d = batch.to_pydict(); seen_rows += batch.num_rows
                    for i in range(batch.num_rows):
                        v = d[colmap["datetime"]][i]
                        if hasattr(v, "strftime"):
                            day = v.strftime("%Y-%m-%d"); dtv = v
                            if time_col and colmap["datetime"] == date_col:
                                tv = d[time_col][i]
                                dtv = f"{day} {tv}"
                        else:
                            s = str(v); day = s[:10]; dtv = s
                            if time_col and colmap["datetime"] == date_col and len(s) <= 10:
                                dtv = f"{day} {d[time_col][i]}"
                        if day in want:
                            kept["datetime"].append(dtv)
                            for k in KEEP_COLS[1:]:
                                kept[k].append(d[colmap[k]][i])
        except Exception as e:
            fails.append(f"decode_{type(e).__name__}:{e}"[:300])
        base["decode_sec"] = round(time.time() - t1, 2)
        # 留存+验收
        bpd = Counter(str(x)[:10] for x in kept["datetime"])
        found = set(bpd); base["found_dates"] = len(found & want)
        base["kept_rows"] = len(kept["datetime"])
        base["bars_per_day"] = ";".join(f"{d}:{bpd[d]}" for d in sorted(bpd))
        if want - found:
            fails.append(f"missing_dates={sorted(want - found)}")
        if found - want:
            fails.append(f"extra_dates={sorted(found - want)}")
        for d in sorted(found & want):
            if not (200 <= bpd[d] <= 241):
                fails.append(f"bars_out_of_band {d}={bpd[d]}")
            elif bpd[d] != 240:
                warns.append(f"bars_ne240 {d}={bpd[d]}")
        dup = len(kept["datetime"]) - len(set(map(str, kept["datetime"])))
        ohlc_bad = sum(1 for o, h, l, c in zip(kept["open"], kept["high"], kept["low"], kept["close"])
                       if None in (o, h, l, c) or h < max(o, c) or l > min(o, c))
        neg = sum(1 for v in kept["volume"] if v is None or v < 0)
        base.update(dup_datetimes=dup, ohlc_bad=ohlc_bad, neg_volume=neg)
        for k, v in (("dup_datetimes", dup), ("ohlc_bad", ohlc_bad), ("neg_volume", neg)):
            if v:
                fails.append(f"{k}={v}")
        out = HERE / "retained" / f"{code}.parquet"
        if kept["datetime"]:
            try:
                tbl = pyarrow.table({k: kept[k] for k in KEEP_COLS})
                pq.write_table(tbl, out, compression="snappy")
                base["retained_bytes"] = out.stat().st_size
                base["retained_file"] = f"retained/{code}.parquet"
                if tbl.column_names != KEEP_COLS:
                    fails.append(f"cols_mismatch={tbl.column_names}")
            except Exception as e:
                fails.append(f"retained_write_{type(e).__name__}:{e}"[:200])
        if base["retained_bytes"] > ret_cap(n_days):
            fails.append(f"retained_over_cap cap={ret_cap(n_days)} got={base['retained_bytes']}")
        tmp.unlink(missing_ok=True)
        base["source_deleted"] = not tmp.exists()
        if not base["source_deleted"]:
            fails.append("source_not_deleted")
        base["stage"] = "done"
        base["verdict"] = "FAIL" if fails else "WARN" if warns else "PASS"
        base["action"] = ";".join(fails + warns) or "ok"
        base["ts"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        rows.append(base)
        print(f"{slot} {code} {ex} {layer} http={status} got_bytes={base['got_bytes']}/{exp_bytes} "
              f"src_rows={seen_rows} src_cols={src_cols} found_dates={base['found_dates']}/{n_days} "
              f"kept_rows={base['kept_rows']} retained_B={base['retained_bytes']} "
              f"dl_s={base['download_sec']} dec_s={base['decode_sec']} verdict={base['verdict']} {base['action'][:240]}",
              flush=True)
    fields = list(rows[0].keys())
    with open(HERE / "ticket_register.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    tot_got = sum(r["got_bytes"] for r in rows)
    tot_days = sum(r["found_dates"] for r in rows)
    tot_kept = sum(r["kept_rows"] for r in rows)
    tot_ret = sum(r["retained_bytes"] for r in rows)
    verdicts = Counter(r["verdict"] for r in rows)
    if stopped:
        batch = "PARTIAL_STOP"
    elif verdicts.get("FAIL"):
        batch = "FAIL"
    elif tot_got == TOTAL_BYTES and tot_days == TOTAL_DAYS and 23200 <= tot_kept <= 27956 \
            and tot_ret <= RET_CAP_TOTAL:
        batch = "PASS"
    else:
        batch = "FAIL"
    bpd_all = Counter()
    for r in rows:
        for part in filter(None, str(r["bars_per_day"]).split(";")):
            bpd_all[int(part.rsplit(":", 1)[1])] += 1
    print(f"TOTAL got_bytes={tot_got}/{TOTAL_BYTES} found_stockdays={tot_days}/{TOTAL_DAYS} "
          f"kept_rows={tot_kept} expect240={TOTAL_DAYS*240} band=[23200,27956] "
          f"retained_B={tot_ret} retained_MB={tot_ret/1e6:.4f} cap_MB={RET_CAP_TOTAL/1e6:.4f} "
          f"B_per_row={tot_ret/tot_kept:.2f}" if tot_kept else
          f"TOTAL got_bytes={tot_got}/{TOTAL_BYTES} kept_rows=0")
    print(f"BARS_PER_DAY_DIST {dict(sorted(bpd_all.items()))}")
    print(f"VERDICTS {dict(verdicts)} BATCH={batch}")
    print("NOTE retained parquet only local retained/ (not pushed); source files deleted per ticket")
    return 0 if batch == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
