#!/usr/bin/env python3
"""小样本回测框架：用新浪日K（缓存到 cache/）比较 screener 规则与候选新规则。
用法: python backtest.py [样本数=400] [datalen=250]
- 股票池：当前新浪全A快照中 流通市值 30-500 亿、非 ST/北交所/新股 的随机样本（固定种子，可复现；有幸存者偏差，仅做相对比较）
- 信号：日K近似 screener v2 规则（换手/市值无历史值，用成交额≥2亿替代）
- 成交：T 日收盘出信号 → T+1 开盘买入（若 T+1 开盘即涨停视为买不进）→ 持有 5 个交易日，第 5 日收盘卖出；
  同时统计 -7% 止损版本（盘中触及即按止损价卖）。
- 指标：信号数、5日平均收益、胜率、平均持有期最大回撤（最低价/买入价-1）、期间最高价达到 +20% 的比例；
  另做「每日只买综合分第 1 名」的单票轮动账户（单票全仓、5 日持有、计手续费≈0.15%双边）。
"""
import json, os, sys, random, time, statistics, urllib.request
from concurrent.futures import ThreadPoolExecutor

D = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(D, "cache"); os.makedirs(CACHE, exist_ok=True)
H = {"Referer": "https://finance.sina.com.cn", "User-Agent": "Mozilla/5.0"}

def get(url, tries=3):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=15).read().decode("utf-8", "ignore")
        except Exception: time.sleep(1 + i)

def kline_cached(sym, n=250, max_age=6 * 3600):
    f = os.path.join(CACHE, f"{sym}_{n}.json")
    if os.path.exists(f) and time.time() - os.path.getmtime(f) < max_age:
        return json.load(open(f))
    t = get(f"https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?symbol={sym}&scale=240&ma=no&datalen={n}")
    try:
        k = [{"d": x["day"], "o": float(x["open"]), "h": float(x["high"]), "l": float(x["low"]), "c": float(x["close"]), "v": float(x["volume"])} for x in json.loads(t)]
    except Exception: return []
    json.dump(k, open(f, "w")); return k

def universe(n):
    f = os.path.join(CACHE, "universe.json")
    if os.path.exists(f) and time.time() - os.path.getmtime(f) < 7 * 86400:
        u = json.load(open(f))
    else:
        rows, page = [], 1
        while page < 80:
            t = get(f"https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData?page={page}&num=100&sort=symbol&asc=1&node=hs_a")
            if not t or t.strip() in ("[]", "null"): break
            rows += json.loads(t); page += 1; time.sleep(0.15)
        u = [{"symbol": r["symbol"], "code": r["code"], "name": r["name"]} for r in rows
             if not r["symbol"].startswith("bj") and "ST" not in r["name"] and "退" not in r["name"]
             and 30 <= float(r.get("nmc") or 0) / 1e4 <= 500]
        json.dump(u, open(f, "w"), ensure_ascii=False)
    random.Random(42).shuffle(u)
    off = int(os.environ.get('OFFSET', 0))
    return u[off:off + n]

def limit_pct(code):
    return 20.0 if code.startswith(("300", "301", "688", "689")) else 10.0

