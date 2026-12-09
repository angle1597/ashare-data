"""baostock 沪深主板全部 A 股（含已退市）日线，不复权 + preclose（可自算后复权）+ 换手率（可推流通股本）+ isST。
python fetch_bs.py --shard i --n N ; python fetch_bs.py --merge"""
import argparse, glob, os, time, datetime as dt
import pandas as pd
OUT = "out"
START = os.environ.get("START", "2018-01-01")
END = dt.date.today().isoformat()
FIELDS = "date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg"
MAIN = ("sh.60", "sz.000", "sz.001", "sz.002", "sz.003")
BUDGET = float(os.environ.get("BUDGET_MIN", "300")) * 60

def q(rs):
    out = []
    while rs.error_code == "0" and rs.next():
        out.append(rs.get_row_data())
    return out, rs.error_code, rs.error_msg

def meta(bs):
    rows, _, _ = q(bs.query_stock_basic())
    df = pd.DataFrame(rows, columns=["code", "name", "ipoDate", "outDate", "type", "status"])
    df = df[(df.type == "1") & df.code.str.startswith(MAIN)]
    return df[(df.outDate == "") | (df.outDate >= START)].sort_values("code").reset_index(drop=True)

def shard(i, n):
    import baostock as bs
    bs.login(); m = meta(bs); codes = m.code.tolist()[i::n]
    print(f"shard {i}/{n}: {len(codes)} (all {len(m)}, delisted {(m.status=='0').sum()})", flush=True)
    parts, fail, t0 = [], [], time.time()
    for j, c in enumerate(codes):
        if time.time() - t0 > BUDGET:
            fail += codes[j:]; break
        for k in range(4):
            try:
                rows, ec, em = q(bs.query_history_k_data_plus(c, FIELDS, start_date=START, end_date=END, frequency="d", adjustflag="3"))
                if ec != "0": raise RuntimeError(em)
                if rows: parts.append(pd.DataFrame(rows, columns=FIELDS.split(",")))
                break
            except Exception as e:
                print("retry", c, e, flush=True); time.sleep(3 * (k + 1))
                try: bs.logout(); bs.login()
                except Exception: pass
        else:
            fail.append(c)
        if j % 50 == 0: print(f"{j}/{len(codes)} {time.time()-t0:.0f}s", flush=True)
    df = pd.concat(parts)
    for f in ["open", "high", "low", "close", "preclose", "volume", "amount", "turn", "pctChg"]:
        df[f] = pd.to_numeric(df[f], errors="coerce")
    df["tradestatus"] = pd.to_numeric(df.tradestatus, errors="coerce").fillna(0).astype("int8")
    df["isST"] = pd.to_numeric(df.isST, errors="coerce").fillna(0).astype("int8")
    os.makedirs(OUT, exist_ok=True)
    df.to_parquet(f"{OUT}/shard_{i}.parquet"); m.to_csv(f"{OUT}/meta.csv", index=False)
    pd.Series(fail, dtype=str).to_csv(f"{OUT}/missing_{i}.csv", index=False)
    print(f"shard {i} done rows={len(df)} fail={len(fail)} {time.time()-t0:.0f}s", flush=True)

def merge():
    fs = sorted(glob.glob(f"{OUT}/**/shard_*.parquet", recursive=True))
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates(["code", "date"])
    df.to_parquet("daily_bs.parquet", compression="zstd")
    m = pd.read_csv(glob.glob(f"{OUT}/**/meta.csv", recursive=True)[0], dtype=str); m.to_csv("meta.csv", index=False)
    ms = glob.glob(f"{OUT}/**/missing_*.csv", recursive=True)
    miss = pd.concat([pd.read_csv(f, dtype=str) for f in ms]) if ms else pd.DataFrame()
    print(f"merged {len(fs)} shards, {df.code.nunique()} stocks, {len(df)} rows, missing {len(miss)}", flush=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--shard", type=int); ap.add_argument("--n", type=int, default=10); ap.add_argument("--merge", action="store_true")
    a = ap.parse_args(); merge() if a.merge else shard(a.shard, a.n)
