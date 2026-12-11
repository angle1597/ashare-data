#!/usr/bin/env python3
"""259 大股东增减持公告:增持/减持后5/20/60日同口径事件研究.
数据:本地原始公告 data_raw/ann_raw_*.parquet(71月,仅标题/类型/时间,无结构化增减持字段)
     + cache_full5_v2 面板 + bs_aligned_v2 isST.
口径:EM type_name含 股东/实际控制人股份增持/减持 且标题含对应词;主样本再要求标题含大股东代理词
     (控股股东/实际控制人/实控人/持股5%以上/大股东/特定股东);敏感性=不限代理词的全股东口径.
     排除双向同题、可转债增减持.同股同signal_date同方向去重.
PIT: ei_time(缺则display_time,再缺notice_date 15:00);盘前<09:15当日为signal_date,否则下一交易日.
入场: signal_date开盘(可执行);非ST、前收>=3、开盘非封涨跌停(|开/前收-1|<9.5%)、1万可买100股.
离场: en+H收盘(H=5/20/60),封跌停/停牌顺延<=60日.成本0.5%往返扣事件净收益(另报0.25/1%均值).
对照: 同入场日合格宇宙(非ST/前收>=3/开盘可交易)等权同H收益均值(填充价,无成本),excess=毛收益-对照.
试次: 主2方向x3期限=6格 + 全股东敏感性6格 + 主样本stage(plan/progress/done/other)x2方向x3期限=24格描述;无扫参.
"""
import sys, os, glob, re, json, hashlib
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd

ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
WORK = os.path.expanduser("~/workspace/18w-work")
CAP, COST = 10000.0, 0.005
HOR = (5, 20, 60)

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

assert sha(f"{WORK}/data/cache_full5_v2.npz") == "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605", "cache SHA STOP"
assert sha(f"{WORK}/bs_aligned_v2.npz") == "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf", "bs SHA STOP"
print("SHA GATE PASSED", flush=True)

d = np.load(f"{WORK}/data/cache_full5_v2.npz", allow_pickle=False)
O, C = d["O"].astype(float), d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; assert (T, N) == (1500, 3446)
b = np.load(f"{WORK}/bs_aligned_v2.npz", allow_pickle=False); isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} prefixes={pd.Series([s[:5] for s in syms]).value_counts().to_dict()}")
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s in enumerate(syms): code_idx.setdefault(s[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])

# ---- 原始公告字段审计 + 筛选 ----
files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
print(f"ANN_FILES n={len(files)} {os.path.basename(files[0])}..{os.path.basename(files[-1])}")
BIG = re.compile(r"控股股东|实际控制人|实控人|持股5%以上|大股东|特定股东")
rows, raw_total, cols_seen = [], 0, None
title_kw = {"增持": 0, "减持": 0}
for f in files:
    df = pd.read_parquet(f)
    raw_total += len(df); cols_seen = list(df.columns)
    t = df.title.fillna(""); tn = df.type_name.fillna("")
    title_kw["增持"] += int(t.str.contains("增持").sum()); title_kw["减持"] += int(t.str.contains("减持").sum())
    for direction, kw in (("inc", "增持"), ("dec", "减持")):
        m = tn.str.contains(f"股东/实际控制人股份{kw}") & t.str.contains(kw)
        sub = df[m]
        for _, r in sub.iterrows():
            rows.append(dict(direction=direction, code=str(r.code).zfill(6), title=r.title,
                             type_name=r.type_name, notice_date=str(r.notice_date)[:10],
                             ei_time=r.ei_time, display_time=r.display_time, source=r.source))
print(f"ANN_RAW total={raw_total} columns={cols_seen}")
print(f"ANN_TITLE_KW {title_kw} type_filtered_rows={len(rows)}")
ev = pd.DataFrame(rows)
print("TYPE_FILTERED by direction", ev.direction.value_counts().to_dict())
# 缺字段证据:结构化列不存在;标题里%只是文本
print("STRUCTURED_HOLDER_COLS present=", [c for c in cols_seen if any(k in c.lower() for k in
      ("holder", "ratio", "share", "amount", "price", "pct", "change"))])
print("TITLE_HAS_PERCENT", {k: int(g.title.str.contains("%").sum()) for k, g in ev.groupby("direction")},
      "of", ev.direction.value_counts().to_dict())
