#!/usr/bin/env python3
"""5685 腾讯守卫第二批真抓实证：5680 守卫再抓 10 只不同分位新样本。

样本：本地主表 2026-12-08 截面排除 5660/5665/5680 已抓 20 只后，
按 amount 升序取十分位 3/4 点（分位 7.5%/17.5%/.../97.5%，与 5680 十分位中点
5%/15%/.../95% 不同分位）10 只新样本（确定性选样，脚本内复算打印）。
验 manifest/耗时稳定性（与 5680 均值 23.01s/kline 21.51s/start_year 1.48s 对照）。
源：akshare.stock_zh_a_hist_tx（腾讯 proxy.finance.qq.com），区间 20261208..20261216，
缺口 6 日（12-09/10/11/14/15/16）。串行、间隔 1.2s、不并发。

5675 守卫真抓落地：manifest 逐只 append+fsync+hash 链、检查点原子落盘
（manifest.jsonl/results.jsonl/checkpoint_latest.json 落本任务目录）、
令牌桶 1次/5s 容量1（5675 mock 集成值，串行下预期不绑定）、kill-switch 文件检查、
403/429 全局熔断立停不重试、超时/空/解析错隔离不即时重试、连续>=3 同类停批、
续跑跳过 manifest 已 ok 只（复跑不重抓已完成只）。
只读真抓小批：不全量、不回填面板、不解冻 HOLD、不下单、不推仓库。
formal_pass=0。
"""
import hashlib
import json
import os
import statistics
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import akshare as ak
import pandas as pd
from akshare.utils import http as ak_http

START, END = "20261208", "20261216"
GAP = ["2026-12-09", "2026-12-10", "2026-12-11",
       "2026-12-14", "2026-12-15", "2026-12-16"]
PRIOR = {"sh600000", "sh600519", "sz000001", "sz002594", "sh601318",   # 5660
         "sh600107", "sh603557", "sz002694", "sz001279", "sh600182",   # 5665
         "sz002571", "sh601002", "sh603222", "sh603992", "sh600470",   # 5680
         "sh603318", "sh603171", "sz002074", "sh603129", "sh601888"}   # 5680
PRIOR5680 = {"mean_s": 23.01, "min_s": 22.21, "max_s": 24.57,
             "kline_mean_s": 21.51, "start_year_mean_s": 1.48, "total_s": 245.37}
MAIN = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
SLEEP_S = 1.2
TOKEN_RATE, TOKEN_CAP = 0.2, 1     # 5675 集成桶示例值（真实限流阈值未核实）
CONSEC_STOP = 3
HERE = Path(__file__).resolve().parent
MANIFEST, RESULTS = HERE / "manifest.jsonl", HERE / "results.jsonl"
CKPT, KILL = HERE / "checkpoint_latest.json", HERE / "KILL_SWITCH"

HTTP_LOG = []
_orig_get = ak_http.get
CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond)))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")
    return bool(cond)


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class Circuit(Exception):
    pass


def guarded_get(url, params=None, **kwargs):
    t0 = time.perf_counter()
    r = _orig_get(url, params=params, **kwargs)
    dt = time.perf_counter() - t0
    host = urlsplit(url).hostname or "?"
    HTTP_LOG.append((host, r.status_code, dt, len(r.content)))
    print(f"  http#{len(HTTP_LOG)} host={host} status={r.status_code} "
          f"elapsed_s={dt:.2f} bytes={len(r.content)}")
    if r.status_code in (403, 429):
        raise Circuit(f"HTTP {r.status_code} from {host}")
    return r


