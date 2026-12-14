#!/usr/bin/env python3
"""2566 akshare中证1000(000852)指数日收益拉取试点.
事前写定: 依次试 akshare 接口(每接口只试一次, 无重试; 403/429/超时记录后不重试该源,
换下一独立源; 首个成功且覆盖2020-12-31..2026-11-30即停, 其余源记未测):
 1 index_hist_csindex(000852,20200901,20261214) 中证官网, 源码注释称只有收盘价
 2 index_zh_daily_sina(sh000852) 3 index_zh_daily_tx(sh000852,20200901,20261214)
 4 index_zh_hist_em(000852,daily,20200901,20261214)
原始返回落盘 index_000852_raw.csv(已存在则复用不重拉, manifest记来源/时间/sha256/行数).
成功: 与2555同口径对照(nav 2021-01-04..2026-11-30, 终值=close末/close(2020-12-31),
逐年/两段/最大回撤/周收益t; 周分组与2555同法ISO周). 小市值代理与主板等权日收益按2555
原构造在本脚本内复算并assert终值奇1.8803/偶1.9216、等权奇1.3569/偶1.3691后才算周超额t.
指数为价格指数抑或全收益: 接口未标注则记未核实, 不假设. 基准不扣成本; 成本三列不适用(无交易).
失败: 如实记卡点, 不编指数收益. 不扫阈值/不换分半/不升级, 正式过线=0, 纸面不动真钱.
运行: ~/workspace/.venv-realtime/bin/python run.py (系统python无akshare, 本轮实测)
"""
import hashlib, json, os, socket, sys, time, traceback, warnings
warnings.filterwarnings("ignore")
socket.setdefaulttimeout(45)
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

RAW = f"{HERE}/index_000852_raw.csv"
MAN = f"{HERE}/index_000852_manifest.json"
attempts = []
df = None; source = None

if os.path.exists(RAW) and os.path.exists(MAN):
    man = json.load(open(MAN))
    df = pd.read_csv(RAW, dtype={"date": str})
    source = man["source"]
    log(f"CACHE_REUSE raw={RAW} source={source} fetched_at={man['fetched_at']} rows={len(df)} (不重拉)")
    attempts = man.get("attempts", [])
else:
    try:
        import akshare as ak
        log(f"AKSHARE version={ak.__version__} python={sys.executable}")
    except Exception as e:
        log(f"AKSHARE_IMPORT_FAIL {type(e).__name__}: {e}")
        ak = None
    if ak is not None:
        calls = [
            ("index_hist_csindex", lambda: ak.index_hist_csindex(symbol="000852", start_date="20200901", end_date="20261214")),
            ("index_zh_daily_sina", lambda: ak.index_zh_daily_sina(symbol="sh000852")),
            ("index_zh_daily_tx", lambda: ak.index_zh_daily_tx(symbol="sh000852", start_date="20200901", end_date="20261214")),
            ("index_zh_hist_em", lambda: ak.index_zh_hist_em(symbol="000852", period="daily", start_date="20200901", end_date="20261214")),
        ]
        for name, fn in calls:
            t0 = time.time()
            try:
                out = fn()
                dt = time.time() - t0
                if out is None or len(out) == 0:
                    attempts.append(dict(interface=name, ok=False, secs=round(dt, 2), error="empty_frame"))
                    log(f"ATTEMPT {name} EMPTY secs={dt:.2f}")
                    continue
                cols = [str(c) for c in out.columns]
                log(f"ATTEMPT {name} OK rows={len(out)} cols={cols} secs={dt:.2f}")
                log(f"HEAD {name} {out.head(3).to_dict('records')}")
                log(f"TAIL {name} {out.tail(3).to_dict('records')}")
                attempts.append(dict(interface=name, ok=True, secs=round(dt, 2), rows=int(len(out)), cols=cols))
                df, source = out, name
                break
            except Exception as e:
                dt = time.time() - t0
                msg = f"{type(e).__name__}: {e}"[:500]
                attempts.append(dict(interface=name, ok=False, secs=round(dt, 2), error=msg))
                log(f"ATTEMPT {name} FAIL secs={dt:.2f} {msg}")
                log("TRACE_TAIL " + " | ".join(traceback.format_exc().strip().splitlines()[-3:]))
                # 403/429/超时: 不重试该源; 继续下一独立源各试一次(2561四路探活计划)

