"""行业/概念/地域板块每日资金流与成交额排行 + 每个板块当日成分股快照（东方财富 push2 行情接口，收盘后跑）。
Release `board`：board_YYYY.parquet（板块一行）、boardmem_YYYYMM.parquet（板块-成分股一行，含成分股当日涨跌幅/成交额/主力净额，
用于还原“当时”的成分，修正幸存者偏差；只能从开始抓的那天起累积）。"""
import os, time
import pandas as pd
from common import *
from emdc import push2

TAG = "board"
URL = "https://push2.eastmoney.com/api/qt/clist/get"
F = "f12,f14,f2,f3,f5,f6,f8,f20,f104,f105,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87,f128,f140"
NAMES = dict(f12="code", f14="name", f2="price", f3="pct_chg", f5="volume", f6="amount", f8="turnover", f20="mktcap",
             f104="n_up", f105="n_down", f62="main_net", f184="main_net_pct", f66="xl_net", f69="xl_net_pct", f72="l_net",
             f75="l_net_pct", f78="m_net", f81="m_net_pct", f84="s_net", f87="s_net_pct", f128="leader_name", f140="leader_code")


def clist(fs, fields=F, pz=100):
    rows, pn = [], 1
    while True:
        j = push2(URL, dict(pn=pn, pz=pz, po=1, np=1, fltt=2, invt=2, fid="f6", fs=fs, fields=fields))
        d = (j.get("data") or {}); diff = d.get("diff") or []
        if isinstance(diff, dict): diff = list(diff.values())
        rows += diff
        if not diff or len(rows) >= (d.get("total") or 0): break
        pn += 1; time.sleep(0.1)
    return pd.DataFrame(rows).rename(columns=NAMES)


if __name__ == "__main__":
    d = target_date(); exit_if_not_trading(d)
    parts = []
    for kind, fs in (("industry", "m:90+t:2"), ("concept", "m:90+t:3"), ("region", "m:90+t:1")):
        b = clist(fs); b.insert(0, "kind", kind); parts.append(b); print(kind, len(b), flush=True)
    B = pd.concat(parts, ignore_index=True); B.insert(0, "date", d.isoformat())
    B["rank_amount"] = B.groupby("kind").amount.rank(ascending=False, method="min")
    B["rank_main_net"] = B.groupby("kind").main_net.rank(ascending=False, method="min")
    mem = []
    for i, (bk, kind) in enumerate(zip(B.code, B.kind)):
        time.sleep(0.15)  # 成员循环节流：数百板块逐个请求，避免触发源侧限流
        try:
            m = clist(f"b:{bk}", "f12,f14,f3,f6,f62")
        except Exception as e:
            print("member fail", bk, e, flush=True); continue
        if m.empty: continue
        m = m[m.code.map(is_main)]
        m = m.assign(board=bk, kind=kind); mem.append(m)
        if i % 100 == 0: print("members", i, len(B), flush=True)
    M = pd.concat(mem, ignore_index=True); M.insert(0, "date", d.isoformat())
    out = [upsert(TAG, f"board_{d.year}.parquet", B, ["date", "kind", "code"]),
           upsert(TAG, f"boardmem_{d:%Y%m}.parquet", M, ["date", "board", "code"])]
    publish(TAG, out, "板块资金流/成交额排行 + 成分股每日快照")