class TokenBucket:
    def __init__(self, rate, cap):
        self.rate, self.cap = rate, cap
        self.tokens, self.last = float(cap), time.monotonic()
        self.grants, self.wait_total = [], 0.0

    def acquire(self):
        now = time.monotonic()
        self.tokens = min(self.cap, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens < 1.0:
            wait = (1.0 - self.tokens) / self.rate
            time.sleep(wait)
            self.wait_total += wait
            self.tokens, self.last = 0.0, time.monotonic()
        else:
            self.tokens -= 1.0
        self.grants.append(time.monotonic())


def read_jsonl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if p.exists() else []


def verify_chain(rows):
    prev = "GENESIS"
    for i, r in enumerate(rows, 1):
        if r.get("seq") != i or r.get("prev_hash") != prev:
            return False
        if sha(prev + canon({k: v for k, v in r.items() if k != "row_hash"})) != r.get("row_hash"):
            return False
        prev = r["row_hash"]
    return True


def append(p, obj):
    with open(p, "a", encoding="utf-8") as f:
        f.write(canon(obj) + "\n")
        f.flush()
        os.fsync(f.fileno())


def write_ckpt(status):
    rows, res = read_jsonl(MANIFEST), read_jsonl(RESULTS)
    ck = {"batch": 0, "status": status, "manifest_rows": len(rows),
          "ok_unique": len({r["symbol"] for r in rows if r["status"] == "ok"}),
          "result_rows": len(res),
          "manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
          if MANIFEST.exists() else sha(""),
          "chain_head": rows[-1]["row_hash"] if rows else "GENESIS"}
    tmp = CKPT.with_suffix(".tmp")
    tmp.write_text(canon(ck) + "\n", encoding="utf-8")
    os.replace(tmp, CKPT)
    print(f"CHECKPOINT status={status} manifest_rows={ck['manifest_rows']} "
          f"ok_unique={ck['ok_unique']} result_rows={ck['result_rows']} "
          f"chain_head={ck['chain_head'][:12]}")
    return ck


def select_samples():
    parts = []
    for ch in pd.read_csv(MAIN, chunksize=300000, dtype={"code": str}):
        m = ch[ch["date"] == "2026-12-08"]
        if len(m):
            parts.append(m[["symbol", "code", "amount", "turnover", "isST"]])
    uni = pd.concat(parts, ignore_index=True)
    print(f"local universe_2026-12-08={len(uni)} amount_nonnull={int(uni['amount'].notna().sum())}")
    pool = uni[uni["amount"].notna() & ~uni["symbol"].isin(PRIOR)] \
        .sort_values(["amount", "symbol"]).reset_index(drop=True)
    print(f"pool_excl_prior20={len(pool)} prior_excluded={sorted(PRIOR & set(uni['symbol']))}")
    idx = [int((i + 0.75) * len(pool) / 10) for i in range(10)]  # 7.5%..97.5%, diff from 5680 midpoints
    sel = pool.iloc[idx]
    samples = []
    for (pos, r) in zip(idx, sel.itertuples()):
        print(f"select quantile={(pos/len(pool)):.4f} decile34_pos={pos}/{len(pool)} symbol={r.symbol} "
              f"amount_1208={r.amount:.2f} turnover_1208={r.turnover} isST_1208={r.isST}")
        samples.append(r.symbol)
    return samples


def main():
    t_all = time.perf_counter()
    print(f"akshare {ak.__version__} source=akshare.stock_zh_a_hist_tx range={START}..{END} gap={GAP}")
    print(f"guard token_rate={TOKEN_RATE}/s cap={TOKEN_CAP} sleep_s={SLEEP_S} serial batch=10(one batch)")
    samples = select_samples()
    check("samples_10_new_not_prior", len(samples) == 10 and not (set(samples) & PRIOR)
          and len(set(samples)) == 10, f"samples={samples}")

    rows0 = read_jsonl(MANIFEST)
    if rows0 and not verify_chain(rows0):
        print("STOP manifest hash chain broken, refuse fetch")
        raise SystemExit(1)
    ok_set = {r["symbol"] for r in rows0 if r["status"] == "ok"}
    print(f"resume manifest_rows={len(rows0)} already_ok={sorted(ok_set & set(samples))}")
    seq, prev = len(rows0), (rows0[-1]["row_hash"] if rows0 else "GENESIS")

    bucket = TokenBucket(TOKEN_RATE, TOKEN_CAP)
    ak_http.get = guarded_get
    outcomes, elapsed_ok, status = Counter(), [], "COMPLETE"
    consec_type, consec_n, attempted = None, 0, []
    try:
        for i, sym in enumerate(samples):
            if sym in ok_set:
                print(f"SKIP [{i+1}/10] {sym} already_ok_in_manifest")
                continue
            if KILL.exists():
                status = "KILL_SWITCH"
                print(f"KILL_SWITCH present, stop before {sym}")
                break
            if attempted:
                time.sleep(SLEEP_S)
            bucket.acquire()
            attempted.append(sym)
            print(f"\n=== [{i+1}/10] {sym} ===")
            http_before, t0 = len(HTTP_LOG), time.perf_counter()
            outcome, res = "ok", None
            try:
                df = ak.stock_zh_a_hist_tx(symbol=sym, start_date=START,
                                           end_date=END, adjust="")
            except Circuit as e:
                outcome, df = f"http_{str(e).split()[1]}", None
                print(f"CIRCUIT {e} action=stop_no_retry")
            except Exception as e:  # noqa: BLE001
                msg = f"{type(e).__name__}: {e}"
                outcome = "timeout" if "time" in msg.lower() or "Timeout" in msg else "error"
                df = None
                print(f"ERROR outcome={outcome} {msg}")
            dt = time.perf_counter() - t0
            http_n = len(HTTP_LOG) - http_before
            http_codes = [h[1] for h in HTTP_LOG[http_before:]]
            if outcome == "ok":
                if df is None or df.empty:
                    outcome = "empty"
                else:
                    df = df.copy()
                    df["date"] = df["date"].astype(str)
                    print(df.to_string(index=False))
                    g = df[df["date"].isin(GAP)]
                    res = {"symbol": sym, "rows": len(df),
                           "gap_rows": len(g),
                           "gap_amount_nonnull": int(g["amount"].notna().sum()),
                           "gap_amount_positive": int((g["amount"] > 0).sum()),
                           "gap_turnover_nonnull": int(g["turnover"].notna().sum()),
                           "gap_turnover_positive": int((g["turnover"] > 0).sum()),
                           "gap_dates": sorted(g["date"].tolist())}
                    res["content_hash"] = sha(canon(res))
                    print(f"gap amount nonnull={res['gap_amount_nonnull']}/{len(g)} "
                          f"positive={res['gap_amount_positive']} turnover "
                          f"nonnull={res['gap_turnover_nonnull']}/{len(g)} "
                          f"positive={res['gap_turnover_positive']}")
            outcomes[outcome] += 1
            print(f"outcome={outcome} elapsed_s={dt:.2f} http_n={http_n} http_codes={http_codes}")
            seq += 1
            mrow = {"seq": seq, "batch": 0, "symbol": sym, "status": outcome,
                    "http_codes": http_codes, "elapsed_s": round(dt, 2),
                    "rows": res["rows"] if res else 0,
                    "gap_amount_nonnull": res["gap_amount_nonnull"] if res else 0,
                    "gap_turnover_nonnull": res["gap_turnover_nonnull"] if res else 0,
                    "content_hash": res["content_hash"] if res else "",
                    "prev_hash": prev}
            mrow["row_hash"] = sha(prev + canon(mrow))
            prev = mrow["row_hash"]
            append(MANIFEST, mrow)
            if outcome == "ok":
                append(RESULTS, res)
                ok_set.add(sym)
                elapsed_ok.append(dt)
                consec_type, consec_n = None, 0
            write_ckpt("in_progress")
            if outcome in ("http_403", "http_429"):
                status = f"CIRCUIT_{outcome[-3:]}"
                break
            if outcome in ("timeout", "empty", "error"):
                consec_n = consec_n + 1 if consec_type == outcome else 1
                consec_type = outcome
                print(f"ISOLATE {sym} {outcome} consec_same={consec_n} no_immediate_retry")
                if consec_n >= CONSEC_STOP:
                    status = f"STOP_CONSEC_{outcome.upper()}"
                    break
    finally:
        ak_http.get = _orig_get

    if status == "COMPLETE" and len(ok_set & set(samples)) < 10:
        status = "COMPLETE_WITH_ISOLATED"
    ck = write_ckpt(status)
    rows, res = read_jsonl(MANIFEST), read_jsonl(RESULTS)
    mok = [r for r in rows if r["status"] == "ok"]
    gap_amt = sum(r["gap_amount_nonnull"] for r in res)
    gap_turn = sum(r["gap_turnover_nonnull"] for r in res)
    gap_rows = sum(r["gap_rows"] for r in res)
    print(f"\nFUNNEL attempted={len(attempted)}/10 outcomes={dict(sorted(outcomes.items()))} "
          f"ok_cumulative={len(ok_set & set(samples))}/10 status={status}")
    print(f"gap_hit amount_nonnull={gap_amt}/{gap_rows} turnover_nonnull={gap_turn}/{gap_rows}")
    if elapsed_ok:
        print(f"timing_ok_s n={len(elapsed_ok)} min={min(elapsed_ok):.2f} "
              f"max={max(elapsed_ok):.2f} mean={statistics.mean(elapsed_ok):.2f} "
              f"sum={sum(elapsed_ok):.2f}")
    if elapsed_ok:
        m = statistics.mean(elapsed_ok)
        print(f"stability_vs_5680 mean_s={m:.2f} prior_mean_s={PRIOR5680['mean_s']} "
              f"diff_s={m-PRIOR5680['mean_s']:+.2f} diff_pct={(m/PRIOR5680['mean_s']-1)*100:+.2f}% "
              f"min_s={min(elapsed_ok):.2f} max_s={max(elapsed_ok):.2f} "
              f"range_s={max(elapsed_ok)-min(elapsed_ok):.2f} prior_range_s={PRIOR5680['max_s']-PRIOR5680['min_s']:.2f} "
              f"stdev_s={statistics.pstdev(elapsed_ok):.2f} cv={statistics.pstdev(elapsed_ok)/m:.4f}")
    by_host = {}
    for host, code, dt, nb in HTTP_LOG:
        by_host.setdefault(host, []).append((code, dt, nb))
    for host, items in sorted(by_host.items()):
        print(f"http host={host} n={len(items)} statuses={sorted(set(x[0] for x in items))} "
              f"elapsed_mean={statistics.mean([x[1] for x in items]):.2f}")
    print(f"http_total n={len(HTTP_LOG)} status_403={sum(1 for h in HTTP_LOG if h[1]==403)} "
          f"status_429={sum(1 for h in HTTP_LOG if h[1]==429)} "
          f"status_non200={sum(1 for h in HTTP_LOG if h[1]!=200)}")
    print(f"token_bucket grants={len(bucket.grants)} wait_total_s={bucket.wait_total:.2f}")
    check("manifest_chain_valid", verify_chain(rows))
    check("manifest_ok_eq_results", len(mok) == len(res)
          and {r["symbol"] for r in mok} == {r["symbol"] for r in res})
    check("checkpoint_consistent", ck["manifest_rows"] == len(rows)
          and ck["result_rows"] == len(res)
          and ck["manifest_sha256"] == hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
          and ck["chain_head"] == (rows[-1]["row_hash"] if rows else "GENESIS"))
    check("result_hash_match_manifest",
          all({r["symbol"]: r["content_hash"] for r in res}[r["symbol"]] == r["content_hash"]
              for r in mok))
    passed = sum(1 for _, ok in CHECKS if ok)
    print(f"checks={passed}/{len(CHECKS)} total_elapsed_s={time.perf_counter()-t_all:.2f}")
    print("done: real small-batch guard probe only, no full-run/backfill/unfreeze/order; formal_pass=0")


if __name__ == "__main__":
    main()
