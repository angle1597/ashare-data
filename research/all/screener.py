#!/usr/bin/env python3
"""可买入候选筛选器（v2）。只选『买得进去』的票：排除涨停封板/一字板/ST/北交所/新股，
按量价动量 + 突破形态打分，输出前 N 只 JSON。数据：新浪行情中心 + 新浪日K。
用法: python screener.py [N=20]"""
import json, sys, time, urllib.request, statistics, datetime
from concurrent.futures import ThreadPoolExecutor

H = {"Referer": "https://finance.sina.com.cn", "User-Agent": "Mozilla/5.0"}
def get(url, tries=3):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=15).read().decode("utf-8", "ignore")
        except Exception:
            time.sleep(1 + i)
    return None

def _tx_codes():
    r = []
    r += [f"sh{c:06d}" for c in range(600000, 606000)]
    r += [f"sh{c:06d}" for c in range(688000, 689300)]
    r += [f"sz{c:06d}" for c in range(1, 4000)]
    r += [f"sz{c:06d}" for c in range(300000, 302000)]
    return r

def spot_all_tx():
    """腾讯批量行情 qt.gtimg.cn（约 20 次请求，几秒）；转成与新浪 Market_Center 相同的字段。"""
    codes = _tx_codes(); chunks = [codes[i:i + 700] for i in range(0, len(codes), 700)]
    def one(ch):
        try:
            t = urllib.request.urlopen(urllib.request.Request("https://qt.gtimg.cn/q=" + ",".join(ch), headers=H), timeout=20).read().decode("gbk", "ignore")
        except Exception:
            return []
        out = []
        for line in t.split(";"):
            if "=" not in line or '~' not in line: continue
            f = line.split("=", 1)[1].strip().strip('"').split("~")
            if len(f) < 46: continue
            try:
                sym = ("sh" if f[0] == "1" else "sz") + f[2]
                out.append({"symbol": sym, "code": f[2], "name": f[1].replace(" ", ""), "trade": f[3], "settlement": f[4], "open": f[5],
                            "changepercent": f[32], "high": f[33], "low": f[34], "amount": float(f[37]) * 1e4,
                            "turnoverratio": f[38] or 0, "nmc": float(f[44] or 0) * 1e8 / 1e4})  # 亿→万元
            except Exception: continue
        return out
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(one, chunks))
    return [r for x in res for r in x]

def spot_all():
    try:
        rows = spot_all_tx()
        if len(rows) >= 4000 and sum(1 for r in rows if float(r["trade"] or 0) > 0) > 3000:
            return rows
    except Exception:
        pass
    return spot_all_sina()

def spot_all_sina():
    rows, page = [], 1
    while page < 80:
        t = get(f"https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData?page={page}&num=100&sort=changepercent&asc=0&node=hs_a")
        if not t or t.strip() in ("[]", "null"):
            break
        rows += json.loads(t); page += 1; time.sleep(0.15)
    return rows

def limit_pct(code, name):
    if code.startswith(("300", "301", "688", "689")): return 20.0
    if "ST" in name: return 5.0
    return 10.0

import os
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache"); os.makedirs(CACHE, exist_ok=True)

def _sina_k(symbol, n):
    t = get(f"https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?symbol={symbol}&scale=240&ma=no&datalen={n}")
    try: return [{"d": x["day"], "o": float(x["open"]), "h": float(x["high"]), "l": float(x["low"]), "c": float(x["close"]), "v": float(x["volume"])} for x in json.loads(t)]
    except Exception: return []

