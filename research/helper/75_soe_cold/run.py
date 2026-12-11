#!/usr/bin/env python3
"""HELPER_TODO #75 SOE/central-SOE theme in main-board cold pool (62-deep D+gate lag1).

Pre-declared (before running):
 Mechanism: SOE reform / central-SOE market-cap management (市值管理考核) gives cold,
  neglected state-controlled names a policy bid / valuation-repair channel that private
  cold names lack; neglect means the policy premium is not fully priced. Money from
  impatient sellers. Failure regime: policy theme fades, SOE value traps (low ROE,
  restructuring uncertainty), small-cap liquidity crunch; central-SOE names are mostly
  large caps so cold-pool overlap may be thin.
 Identity: no local PIT controller-nature data, no akshare; eastmoney F10/xuangu expose
  no enterprise-nature field (probed 2026-12-11). First attempt, semi-annual rank-1
  holder-name keyword proxy (RPT_F10_EH_HOLDERS, PIT by disclosure deadline), captured
  only 1.6-2.1% of main board and 0.28% of cold candidate-days (group-company-held SOEs
  missed; ONLY_SOE 4 trades) -> untestable, kept as funnel evidence only.
  Identity used = eastmoney F10 actual controller (sjkzr) CURRENT snapshot fetched
  2026-12-11 for the 918 distinct cold-candidate codes, keyword-classified ex ante:
   CENTRAL: controller contains 国务院 / 中华人民共和国财政部
   STATE:   CENTRAL or contains 国有资产监督管理委员会/管理局 / 国资委 / 国有资本 /
            国有资产经营 / 国有控股 / 国有资产投资 / 国有资产 / 国资 / 人民政府 / 财政厅 / 财政局
   LOCAL = STATE and not CENTRAL. STRICT variant: 国务院/国有资产监督管理委员会/国资委/人民政府.
  NON-PIT main limitation: historical controller changes 未核实 (a name state-controlled
  today may not have been in 2021 and vice versa); missing/delisted treated non-state.
 Arms (all: 62-deep cold mask, K=8, hold10, lag1 T+1 close buy, gate MA20, 30 seeds):
  BASE      cold, random fill (must reproduce 2.5349 @0.5%)
  PRI_SOE   cold, STATE candidates fill free slots first, then rest (primary)
  ONLY_SOE  cold AND STATE only (independent basket)
  PRI_CENT  cold, CENTRAL first; PRI_LOCAL cold, LOCAL first; ONLY_CENT cold AND CENTRAL
 Variants (counted): PRI_SOE hold5 / hold20, PRI_SOE_STRICT keyword set, costs
  0.25/0.5/1% same sims, excl-best-5%-trades mean.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (~/workspace/18w-work); controller cache controller_cache.csv in this dir (fetch_controller.py), refetched
 from eastmoney F10 if absent (403/429 -> raise, stop, no retry storm).
"""
import json, os, gzip, datetime as dt, urllib.parse, urllib.request, time
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(OUT, "soe_holders_cache.csv")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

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
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)   # 62-deep D: 0.4/0.2/0.2
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f})")
code6_of_col = [x[-6:] for x in syms]; col_of_code6 = {c: i for i, c in enumerate(code6_of_col)}

# ---------- SOE identity: actual-controller current snapshot (non-PIT) ----------
# Amendment after funnel check (disclosed): rank-1 holder keyword proxy captured only
# 1.6-2.1% of main board / 0.28% of cold candidate-days (group-company-held SOEs missed;
# ONLY_SOE had 4 trades) -> untestable. Identity therefore = eastmoney F10 actual
# controller (sjkzr) CURRENT snapshot (fetched 2026-12-11) for the 918 distinct
# cold-candidate codes, classified by controller-name keywords fixed ex ante.
# NON-PIT: historical controller changes 未核实; survivorship: delisted candidates may
# have no F10 page (counted as missing, treated non-state). This is the main limitation.
CTRL_CACHE = os.path.join(OUT, "controller_cache.csv")
cand_codes = [code6_of_col[i] for i in np.where(mask[s:e+1].any(0))[0]]
print(f"FUNNEL distinct cold candidate codes={len(cand_codes)}")
if not os.path.exists(CTRL_CACHE):
    import urllib.error
    rows = []
    for code in cand_codes:
        mkt = "SH" if code[0] == "6" else "SZ"
        url = f"https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/PageAjax?code={mkt}{code}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                                   "Referer": "https://emweb.securities.eastmoney.com/"})
        with urllib.request.urlopen(req, timeout=20) as r: raw = r.read()
        if raw[:2] == b"\x1f\x8b": raw = gzip.decompress(raw)
        dd = json.loads(raw)
        sj = dd.get("sjkzr") or []
        rows.append(dict(code=code, controller=sj[0].get("HOLDER_NAME") if sj else None))
        time.sleep(0.2)
    pd.DataFrame(rows).to_csv(CTRL_CACHE, index=False)