cls_files = sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))
cats = {}
for f in cls_files:
    cdf = pd.read_parquet(f, columns=["category"])
    for k, v in cdf.category.value_counts().items(): cats[k] = cats.get(k, 0) + int(v)
print(f"CLASSIFIED categories={cats} (no decrease category)")

def signal_date(r):
    ts, tq = "", ""
    for col in ("ei_time", "display_time"):
        v = str(r[col] or "").strip().replace("T", " ")
        m = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if m: ts, tq = f"{m.group(1)} {m.group(2)}", col; break
        m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if m: ts, tq = f"{m.group(1)} 15:00:00", col + "_date_only"; break
    if not ts: ts, tq = f"{r.notice_date} 15:00:00", "notice_date_only"
    dd, tm = ts[:10], ts[11:19]
    if dd in day_idx and tm < "09:15:00": return dd, tq, "pre"
    nxt = [x for x in days if x > dd]
    return (nxt[0] if nxt else None), tq, ("intra" if "09:30:00" <= tm < "15:00:00" and dd in day_idx else "post")

def stage_of(title):
    t = title or ""
    if re.search(r"完成|完毕|结果|期限届满|期满|实施完毕", t): return "done"
    if re.search(r"进展|过半|实施情况|权益变动|触及|达到|减持至|增持至", t): return "progress"
    if re.search(r"预披露|计划|拟|预案", t): return "plan"
    return "other"

ev["both_kw"] = ev.title.str.contains("增持") & ev.title.str.contains("减持")
ev["cb"] = ev.title.str.contains("可转债")
ev["big_proxy"] = ev.title.str.contains(BIG)
ev["stage"] = ev.title.map(stage_of)
sig = ev.apply(signal_date, axis=1, result_type="expand"); ev[["signal_date", "time_quality", "bucket"]] = sig
print("FUNNEL0 both_kw", int(ev.both_kw.sum()), "convertible", int(ev.cb.sum()),
      "big_proxy", ev[ev.big_proxy].direction.value_counts().to_dict(),
      "time_quality", ev.time_quality.value_counts().to_dict(), "bucket", ev.bucket.value_counts().to_dict())
print("STAGE big_proxy", ev[ev.big_proxy].groupby(["direction", "stage"]).size().to_dict())

# ---- 同日合格宇宙对照(每H) ----
prev = np.vstack([np.full((1, N), np.nan), C[:-1]])
rel = O / prev - 1
elig = np.isfinite(prev) & (prev >= 3) & (~isST) & np.isfinite(O) & (O > 0) & (np.abs(rel) < 0.095)
bench = {}
for H in HOR:
    bh = np.full(T, np.nan)
    for en in range(1, T - H):
        m = elig[en]
        if m.sum() > 50: bh[en] = np.mean(Cf[en + H, m] / O[en, m] - 1)
    bench[H] = bh
print("BENCH eligible_per_day_mean", round(float(elig[1:].sum(1).mean()), 1))