def _tx_k(symbol, n):  # 腾讯兜底：[日期,开,收,高,低,量(手)]，量×100 统一为股
    t = get(f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={symbol},day,,,{n},qfq", tries=2)
    try:
        d = json.loads(t)["data"][symbol]; rows = d.get("qfqday") or d.get("day") or []
        return [{"d": x[0], "o": float(x[1]), "c": float(x[2]), "h": float(x[3]), "l": float(x[4]), "v": float(x[5]) * 100} for x in rows]
    except Exception: return []

def kline(symbol, n=60, max_age=1800):
    """日K：本地缓存(30分钟) → 新浪 → 腾讯兜底。"""
    f = os.path.join(CACHE, f"scr_{symbol}_{n}.json")
    if os.path.exists(f) and time.time() - os.path.getmtime(f) < max_age:
        try: return json.load(open(f))
        except Exception: pass
    k = _sina_k(symbol, n) or _tx_k(symbol, n)
    if k: json.dump(k, open(f, "w"))
    return k


def preopen_rows(rows):
    """盘前模式：新浪实时行情全为0时，用上一交易日日K重建 changepercent/trade/high/low/open/turnover/amount。"""
    cand = []
    for r in rows:
        sym, name = r["symbol"], r["name"]
        if sym.startswith("bj") or "ST" in name or "退" in name or name.startswith(("N", "C")): continue
        try:
            pc, nmc = float(r["settlement"] or 0), float(r["nmc"] or 0) / 1e4
        except Exception: continue
        if pc <= 0 or not (25 <= nmc <= 550): continue
        cand.append(r)
    def one(r):
        k = kline(r["symbol"])
        if len(k) < 2: return None
        a, b = k[-2], k[-1]
        fs = float(r["nmc"]) * 1e4 / float(r["settlement"])  # 流通股数
        rr = dict(r); rr.update({"trade": b["c"], "changepercent": (b["c"] / a["c"] - 1) * 100, "high": b["h"], "low": b["l"], "open": b["o"],
                   "turnoverratio": b["v"] / fs * 100 if fs else 0, "amount": b["v"] * (b["h"] + b["l"] + b["c"]) / 3, "nmc": fs * b["c"] / 1e4})
        return rr
    with ThreadPoolExecutor(32) as ex:
        out = [x for x in ex.map(one, cand) if x]
    return out

def market_regime(rows, nsamp=150):
    """等权市场代理：取流通市值 30-500 亿的固定间隔样本 nsamp 只，算等权指数距 60 日高点回撤 dd(%)。
    v2.3：dd<-10 视为『超跌市场』，启用超跌反转模式（回测 bt_regime2.py）。"""
    cand = sorted((r["symbol"] for r in rows if not r["symbol"].startswith("bj") and "ST" not in r["name"] and "退" not in r["name"]
                   and 30 <= float(r.get("nmc") or 0) / 1e4 <= 500 and float(r.get("trade") or 0) > 0))
    if len(cand) < nsamp: return None
    step = len(cand) / nsamp; samp = [cand[int(i * step)] for i in range(nsamp)]
    with ThreadPoolExecutor(8) as ex:
        ks = list(ex.map(lambda x: kline(x, 70, 6 * 3600), samp))
    import collections
    dr = collections.defaultdict(list)
    for k in ks:
        for j in range(1, len(k)): dr[k[j]["d"]].append(k[j]["c"] / k[j - 1]["c"] - 1)
    days = sorted(d for d in dr if len(dr[d]) >= nsamp * 0.6)
    if len(days) < 30: return None
    nav, idx = 1.0, []
    for d in days: nav *= 1 + statistics.mean(dr[d]); idx.append(nav)
    w = idx[-61:]
    return {"dd": round((idx[-1] / max(w) - 1) * 100, 2), "m1": round((idx[-1] / idx[-2] - 1) * 100, 2), "date": days[-1], "n": nsamp}

def main(N=20):
    rows = spot_all()
    if rows and sum(1 for r in rows if float(r.get("trade") or 0) > 0) < len(rows) * 0.2:
        rows = preopen_rows(rows)  # 盘前（9:30 前）行情全为 0：用上一交易日日K重建
    pool = []
    for r in rows:
        code, name, sym = r["code"], r["name"], r["symbol"]
        if code.startswith(("300", "301", "688", "689")): continue  # 用户只能买沪深主板（2026-12-03）
        if sym.startswith("bj") or "ST" in name or "退" in name or name.startswith(("N", "C")): continue
        try:
            pct, price, high, low, open_ = float(r["changepercent"]), float(r["trade"]), float(r["high"]), float(r["low"]), float(r["open"])
            tor, nmc, amt = float(r["turnoverratio"] or 0), float(r["nmc"] or 0) / 1e4, float(r["amount"] or 0) / 1e8  # nmc 亿, amt 亿
        except Exception: continue
        lim = limit_pct(code, name)
        if price <= 0 or pct >= lim - 0.5: continue          # 封板/接近涨停：买不进
        if high == low: continue                               # 一字板
        if not (2.0 <= pct <= lim * 0.7): continue             # 有动量但未封板
        if not (3 <= tor <= 20): continue                      # 换手适中
        if not (30 <= nmc <= 500): continue                    # 流通市值 30-500 亿
        if amt < 2: continue                                   # 成交额 ≥2 亿
        upper_shadow = (high - price) / price * 100
        pool.append({"symbol": sym, "code": code, "name": name, "price": price, "pct": pct, "turnover": tor, "nmc_yi": round(nmc, 1), "amount_yi": round(amt, 2), "upper_shadow_pct": round(upper_shadow, 2), "limit": lim})
    pool.sort(key=lambda x: x["pct"] * min(x["amount_yi"], 30), reverse=True)
    try: regime = market_regime(rows)
    except Exception: regime = None
    rev_mode = bool(regime and regime["dd"] < -10)
    pool = pool[:200 if rev_mode else 80]
    with ThreadPoolExecutor(8) as ex:
        ks = list(ex.map(lambda p: kline(p["symbol"], 120), pool))
    out = []
    for p, k in zip(pool, ks):
        if len(k) < 25: continue
        c = [x["c"] for x in k]; v = [x["v"] for x in k]
        ma5, ma10, ma20 = [statistics.mean(c[-n:]) for n in (5, 10, 20)]
        vr = v[-1] / statistics.mean(v[-6:-1]) if statistics.mean(v[-6:-1]) else 0
        hi20 = max(x["h"] for x in k[-21:-1])
        ret5 = (c[-1] / c[-6] - 1) * 100
        ret20 = (c[-1] / c[-21] - 1) * 100
        lu20 = sum(1 for j in range(len(k) - 20, len(k)) if c[j] / c[j - 1] - 1 >= 0.095)
        if ret20 > 30 or lu20 >= 3: continue  # v2.4 排除趋势追高（2026-12-05 回测：20日涨>30% 后20日超额-2.4%，≥3涨停 -2.2%）
        if len(c) >= 61:  # v2.5 排除高位/高位回落（2026-12-07 用户同意；回测：60日涨>80% 后10日均-3.5%，回落>15% 后-4.9%）
            hi60, lo60 = max(x["h"] for x in k[-60:]), min(x["l"] for x in k[-60:])
            if c[-1] / c[-61] - 1 > 0.8: continue
            if hi60 / lo60 > 1.8 and c[-1] < hi60 * 0.85: continue
        night = sum(k[j]["o"] / k[j - 1]["c"] - 1 for j in range(len(k) - 20, len(k))) * 100
        intra = sum(k[j]["c"] / k[j]["o"] - 1 for j in range(len(k) - 20, len(k))) * 100
        smart = round(night - intra, 2)  # 东吴聪明动量日线版：>0 优先（v2.2 回测）
        s = 0
        s += 20 if c[-1] > ma5 > ma10 > ma20 else (10 if c[-1] > ma20 else 0)  # 多头排列
        s += 20 if c[-1] >= hi20 else (10 if c[-1] >= hi20 * 0.97 else 0)       # 突破20日高点
        s += 15 if 1.5 <= vr <= 4 else (5 if vr > 4 else 0)                     # 温和放量
        s += 15 if ret20 < 40 else (0 if ret20 > 60 else 5)                     # 未过度炒作
        s += 10 if p["upper_shadow_pct"] < 2 else 0                             # 收盘强势
        s += 10 if 5 <= p["turnover"] <= 15 else 5
        s += 10 if 50 <= p["nmc_yi"] <= 300 else 5
        w = k[-120:]; lo_, hi_ = min(x["l"] for x in w), max(x["h"] for x in w)
        pos = (c[-1] - lo_) / (hi_ - lo_) if hi_ > lo_ else 0.5
        p.update({"pos120": round(pos, 3), "rev_ok": bool(rev_mode and ret20 < -20), "ma5": round(ma5, 2), "ma10": round(ma10, 2), "ma20": round(ma20, 2), "vol_ratio": round(vr, 2), "high20": hi20, "ret5": round(ret5, 1), "ret20": round(ret20, 1), "tech_score": s, "smart_mom": smart, "smart_ok": smart > 0,
                  "stop_loss": round(max(ma10, c[-1] * 0.93), 2), "target_1w": round(c[-1] * 1.15, 2), "kline_date": k[-1]["d"]})
        out.append(p)
    if rev_mode:  # v2.3 超跌市场模式：反转候选(ret20<-20)优先，位置低者优先；其后才是常规票
        out.sort(key=lambda x: (x["rev_ok"], -x["pos120"] if x["rev_ok"] else 0, x["tech_score"] >= 70 and x["smart_ok"], x["tech_score"]), reverse=True)
    else:
        out.sort(key=lambda x: (x["tech_score"] >= 70 and x["smart_ok"], x["tech_score"], x["smart_mom"]), reverse=True)
    print(json.dumps({"regime": regime, "mode": "超跌反转(v2.3)" if rev_mode else "常规(v2.2)", "generated_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(), "scanned": len(rows), "passed_filter": len(pool), "candidates": out[:N]}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
