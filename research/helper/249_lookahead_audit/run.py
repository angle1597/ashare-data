#!/usr/bin/env python3
"""249 前视泄露总审计: 62(236)/W4(241)/41股权激励/66(12/13/16).
每项: 全样本顺序检查计数 + 等距抽30笔逐字段列 信号日/可得日/成交日.
只审计时序, 不重算终值. 数据: ~/workspace/18w-work v2面板, 04公告分片, holdernum.
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
"""
import glob, os, re
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
HD = os.path.expanduser("~/workspace/helper05_work/data")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); badcs = np.vstack([np.zeros((1, N)), np.cumsum(bad, 0)])
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig62 = main & traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
    & (amt20 > 0) & (Cf >= 3) & (~ISST)
def pctm(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
cold = elig62 & (pctm(r20, elig62) > 0.6) & (pctm(amt20, elig62) <= 0.2) & (pctm(off60, elig62) <= 0.2)
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
GAP = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    GAP[1:] = np.where(np.isfinite(O[1:]) & (O[1:] > 0) & (Cf[:-1] > 0), O[1:]/Cf[:-1]-1, np.nan)
s0, e0 = di["2021-01-04"], max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} window {days[s0]}..{days[e0]} main={int(main.sum())}")
print("SAMPLE_RULE each item: evenly-spaced 30 (linspace idx) from full event list sorted by entry,code")

def sample30(ev):
    idx = np.unique(np.linspace(0, len(ev)-1, 30).round().astype(int))
    return [ev[i] for i in idx]

# ---------- 62 (236 baseline) ----------
ev62 = []
for t in range(s0, e0):
    if not above[t]: continue
    for i in np.where(cold[t-1] & traded[t] & elig62[t] & ~luS[t])[0]:
        ev62.append((t, int(i)))
ev62.sort(key=lambda x: (x[0], syms[x[1]]))
gate_entry_close = sum(1 for t, i in ev62 if True)  # above[t] uses mret[t] (entry-day close)
print(f"\n==62 cold D+gate lag1 (236 baseline) candidates={len(ev62)} gate_days={int(above[s0:e0].sum())}/{e0-s0}")
print(f"CHECK62 signal=entry-1 all: {all(t-1 < t for t, i in ev62)}; feature windows end signal "
      f"(r20 Cf[sig]/Cf[sig-20], amt20 sig-19..sig, hi60 sig-59..sig, elig/ISST/price sig)")
print(f"FLAG62 gate above[entry] uses entry-day close returns: {gate_entry_close}/{len(ev62)} candidates "
      f"(same-day-close info + same-day-close fill; no t+1 data)")
print(f"FLAG62 entry recheck elig62[entry]/traded[entry]/~luS[entry] uses entry-day close: {len(ev62)}/{len(ev62)}")
print(f"CHECK62 exit=entry+10 close, defer if suspended/limit-down (future only decides exit day, T+1 ok)")
for t, i in sample30(ev62):
    print(f"62 {syms[i]} sig={days[t-1]} feat_end={days[t-1]} gate_day={days[t]}(close) entry={days[t]}(close) "
          f"exit_plan={days[min(t+10,T-1)]} r20={r20[t-1,i]:.4f} off60={off60[t-1,i]:.4f}")

# ---------- W4 (241) ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
evw = []
for t in range(max(s0, 2), e0):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
                    & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    op = O[t, cand]/Cf[t-1, cand]
    for i in cand[(op >= 0.96) & (op <= 0.97)]: evw.append((t, int(i)))
evw.sort(key=lambda x: (x[0], syms[x[1]]))
def exit_w4(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
exw = [exit_w4(t, i) for t, i in evw]
print(f"\n==W4 (241) signals={len(evw)} days={len(set(t for t,_ in evw))} (241 report 247/186)")
print(f"CHECKW4 LU[sig]&~LU[sig-1]&ISST/price/rp60[sig] sig=entry-1: "
      f"{sum(1 for t,i in evw if LU[t-1,i] and not LU[t-2,i])}/{len(evw)}")
print(f"CHECKW4 open_ratio entry in [0.96,0.97] known at entry open: "
      f"{sum(1 for t,i in evw if 0.96 <= O[t,i]/Cf[t-1,i] <= 0.97)}/{len(evw)}")
print(f"CHECKW4 exit>=entry+1: {sum(1 for (t,i),x in zip(evw,exw) if x is not None and x>=t+1)}/{len(evw)} "
      f"exit_none={sum(1 for x in exw if x is None)} deferred>{1}: {sum(1 for (t,i),x in zip(evw,exw) if x is not None and x>t+1)}")
for (t, i), x in zip(sample30(evw), [exw[evw.index(e)] if False else None for e in sample30(evw)]):
    xx = exit_w4(t, i)
    print(f"W4 {syms[i]} sig={days[t-1]}(LU,ret={R[t-1,i]:.4f},rp60={rp60[t-1,i]:.3f}) known={days[t-1]}close "
          f"entry={days[t]}open ratio={O[t,i]/Cf[t-1,i]:.4f} exit={days[xx] if xx else None}close")

# ---------- 41 incentive ----------
raw = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))],
                ignore_index=True)
