#!/usr/bin/env python3
"""Item 246: delisting / long-halt handling audit for cold-pool rule 62 (D+gate lag1).
Baseline engine identical to item 236 / 62 (8 slots, hold 10d, T signal T+1 close buy,
gate entry-day main EQW > 20d MA, r20 top40% & amt20 lowest20% & off60 deepest20%,
real daily isST excluded, price>=3, listed>=120d, exit delayed while halted/limit-down-sealed,
forced exit at window end).
Baseline implicit delist assumption: Cf forward-filled, P flat after last trade, trapped
position exits at window end at 1.0x last close (slot blocked meanwhile).
Sensitivity: for meta-delisted stocks (meta.csv status=0, outDate in 2021-01-04..2026-11-30,
traded at least once in panel), price series P_f drops to f * P[last traded] from the day
after last trade onward, f in {1.0, 0.5, 0.0}. Selection/candidates/exit timing unchanged
(mask/gate use Cf/Rc, not P), so trade sets are identical across f; only proceeds/MTM differ.
MTM haircut timing is ex-post (day after last trade); declared, affects MDD/weekly t only.
Stocks stopped trading without meta delisting record are counted separately, NOT haircut.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz", "data/meta.csv"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_common = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig = base_common & main & (Cf >= 3) & (~ISST)

def make_mask(elig_):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig_[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig_ & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

mask = make_mask(elig)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# ---- delisting / halt universe diagnostics ----
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta["code2"] = meta["code"].str.replace(".", "", regex=False)
mm = meta.set_index("code2")
out_date = [None]*N; status = [None]*N
for i, s in enumerate(syms):
    if s in mm.index:
        status[i] = mm.at[s, "status"]
        od = mm.at[s, "outDate"]
        out_date[i] = od if isinstance(od, str) and od else None
ntraded = traded.sum(0)
last_tr = np.full(N, -1); first_tr = np.full(N, -1)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx): first_tr[i] = idx[0]; last_tr[i] = idx[-1]
delist_meta = np.array([status[i] == "0" and out_date[i] is not None
                        and "2021-01-04" <= out_date[i] <= "2026-11-30" for i in range(N)])
delist_before = np.array([status[i] == "0" and out_date[i] is not None and out_date[i] < "2021-01-04"
                          for i in range(N)])
print(f"UNIV meta_status0={sum(1 for x in status if x=='0')} not_in_meta={sum(1 for x in status if x is None)} "
      f"never_traded_in_panel={int((ntraded==0).sum())}")
print(f"UNIV delist_meta_outDate_in_window={int(delist_meta.sum())} of_which_traded_in_panel={int((delist_meta&(ntraded>0)).sum())} "
      f"delist_before_window={int(delist_before.sum())} of_which_traded_in_panel={int((delist_before&(ntraded>0)).sum())}")
# stopped trading >60 panel days before panel end, not meta-delisted-in-window
stopped = (ntraded > 0) & (last_tr < T-61) & (~delist_meta)
print(f"UNIV stopped_gt60d_before_panel_end_not_meta_delist_window={int(stopped.sum())} "
      f"(status0_before_window={int((stopped&delist_before).sum())}, status1={int(sum(1 for i in np.where(stopped)[0] if status[i]=='1'))}, "
      f"no_meta={int(sum(1 for i in np.where(stopped)[0] if status[i] is None))})")
for i in np.where(stopped)[0]:
    print(f"  STOPPED {syms[i]} status={status[i]} outDate={out_date[i]} last_traded={days[last_tr[i]]} ntraded={int(ntraded[i])}")
# gap last trade -> outDate for delisted
gaps = []
for i in np.where(delist_meta & (ntraded > 0))[0]:
    gaps.append((dt.date.fromisoformat(out_date[i]) - dt.date.fromisoformat(days[last_tr[i]])).days)
gaps = np.array(gaps)
print(f"UNIV delist gap outDate-minus-last_traded_days: n={len(gaps)} median={np.median(gaps):.0f} p90={np.percentile(gaps,90):.0f} max={gaps.max()} min={gaps.min()}")
# long-halt episodes between first and last trade (resumed afterwards by construction)
for thr in (20, 60):
    eps = 0; syms_hit = 0; maxrun_all = 0
    for i in range(N):
        if ntraded[i] == 0: continue
        seg = traded[first_tr[i]:last_tr[i]+1, i]
        # runs of False
        runs = []; cur = 0
        for v in seg:
            cur = 0 if v else cur+1
            if v and cur == 0: pass
            runs.append(cur)
        mx = max(runs) if runs else 0
        maxrun_all = max(maxrun_all, mx)
        # count episodes >=thr: transitions where run reaches thr
        cnt = sum(1 for k in range(len(runs)) if runs[k] == thr)
        eps += cnt; syms_hit += int(cnt > 0)
    print(f"UNIV halt_episodes_ge{thr}d_between_first_last_trade: episodes={eps} syms={syms_hit} share_of_traded_syms={syms_hit/max(int((ntraded>0).sum()),1):.4f} max_run={maxrun_all}")
# candidate / eligible exposure to later-delisted names
cand_win = mask[s0:e0+1]; elig_win = elig[s0:e0+1]
def exposure(win, label):
    tot = int(win.sum())
    dl = int(win[:, delist_meta].sum())
    # outDate within 250 calendar days after signal day
    near = 0
    dl_idx = np.where(delist_meta)[0]
    for i in dl_idx:
        od = dt.date.fromisoformat(out_date[i])
        sig_days = np.where(win[:, i])[0] + s0
        near += sum(1 for t in sig_days if 0 <= (od - dt.date.fromisoformat(days[t])).days <= 250)
    print(f"EXPOSURE {label}: total_days={tot} delist_meta_share={dl/max(tot,1):.5f} ({dl}) outDate_within250d_after_signal={near} share={near/max(tot,1):.5f}")
exposure(elig_win, "eligible_pool")
exposure(cand_win, "candidates62")
print(f"EXPOSURE candidates unique_syms={int((cand_win.sum(0)>0).sum())} delist_meta_unique={int(((cand_win.sum(0)>0)&delist_meta).sum())} "
      f"eligible_unique_syms={int((elig_win.sum(0)>0).sum())} delist_meta_unique={int(((elig_win.sum(0)>0)&delist_meta).sum())}")

# ---- price series under haircut f ----
def make_P(f):
    Pf = P.copy()
    if f < 1.0:
        for i in np.where(delist_meta & (ntraded > 0))[0]:
            if last_tr[i] + 1 < T:
                Pf[last_tr[i]+1:, i] = f * P[last_tr[i], i]
    return Pf

def run(mask_, elig_, Pf, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, record=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm_ = mask_[t-lag] & traded[t] & elig_[t] & ~luS[t]
        idx = np.where(mm_)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = Pf[t, i]/Pf[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
                    if record:
                        trades.append((k, i, ent[j], exd[j], t))
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*Pf[t, i]/Pf[ent[j], i]
            eq[t-s] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin_, mdd=mdd, ntr=ntr, s=s, e=e, trades=trades)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), mdd_med=round(float(np.median(md)), 3),
                ntr=int(np.median(o["ntr"])))

# baseline with trade recording
base = run(mask, elig, make_P(1.0), curve=True, record=True)
tr = base["trades"]
print(f"TRADES pooled_30seeds={len(tr)} per_seed_median={int(np.median(base['ntr']))} unique_syms={len(set(i for _, i, *_ in tr))}")
delays = np.array([t - exd for _, _, _, exd, t in tr])
holds = np.array([t - ent for _, _, ent, _, t in tr])
print(f"TRADES exit_delay_days: median={np.median(delays):.0f} p90={np.percentile(delays,90):.0f} max={delays.max()} "
      f"share_delay_gt0={float((delays>0).mean()):.4f} ge5={float((delays>=5).mean()):.4f} ge10={float((delays>=10).mean()):.4f} "
      f"ge20={float((delays>=20).mean()):.4f} ge60={float((delays>=60).mean()):.4f}")
print(f"TRADES hold_days: median={np.median(holds):.0f} p90={np.percentile(holds,90):.0f} max={holds.max()} extra_slot_days_total={int(delays.sum())} per_seed_mean={delays.sum()/30:.1f}")
# max consecutive non-traded run during holding (ent+1..exit)
def max_halt(i, ent, t):
    seg = traded[ent+1:t+1, i]; cur = mx = 0
    for v in seg:
        cur = 0 if v else cur+1; mx = max(mx, cur)
    return mx
halts = np.array([max_halt(i, ent, t) for _, i, ent, _, t in tr])
for thr in (1, 5, 10, 20, 60):
    print(f"TRADES max_halt_run_ge{thr}d share={float((halts>=thr).mean()):.4f} count={int((halts>=thr).sum())}")
print(f"TRADES max_halt_run max={halts.max()} p99={np.percentile(halts,99):.0f}")
# delisted involvement
tr_delist = [(k, i, ent, exd, t) for k, i, ent, exd, t in tr if delist_meta[i]]
trapped = [(k, i, ent, exd, t) for k, i, ent, exd, t in tr if t == e0 and not traded[t, i]]
trapped_delist = [x for x in trapped if delist_meta[x[1]]]
print(f"TRADES entry_sym_delist_meta_later={len(tr_delist)} share={len(tr_delist)/max(len(tr),1):.5f} unique_syms={len(set(i for _, i, *_ in tr_delist))}")
if tr_delist:
    gaps_e = [(dt.date.fromisoformat(out_date[i]) - dt.date.fromisoformat(days[ent])).days for _, i, ent, _, _ in tr_delist]
    gaps_x = [(dt.date.fromisoformat(out_date[i]) - dt.date.fromisoformat(days[t])).days for _, i, _, _, t in tr_delist]
    print(f"TRADES delist gap_days entry_to_outDate min={min(gaps_e)} median={int(np.median(gaps_e))} exit_to_outDate min={min(gaps_x)} median={int(np.median(gaps_x))}")
    for i, cnt in Counter(i for _, i, *_ in tr_delist).most_common():
        ents = [days[ent] for _, ii, ent, _, _ in tr_delist if ii == i]
        print(f"  DELIST_SYM {syms[i]} trades_pooled={cnt} entry_range={min(ents)}..{max(ents)} outDate={out_date[i]} last_traded={days[last_tr[i]]} last_price={Cf[last_tr[i],i]:.2f}")
halt_syms = Counter(i for (_, i, _, _, _), h in zip(tr, halts) if h >= 5)
for i, cnt in halt_syms.most_common():
    print(f"  HALT_GE5_SYM {syms[i]} trades_pooled={cnt} outDate={out_date[i]} status={status[i]}")
print(f"TRADES trapped_forced_exit_at_window_end_not_traded={len(trapped)} of_which_delist_meta={len(trapped_delist)}")
for k, i, ent, exd, t in trapped:
    print(f"  TRAPPED seed={k} {syms[i]} entry={days[ent]} sched_exit={days[exd]} outDate={out_date[i]} status={status[i]} last_traded={days[last_tr[i]]}")
# entries whose outDate within 60/250d after entry (exited before delisting or not)
for wd in (60, 250):
    cnt = sum(1 for _, i, ent, _, _ in tr if delist_meta[i]
              and 0 <= (dt.date.fromisoformat(out_date[i]) - dt.date.fromisoformat(days[ent])).days <= wd)
    print(f"TRADES outDate_within{wd}d_after_entry={cnt} share={cnt/max(len(tr),1):.5f}")
# longest-delay trades detail
order = np.argsort(-delays)[:10]
for o_ in order:
    k, i, ent, exd, t = tr[o_]
    print(f"  LONGDELAY seed={k} {syms[i]} entry={days[ent]} sched_exit={days[exd]} exit={days[t]} delay={int(delays[o_])} max_halt={int(halts[o_])} outDate={out_date[i]} status={status[i]}")

# ---- sensitivity f in {1, 0.5, 0} : full P2 each ----
for f in (1.0, 0.5, 0.0):
    Pf = make_P(f)
    o = base if f == 1.0 else run(mask, elig, Pf, curve=True)
    seg1 = summ(run(mask, elig, Pf, end="2023-12-29"), 1)
    seg2 = summ(run(mask, elig, Pf, start="2024-01-02"), 1)
    print(f"F={f} costs={{ {', '.join(f'cost{c}: {summ(o,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }} seg2021_23={seg1} seg2024_26={seg2}")
    cur = o["curves"][:, :, 1]; dts = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"F={f} yearly_0.5% med/p10: {yr}")
    lr = np.diff(np.log(np.maximum(np.median(cur, axis=0), 1e-12))); br = mret[o["s"]+1:o["e"]+1]; wk = {}
    for ii, dd in enumerate(dts[1:]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[ii]; wk[key][1] += br[ii]
    keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
    tt, pp = stats.ttest_rel(a, b)
    print(f"F={f} weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
    o_rc = run(elig, elig, Pf)
    print(f"F={f} RANDOM control gated: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")
    print(f"F={f} SELECTION contribution 0.5% med diff: {summ(o,1)['med']-summ(o_rc,1)['med']:.3f}")
    cum = 1.0; parts = {}
    for y in range(2023, 2027):
        oy = run(mask, elig, Pf, start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
        sy = summ(oy, 1); parts[y] = sy; cum *= sy["med"]
    print(f"F={f} ROLLING fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")

bench = float(lvl[e0]/lvl[s0-1]); bpk = np.maximum.accumulate(lvl[s0:e0+1]); bmdd = float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal={bench:.3f} mdd={bmdd:.3f} alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f}")
cand_per_day = mask[s0:e0+1].sum(1)
print(f"CAND mean={cand_per_day.mean():.2f} median={np.median(cand_per_day):.0f} zero_days={int((cand_per_day==0).sum())} window_days={e0-s0+1} elig_mean={elig[s0:e0+1].sum(1).mean():.1f}")
print("TRIALS: 3 haircut factors (1.0/0.5/0.0) x (full+2 segments+4 yearly-rolling+random control), each 30 seeds x 3 costs; no parameter search; trade sets identical across f by construction")