ctrl = pd.read_csv(CTRL_CACHE, dtype={"code": str})
ctrl["controller"] = ctrl.controller.fillna("")
print(f"FUNNEL controller rows={len(ctrl)} missing={int((ctrl.controller=='').sum())} "
      f"coverage_of_candidates={ctrl.code.isin(cand_codes).mean():.4f}")
CENT_KW = ("国务院", "中华人民共和国财政部")
STATE_KW = CENT_KW + ("国有资产监督管理委员会", "国有资产监督管理局", "国资委", "国有资本",
                      "国有资产经营", "国有控股", "国有资产投资", "人民政府", "财政厅", "财政局",
                      "国有资产", "国资")
NARROW_KW = ("国务院", "国有资产监督管理委员会", "国资委", "人民政府")
def classify(name, kws): return any(k in str(name) for k in kws)
ctrl["is_cent"] = ctrl.controller.map(lambda x: classify(x, CENT_KW))
ctrl["is_state"] = ctrl.controller.map(lambda x: classify(x, STATE_KW))
ctrl["is_narrow"] = ctrl.controller.map(lambda x: classify(x, NARROW_KW))
print(f"CLASS candidates: n={len(ctrl)} state={int(ctrl.is_state.sum())} ({ctrl.is_state.mean():.3f}) "
      f"cent={int(ctrl.is_cent.sum())} local={int((ctrl.is_state & ~ctrl.is_cent).sum())} narrow={int(ctrl.is_narrow.sum())}")
print("SAMPLE state controllers:", ctrl[ctrl.is_state].controller.value_counts().head(10).to_dict())
print("SAMPLE cent controllers:", ctrl[ctrl.is_cent].controller.value_counts().head(10).to_dict())
grp = ctrl[(~ctrl.is_state) & ctrl.controller.str.contains("集团", na=False)]
print(f"DIAG nonstate controller contains 集团 (possible missed group-held SOE, 未核实): n={len(grp)} sample={grp.controller.value_counts().head(8).to_dict()}")
print("SAMPLE nonstate controllers:", ctrl[~ctrl.is_state].controller.value_counts().head(10).to_dict())
def build_matrix(col):
    M = np.zeros((T, N), bool)
    for code, val in zip(ctrl.code, ctrl[col]):
        j = col_of_code6.get(code)
        if j is not None and val: M[:, j] = True
    return M
STATE = build_matrix("is_state"); CENT = build_matrix("is_cent"); NARROW = build_matrix("is_narrow")
LOCAL = STATE & ~CENT
for tag, M in (("STATE", STATE), ("CENT", CENT), ("LOCAL", LOCAL), ("NARROW", NARROW)):
    cw, ew = mask[s:e+1], elig[s:e+1]
    print(f"SHARE {tag}: cold_cand_days={int(cw.sum())} share_in_cold={float(M[s:e+1][cw].mean()):.4f} "
          f"per_day_in_cold={float((M[s:e+1]&cw).sum()/(e-s+1)):.2f} share_in_elig={float(M[s:e+1][ew].mean()):.4f}")
    for y in range(2021, 2027):
        tt = [t for t in range(s, e+1) if days[t][:4] == str(y)]
        if mask[tt].sum(): print(f"SHARE {tag} {y}: cold_cand={int(mask[tt].sum())} share={float(M[tt][mask[tt]].mean()):.4f} per_day={float((M[tt]&mask[tt]).sum()/len(tt)):.2f}")

# ---------- slot engine (62-deep + priority tier), same as helper-74 ----------
def run(mask_=None, prio=None, K=8, Hd=10, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; cand_hi = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
            cand_hi[t] = prio[t-1, idx] if prio is not None else np.zeros(len(idx), bool)
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold_ = [-1]*K; ent = [0]*K; exd = [0]*K
        hi_flag = [False]*K
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold_[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + (r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r), hi=bool(hi_flag[j]),
                                   state=bool(STATE[ent[j]-1, i]), cent=bool(CENT[ent[j]-1, i]),
                                   amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else np.nan))
                    hold_[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold_[j] < 0]
                if free:
                    held = set(h for h in hold_ if h >= 0)
                    keep = [q for q, i in enumerate(cands[t]) if i not in held]
                    cl = [int(cands[t][q]) for q in keep]; hi = [bool(cand_hi[t][q]) for q in keep]
                    hi_list = [i for i, h in zip(cl, hi) if h]; lo_list = [i for i, h in zip(cl, hi) if not h]
                    if prio is not None: rng.shuffle(hi_list); rng.shuffle(lo_list)
                    pick = (hi_list + lo_list)[:len(free)] if prio is not None else list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold_[j] = i; ent[j] = t; exd[j] = t+Hd
                        hi_flag[j] = bool(prio[t-1, i]) if prio is not None else bool(STATE[t-1, i])
            v = cap.copy()
            for j in range(K):
                if hold_[j] >= 0: v[j] = cap[j]*(1 + (P[t, hold_[j]]/P[ent[j], hold_[j]]-1))
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold_ if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med),4), p10=round(float(np.percentile(f,10)),4),
                p90=round(float(np.percentile(f,90)),4), cagr=round(float(med**(1/o["yrs"])-1),4),
                mdd_med=round(float(np.median(md)),4), ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)),4), round(float(np.percentile(rr,10)),4))
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0+1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if not len(idx): continue
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1),4); prev = v
    return dict(fin=round(float(lv[-1]),4), mdd=round(float((lv/pk-1).min()),4), by_year=by)
