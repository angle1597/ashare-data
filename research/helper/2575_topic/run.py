#!/usr/bin/env python3
"""2575 中证1000价格/全收益口径核实(只核实,非回测,正式过线=0).
事前写定:
1 本地: 读 akshare(.venv-realtime) index_hist_csindex 源码(URL/字段映射/docstring),
  全包 grep 全收益/total return/H00852/000852; 接口清单 index_all_csindex 等.
2 落盘序列: 读 2566 index_000852_raw.csv(sha256 assert), 复算终值
  2026-11-30/2020-12-31 应=0.9426.
3 联网(限速,每码只试一次,间隔>=2s,403/429立即停并记录,不重试):
  index_hist_csindex(000852,20261201,20261214) 取指数中英文全称并与2566落盘收盘逐日比对;
  index_hist_csindex(H00852,20200901,20261214) 验全收益代码可得性,成功则落盘缓存
  index_H00852_raw.csv+probe_meta.json(已存在则复用不重拉),算同区间终值/逐年/回撤
  与价格版差距. H00852 为待验假设,名称以接口返回为准,无返回不编.
判读: 000852名称不含全收益且另有H00852全收益码 => 2566序列为价格指数口径;
全收益终值高于价格版的方向与量级只按实拉数据报. 不扫阈值/不升级/不动真钱.
运行: ~/workspace/.venv-realtime/bin/python run.py [2566_raw_csv路径]
"""
import hashlib, json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

res = dict(task="2575 CSI1000 price vs total-return caliber verification, diagnostic, formal_pass=0",
           formal_pass=0, status="ok")

# ---- 1 本地 akshare 源码 ----
import akshare as ak, inspect
src_file = inspect.getsourcefile(ak.index_hist_csindex)
src = inspect.getsource(ak.index_hist_csindex)
log(f"AKSHARE version={ak.__version__} file={src_file}")
url = re.search(r'url = "([^"]+)"', src).group(1)
fields = re.findall(r'"(\w+)": "([^"]+)"', src)
log(f"CSINDEX_URL {url} params=indexCode/startDate/endDate(symbol原样透传)")
log(f"FIELD_MAP {fields}")
log(f"DOCSTRING_HEAD {[l.strip() for l in src.splitlines() if '只有收盘价' in l or 'H30374' in l]}")
res["akshare"] = dict(version=ak.__version__, source_file=os.path.basename(src_file),
                      url=url, field_map=dict(fields),
                      docstring_note="只有收盘价(与2566实测16列不符,以实测为准)")
pkg = os.path.dirname(inspect.getfile(ak))
hits = {}
for pat in ("全收益", "total return", "H00852", "000852"):
    found = []
    for root, _, files in os.walk(pkg):
        for f in files:
            if f.endswith(".py"):
                p = os.path.join(root, f)
                for i, line in enumerate(open(p, encoding="utf-8", errors="ignore"), 1):
                    if pat.lower() in line.lower():
                        found.append(f"{os.path.relpath(p, pkg)}:{i}:{line.strip()[:120]}")
    hits[pat] = found
    log(f"LOCAL_GREP {pat!r} n={len(found)} {found[:5]}")
res["local_grep_counts"] = {k: len(v) for k, v in hits.items()}
res["local_grep_000852"] = hits["000852"]
cs_funcs = [n for n in dir(ak) if "csindex" in n]
log(f"CSINDEX_FUNCS {cs_funcs}")
res["csindex_funcs"] = cs_funcs

# ---- 2 2566 落盘序列复算 ----
cands = [sys.argv[1]] if len(sys.argv) > 1 else [
    os.path.join(HERE, "..", "..", "helper-1327", "2566_topic", "index_000852_raw.csv"),
    os.path.join(HERE, "..", "2566_topic", "index_000852_raw.csv")]