def features(k, i, code):
    """第 i 日收盘可得的特征（不含未来数据）。"""
    c = [x["c"] for x in k[: i + 1]]; v = [x["v"] for x in k[: i + 1]]
    if len(c) < 61: return None
    lim = limit_pct(code)
    pct = (c[-1] / c[-2] - 1) * 100
    x = k[i]
    ma5, ma10, ma20 = [statistics.mean(c[-n:]) for n in (5, 10, 20)]
    mv = statistics.mean(v[-6:-1]); vr = v[-1] / mv if mv else 0
    hi20 = max(y["h"] for y in k[i - 20: i])
    ret20 = (c[-1] / c[-21] - 1) * 100
    upper = (x["h"] - x["c"]) / x["c"] * 100
    amt = x["v"] * x["c"] / 1e8
    # 东吴「聪明动量」日线降级版：20 日隔夜收益累计 − 20 日日内收益累计
    night = sum(k[j]["o"] / k[j - 1]["c"] - 1 for j in range(i - 19, i + 1))
    intra = sum(k[j]["c"] / k[j]["o"] - 1 for j in range(i - 19, i + 1))
    s = 0
    s += 20 if c[-1] > ma5 > ma10 > ma20 else (10 if c[-1] > ma20 else 0)
    s += 20 if c[-1] >= hi20 else (10 if c[-1] >= hi20 * 0.97 else 0)
    s += 15 if 1.5 <= vr <= 4 else (5 if vr > 4 else 0)
    s += 15 if ret20 < 40 else (0 if ret20 > 60 else 5)
    s += 10 if upper < 2 else 0
    s += 15  # 换手/市值项无历史数据，给中性分
    base_ok = (pct < lim - 0.5 and x["h"] != x["l"] and 2.0 <= pct <= lim * 0.7 and amt >= 2)
    w=k[max(0,i-120):i]; lo_,hi_=min(y["l"] for y in w),max(y["h"] for y in w)
    pos=(c[-1]-lo_)/(hi_-lo_) if hi_>lo_ else 0.5
    mom5 = (c[-1] / c[-6] - 1) * 100
    trs = [max(k[j]["h"] - k[j]["l"], abs(k[j]["h"] - k[j-1]["c"]), abs(k[j]["l"] - k[j-1]["c"])) for j in range(i - 13, i + 1)]
    atrp = statistics.mean(trs) / c[-1] * 100
    vol10 = statistics.pstdev([c[j] / c[j-1] - 1 for j in range(len(c) - 10, len(c))]) * 100
    amt20 = statistics.mean([k[j]["v"] * k[j]["c"] for j in range(i - 19, i + 1)]) / 1e8
    return {"mom5": mom5, "atrp": atrp, "vol10": vol10, "amt20": amt20, "pos": pos, "pct": pct, "vr": vr, "ret20": ret20, "upper": upper, "score": s, "smart": (night - intra) * 100,
            "night": night * 100, "intra": intra * 100, "ma10": ma10, "c_ma": bool(c[-1] > ma5 > ma10 > ma20), "base_ok": base_ok, "lim": lim}

def outcome(k, i, lim, hold=5, stop=-0.07):
    if i + hold >= len(k): return None
    b = k[i + 1]["o"]
    if b >= k[i]["c"] * (1 + (lim - 0.5) / 100) and k[i + 1]["h"] == k[i + 1]["l"]: return None  # 一字涨停买不进
    seg = k[i + 1: i + 1 + hold]
    ret = seg[-1]["c"] / b - 1
    mdd = min(y["l"] for y in seg) / b - 1
    mx = max(y["h"] for y in seg) / b - 1
    stop_ret = ret
    for j, y in enumerate(seg):
        if j > 0 and y["l"] / b - 1 <= stop:  # T+1：买入当天不能卖
            stop_ret = min(stop, y["o"] / b - 1); break
    return {"ret": ret, "mdd": mdd, "max": mx, "stop_ret": stop_ret, "hit20": mx >= 0.20}

def stats(ev):
    if not ev: return {"n": 0}
    r = [e["ret"] for e in ev]
    return {"n": len(ev), "avg5": round(statistics.mean(r) * 100, 2), "median5": round(statistics.median(r) * 100, 2),
            "win": round(sum(x > 0 for x in r) / len(r) * 100, 1), "avg_mdd": round(statistics.mean(e["mdd"] for e in ev) * 100, 2),
            "hit20": round(sum(e["hit20"] for e in ev) / len(ev) * 100, 1),
            "avg5_stop7": round(statistics.mean(e["stop_ret"] for e in ev) * 100, 2)}

def rotation(events, key, fee=0.0015):
    """每个信号日只买 key 最大的 1 只，持有 5 日后才可再买（单票全仓）。"""
    by_day = {}
    for e in events: by_day.setdefault(e["d"], []).append(e)
    nav, free_after, curve = 1.0, "", []
    for d in sorted(by_day):
        if d <= free_after: continue
        e = max(by_day[d], key=key)
        nav *= (1 + e["stop_ret"] - fee); free_after = e["exit_d"]; curve.append(nav)
    peak, mdd = 1, 0
    for x in curve: peak = max(peak, x); mdd = min(mdd, x / peak - 1)
    return {"trades": len(curve), "nav": round(nav, 3), "max_dd": round(mdd * 100, 1)}