def weekly_series(vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(vals)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_ttest(o, ci=1, other=None):
    cur = np.median(o["curves"][:, :, ci], axis=0); keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}
        dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly_series(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),5), t=round(float(t),3), p=round(float(p),4))

RES = {}
ARMS = {
 "BASE":      dict(),
 "PRI_SOE":   dict(prio=STATE),
 "ONLY_SOE":  dict(mask_=mask & STATE),
 "PRI_CENT":  dict(prio=CENT),
 "PRI_LOCAL": dict(prio=LOCAL),
 "ONLY_CENT": dict(mask_=mask & CENT),
 "PRI_SOE_STRICT": dict(prio=NARROW),
 "PRI_SOE_H5":  dict(prio=STATE, Hd=5),
 "PRI_SOE_H20": dict(prio=STATE, Hd=20),
}
runs = {}
for tag, kw in ARMS.items():
    o = run(curve=True, collect=2, **kw); runs[tag] = o
    tr = pd.DataFrame(o["trades"])
    rec = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01))}
    rec["yearly_0.5%"] = yearly(o, 1)
    rec["seg_2021-23"] = summ(run(end="2023-12-29", **kw), 1)
    rec["seg_2024-26"] = summ(run(start="2024-01-02", **kw), 1)
    rec["weekly_t_vs_bench"] = weekly_ttest(o, 1)
    rec["state_trade_share"] = round(float(tr.state.mean()),4) if len(tr) else None
    rec["cent_trade_share"] = round(float(tr.cent.mean()),4) if len(tr) else None
    rec["trade_mean_net05"] = round(float((tr.r-0.005).mean()),5) if len(tr) else None
    rec["trade_win_net05"] = round(float(((tr.r-0.005) > 0).mean()),4) if len(tr) else None
    if len(tr):
        q95 = tr.r.quantile(0.95)
        rec["trade_mean_net05_excl_best5pct"] = round(float((tr[tr.r <= q95].r-0.005).mean()),5)
    if len(tr) and tr.state.any() and (~tr.state).any():
        rec["state_mean_net05"] = round(float((tr[tr.state].r-0.005).mean()),5)
        rec["nonstate_mean_net05"] = round(float((tr[~tr.state].r-0.005).mean()),5)
        rec["state_win"] = round(float(((tr[tr.state].r-0.005) > 0).mean()),4)
        rec["nonstate_win"] = round(float(((tr[~tr.state].r-0.005) > 0).mean()),4)
    rec["entry_amt_med_cny"] = int(tr.amt_en.median()) if len(tr) else None
    rec["avg_slot_fill"] = round(float(np.median(o["expo"], axis=0).mean()),4)
    RES[tag] = rec
    print(f"ARM {tag}: {rec}", flush=True)
    if len(tr):
        tr.assign(entry_day=[days[t] for t in tr.ent], exit_day=[days[t] for t in tr.ex],
                  code=[code6_of_col[i] for i in tr.i]).to_csv(f"{OUT}/trades_{tag}.csv", index=False)
    else:
        pd.DataFrame(columns=["seed","ent","ex","i","r","entry_day","code"]).to_csv(f"{OUT}/trades_{tag}.csv", index=False)

print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
for a in ("PRI_SOE","ONLY_SOE","PRI_CENT","PRI_LOCAL","ONLY_CENT","PRI_SOE_STRICT"):
    print(f"WEEKLY-T {a} vs BASE: {weekly_ttest(runs[a], 1, other=runs['BASE'])}")
rc = run(mask_=elig, curve=True)
print(f"RANDOM-CONTROL gated elig: cost0.005={summ(rc,1)} weekly_t_base_vs_random={weekly_ttest(runs['BASE'],1,other=rc)} weekly_t_pri_soe_vs_random={weekly_ttest(runs['PRI_SOE'],1,other=rc)}")