raw2566 = next((c for c in cands if os.path.exists(c)), None)
assert raw2566, f"2566 raw csv not found in {cands} STOP"
sha = hashlib.sha256(open(raw2566, "rb").read()).hexdigest()
log(f"RAW2566 {raw2566} sha256={sha}")
assert sha == "d293b1ddfcb9b02b9850b83766218b92d5fbf83208a73683b62682f964f1ad5b", "sha mismatch STOP"
import csv
price = {}
for row in csv.DictReader(open(raw2566)):
    price[row["date"]] = float(row["close"])
log(f"PRICE2566 rows={len(price)} {min(price)}..{max(price)} cols=date,close,open,high,low,volume(名称列未落盘)")
term_p = price["2026-11-30"] / price["2020-12-31"]
log(f"PRICE_TERMINAL 2026-11-30/2020-12-31 = {price['2026-11-30']}/{price['2020-12-31']} = {term_p:.4f} expect=0.9426")
assert round(term_p, 4) == 0.9426
res["price_2566"] = dict(rows=len(price), first=min(price), last=max(price), sha256=sha,
                         base_close=price["2020-12-31"], end_close=price["2026-11-30"],
                         terminal=term_p)

# ---- 3 联网探针(缓存复用;每码一次;403/429停) ----
META = os.path.join(HERE, "probe_meta.json")
TRCSV = os.path.join(HERE, "index_H00852_raw.csv")
if os.path.exists(META) and os.path.exists(TRCSV):
    meta = json.load(open(META))
    log(f"CACHE_REUSE probe_meta fetched_at={meta['fetched_at']} (不重拉)")
else:
    meta = dict(fetched_at=time.strftime("%Y-%m-%d %H:%M:%S %z"), probes=[])
    stop = False
    for sym, s, e in (("000852", "20261201", "20261214"), ("H00852", "20200901", "20261214")):
        if stop:
            meta["probes"].append(dict(symbol=sym, ok=False, error="skipped_after_403_429"))
            log(f"PROBE {sym} SKIPPED after 403/429")
            continue
        t0 = time.time()
        try:
            df = ak.index_hist_csindex(symbol=sym, start_date=s, end_date=e)
            dt = time.time() - t0
            if df is None or len(df) == 0:
                meta["probes"].append(dict(symbol=sym, ok=False, secs=round(dt, 2), error="empty_frame"))
                log(f"PROBE {sym} EMPTY secs={dt:.2f}")
            else:
                rec = dict(symbol=sym, ok=True, secs=round(dt, 2), rows=int(len(df)),
                           cols=[str(c) for c in df.columns],
                           name_cn_all=str(df["指数中文全称"].iloc[0]),
                           name_cn=str(df["指数中文简称"].iloc[0]),
                           name_en_all=str(df["指数英文全称"].iloc[0]),
                           cons_number=float(df["样本数量"].iloc[0]))
                meta["probes"].append(rec)
                log(f"PROBE {sym} OK rows={len(df)} secs={dt:.2f} name={rec['name_cn_all']}/{rec['name_en_all']} cons={rec['cons_number']}")
                if sym == "000852":
                    meta["price_short"] = {str(r["日期"]): float(r["收盘"]) for _, r in df.iterrows()}
                else:
                    out = df.rename(columns={"日期": "date", "收盘": "close", "开盘": "open",
                                             "最高": "high", "最低": "low", "成交量": "volume"})
                    out[["date", "close", "open", "high", "low", "volume"]].to_csv(TRCSV, index=False)
                    meta["tr_csv_sha256"] = hashlib.sha256(open(TRCSV, "rb").read()).hexdigest()
                    log(f"SAVED {TRCSV} sha256={meta['tr_csv_sha256']}")
        except Exception as ex:
            dt = time.time() - t0
            msg = f"{type(ex).__name__}: {ex}"[:400]
            meta["probes"].append(dict(symbol=sym, ok=False, secs=round(dt, 2), error=msg))
            log(f"PROBE {sym} FAIL secs={dt:.2f} {msg}")
            if "403" in msg or "429" in msg:
                stop = True
                log("STOP_403_429 不重试不绕过")
        time.sleep(2)
    json.dump(meta, open(META, "w"), ensure_ascii=False, indent=2)