results = dict(task="2566 akshare CSI1000 000852 daily pull pilot + vs 2555 smallcap proxy/mainboard EW, diagnostic, formal_pass=0",
               attempts=attempts, source=source, formal_pass=0,
               index_type="未核实（接口未标注价格指数/全收益）",
               execution="未核实", rolling_oos="未核实（本项未做）", random_control="未核实（本项未做）")

if df is None:
    log("RESULT FAIL 全部接口未得数据; 不编指数收益; 正式过线=0")
    results["status"] = "fail_no_data"
    json.dump(results, open(f"{HERE}/results.json", "w"), ensure_ascii=False, indent=2)
    open(f"{HERE}/output.txt", "w").write("\n".join(LINES) + "\n")
    sys.exit(0)

# ---- 规范化: 找日期列与收盘列(中英文列名都认, 认不出则停记) ----
cols = {str(c): c for c in df.columns}
date_col = next((cols[c] for c in cols if c.lower() in ("date", "日期", "时间")), None)
close_col = next((cols[c] for c in cols if c.lower() in ("close", "收盘", "收盘价", "指数收盘")), None)
log(f"NORMALIZE date_col={date_col} close_col={close_col} all_cols={list(cols)}")
assert date_col is not None and close_col is not None, "列名无法识别 STOP 不猜"
norm = pd.DataFrame({"date": pd.to_datetime(df[date_col]).dt.strftime("%Y-%m-%d"),
                     "close": pd.to_numeric(df[close_col], errors="coerce")})
for en, cands in (("open", ("open", "开盘")), ("high", ("high", "最高")), ("low", ("low", "最低")),
                  ("volume", ("volume", "成交量")), ("amount", ("amount", "成交额"))):
    c = next((cols[c] for c in cols if c.lower() in cands), None)
    if c is not None:
        norm[en] = pd.to_numeric(df[c], errors="coerce")
norm = norm.dropna(subset=["close"]).sort_values("date").drop_duplicates("date").reset_index(drop=True)
log(f"FUNNEL raw_rows={len(df)} norm_rows={len(norm)} {norm.date.iloc[0]}..{norm.date.iloc[-1]} "
    f"close_first={norm.close.iloc[0]} close_last={norm.close.iloc[-1]} dup_or_nan_dropped={len(df)-len(norm)}")

if not os.path.exists(RAW):
    norm.to_csv(RAW, index=False)
    sha = hashlib.sha256(open(RAW, "rb").read()).hexdigest()
    man = dict(source=source, symbol="000852", fetched_at=time.strftime("%Y-%m-%d %H:%M:%S %z"),
               rows=int(len(norm)), first=str(norm.date.iloc[0]), last=str(norm.date.iloc[-1]),
               sha256=sha, attempts=attempts,
               note="akshare接口原始返回规范化(date/close及源提供的OHLCV); 指数口径价格/全收益未核实")
    json.dump(man, open(MAN, "w"), ensure_ascii=False, indent=2)
    log(f"SAVED {RAW} sha256={sha} bytes={os.path.getsize(RAW)} manifest={MAN}")
else:
    log(f"RAW_EXISTS {RAW} sha256={hashlib.sha256(open(RAW,'rb').read()).hexdigest()} bytes={os.path.getsize(RAW)}")

close_by_date = dict(zip(norm.date, norm.close))
for dchk in ("2020-12-31", "2021-01-04", "2026-11-30"):
    log(f"CHECK_DATE {dchk} close={close_by_date.get(dchk, 'MISSING')}")