# event layer: all cold candidates, 10d forward return from T+1 close, by state flag (signal day)
ev = []
for t in range(s, e-11):
    if not above[t+1]: continue
    idx = np.where(mask[t] & traded[t+1] & ~luS[t+1] & elig[t+1])[0]
    for i in idx:
        ev.append((days[t], code6_of_col[i], bool(STATE[t,i]), bool(CENT[t,i]), float(P[t+11,i]/P[t+1,i]-1)))
ev = pd.DataFrame(ev, columns=["sig_day","code","state","cent","r10"])
for nm, g in (("all",ev),("state",ev[ev.state]),("nonstate",ev[~ev.state]),("cent",ev[ev.cent]),("local",ev[ev.state&~ev.cent])):
    if len(g): print(f"EVENT {nm}: n={len(g)} days={g.sig_day.nunique()} mean_r10_net05={g.r10.mean()-0.005:.5f} median={g.r10.median()-0.005:.5f} win={float(((g.r10-0.005)>0).mean()):.4f}")
ev.to_csv(f"{OUT}/events_cold.csv", index=False)

grid = tuple(round(0.001*i,4) for i in range(0,31))
def breakeven(kw, target=1.0):
    o = run(costs=grid, **kw); vals = np.array([np.median(o["fin"][:,ci]) for ci in range(len(grid))])
    for i in range(len(grid)-1):
        if (vals[i]-target)*(vals[i+1]-target) <= 0 and vals[i] != vals[i+1]:
            return round(float(grid[i]+(target-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4)
    return None
for tag in ("BASE","PRI_SOE","ONLY_SOE"):
    print(f"BREAKEVEN {tag}: med=1 at cost {breakeven(ARMS[tag])} med=bench({bench_stats()['fin']}) at {breakeven(ARMS[tag], bench_stats()['fin'])}")
for tag in ("PRI_SOE","ONLY_SOE"):
    cur = np.median(runs[tag]["curves"][:, :, 1], axis=0); dd = np.array(days[s:e+1])
    months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
    for mo in months:
        idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
    print(f"CONCENTRATION {tag}: total_log={tot:.4f} top3={[(a,round(b,4)) for a,b in top3]} share={sum(b for _,b in top3)/tot:.4f} terminal_wo_top3={np.exp(tot-sum(b for _,b in top3)):.4f} pos_months={sum(1 for v in lm.values() if v>0)}/{len(months)} worst_month={min(lm.items(), key=lambda kv: kv[1])}")
for tag in ("BASE","PRI_SOE","ONLY_SOE"):
    yrs = {}
    for y in (2024,2025,2026):
        yrs[y] = summ(run(start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30", **ARMS[tag]), 1)
    print(f"ROLLING-FIXED {tag} standalone years (empty start, no param selection): {yrs}")
# best/worst 10 trades, primary arm, seed0..all seeds pooled dedup by entry+code (median r same)
tr = pd.DataFrame(runs["PRI_SOE"]["trades"])
tr["entry_day"] = [days[t] for t in tr.ent]; tr["code"] = [code6_of_col[i] for i in tr.i]
trd = tr.drop_duplicates(["entry_day","code"]).sort_values("r")
print("WORST10 PRI_SOE:", trd.head(10)[["entry_day","code","r","state","cent"]].to_dict("records"))
print("BEST10 PRI_SOE:", trd.tail(10)[["entry_day","code","r","state","cent"]].to_dict("records"))
print("TRIALS: 9 arms (BASE/PRI_SOE/ONLY_SOE/PRI_CENT/PRI_LOCAL/ONLY_CENT/PRI_SOE_STRICT/PRI_SOE_H5/PRI_SOE_H20) x 3 costs same sims, 30 seeds; segments/years/breakeven/event-layer are re-slices; cold-pool definition inherited from prior ~15000-set search (62), not re-searched here; keyword sets fixed ex ante, 2 sets tried (main/narrow)")
json.dump(RES, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
pd.DataFrame([dict(arm=k, med025=v["cost0.0025"]["med"], med05=v["cost0.005"]["med"], p10_05=v["cost0.005"]["p10"],
                   p90_05=v["cost0.005"]["p90"], med1=v["cost0.01"]["med"], mdd05=v["cost0.005"]["mdd_med"],
                   ntr=v["cost0.005"]["ntr"], seg21_23=v["seg_2021-23"]["med"], seg24_26=v["seg_2024-26"]["med"],
                   wk_t_bench=v["weekly_t_vs_bench"]["t"], state_share=v["state_trade_share"]) for k,v in RES.items()]).to_csv(f"{OUT}/summary.csv", index=False)
print("DONE")
