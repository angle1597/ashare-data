#!/usr/bin/env python3
"""1343 2015回填小闭环:五门核查清单+可复跑脚本。
默认 dry-run(不联网):核对本地meta中5只样本+打印计划与五门判定标准。
--live:baostock小样本验证,1次query_stock_basic+5只日线(2015-01-01..2018-08-31,
同fetch_bs.py口径:FIELDS/adjustflag=3不复权/主板前缀),请求间隔>=1s,
error_code!=0或403/429即停不重试。不写仓库、不全量爬取。
样本(均出自本地18w-work/data/meta.csv):
 sh.600000浦发银行/sz.000001平安银行=长寿主板对照;sh.601021春秋航空=2015新股(ipo2015-01-21);
 sh.600432退市吉恩(out2018-07-13)/sz.000511烯碳退(out2018-07-18)=退市股,兼测历史isST。
"""
import argparse, csv, os, sys, time
from collections import Counter, defaultdict

H = os.path.expanduser("~")
FIELDS = "date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg"
MAIN = ("sh.60", "sz.000", "sz.001", "sz.002", "sz.003")
START = os.environ.get("PILOT_START", "2015-01-01")
END = os.environ.get("PILOT_END", "2018-08-31")
SAMPLE = os.environ.get("PILOT_CODES", "sh.600000,sz.000001,sh.601021,sh.600432,sz.000511").split(",")
META = f"{H}/workspace/18w-work/data/meta.csv"
DAILY_BS = os.environ.get("DAILY_BS", f"{H}/workspace/18w-work/data/daily_bs.parquet")

GATES = [
    "门1 行数对账:2015年union交易日数;每只2015行数/缺日数(缺日须能由停牌/未上市/已退市解释)",
    "门2 isST真实性:样本isST_true>0且逐月/逐年变动(全0或全1=占位嫌疑,判未过/未核实)",
    "门3 退市覆盖:query_stock_basic中outDate落在2015-2017的主板股数>0;退市样本末行日期<=outDate且接近",
    "门4 2018重叠一致:2018-01样本行与本地daily_bs.parquet逐值比对(close/preclose/isST/tradestatus)",
    "门5 停牌占比:tradestatus=0占比在0..30%量级(全0或异常高=字段不可信)",
]

def dry():
    print("== DRY-RUN (no network) ==")
    print(f"plan: 1x query_stock_basic + {len(SAMPLE)}x query_history_k_data_plus {START}..{END}")
    print(f"fields={FIELDS} adjustflag=3 frequency=d interval>=1s stop-on-error/403/429 no-retry")
    rows = {r["code"]: r for r in csv.DictReader(open(META, encoding="utf-8"))}
    print(f"local meta rows={len(rows)}")
    for c in SAMPLE:
        print(" sample", c, rows.get(c, "NOT IN LOCAL META"))
    try:
        import baostock  # noqa
        print("baostock import: OK")
    except Exception as e:
        print(f"baostock import: FAIL {e} (live需先装: pip install --target /tmp/bs_pkg baostock, 再 PYTHONPATH=/tmp/bs_pkg)")
    print("daily_bs exists:", os.path.exists(DAILY_BS), DAILY_BS)
    print("\n".join(GATES))
    print("live命令: PYTHONPATH=/tmp/bs_pkg python3 -u run.py --live > output.txt 2>&1")

def q(rs):
    out = []
    while rs.error_code == "0" and rs.next():
        out.append(rs.get_row_data())
    return out, rs.error_code, rs.error_msg

def check_err(ec, em, what):
    if ec != "0" or "403" in str(em) or "429" in str(em):
        print(f"STOP {what}: error_code={ec} error_msg={em} (按纪律停,不重试不绕限)")
        sys.exit(2)