# ---- 2555 面板: 交易日历 + 复算等权/小市值代理日收益(原构造) ----
W = os.path.expanduser("~/workspace/18w-work")
for f, exp in ((f"{W}/data/cache_full5_v2.npz", "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (f"{W}/bs_aligned_v2.npz", "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"),
               (f"{W}/turn_aligned_v2.npz", "43e4695b4dceeec8d3c37cf305648aac585d636d52299904c5605fa40f403eec")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool); RAWp = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
TURN = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)["turn"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30"); dts = days[s0:e0+1]; ND = len(dts)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} nav={dts[0]}..{dts[-1]} ndays={ND} prev_day={days[s0-1]}")

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out

def eqw_curve(par):
    m = main & (parity == par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return np.cumprod(1+mr[s0:e0+1])

def smallcap_proxy_curve(par, k=500):
    pm = (parity == par)
    amt_ok = traded & np.isfinite(AMTBS) & (AMTBS > 0)
    turn_ok = traded & np.isfinite(TURN) & (TURN > 0)
    amt20 = rsum(np.where(amt_ok, AMTBS, 0.0), 20); amt_n = rsum(amt_ok.astype(float), 20)
    turn20 = rsum(np.where(turn_ok, TURN, 0.0), 20); turn_n = rsum(turn_ok.astype(float), 20)
    with np.errstate(invalid="ignore", divide="ignore"):
        cap = np.where((amt_n >= 10) & (turn_n >= 10) & (turn20 > 0),
                       (amt20/np.maximum(amt_n, 1)) / ((turn20/np.maximum(turn_n, 1))/100.0), np.nan)
    months = {}
    for i, dd in enumerate(dts): months.setdefault(dd[:7], []).append(i)
    mr = np.zeros(ND)
    for ym in sorted(months):
        i0 = months[ym][0]; tsel = s0 + i0 - 1
        elig = main & pm & ~ISST[tsel] & np.isfinite(RAWp[tsel]) & (RAWp[tsel] >= 3) & np.isfinite(cap[tsel]) & (cap[tsel] > 0)
        idx = np.where(elig)[0]; idx = idx[np.argsort(cap[tsel, idx])][:k]
        for i in months[ym]:
            t = s0 + i; m = traded[t, idx] & ~bad[t, idx]
            mr[i] = Rc[t, idx[m]].mean() if m.any() else 0.0
    return np.cumprod(1+mr)

EXP = {"odd": dict(proxy=1.8803, eqw=1.3569), "even": dict(proxy=1.9216, eqw=1.3691)}
bench = {}
for uname, par in (("odd", 1), ("even", 0)):
    bench[(uname, "eqw")] = eqw_curve(par)
    bench[(uname, "proxy")] = smallcap_proxy_curve(par)
    for bname in ("eqw", "proxy"):
        term = float(bench[(uname, bname)][-1])
        log(f"REPRO_2555 {uname} {bname} terminal={term:.4f} expect={EXP[uname][bname]}")
        assert round(term, 4) == EXP[uname][bname], f"2555 repro mismatch {uname} {bname} STOP"

# ---- 指数曲线对齐面板日历 ----
base_date = days[s0-1]
assert base_date in close_by_date, f"基准日 {base_date} 指数缺失 STOP"
missing = [x for x in dts if x not in close_by_date]
extra_in_window = [x for x in norm.date if dts[0] <= x <= dts[-1] and x not in set(dts)]
log(f"ALIGN base={base_date} close={close_by_date[base_date]} nav_days={ND} index_missing_on_panel_days={len(missing)} {missing[:10]} index_extra_nonpanel_days={len(extra_in_window)} {extra_in_window[:10]}")
idx_close = np.array([close_by_date.get(x, np.nan) for x in dts], float)
# 缺失日: 不前填收益的等价处理=曲线在缺失处沿用上一收盘(收益0)并计数披露; 若0缺失则无此问题
filled = pd.Series(idx_close).ffill().values
idx_curve = filled / close_by_date[base_date]

def yearly_mult(curve):
    out = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        out[y] = float(curve[idx[-1]]/base)
    return out
def seg_mult(curve):
    out = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        out.append(float(curve[idx[-1]]/base))
    return out
def mdd(curve):
    ext = np.concatenate([[1.0], curve])
    return float((ext/np.maximum.accumulate(ext)-1).min())
iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk, sort=False).indices.values())
def weekly(curve):
    ext = np.concatenate([[1.0], curve])
    return np.array([ext[g[-1]+1]/ext[g[0]]-1 for g in GROUPS])
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")