res["probes"] = meta["probes"]

# ---- 4 比对与全收益差距 ----
short = meta.get("price_short", {})
overlap = {d: (short[d], price[d]) for d in short if d in price}
match = all(abs(a - b) < 1e-9 for a, b in overlap.values()) and len(overlap) > 0
log(f"OVERLAP_000852 n={len(overlap)} all_close_match_2566={match} {overlap}")
res["overlap_000852"] = dict(n=len(overlap), all_match=bool(match))

if os.path.exists(TRCSV):
    tr = {}
    for row in csv.DictReader(open(TRCSV)):
        tr[row["date"]] = float(row["close"])
    log(f"TR_H00852 rows={len(tr)} {min(tr)}..{max(tr)} base2020-12-31={tr.get('2020-12-31')} end2026-11-30={tr.get('2026-11-30')}")
    term_tr = tr["2026-11-30"] / tr["2020-12-31"]
    def yearly(series):
        out = {}
        dates = sorted(series)
        for y in range(2021, 2027):
            yd = [d for d in dates if d.startswith(str(y)) and d <= "2026-11-30"]
            prev = [d for d in dates if d < yd[0]][-1]
            out[str(y)] = series[yd[-1]] / series[prev]
        return out
    def mdd(series):
        dates = [d for d in sorted(series) if "2020-12-31" <= d <= "2026-11-30"]
        peak, worst = series[dates[0]], 0.0
        for d in dates:
            peak = max(peak, series[d]); worst = min(worst, series[d] / peak - 1)
        return worst
    yp, yt = yearly(price), yearly(tr)
    yrs = (2026 - 2021) + 11 / 12
    log(f"TR_TERMINAL={term_tr:.4f} PRICE_TERMINAL={term_p:.4f} RATIO_TR_OVER_PRICE={term_tr/term_p:.4f} "
        f"DIFF_PP={term_tr-term_p:+.4f} IMPLIED_ANNUALIZED_EXCESS={(term_tr/term_p)**(1/yrs)-1:+.4f} (years~{yrs:.2f})")
    log(f"MDD price={mdd(price):.4f} tr={mdd(tr):.4f}")
    log("YEARLY price " + ",".join(f"{y}:{v:.4f}" for y, v in yp.items()))
    log("YEARLY tr    " + ",".join(f"{y}:{v:.4f}" for y, v in yt.items()))
    log("YEARLY tr-price pp " + ",".join(f"{y}:{yt[y]-yp[y]:+.4f}" for y in yp))
    res["total_return_H00852"] = dict(rows=len(tr), first=min(tr), last=max(tr),
        base_close=tr["2020-12-31"], end_close=tr["2026-11-30"], terminal=term_tr,
        ratio_over_price=term_tr / term_p, diff_pp=term_tr - term_p,
        implied_annualized_excess=(term_tr / term_p) ** (1 / yrs) - 1,
        mdd=mdd(tr), yearly=yt)
    res["price_yearly"] = yp; res["price_mdd_recomputed"] = mdd(price)

names = {p["symbol"]: p.get("name_cn_all") for p in meta["probes"] if p.get("ok")}
res["verdict"] = dict(
    price_code_name=names.get("000852", "未核实"),
    total_return_code="H00852" if names.get("H00852") else "未核实",
    total_return_name=names.get("H00852", "未核实"),
    series_2566_caliber=("价格指数(000852中证1000指数,非全收益;全收益为独立代码H00852)"
                         if names.get("000852") and names.get("H00852") and match else "未核实"))
log(f"VERDICT {res['verdict']}")
log("NOTE 只核实口径不升级任何结论; 与策略净值(含分红)对比须用全收益版或注明价格版低估; 正式过线=0")
log("DONE")
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=2)
open(os.path.join(HERE, "output.txt"), "w").write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