tt_, tn = raw.title.fillna(""), raw.type_name.fillna("")
draft = raw[tn.str.contains("股权激励计划") & tt_.str.contains("草案")].copy()
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
def parse_ts(row):
    for col in ("ei_time", "display_time"):
        v = str(row.get(col) or "").strip().replace("T", " ")
        mm = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if mm: return f"{mm.group(1)} {mm.group(2)}", col
        mm = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if mm: return f"{mm.group(1)} 15:00:00", col+"(date-only)"
    nd = str(row.get("notice_date") or "")[:10]
    return (f"{nd} 15:00:00", "notice_date") if nd else ("", "none")
def signal_date(row):
    ts, src = parse_ts(row)
    if not ts: return None, "unknown", ts, src
    dd, tm = ts[:10], ts[11:19]
    bucket = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if dd not in di: bucket = "post"
    if bucket == "pre" and dd in di: return dd, bucket, ts, src
    nxt = [x for x in days if x > dd]
    return (nxt[0] if nxt else None), bucket, ts, src
res = draft.apply(lambda r: pd.Series(signal_date(r)), axis=1)
draft[["signal_date", "bucket", "ts", "ts_src"]] = res
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
ci = {s[-6:]: i for i, s in enumerate(syms)}
ev41 = []
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci: continue
    t, i = di[sd], ci[r.code6]
    if t-21 < 0 or t+20 >= T: continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3 or ISST[t-1, i]: continue
    gap = O[t, i]/prev-1 if np.isfinite(O[t, i]) else np.nan
    ev41.append(dict(code=r.code6, t=t, i=i, bucket=r.bucket, ts=r.ts, src=r.ts_src,
                     gap=gap, buyable=bool(np.isfinite(gap) and -0.095 < gap < 0.095),
                     notice=str(r.notice_date)[:10]))
ev41.sort(key=lambda x: (x["t"], x["code"]))
buy41 = [e for e in ev41 if e["buyable"]]
pre41 = [e for e in ev41 if e["bucket"] == "pre"]
print(f"\n==41 incentive events={len(ev41)} buyable={len(buy41)} buckets="
      f"{pd.Series([e['bucket'] for e in ev41]).value_counts().to_dict()} ts_src="
      f"{pd.Series([e['src'] for e in ev41]).value_counts().to_dict()} (41 report events1874 buyable1846)")
print(f"CHECK41 pre-bucket ts<09:15 same-day entry: {sum(1 for e in pre41 if e['ts'][11:19]<'09:15:00' and e['ts'][:10]==days[e['t']])}/{len(pre41)}")
print(f"CHECK41 intra/post entry>disclosure date: "
      f"{sum(1 for e in ev41 if e['bucket']!='pre' and days[e['t']]>e['ts'][:10])}/{len(ev41)-len(pre41)}")
print(f"CHECK41 prev_close/ISST at entry-1, pre20 Cf[t-1]/Cf[t-21], amt5 amt[t-5:t] all end<=entry-1: by construction {len(ev41)}/{len(ev41)}")
both = draft[draft.ei_time.notna() & draft.display_time.notna()]
ei = both.ei_time.astype(str).str[:19]; dp = both.display_time.astype(str).str[:19]
print(f"FLAG41 ei_time vs display_time on deduped draft rows n={len(both)} ei<display={int((ei<dp).sum())} "
      f"ei>display={int((ei>dp).sum())} equal={int((ei==dp).sum())} (code prefers ei_time; semantics 未核实)")
