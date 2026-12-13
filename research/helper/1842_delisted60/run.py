#!/usr/bin/env python3
"""1842 delisted-stock pre-60d behavior in frozen 62 single-ticket cold mask.
Engine/elig/mask/run_one copied from helper-1707-1213/1765_task/run.py
(half_setup(None), cold_cands, run_one flat/real_lot). Description only:
no rule, no threshold scan, no passing verdict (292, no split-half).
Definitions (panel-based, primary):
  traded = finite C & V>0. last_td[i] = last traded index in full panel
  (panel ends 2026-12-08; strategy window ends e0=2026-11-30).
  GONE (disappeared/delisted candidate): main & ever traded &
    last_td <= e0-60, i.e. no trade in final 60 trading days of window
    [e0-59, e0] and none in the 6 panel days after e0 either (by last_td
    definition over full panel). Long suspension >60td to sample end is
    indistinguishable from delisting in-panel -> cross-checked vs
    data/meta.csv outDate/status (auxiliary, provenance unverified).
  TAIL (unverified): main & ever traded & e0-60 < last_td < e0
    (stopped trading inside final 60td, still absent at e0; could be
    suspension or delisting in progress, unverified).
  ALIVE: last_td >= e0. NEVER: main & never traded in panel.
Signals: mask day d in [s0-1, e0-1] (signal for entry d+1); also
  candidate exposure = cands[t] membership (gate open, mask[t-1],
  traded[t] & elig[t]) for t in [s0, e0). within60: 0<=last_td-d<=60.
Buys: seeds 0-29, flat 0.5% roundtrip (anchor 2.3442) + real_lot
  1w slip0.1% (anchor 2.4260) count check. Per-trade net log =
  log(1+r-0.005), r=P[ex]/P[ent]-1 (engine forward-filled P: after
  last trade price is frozen, so a delisting write-off below last
  price is NOT in r). Counterfactual: replace GONE/TAIL trades by
  cash (factor 1) sequentially -> terminal ratio, accounting only.
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"window={days[s0]}..{days[e0]} ndays={e0-s0+1} s0={s0} e0={e0}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)

def half_setup(half_mask):
    hm = np.ones(N, bool) if half_mask is None else half_mask
    m = main & hm & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma
    elig = elig_b & hm
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    return mret, above, elig, mask

def cold_cands(mask_, elig_, above_):
    cands = [None]*T
    for t in range(s0, e0):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def buy_fees(notional, day):
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, notional*0.00025) + notional*tr
def sell_fees(sn, day):
    stamp = 0.001 if day < "2023-08-28" else 0.0005
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, sn*0.00025) + sn*(stamp+tr)

def run_one(k, cands, kind, param, seed_off=0, Hd=10):
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold = -1; ent = 0; exd = 0; pend = -1
    eq = np.zeros(e0-s0+1); trades = []; cur_trade = -1
    ntr = entries = 0
    def try_buy(i, t, via_pend=False):
        nonlocal hold, ent, exd, entries, cur_trade, cash
        if kind == "flat":
            hold = i; ent = t; exd = t+Hd; entries += 1
            trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend))); cur_trade = len(trades)-1
            return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0): return False
        sh = int(cash // (100*px*(1+slip)))
        while sh > 0 and sh*100*px*(1+slip) + buy_fees(sh*100*px*(1+slip), days[t]) > cash: sh -= 1
        if sh == 0: return False
        notional = sh*100*px; buyfee = buy_fees(notional*(1+slip), days[t])
        leftover = cash - notional*(1+slip) - buyfee
        hold = i; ent = t; exd = t+Hd; entries += 1
        trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend),
                           notional=float(notional), leftover=float(leftover),
                           buyfee=float(buyfee))); cur_trade = len(trades)-1
        try_buy.state = (notional, leftover)
        return True
    notional = leftover = 0.0
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1
            if kind == "flat":
                cash *= (1+r-param)
            else:
                notional, leftover = try_buy.state
                sn_gross = notional*(1+r); sn = sn_gross*(1-slip); sf = sell_fees(sn, days[t])
                cash = leftover + sn - sf
            hold = -1; ntr += 1
            if cur_trade >= 0: trades[cur_trade]["ex"] = int(t); cur_trade = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t, via_pend=True)
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k+seed_off, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]
                else:
                    try_buy(i, t)
        if hold >= 0:
            if kind == "flat": v = cash*P[t, hold]/P[ent, hold]
            else:
                notional, leftover = try_buy.state
                v = leftover + notional*P[t, hold]/P[ent, hold]
        else: v = cash
        eq[t-s0] = v if kind == "flat" else v/float(param[0])
    return eq, dict(ntr=ntr, entries=entries, trades=trades)

mret_f, above_f, elig_f, mask_f = half_setup(None)
cands_f = cold_cands(mask_f, elig_f, above_f)
print(f"FUNNEL1842 trials=0_param_search seeds=0-29 cand_days={sum(c is not None for c in cands_f)} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")
curves, sts = [], []
for k in range(30):
    eq, st = run_one(k, cands_f, "flat", 0.005); curves.append(eq); sts.append(st)
curves = np.array(curves); fin = curves[:, -1]
med = float(np.median(fin))
print(f"ANCHOR1842 flat0.005 med={med:.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
      f"must=2.3442 match={abs(med-2.3442)<0.00005} entries_per_seed={sorted({s['entries'] for s in sts})}")
cur_r, sts_r = [], []
for k in range(30):
    eq, st = run_one(k, cands_f, "real_lot", (10000.0, 0.001)); cur_r.append(eq); sts_r.append(st)
med_r = float(np.median(np.array(cur_r)[:, -1]))
print(f"ANCHOR1842 real_lot_slip01_1w med={med_r:.4f} must=2.4260 match={abs(med_r-2.4260)<0.00005} "
      f"entries_per_seed={sorted({s['entries'] for s in sts_r})}")
if abs(med-2.3442) >= 0.00005 or abs(med_r-2.4260) >= 0.00005:
    print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- delisted / disappeared identification ----------
ever = traded.any(0)
last_td = np.full(N, -1, int); first_td = np.full(N, -1, int)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx): last_td[i] = idx[-1]; first_td[i] = idx[0]
gone = main & ever & (last_td <= e0-60)
tail = main & ever & (last_td > e0-60) & (last_td < e0)
alive = main & ever & (last_td >= e0)
never = main & ~ever
print(f"DEF1842 gone=main&ever&last_td<=e0-60({days[e0-60]}) tail=e0-60<last_td<e0 alive=last_td>=e0 never=main&~ever")
print(f"FUNNEL1842 main={int(main.sum())} ever={int((main&ever).sum())} gone={int(gone.sum())} "
      f"tail={int(tail.sum())} alive={int(alive.sum())} never={int(never.sum())} "
      f"check_sum={int(gone.sum()+tail.sum()+alive.sum()+never.sum())}")
for name, g in [("GONE", gone), ("TAIL", tail)]:
    if g.sum():
        yrs = Counter(days[last_td[i]][:4] for i in np.where(g)[0])
        print(f"LASTTD1842 group={name} n={int(g.sum())} last_year={dict(sorted(yrs.items()))} "
              f"last_min={days[last_td[g].min()]} last_max={days[last_td[g].max()]} "
              f"absence_td_at_e0_med={float(np.median(e0-last_td[g])):.0f} "
              f"absence_range={int((e0-last_td[g]).min())}-{int((e0-last_td[g]).max())}")
# what is missing after last trade: C finite? V>0? RAW finite? amt?
for name, g in [("GONE", gone), ("TAIL", tail)]:
    idx = np.where(g)[0]
    if not len(idx): continue
    post_Cfin = post_Vpos = post_RAWfin = post_amtpos = 0; tot_post = 0
    for i in idx:
        sl = slice(last_td[i]+1, T)
        tot_post += T-last_td[i]-1
        post_Cfin += int(np.isfinite(C[sl, i]).sum())
        post_Vpos += int((np.nan_to_num(V[sl, i]) > 0).sum())
        post_RAWfin += int(np.isfinite(RAW[sl, i]).sum())
        post_amtpos += int((np.nan_to_num(AMTBS[sl, i]) > 0).sum())
    print(f"POST1842 group={name} post_cells={tot_post} C_finite_share={post_Cfin/max(tot_post,1):.4f} "
          f"V_pos_share={post_Vpos/max(tot_post,1):.4f} RAW_finite_share={post_RAWfin/max(tot_post,1):.4f} "
          f"amt_pos_share={post_amtpos/max(tot_post,1):.4f}")
    # state in final 60td before/at last trade
    st_share, raw_last, ret60, dn_last = [], [], [], []
    for i in idx:
        lo = max(0, last_td[i]-59)
        st_share.append(ISST[lo:last_td[i]+1, i].mean())
        raw_last.append(RAW[last_td[i], i])
        if last_td[i] >= 60: ret60.append(Cf[last_td[i], i]/Cf[last_td[i]-60, i]-1)
        dn_last.append(bool(dnS[last_td[i], i]))
    raw_last = np.array(raw_last, float); ret60 = np.array(ret60, float)
    print(f"PRE60_1842 group={name} n={len(idx)} isST_share_last60_mean={np.mean(st_share):.4f} "
          f"frac_everST_last60={np.mean([x>0 for x in st_share]):.4f} "
          f"RAW_last_med={np.nanmedian(raw_last):.2f} RAW_last_p10={np.nanpercentile(raw_last,10):.2f} "
          f"frac_RAW_last_lt3={np.nanmean(raw_last<3):.4f} frac_RAW_last_nan={np.isnan(raw_last).mean():.4f} "
          f"ret60_to_last_med={np.nanmedian(ret60):.4f} ret60_p10={np.nanpercentile(ret60,10):.4f} "
          f"ret60_mean={np.nanmean(ret60):.4f} ret60_nan={int(np.isnan(ret60).sum())} frac_dnS_on_last={np.mean(dn_last):.4f}")
# meta.csv cross-check (auxiliary, provenance unverified)
try:
    meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
    meta["key"] = meta["code"].str.replace(".", "", regex=False)
    mm = meta.set_index("key").reindex(syms)
    out = mm["outDate"]; status = mm["status"]
    print(f"META1842 meta_rows={len(meta)} syms_matched={int(mm['code'].notna().sum())}/{N} "
          f"syms_outDate_notna={int(out.notna().sum())} syms_status0={int((status=='0').sum())}")
    for name, g in [("GONE", gone), ("TAIL", tail), ("ALIVE", alive)]:
        idx = np.where(g)[0]
        print(f"META1842 group={name} n={len(idx)} matched={int(mm['code'].iloc[idx].notna().sum())} "
              f"outDate_notna={int(out.iloc[idx].notna().sum())} status0={int((status.iloc[idx]=='0').sum())} "
              f"outDate_le_e0={int((out.iloc[idx] <= days[e0]).sum())} "
              f"outDate_gt_e0={int((out.iloc[idx] > days[e0]).sum())}")
    gi = np.where(gone)[0]
    diffs = []
    for i in gi:
        if pd.notna(out.iloc[i]):
            # trading-day distance last_td -> first panel day >= outDate
            j = next((t for t in range(T) if days[t] >= out.iloc[i]), None)
            if j is not None: diffs.append(j-last_td[i])
    if diffs:
        diffs = np.array(diffs, float)
        print(f"META1842 gone_outDate_minus_lasttd_td n={len(diffs)} med={np.median(diffs):.0f} "
              f"p10={np.percentile(diffs,10):.0f} p90={np.percentile(diffs,90):.0f} "
              f"min={diffs.min():.0f} max={diffs.max():.0f} frac_0_30={np.mean((diffs>=0)&(diffs<=30)):.4f}")
    print("META1842 gone_without_outDate_syms=" +
          ",".join(syms[i] for i in gi if pd.isna(out.iloc[i]))[:2000])
    print("TAIL1842 syms_lasttd=" + ",".join(f"{syms[i]}@{days[last_td[i]]}" for i in np.where(tail)[0]))
except Exception as ex:
    print(f"META1842 unavailable err={ex} (unverified)")

# ---------- signals ----------
sig_days = np.arange(s0-1, e0)  # mask day d, entry d+1 in window
mask_sig = mask_f[sig_days]
elig_sig = elig_f[sig_days]
def sig_stats(name, g):
    sub = mask_sig[:, g]; tot = int(sub.sum())
    dgrid = sig_days[:, None]; lgrid = last_td[None, g]
    within = int((sub & (lgrid-dgrid >= 0) & (lgrid-dgrid <= 60)).sum())
    within10 = int((sub & (lgrid-dgrid >= 0) & (lgrid-dgrid <= 10)).sum())
    after = int((sub & (dgrid > lgrid)).sum())
    stocks_with = int((sub.sum(0) > 0).sum())
    stocks_with60 = int(((sub & (lgrid-dgrid >= 0) & (lgrid-dgrid <= 60)).sum(0) > 0).sum())
    print(f"SIG1842 group={name} stocks={int(g.sum())} mask_signals={tot} "
          f"share_of_all_mask={tot/max(int(mask_sig.sum()),1):.6f} "
          f"within60={within} within60_share_of_group={within/max(tot,1):.4f} "
          f"within60_share_of_all={within/max(int(mask_sig.sum()),1):.6f} "
          f"within10={within10} within10_share_of_group={within10/max(tot,1):.4f} "
          f"after_last={after} stocks_with_signal={stocks_with} stocks_with_within60={stocks_with60} "
          f"elig_days={int(elig_sig[:, g].sum())} elig_share={int(elig_sig[:, g].sum())/max(int(elig_sig.sum()),1):.6f} "
          f"mask_per_elig={tot/max(int(elig_sig[:, g].sum()),1):.6f}")
    return tot, within
print(f"SIG1842 all_mask_signals={int(mask_sig.sum())} all_elig_days={int(elig_sig.sum())} "
      f"sig_day_range={days[sig_days[0]]}..{days[sig_days[-1]]} mask_per_elig_all={mask_sig.sum()/elig_sig.sum():.6f}")
for name, g in [("GONE", gone), ("TAIL", tail), ("ALIVE", alive), ("GONE_TAIL", gone|tail)]:
    sig_stats(name, g)
# candidate exposure (gate-open entry days)
cand_tot = Counter(); cand_within = Counter(); cand_days_n = 0
for t in range(s0, e0):
    if cands_f[t] is None: continue
    cand_days_n += 1
    for i in cands_f[t]:
        grp = "GONE" if gone[i] else ("TAIL" if tail[i] else "ALIVE")
        cand_tot[grp] += 1; cand_tot["ALL"] += 1
        if 0 <= last_td[i]-(t-1) <= 60:
            cand_within[grp] += 1; cand_within["ALL"] += 1
for grp in ["GONE", "TAIL", "ALIVE", "ALL"]:
    print(f"CAND1842 group={grp} cand_exposures={cand_tot[grp]} share={cand_tot[grp]/max(cand_tot['ALL'],1):.6f} "
          f"within60_of_last={cand_within[grp]} within60_share_of_group={cand_within[grp]/max(cand_tot[grp],1):.4f} "
          f"cand_days={cand_days_n}")
# baseline: alive stocks' signals within 60td of e0 (mechanical end effect, for scale only)
alive_idx = np.where(alive)[0]
sub = mask_sig[:, alive]
w_end = int((sub & (sig_days[:, None] >= e0-60)).sum())
print(f"SIG1842 alive_signals_last60td_of_window={w_end} share_of_alive={w_end/max(int(sub.sum()),1):.4f} "
      f"(mechanical: alive last_td>=e0, not comparable to gone within60)")

# ---------- buys seeds 0-29 ----------
def trade_rows(sts_):
    rows = []
    for k, st in enumerate(sts_):
        for tr in st["trades"]:
            i, ent, ex = tr["sym"], tr["ent"], tr["ex"]
            r = P[ex, i]/P[ent, i]-1 if ex >= 0 else np.nan
            rows.append(dict(seed=k, sym=i, ent=ent, ex=ex, r=r,
                             net_log=float(np.log(1+r-0.005)) if ex >= 0 else np.nan,
                             grp="GONE" if gone[i] else ("TAIL" if tail[i] else "ALIVE"),
                             dist_last=int(last_td[i]-ent), hold_td=int(ex-ent) if ex >= 0 else -1,
                             via_pend=tr["via_pend"]))
    return rows
rows = trade_rows(sts)
print(f"BUY1842 pooled_trades={len(rows)} per_seed={len(rows)/30:.2f} "
      f"unexited={sum(1 for x in rows if x['ex']<0)}")
tot_neg_log = sum(x["net_log"] for x in rows if x["net_log"] < 0)
tot_log = sum(x["net_log"] for x in rows)
print(f"BUY1842 pooled_net_log_sum={tot_log:.4f} pooled_neg_log_sum={tot_neg_log:.4f} "
      f"mean_net_log_per_trade={tot_log/len(rows):.6f}")
for grp in ["GONE", "TAIL", "ALIVE"]:
    sub = [x for x in rows if x["grp"] == grp]
    if not sub:
        print(f"BUY1842 group={grp} n=0 share=0.0000"); continue
    nl = np.array([x["net_log"] for x in sub]); rr = np.array([x["r"] for x in sub])
    per_seed = [sum(1 for x in sub if x["seed"] == k) for k in range(30)]
    print(f"BUY1842 group={grp} n={len(sub)} share={len(sub)/len(rows):.6f} "
          f"per_seed_med={np.median(per_seed):.1f} per_seed_range={min(per_seed)}-{max(per_seed)} "
          f"seeds_with_any={sum(1 for v in per_seed if v>0)}/30 distinct_syms={len({x['sym'] for x in sub})} "
          f"r_mean={rr.mean():.4f} r_med={np.median(rr):.4f} r_min={rr.min():.4f} r_max={rr.max():.4f} "
          f"net_log_sum={nl.sum():.4f} net_log_mean={nl.mean():.6f} "
          f"neg_log_sum={nl[nl<0].sum():.4f} share_of_pooled_neg_log={nl[nl<0].sum()/tot_neg_log:.4f} "
          f"frac_loss_net={np.mean(nl<0):.4f} within60_entry={sum(1 for x in sub if 0<=x['dist_last']<=60)} "
          f"dist_last_min={min(x['dist_last'] for x in sub)} dist_last_med={np.median([x['dist_last'] for x in sub]):.0f} "
          f"hold_td_med={np.median([x['hold_td'] for x in sub]):.0f} hold_td_max={max(x['hold_td'] for x in sub)} "
          f"exit_after_last={sum(1 for x in sub if x['ex']>last_td[x['sym']])} "
          f"exit_at_e0={sum(1 for x in sub if x['ex']==e0)}")
# per-seed counterfactual: gone/tail trades -> cash
for grp in ["GONE", "TAIL", "GONE_TAIL"]:
    ratios, diffs, ns = [], [], []
    for k in range(30):
        sub = [x for x in rows if x["seed"] == k and (x["grp"] == grp or (grp == "GONE_TAIL" and x["grp"] in ("GONE", "TAIL")))]
        ns.append(len(sub))
        cf = fin[k]/np.prod([1+x["r"]-0.005 for x in sub]) if sub else fin[k]
        ratios.append(cf/fin[k]); diffs.append(np.log(cf)-np.log(fin[k]))
    ratios = np.array(ratios); diffs = np.array(diffs)
    print(f"CF1842 group={grp} n_per_seed_med={np.median(ns):.1f} range={min(ns)}-{max(ns)} "
          f"cash_replacement_terminal_ratio_med={np.median(ratios):.4f} p10={np.percentile(ratios,10):.4f} "
          f"p90={np.percentile(ratios,90):.4f} logdiff_med={np.median(diffs):.4f} "
          f"frac_seeds_cf_better={np.mean(ratios>1):.4f}")
# individual gone/tail buys detail
for x in sorted([x for x in rows if x["grp"] in ("GONE", "TAIL")], key=lambda z: (z["grp"], z["ent"], z["seed"])):
    i = x["sym"]
    print(f"DETAIL1842 grp={x['grp']} seed={x['seed']} sym={syms[i]} entry={days[x['ent']]} exit={days[x['ex']]} "
          f"last_td={days[last_td[i]]} dist_last_td={x['dist_last']} hold_td={x['hold_td']} "
          f"r={x['r']:.4f} net_log={x['net_log']:.4f} via_pend={x['via_pend']} "
          f"RAW_entry={RAW[x['ent'],i]:.2f} RAW_last={RAW[last_td[i],i]:.2f} isST_entry={bool(ISST[x['ent'],i])}")
# real_lot buy count check (same selection?)
rows_r = trade_rows(sts_r)
print(f"BUY1842 real_lot1w pooled={len(rows_r)} gone={sum(1 for x in rows_r if x['grp']=='GONE')} "
      f"tail={sum(1 for x in rows_r if x['grp']=='TAIL')} alive={sum(1 for x in rows_r if x['grp']=='ALIVE')} "
      f"same_sym_entry_as_flat={sum(1 for a,b in zip(rows,rows_r) if a['sym']==b['sym'] and a['ent']==b['ent'])}/{len(rows)}")
# strategy P2 context numbers (flat 0.5%)
ext = np.hstack([np.ones((30, 1)), curves])
mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
def seg(cur):
    out = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        out.append(float(np.median(cur[:, idx[-1]]/base)))
    yrs = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return out, yrs
segs, yrs = seg(curves)
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(cur):
    e = np.hstack([np.ones((len(cur), 1)), cur])
    return np.array([[e[k][idx[-1]+1]/e[k][idx[0]]-1 for idx in GROUPS] for k in range(len(cur))])
mret_w = mret_f[s0:e0+1]; eqw = np.cumprod(1+mret_w)
we = weekly(eqw[None, :])[0]; w = weekly(curves)
t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
print(f"P2CTX1842 flat005 med={med:.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
      f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg2021_23={segs[0]:.4f} seg2024_26={segs[1]:.4f} "
      + " ".join(f"y{2021+i}={y:.4f}" for i, y in enumerate(yrs)) +
      f" wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} eqw_term={eqw[-1]:.4f} nweeks={len(GROUPS)}")

# extra diagnostics: closest signal/elig to last trade; never group; tail meta detail
for name, g in [("GONE", gone), ("TAIL", tail)]:
    idx = np.where(g)[0]; dmask, delig = [], []
    for i in idx:
        md = np.where(mask_f[s0-1:e0, i])[0]
        if len(md): dmask.append(last_td[i]-(md[-1]+s0-1))
        ed = np.where(elig_f[s0-1:e0, i])[0]
        if len(ed): delig.append(last_td[i]-(ed[-1]+s0-1))
    print(f"CLOSE1842 group={name} stocks_with_mask={len(dmask)} last_mask_dist_td_min={min(dmask) if dmask else -1} "
          f"med={float(np.median(dmask)) if dmask else -1:.0f} stocks_with_elig={len(delig)} "
          f"last_elig_dist_td_min={min(delig) if delig else -1} med={float(np.median(delig)) if delig else -1:.0f} "
          f"p10={float(np.percentile(delig,10)) if delig else -1:.0f}")
try:
    meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
    meta["key"] = meta["code"].str.replace(".", "", regex=False)
    mm = meta.set_index("key").reindex(syms)
    ni = np.where(never)[0]
    print(f"NEVER1842 n={len(ni)} meta_matched={int(mm['code'].iloc[ni].notna().sum())} "
          f"outDate_notna={int(mm['outDate'].iloc[ni].notna().sum())} "
          f"outDate_range={mm['outDate'].iloc[ni].dropna().min()}..{mm['outDate'].iloc[ni].dropna().max()} "
          f"unmatched_syms={','.join(syms[i] for i in ni if pd.isna(mm['code'].iloc[i]))[:1000]}")
    for i in np.where(tail)[0]:
        print(f"TAILMETA1842 sym={syms[i]} last_td={days[last_td[i]]} meta_name={mm['name'].iloc[i]} "
              f"outDate={mm['outDate'].iloc[i]} status={mm['status'].iloc[i]}")
    # gone stocks that ever signalled: entry-price/ST at signal vs last
    gi = [i for i in np.where(gone)[0] if mask_f[s0-1:e0, i].any()]
    print(f"GONESIG1842 n_stocks={len(gi)} syms={','.join(syms[i] for i in gi)}")
except Exception as ex:
    print(f"EXTRA1842 err={ex}")
print("NOTE1842 description only; gone includes any >60td suspension to sample end (panel cannot "
      "distinguish, meta cross-check auxiliary/unverified); engine P freezes price after last trade, "
      "so post-last delisting write-off/recovery value unverified and not in returns; 30 seeds share "
      "mask/gate path, not independent; no split-half, no passing verdict (292)")
