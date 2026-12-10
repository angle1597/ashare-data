"""个股资金流（超大单/大单/中单/小单净额）。
日常（收盘后）：东财 push2 clist 全市场当日资金流 → fflow_em_YYYY.parquet；push2 不通时逐只用 push2his fflow 日线(lmt=5)。
回填：MODE=em_hist 逐只取东财 fflow 日线全部（约近 120 个交易日，四档齐全）；MODE=sina_hist 逐只取新浪资金流趋势（2010 起，
只有 净流入 netamount 与 主力净流入 r0_net 等，不分四档）→ fflow_sina_YYYY.parquet。SHARD=i/n 分片。Release `fflow`。"""
import os, time, requests, threading, queue
import pandas as pd
from common import *
from emdc import push2

TAG = "fflow"
CL = "https://push2.eastmoney.com/api/qt/clist/get"
FS = "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23"
F = "f12,f14,f2,f3,f6,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87"
NM = dict(f12="code", f14="name", f2="close", f3="pct_chg", f6="amount", f62="main_net", f184="main_net_pct", f66="xl_net",
          f69="xl_net_pct", f72="l_net", f75="l_net_pct", f78="m_net", f81="m_net_pct", f84="s_net", f87="s_net_pct")
KL = ["date", "main_net", "s_net", "m_net", "l_net", "xl_net", "main_net_pct", "s_net_pct", "m_net_pct", "l_net_pct", "xl_net_pct",
      "close", "pct_chg", "_a", "_b"]


def codes_main():
    meta = fetch_asset("data-latest", "meta.csv")
    if meta is None:
        raise RuntimeError("meta.csv 未找到：fflow 需要 data-latest Release 的 meta.csv（本地请把 meta.csv 放在 data/ 下，或在 GitHub Actions 环境运行）；未拿到代码表前无法继续")
    m = pd.read_csv(meta, dtype=str)
    if os.environ.get("MODE", "").startswith("sina"): m = m  # 新浪含退市股历史
    else: m = m[m.status == "1"]
    c = sorted(x.split(".")[1] for x in m.code)
    sh = os.environ.get("SHARD")
    if sh: i, n = map(int, sh.split("/")); c = c[i::n]
    if os.environ.get("LIMIT"): c = c[:int(os.environ["LIMIT"])]
    return c


def em_kline(code, lmt=0):
    j = push2("https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get",
              dict(lmt=lmt, klt=101, secid=("1." if code.startswith("6") else "0.") + code, fields1="f1,f2,f3,f7",
                   fields2="f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65"), n=3)
    ks = ((j.get("data") or {}).get("klines")) or []
    df = pd.DataFrame([k.split(",") for k in ks]).iloc[:, :len(KL)]
    if df.empty: return df
    df.columns = KL[:df.shape[1]]; df = df.drop(columns=[c for c in ("_a", "_b") if c in df])
    for c in df.columns[1:]: df[c] = pd.to_numeric(df[c], errors="coerce")
    df.insert(1, "code", code); return df


def sina_hist(code):
    sym = ("sh" if code.startswith("6") else "sz") + code
    r = retry(lambda: requests.get("https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/MoneyFlow.ssl_qsfx_zjlrqs",
                                   params=dict(page=1, num=10000, sort="opendate", asc=0, daima=sym),
                                   headers={"User-Agent": "Mozilla/5.0"}, timeout=60).json(), n=3, wait=5)
    df = pd.DataFrame(r or [])
    if df.empty: return df
    df = df.rename(columns={"opendate": "date"}); df.insert(1, "code", code)
    for c in df.columns[2:]: df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def many(fn, codes, nt=6):
    q = queue.Queue(); [q.put(c) for c in codes]; out, fails, lock = [], [], threading.Lock(); t0 = time.time()
    def w():
        while True:
            try: c = q.get_nowait()
            except queue.Empty: return
            try:
                df = fn(c)
                with lock:
                    if df is not None and not df.empty: out.append(df)
                    if (len(out) + len(fails)) % 200 == 0: print(len(out) + len(fails), "/", len(codes), f"{time.time()-t0:.0f}s", flush=True)
            except Exception as e:
                with lock: fails.append(c)
            time.sleep(0.05)
    ts = [threading.Thread(target=w) for _ in range(nt)]; [t.start() for t in ts]; [t.join() for t in ts]
    print("ok", len(out), "fail", len(fails), fails[:10], flush=True)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


if __name__ == "__main__":
    mode = os.environ.get("MODE", "daily")
    out = []
    if mode == "daily":
        d = target_date(); exit_if_not_trading(d)
        try:
            rows, pn = [], 1
            while True:
                j = push2(CL, dict(pn=pn, pz=100, po=1, np=1, fltt=2, invt=2, fid="f62", fs=FS, fields=F))
                dd = j.get("data") or {}; diff = dd.get("diff") or []
                if isinstance(diff, dict): diff = list(diff.values())
                rows += diff
                if not diff or len(rows) >= (dd.get("total") or 0): break
                pn += 1; time.sleep(0.1)
            df = pd.DataFrame(rows).rename(columns=NM); df = df[df.code.map(is_main)].copy(); df.insert(0, "date", d.isoformat())
            df["src"] = "em_clist"
        except Exception as e:
            print("clist failed, per-stock kline:", e, flush=True)
            df = many(lambda c: em_kline(c, 5), codes_main()); df["src"] = "em_kline"
        print("rows", len(df), flush=True)
        if df.empty: raise SystemExit("no fflow")
        out = [upsert(TAG, f"fflow_em_{y}.parquet", g, ["date", "code"]) for y, g in df.groupby(df.date.str[:4])]
    elif mode == "em_hist":
        df = many(em_kline, codes_main()); df["src"] = "em_kline"
        if df.empty: raise SystemExit("no fflow rows (em_hist, empty table)")
        pref = f"s{os.environ.get('SHARD','0/1').split('/')[0]}_"
        out = [upsert(TAG, f"{pref}fflow_em_hist_{y}.parquet", g, ["date", "code"]) for y, g in df.groupby(df.date.str[:4])]
    elif mode == "sina_hist":
        df = many(sina_hist, codes_main(), nt=4)
        if df.empty: raise SystemExit("no fflow rows (sina_hist, empty table)")
        pref = f"s{os.environ.get('SHARD','0/1').split('/')[0]}_"
        out = [upsert(TAG, f"{pref}fflow_sina_{y}.parquet", g, ["date", "code"]) for y, g in df.groupby(df.date.str[:4])]
    publish(TAG, out, "个股资金流（东财四档 / 新浪主力净流入历史）")