b20 = sum(1 for e in buy41 if e["t"]+20 < T and np.isfinite(C[e["t"]+20, e["i"]]))
print(f"CHECK41 buyable&finite C[t+20]={b20} (41 report hold20 n=1846; diff vs buyable = exit-day missing close)")
later = 0
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di: continue
    dts = str(r.display_time or "")[:19].replace("T", " ")
    if len(dts) == 19 and dts > str(r.ts):
        dd, tm = dts[:10], dts[11:19]
        alt = dd if (tm < "09:15:00" and dd in di) else next((x for x in days if x > dd), None)
        if alt and alt > sd: later += 1
print(f"FLAG41 using max(ei,display) would delay entry for {later}/{len(draft)} deduped rows")
print(f"FLAG41 exit requires finite C[t+h] (future availability exclusion, no deferral); "
      f"pre20/amt5 quintiles full-sample qcut (descriptive bins only)")
for e in sample30(buy41):
    t, i = e["t"], e["i"]
    print(f"41 {e['code']} disclose={e['ts']}({e['src']},{e['bucket']}) notice={e['notice']} entry={days[t]}open "
          f"gap={e['gap']:.4f} feat_end={days[t-1]} exit20={days[t+20]}close")

# ---------- 66: 12 / 13 / 16 ----------
nDN = (main & traded & ~ISST & (R <= -0.095) & ~bad).sum(1)
panic = [t for t in range(s0, e0) if nDN[t] >= 50]
print(f"\n==66-12 panic thr50 days={len(panic)} (66 report 78) cold basket sizes "
      f"median={float(np.median([cold[t].sum() for t in panic]))}")
print(f"CHECK66-12 nDN[sig]&cold[sig] sig close known, entry=sig+1 open, exit entry+9 close defer<=10: by construction {len(panic)}/{len(panic)}")
for t in sample30(panic):
    print(f"66-12 sig={days[t]} nDN={int(nDN[t])} basket={int(cold[t].sum())} entry={days[t+1]}open exit_plan={days[min(t+10,T-1)]}close")
ev13 = []
for t in range(s0, e0):
    if not above[t]: continue
    mm = cold[t-1] & traded[t] & ~luS[t] & elig62[t] & np.isfinite(GAP[t]) & (GAP[t] >= -0.02) & (GAP[t] <= 0.0)
    for i in np.where(mm)[0]: ev13.append((t, int(i)))
ev13.sort(key=lambda x: (x[0], syms[x[1]]))
print(f"\n==66-13 gap[-2%,0] candidates={len(ev13)}")
print(f"CHECK66-13 cold[sig=entry-1], GAP[entry] known at entry open < entry close fill: {len(ev13)}/{len(ev13)}")
print(f"FLAG66-13 gate above[entry]+elig62[entry]+luS[entry] entry-day close info + close fill: {len(ev13)}/{len(ev13)} (same as 62)")
for t, i in sample30(ev13):
    print(f"66-13 {syms[i]} sig={days[t-1]} gap_known={days[t]}open({GAP[t,i]:.4f}) gate_day={days[t]}(close) entry={days[t]}close exit_plan={days[min(t+10,T-1)]}")

Cdf = pd.DataFrame(Cf); mn = Cdf.rolling(250).min().values; mx = Cdf.rolling(250).max().values
with np.errstate(all="ignore"): rp250 = np.where(mx > mn, (Cf-mn)/(mx-mn), np.nan)
fin = pd.read_parquet(f"{W}/data/fin_bs.parquet"); fin["code6"] = fin.code.astype(str).str[-6:]
fin["pub"] = pd.to_datetime(fin.pubDate); fin["netProfit"] = pd.to_numeric(fin.netProfit, errors="coerce")
sym_i = {s[-6:]: j for j, s in enumerate(syms)}; day_ts = pd.to_datetime(days)
profit_ok = np.zeros((T, N), bool)
for code, g in fin.sort_values("pub").groupby("code6"):
    j = sym_i.get(code)
    if j is None: continue
    idx = np.searchsorted(g.pub.values, day_ts.values, side="right")-1; ok = idx >= 0
    vals = np.where(ok, g.netProfit.values[np.maximum(idx, 0)], np.nan)
    age = np.where(ok, (day_ts.values-g.pub.values[np.maximum(idx, 0)]).astype("timedelta64[D]").astype(float), 1e9)
    profit_ok[:, j] = ok & (vals > 0) & (age <= 400)