RULES = {
    "ONE:pct3-5+vr1-3+bull+upper<1": lambda f: f["base_ok"] and 3 <= f["pct"] <= 5 and 1 <= f["vr"] <= 3 and f["score"] >= 40 and f["c_ma"] and f["upper"] < 1,
    "ONE:pct3-5+vr1-3+bull": lambda f: f["base_ok"] and 3 <= f["pct"] <= 5 and 1 <= f["vr"] <= 3 and f["c_ma"],
    "ONE+smart>0": lambda f: f["base_ok"] and 3 <= f["pct"] <= 5 and 1 <= f["vr"] <= 3 and f["c_ma"] and f["smart"] > 0,
    "v2+smart>0+pct3-5": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and 3 <= f["pct"] <= 5,
    "v2+smart>0+upper<0.5": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["upper"] < 0.5,
    "small:amt20<3+v2": lambda f: f["base_ok"] and f["score"] >= 70 and f["amt20"] < 3,
    "small:amt20<3+smart>0": lambda f: f["base_ok"] and f["score"] >= 70 and f["amt20"] < 3 and f["smart"] > 0,
    "v2_base(score>=70)": lambda f: f["base_ok"] and f["score"] >= 70,
    "v2+smart>0": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0,
    "v2+smart_top(>5)": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 5,
    "v2+intra20<0": lambda f: f["base_ok"] and f["score"] >= 70 and f["intra"] < 0,
    "v2+smart>0+pos<0.5": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["pos"] < 0.5,
    "base+pos<0.35+vr>=2": lambda f: f["base_ok"] and f["pos"] < 0.35 and f["vr"] >= 2,
    "rev:base+ret20<-15": lambda f: f["base_ok"] and f["ret20"] < -15,
    "rev:base+ret20<-15+vr>=1.5": lambda f: f["base_ok"] and f["ret20"] < -15 and f["vr"] >= 1.5,
    "rev:base+ret20<-10+pos<0.3": lambda f: f["base_ok"] and f["ret20"] < -10 and f["pos"] < 0.3,
    "v2+smart>0+mom5>3": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["mom5"] > 3,
    "v2+smart>0+mom5>6": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["mom5"] > 6,
    "v2+smart>0+atr<=5": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["atrp"] <= 5,
    "v2+smart>0+atr<=4": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["atrp"] <= 4,
    "v2+smart>0+atr>5": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["atrp"] > 5,
    "v2+smart>0+amt20<6": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["amt20"] < 6,
    "v2+smart>0+amt20>=6": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["amt20"] >= 6,
    "v2+smart>0+ret20 0-25": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and 0 <= f["ret20"] <= 25,
    "v2+smart>0+ret20>25": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["ret20"] > 25,
    "v2+smart>0+pos>=0.5": lambda f: f["base_ok"] and f["score"] >= 70 and f["smart"] > 0 and f["pos"] >= 0.5,
}

def main(n=400, datalen=250):
    u = universe(n)
    with ThreadPoolExecutor(8) as ex:
        ks = list(ex.map(lambda s: kline_cached(s["symbol"], datalen), u))
    ev = {r: [] for r in RULES}
    for s, k in zip(u, ks):
        if len(k) < 80: continue
        for i in range(60, len(k) - 6):
            f = features(k, i, s["code"])
            if not f or not f["base_ok"]: continue
            o = outcome(k, i, f["lim"])
            if not o: continue
            for r, fn in RULES.items():
                if fn(f): ev[r].append({**o, **f, "d": k[i]["d"], "exit_d": k[i + 5]["d"], "sym": s["symbol"]})
    res = {"sample": n, "loaded": sum(len(k) >= 80 for k in ks), "period": None, "rules": {}}
    days = sorted({e["d"] for v in ev.values() for e in v})
    if days: res["period"] = f"{days[0]}~{days[-1]}"
    for r, v in ev.items():
        res["rules"][r] = {**stats(v), "rot_by_score": rotation(v, lambda e: (e["score"], e["smart"])) if v else None}
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:3]))