def build(sub, label):
    funnel = dict(raw=len(sub))
    sub = sub[~sub.both_kw & ~sub.cb].copy(); funnel["after_both_cb_excl"] = len(sub)
    sub = sub.dropna(subset=["signal_date"])
    sub = sub.drop_duplicates(["code", "signal_date", "direction"], keep="first")
    funnel["dedup_code_signaldate"] = len(sub)
    trades, skips = [], {}
    for _, r in sub.iterrows():
        if r.signal_date not in day_idx: skips["signal_not_in_calendar"] = skips.get("signal_not_in_calendar", 0) + 1; continue
        if r.code not in code_idx: skips["code_not_in_universe"] = skips.get("code_not_in_universe", 0) + 1; continue
        en, i = day_idx[r.signal_date], code_idx[r.code]
        if en < 1 or en + 60 >= T: skips["window60"] = skips.get("window60", 0) + 1; continue
        pv, o = C[en - 1, i], O[en, i]
        if not np.isfinite(pv) or pv < 3: skips["price_lt3_or_missing"] = skips.get("price_lt3_or_missing", 0) + 1; continue
        if isST[en, i]: skips["st"] = skips.get("st", 0) + 1; continue
        if not np.isfinite(o) or o <= 0: skips["no_open"] = skips.get("no_open", 0) + 1; continue
        rr = o / pv - 1
        if rr >= 0.095: skips["limup_open"] = skips.get("limup_open", 0) + 1; continue
        if rr <= -0.095: skips["limdown_open"] = skips.get("limdown_open", 0) + 1; continue
        if int(CAP // (o * 100)) <= 0: skips["lot0"] = skips.get("lot0", 0) + 1; continue
        tr = dict(direction=r.direction, stage=r.stage, en=en, i=i, yr=int(yrs[en]), date=days[en])
        ok = True
        for H in HOR:
            ex = en + H
            for _ in range(60):
                if ex >= T: ok = False; break
                if np.isfinite(C[ex, i]) and R[ex, i] > -0.095: break
                ex += 1
            if not ok or ex >= T: ok = False; break
            tr[f"r{H}"] = float(C[ex, i] / o - 1); tr[f"excess{H}"] = float(tr[f"r{H}"] - bench[H][en])
            tr[f"hold{H}"] = int(ex - en)
        if not ok: skips["exit_void"] = skips.get("exit_void", 0) + 1; continue
        trades.append(tr)
    funnel["skips"] = skips; funnel["buyable"] = len(trades)
    print(label, "funnel", json.dumps(funnel, ensure_ascii=False), flush=True)
    return pd.DataFrame(trades), funnel

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return None
    return round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 3)

def stats(df, H):
    if len(df) == 0: return dict(n=0)
    r, ex = df[f"r{H}"].values, df[f"excess{H}"].values
    byday = df.groupby("date")[f"excess{H}"].mean().values
    return dict(n=int(len(df)), days=int(df.date.nunique()),
                mean_gross=round(float(r.mean()), 4), med_gross=round(float(np.median(r)), 4),
                mean_net05=round(float(r.mean() - COST), 4), mean_net025=round(float(r.mean() - 0.0025), 4),
                mean_net10=round(float(r.mean() - 0.01), 4),
                hit_net05=round(float(np.mean(r - COST > 0)), 3),
                mean_excess=round(float(ex.mean()), 4), med_excess=round(float(np.median(ex)), 4),
                t_excess=tstat(ex), t_excess_byday=tstat(byday),
                seg21_excess=round(float(df[df.yr <= 2023][f"excess{H}"].mean()), 4) if (df.yr <= 2023).any() else None,
                seg21_n=int((df.yr <= 2023).sum()),
                seg24_excess=round(float(df[df.yr >= 2024][f"excess{H}"].mean()), 4) if (df.yr >= 2024).any() else None,
                seg24_n=int((df.yr >= 2024).sum()),
                yearly_excess={str(y): [round(float(g[f"excess{H}"].mean()), 4), int(len(g))]
                               for y, g in df.groupby("yr")},
                hold_med=int(df[f"hold{H}"].median()), hold_max=int(df[f"hold{H}"].max()))

for label, sub in (("MAIN_big_proxy", ev[ev.big_proxy]), ("SENS_all_shareholder", ev)):
    tr, _ = build(sub, label)
    for direction in ("inc", "dec"):
        g = tr[tr.direction == direction]
        for H in HOR:
            print(label, direction, f"H{H}", json.dumps(stats(g, H), ensure_ascii=False), flush=True)
    for H in HOR:  # inc-dec 差(Welch t on excess)
        a = tr[tr.direction == "inc"][f"excess{H}"].values; c = tr[tr.direction == "dec"][f"excess{H}"].values
        se = np.sqrt(a.var(ddof=1) / len(a) + c.var(ddof=1) / len(c))
        print(label, f"DIFF_inc_minus_dec_excess H{H}", round(float(a.mean() - c.mean()), 4),
              "welch_t", round(float((a.mean() - c.mean()) / se), 3), flush=True)
    if label.startswith("MAIN"):
        for (direction, st), g in tr.groupby(["direction", "stage"]):
            for H in HOR:
                s = stats(g, H)
                print("MAIN_stage", direction, st, f"H{H}",
                      json.dumps({k: s[k] for k in ("n", "mean_net05", "mean_excess", "t_excess_byday",
                                                     "seg21_excess", "seg24_excess")}, ensure_ascii=False), flush=True)
print("DONE 259")