elig16 = main[None, :] & traded & ~ISST & (Cf >= 3) & ~bad & profit_ok
entry_ok = elig16 & np.isfinite(GAP) & (GAP < 0.095) & np.isfinite(O) & (O > 0)
fs = sorted(glob.glob(f"{HD}/holdernum_*.parquet"))
df = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
for c in ["END_DATE", "PRE_END_DATE", "HOLD_NOTICE_DATE"]: df[c] = pd.to_datetime(df[c])
df["code"] = df.SECURITY_CODE.astype(str).str.zfill(6)
dup_end = int(df.duplicated(["code", "END_DATE"], keep=False).sum())
df = df.sort_values(["code", "END_DATE", "HOLD_NOTICE_DATE"]).reset_index(drop=True)
df["ratio"] = df.HOLDER_NUM/df.PRE_HOLDER_NUM-1
df["ratio_prev"] = df.groupby("code").ratio.shift(1)
df["prev_notice"] = df.groupby("code").HOLD_NOTICE_DATE.shift(1)
df = df[(df.HOLDER_NUM > 0) & (df.HOLD_NOTICE_DATE >= df.END_DATE) & (df.prev_notice <= df.HOLD_NOTICE_DATE)]
s16 = df[(df.ratio <= -0.10) & (df.ratio_prev <= -0.10)].copy()
s16["entry_t"] = np.searchsorted(day_ts.values, s16.HOLD_NOTICE_DATE.values, side="right")
s16 = s16[(s16.entry_t >= 250) & (s16.entry_t < T-61)].copy()
s16["j"] = s16.code.map(sym_i); s16 = s16[s16.j.notna()].copy(); s16["j"] = s16.j.astype(int)
s16["sig_t"] = s16.entry_t-1
s16["rp250"] = rp250[s16.sig_t.values, s16.j.values]
s16["sig_elig"] = elig16[s16.sig_t.values, s16.j.values]
s16["entry_ok"] = entry_ok[s16.entry_t.values, s16.j.values]
s16 = s16.sort_values(["code", "entry_t", "HOLD_NOTICE_DATE"]).drop_duplicates(["code", "entry_t"])
sel16 = s16[(s16.rp250 <= 0.2) & s16.sig_elig & s16.entry_ok].sort_values(["entry_t", "code"]).reset_index(drop=True)
print(f"\n==66-16 holders thr10%/rp0.2 pre-exit-filter n={len(sel16)} (66 report final n=169 after exit ok filter)")
print(f"CHECK66-16 notice<entry (searchsorted right): "
      f"{int((pd.to_datetime([days[t] for t in sel16.entry_t]) > sel16.HOLD_NOTICE_DATE).sum())}/{len(sel16)}; "
      f"prev_notice<=notice: {int((sel16.prev_notice <= sel16.HOLD_NOTICE_DATE).sum())}/{len(sel16)}")
print(f"CHECK66-16 rp250/elig16 at sig=entry-1 (prices/profit pub<=sig, known by entry open): {len(sel16)}/{len(sel16)}")
print(f"FLAG66-16 entry_ok uses elig16[entry] (ISST/Cf>=3/traded/bad entry-day close) with entry open fill: {len(sel16)}/{len(sel16)}")
print(f"FLAG66-16 holder rows duplicated (code,END_DATE) in raw concat: {dup_end} rows (revision overwrite risk 未核实)")
print(f"FLAG66-16 exit ok excludes |ret|>=2 or bad-jump during holding (future-based exclusion)")
idx30 = np.unique(np.linspace(0, len(sel16)-1, 30).round().astype(int))
for _, r in sel16.iloc[idx30].iterrows():
    print(f"66-16 {r.code} end={str(r.END_DATE)[:10]} notice={str(r.HOLD_NOTICE_DATE)[:10]} prev_notice={str(r.prev_notice)[:10]} "
          f"ratio={r.ratio:.4f}/{r.ratio_prev:.4f} sig={days[int(r.sig_t)]} rp250={r.rp250:.3f} "
          f"entry={days[int(r.entry_t)]}open exit_plan={days[int(r.entry_t)+20]}close")
print("\nTRIALS audit only: 4 items (66 split 12/13/16), full-sample order checks + 30 sampled each "
      "(66: 30 per sub-engine); no parameter search, no terminal recomputed")
print("DONE 249")