def live():
    import baostock as bs
    print("== LIVE pilot: 5 stocks, rate-limited, stop on error ==")
    lg = bs.login()
    print(f"login error_code={lg.error_code} error_msg={lg.error_msg}")
    check_err(lg.error_code, lg.error_msg, "login")
    try:
        time.sleep(1)
        rows, ec, em = q(bs.query_stock_basic())
        check_err(ec, em, "query_stock_basic")
        basic = [dict(zip(["code", "name", "ipoDate", "outDate", "type", "status"], r)) for r in rows]
        main = [r for r in basic if r["type"] == "1" and r["code"].startswith(MAIN)]
        outs = sorted(r["outDate"] for r in main if r["outDate"])
        out1517 = [r for r in main if "2015-01-01" <= r["outDate"] <= "2017-12-31"]
        listed15 = [r for r in main if r["ipoDate"] <= "2015-12-31" and (not r["outDate"] or r["outDate"] >= "2015-01-01")]
        print(f"[gate3] basic_rows={len(basic)} main_rows={len(main)} outDate_nonblank={len(outs)} "
              f"outDate_min={outs[0] if outs else '-'} outDate_max={outs[-1] if outs else '-'}")
        print(f"[gate3] main_outDate_2015_2017={len(out1517)} examples={[(r['code'],r['name'],r['outDate']) for r in out1517[:5]]}")
        print(f"[gate3] main_listed_in_2015_by_basic={len(listed15)} (本地meta推2313,差值即早期退市补回量级)")
        by_code = {r["code"]: r for r in basic}
        for c in SAMPLE:
            print(" sample_basic", c, by_code.get(c, "NOT IN BASIC"))

        data = {}
        for c in SAMPLE:
            time.sleep(1)
            rows, ec, em = q(bs.query_history_k_data_plus(
                c, FIELDS, start_date=START, end_date=END, frequency="d", adjustflag="3"))
            check_err(ec, em, f"k_data {c}")
            recs = [dict(zip(FIELDS.split(","), r)) for r in rows]
            data[c] = recs
            yrs = Counter(r["date"][:4] for r in recs)
            st_yrs = Counter(r["date"][:4] for r in recs if r["isST"] == "1")
            susp = sum(1 for r in recs if r["tradestatus"] == "0")
            blank = {f: sum(1 for r in recs if r[f] == "") for f in FIELDS.split(",")}
            print(f"{c} rows={len(recs)} range={recs[0]['date'] if recs else '-'}..{recs[-1]['date'] if recs else '-'} "
                  f"rows_by_year={dict(sorted(yrs.items()))} isST_true_by_year={dict(sorted(st_yrs.items()))} "
                  f"tradestatus0={susp} ({susp/len(recs)*100:.2f}% )" if recs else f"{c} rows=0")
            print(f"  blank_fields={ {k:v for k,v in blank.items() if v} } first={recs[0] if recs else None}")

        days15 = sorted({r["date"] for recs in data.values() for r in recs if r["date"].startswith("2015")})
        print(f"[gate1] union_trading_days_2015={len(days15)} {days15[0] if days15 else '-'}..{days15[-1] if days15 else '-'}")
        for c, recs in data.items():
            d15 = {r["date"] for r in recs if r["date"].startswith("2015")}
            print(f"[gate1] {c} rows2015={len(d15)} missing_vs_union={len(set(days15)-d15)}")
        st_month = Counter(r["date"][:7] for recs in data.values() for r in recs if r["isST"] == "1")
        print(f"[gate2] isST_true_total={sum(st_month.values())} months_with_ST={len(st_month)} by_month={dict(sorted(st_month.items()))}")
        for c in ("sh.600432", "sz.000511"):
            recs = data[c]
            print(f"[gate3] {c} outDate={by_code.get(c,{}).get('outDate')} last_row={recs[-1]['date'] if recs else '-'}")
        tot = sum(len(v) for v in data.values())
        susp = sum(1 for recs in data.values() for r in recs if r["tradestatus"] == "0")
        print(f"[gate5] total_rows={tot} tradestatus0={susp} share={susp/tot*100:.2f}%")

        # gate4: 2018-01 overlap vs local daily_bs
        try:
            sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
            import pyarrow.parquet as pq
            t = pq.read_table(DAILY_BS, filters=[("date", ">=", "2018-01-01"), ("date", "<=", "2018-01-31")]).to_pylist()
            local = {(str(r["date"])[:10], r["code"]): r for r in t}
            n = match = 0; mism = []
            for c, recs in data.items():
                for r in recs:
                    if not r["date"].startswith("2018-01"):
                        continue
                    lr = local.get((r["date"], c))
                    if lr is None:
                        mism.append((r["date"], c, "missing_local")); continue
                    n += 1
                    ok = (abs(float(r["close"]) - float(lr["close"])) < 1e-9
                          and abs(float(r["preclose"]) - float(lr["preclose"])) < 1e-9
                          and int(r["isST"]) == int(lr["isST"])
                          and int(r["tradestatus"]) == int(lr["tradestatus"]))
                    match += ok
                    if not ok and len(mism) < 5:
                        mism.append((r["date"], c, r["close"], lr["close"], r["isST"], lr["isST"]))
            print(f"[gate4] overlap_2018_01 compared={n} exact_match={match} mismatch_examples={mism}")
        except Exception as e:
            print(f"[gate4] ERR {e} (未核实)")
    finally:
        bs.logout()
        print("logout done")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    live() if a.live else dry()