ym, segs = yearly_mult(idx_curve), seg_mult(idx_curve)
wk_idx = weekly(idx_curve)
log(f"INDEX000852 source={source} terminal={idx_curve[-1]:.4f} mdd={mdd(idx_curve):.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
    f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in ym.items()) +
    f" wk_n={len(wk_idx)} wk_mean={wk_idx.mean():+.5f} wk_sd={wk_idx.std(ddof=1):.5f} wk_t_vs0={wk_t(wk_idx):.3f}")
results.update(status="ok", index=dict(source=source, rows=int(len(norm)),
    first=str(norm.date.iloc[0]), last=str(norm.date.iloc[-1]),
    nav_terminal=float(idx_curve[-1]), mdd=mdd(idx_curve), segs=segs,
    yearly={str(k): v for k, v in ym.items()}, wk_n=int(len(wk_idx)),
    wk_mean=float(wk_idx.mean()), wk_sd=float(wk_idx.std(ddof=1)), wk_t_vs0=wk_t(wk_idx),
    missing_on_panel_days=len(missing), extra_nonpanel_days=len(extra_in_window),
    base_date=base_date, base_close=float(close_by_date[base_date])),
    head=norm.head(3).to_dict("records"), tail=norm.tail(3).to_dict("records"),
    comparisons={})
for uname in ("odd", "even"):
    for bname in ("proxy", "eqw"):
        bc = bench[(uname, bname)]; yb = yearly_mult(bc)
        diff = wk_idx - weekly(bc)
        # 日收益相关(指数 vs 基准), 同日对齐
        ri = np.diff(np.concatenate([[1.0], idx_curve])) / np.concatenate([[1.0], idx_curve])[:-1]
        rb = np.diff(np.concatenate([[1.0], bc])) / np.concatenate([[1.0], bc])[:-1]
        corr = float(np.corrcoef(ri, rb)[0, 1])
        log(f"COMPARE index vs {uname}_{bname} bench_terminal={bc[-1]:.4f} bench_mdd={mdd(bc):.4f} "
            f"terminal_ratio_index_over_bench={idx_curve[-1]/bc[-1]:.4f} daily_corr={corr:.4f} "
            f"yearly_diff_pp=" + ",".join(f"{y}:{ym[y]-yb[y]:+.4f}" for y in ym) +
            f" wk_excess_mean={diff.mean():+.5f} wk_excess_sd={diff.std(ddof=1):.5f} wk_t={wk_t(diff):.3f} (n={len(diff)})")
        results["comparisons"][f"{uname}_{bname}"] = dict(
            bench_terminal=float(bc[-1]), bench_mdd=mdd(bc),
            terminal_ratio=float(idx_curve[-1]/bc[-1]), daily_corr=corr,
            yearly_diff_pp={str(y): ym[y]-yb[y] for y in ym},
            wk_excess_mean=float(diff.mean()), wk_excess_sd=float(diff.std(ddof=1)),
            wk_t=wk_t(diff), wk_n=int(len(diff)))
log("NOTE 指数口径(价格/全收益)未核实; 基准不扣成本; 代理非中证1000(2555口径); 只对照不升级; 正式过线=0; 执行/滑点/滚动样本外/随机对照未核实")
log("DONE")
json.dump(results, open(f"{HERE}/results.json", "w"), ensure_ascii=False, indent=2)
open(f"{HERE}/output.txt", "w").write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
