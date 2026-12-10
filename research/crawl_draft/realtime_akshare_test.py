# realtime_akshare_test.py — AKShare + 同花顺 HTTP 双源小闭环（只读，不下单）
# 跑法：在 research/crawl_draft 下 `python realtime_akshare_test.py`
# 口径（写死，不事后改）：
#   - 串行调用，每次调用后 sleep >= 1.2s；每接口只试一次，不重试风暴
#   - 403/429 出现即记 FAIL 并跳过该步，不绕过、不换代理
#   - 验收 3 条：spot 行数约 5000+；12-10 跌停池非 ST 约 1 只（博菲电气）；
#     002197 日线 12-08 收盘价与 cache_full5 的 11.36 元对上（容差 0.10 元，前复权）
#   - 产物：research/data/spot_YYYYMMDD.parquet、
#     zt_pool_YYYYMMDD.parquet、zt_pool_dtgc_YYYYMMDD.parquet、
#     hist_002197_20261208_20261210.parquet；结果写 realtime-test-results.txt
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import akshare as ak

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "research" / "data"
RESULTS = ROOT / "realtime-test-results.txt"
DATA.mkdir(parents=True, exist_ok=True)

BEIJING = timezone(timedelta(hours=8))
TODAY = datetime.now(BEIJING).strftime("%Y%m%d")
DATES = ("20261209", "20261210")
EXPECTED_CLOSE_1208 = 11.36  # 证通电子 002197，cache_full5 前复权收盘，见 daily-pick-2026-12-11-forced.md

results = {}


def rec(key, ok, detail=""):
    results[key] = ("PASS" if ok else "FAIL") + (f" | {detail}" if detail else "")
    print(f"[{results[key].split(' |')[0]}] {key}: {detail}", flush=True)


def sleep():
    time.sleep(1.2)


def main():
    rec("akshare_version", True, f"akshare {ak.__version__}")

    # 1) 全市场实时截面（东财源）
    try:
        spot = ak.stock_zh_a_spot_em()
        sleep()
        n = len(spot)
        has_chg = "涨跌幅" in spot.columns
        spot.to_parquet(DATA / f"spot_{TODAY}.parquet", index=False)
        rec("spot", n >= 5000 and has_chg, f"rows={n} has_涨跌幅={has_chg}")
    except Exception as e:  # noqa: BLE001 - 只记录，不重试
        rec("spot", False, f"exception {type(e).__name__}: {e}")

    # 2) 涨停池 / 跌停池（2026-12-09、2026-12-10）
    for d in DATES:
        try:
            zt = ak.stock_zt_pool_em(date=d)
            sleep()
            zt.to_parquet(DATA / f"zt_pool_{d}.parquet", index=False)
            rec(f"zt_pool_{d}", len(zt) > 0, f"rows={len(zt)}")
        except Exception as e:  # noqa: BLE001
            rec(f"zt_pool_{d}", False, f"exception {type(e).__name__}: {e}")
        try:
            dt = ak.stock_zt_pool_dtgc_em(date=d)
            sleep()
            dt.to_parquet(DATA / f"zt_pool_dtgc_{d}.parquet", index=False)
            non_st = 0
            if "名称" in dt.columns:
                non_st = int((~dt["名称"].astype(str).str.contains("ST")).sum())
            rec(f"dtgc_pool_{d}", len(dt) > 0, f"rows={len(dt)} nonST={non_st}")
            if d == "20261210":
                rec("dtgc_nonst_1210", non_st == 1,
                    f"nonST={non_st} (expect 1, 博菲电气)")
        except Exception as e:  # noqa: BLE001
            rec(f"dtgc_pool_{d}", False, f"exception {type(e).__name__}: {e}")
            if d == "20261210":
                rec("dtgc_nonst_1210", False, "no dtgc data")

    # 3) 002197 日线复核（前复权，与 cache_full5 对 2026-12-08 收盘）
    try:
        hist = ak.stock_zh_a_hist(symbol="002197", period="daily",
                                  start_date="20261208", end_date="20261210",
                                  adjust="qfq")
        sleep()
        hist.to_parquet(DATA / "hist_002197_20261208_20261210.parquet", index=False)
        closes = {}
        if "日期" in hist.columns and "收盘" in hist.columns:
            for _, r in hist.iterrows():
                closes[str(r["日期"])[:10]] = float(r["收盘"])
        c1208 = closes.get("2026-12-08")
        ok = c1208 is not None and abs(c1208 - EXPECTED_CLOSE_1208) <= 0.10
        rec("hist_002197", ok, f"closes={closes} expect_1208={EXPECTED_CLOSE_1208}")
    except Exception as e:  # noqa: BLE001
        rec("hist_002197", False, f"exception {type(e).__name__}: {e}")

    # 4) 002197 1 分钟线（AKShare，近 5 交易日窗口内）
    try:
        m1 = ak.stock_zh_a_hist_min_em(symbol="002197", period="1", adjust="qfq")
        sleep()
        rec("min1_akshare", len(m1) > 0, f"rows={len(m1)}")
    except Exception as e:  # noqa: BLE001
        rec("min1_akshare", False, f"exception {type(e).__name__}: {e}")

    # 5) 同花顺 HTTP 备线探针（单次、无重试；两接口都非 200 即记 FAIL）
    try:
        import requests
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Referer": "https://www.10jqka.com.cn/",
        }
        probe = []
        for label, url in (
            ("realtime", "https://d.10jqka.com.cn/v6/realtime/hs_002197.js"),
            ("min1", "https://d.10jqka.com.cn/v4/line/hs_002197/01/20261210.js"),
        ):
            try:
                r = requests.get(url, headers=headers, timeout=15)
                probe.append(f"{label}={r.status_code}")
                time.sleep(1.2)
            except Exception as e:  # noqa: BLE001
                probe.append(f"{label}=ERR:{type(e).__name__}")
        ok = any(p.endswith("=200") for p in probe)
        rec("ths_http", ok, " ".join(probe))
    except Exception as e:  # noqa: BLE001
        rec("ths_http", False, f"exception {type(e).__name__}: {e}")

    # 验收汇总：3 条都过才算通
    spot_ok = results.get("spot", "").startswith("PASS")
    dtgc_ok = results.get("dtgc_nonst_1210", "").startswith("PASS")
    hist_ok = results.get("hist_002197", "").startswith("PASS")
    overall = spot_ok and dtgc_ok and hist_ok
    rec("acceptance_overall", overall,
        f"spot={spot_ok} dtgc_nonst_1210={dtgc_ok} hist_002197={hist_ok}")

    lines = [f"# realtime-akshare-test {TODAY}",
             f"akshare={ak.__version__}"] + [
        f"{k}={v}" for k, v in results.items()
    ]
    RESULTS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines), flush=True)
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
