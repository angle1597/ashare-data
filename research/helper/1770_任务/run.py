"""1770 cold-pool v2 last-30-trading-day paper tracking.

Engine/mask/gate/elig copied from 1765_task/run.py (which is 1645/1650/1655/1660
caliber): main-board 3446, point-in-time isST excluded, RAW>=3, hist>=120,
61d no |r|>25%, mask = r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 within elig,
gate = EW level > 20d MA (signal uses t-1), K=1 random draw among candidates
(mask[t-1] & traded[t] & elig[t]), entry at t close, sealed limit-up draw is
blocked and substitute goes to pend (bought first later non-sealed day close),
hold 10 trading days, sell at close (defer if sealed limit-down/suspended),
real fees + 100-share lots + 0.1% one-side slippage, principals 10k/100k, 30 seeds.

This item only: (a) anchor-reproduce 1765 full-window medians, stop if mismatch;
(b) daily signal/feasibility table for the last 30 cache trading days
(2026-10-28..2026-12-08) with continuation NAV (state carried from 2021 run,
rebased at 2026-10-27 close) vs main-board EW, plus a fresh-start sensitivity
(cash reset at base close, entries only inside the window);
(c) 2026-12-09..11 NAV-only extension from ~/workspace/data-3y daily bars:
amount/isST are missing there, so new signals are NOT verified and no new
entries are taken in the extension; holdings are marked/exited by the same
10-day rule using close/prev_close returns. Paper only, no orders, no
passing verdict (292: no split-half in this item, do not claim a candidate).
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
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
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e_anchor = max(i for i, x in enumerate(days) if x <= "2026-11-30")
e_end = T - 1
w_start = T - 30; base = w_start - 1
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"anchor_window={days[s0]}..{days[e_anchor]} track30={days[w_start]}..{days[e_end]} base={days[base]}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out

bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS / 100.0, 0.0), 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)

def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o + 0.5) / len(idx)
    return Pp

P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma20
elig = elig_b
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
       & (pct_within(off60, elig) <= 0.2)

def cold_cands(end):
    cands = [None] * T
    for t in range(s0, end):
        if not above[t - 1]:
            continue
        idx = np.where(mask[t - 1] & traded[t] & elig[t])[0]
        if len(idx):
            cands[t] = idx
    return cands

def buy_fees(notional, day):
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, notional * 0.00025) + notional * tr

def sell_fees(sn, day):
    stamp = 0.001 if day < "2023-08-28" else 0.0005
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, sn * 0.00025) + sn * (stamp + tr)

def run_one(k, cands, kind, param, start, end, entry_from=None, force_exit_end=True, Hd=10):
    """1765 run_one, parameterized start/end; passive daily att/blk/entry/exit counts.
    entry_from: first index at which a new entry may be taken (fresh-start use).
    force_exit_end=False: open holding at `end` is marked to market, not sold."""
    if entry_from is None:
        entry_from = start
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold = -1; ent = 0; exd = 0; pend = -1
    notional = 0.0; leftover = 0.0; buyfee = 0.0
    n = end - start + 1
    eq = np.zeros(n)
    day_hold = np.zeros(n, bool); day_entry = np.zeros(n, bool); day_exit = np.zeros(n, bool)
    day_att = np.zeros(n, bool); day_blk = np.zeros(n, bool); day_sub = np.zeros(n, bool)
    trades = []; cur = -1
    ntr = att = blk = sub = nosub = decide = skip = entries = 0

    def try_buy(i, t, via_pend=False):
        nonlocal decide, skip, hold, ent, exd, notional, leftover, buyfee, entries, cur
        decide += 1
        if kind == "flat":
            hold = i; ent = t; exd = t + Hd; entries += 1; day_entry[t - start] = True
            trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend))); cur = len(trades) - 1
            return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0):
            skip += 1; return False
        sh = int(cash // (100 * px * (1 + slip)))
        while sh > 0 and sh * 100 * px * (1 + slip) + buy_fees(sh * 100 * px * (1 + slip), days[t]) > cash:
            sh -= 1
        if sh == 0:
            skip += 1; return False
        notional = sh * 100 * px
        buyfee = buy_fees(notional * (1 + slip), days[t])
        leftover = cash - notional * (1 + slip) - buyfee
        hold = i; ent = t; exd = t + Hd; entries += 1; day_entry[t - start] = True
        trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend),
                           cash_before=float(cash), lots=int(sh), entry_px_raw=float(px),
                           notional=float(notional), leftover=float(leftover),
                           buyfee=float(buyfee))); cur = len(trades) - 1
        return True

    for t in range(start, end + 1):
        if hold >= 0 and t >= exd and ((traded[t, hold] and not dnS[t, hold]) or (force_exit_end and t == end)):
            r = P[t, hold] / P[ent, hold] - 1
            if kind == "flat":
                cash *= (1 + r - param)
            else:
                sn_gross = notional * (1 + r); sn = sn_gross * (1 - slip); sf = sell_fees(sn, days[t])
                cash = leftover + sn - sf
                if cur >= 0:
                    trades[cur].update(cum_r_to_exit=float(r), sellfee=float(sf))
            hold = -1; ntr += 1; day_exit[t - start] = True
            if cur >= 0:
                trades[cur]["ex"] = int(t); cur = -1
        if t < end and t >= entry_from:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t, via_pend=True)
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                att += 1; day_att[t - start] = True; i = cl[0]
                if luS[t, i]:
                    blk += 1; day_blk[t - start] = True
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest:
                        pend = rest[0]; sub += 1; day_sub[t - start] = True
                    else:
                        nosub += 1
                else:
                    try_buy(i, t)
        if hold >= 0:
            v = cash * P[t, hold] / P[ent, hold] if kind == "flat" \
                else leftover + notional * P[t, hold] / P[ent, hold]
        else:
            v = cash
        eq[t - start] = v if kind == "flat" else v / float(param[0])
        day_hold[t - start] = hold >= 0
    state = dict(hold=int(hold), ent=int(ent), exd=int(exd), pend=int(pend),
                 cash=float(cash), notional=float(notional), leftover=float(leftover),
                 pos_value=float(notional * P[end, hold] / P[ent, hold]) if hold >= 0 and kind != "flat" else 0.0)
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub, decide=decide,
                    skip=skip, entries=entries, trades=trades, state=state,
                    day_hold=day_hold, day_entry=day_entry, day_exit=day_exit,
                    day_att=day_att, day_blk=day_blk, day_sub=day_sub)

def run_cell(cands, kind, param, start, end, entry_from=None, force_exit_end=True):
    curves, sts = [], []
    for k in range(30):
        eq, st = run_one(k, cands, kind, param, start, end,
                         entry_from=entry_from, force_exit_end=force_exit_end)
        curves.append(eq); sts.append(st)
    return np.array(curves), sts

# ---------- anchors (1765 full window, must match or stop) ----------
cands_anchor = cold_cands(e_anchor)
anchor_ok = True
for cost, must in [(0.0025, 2.9899), (0.005, 2.3442), (0.01, 1.4380)]:
    cur, _ = run_cell(cands_anchor, "flat", cost, s0, e_anchor)
    med = float(np.median(cur[:, -1])); ok = abs(med - must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR flat{cost} med={med:.4f} must={must:.4f} match={ok}")
for prin, must in [(10000.0, 2.4260), (100000.0, 2.7549)]:
    cur, _ = run_cell(cands_anchor, "real_lot", (prin, 0.001), s0, e_anchor)
    med = float(np.median(cur[:, -1])); ok = abs(med - must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR slip01_lot_{int(prin)} med={med:.4f} must={must:.4f} match={ok}")
print(f"ANCHOR_ALL match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; 1770 table NOT read"); raise SystemExit(1)

# ---------- last-30 signal layer ----------
cands = cold_cands(e_end)
sig_rows = []
for t in range(w_start, e_end + 1):
    cand = np.where(mask[t - 1] & traded[t] & elig[t])[0]
    gate = bool(above[t - 1])
    sig = cand if gate else np.array([], dtype=int)
    lu = [int(i) for i in sig if luS[t, i]]
    feas = [int(i) for i in sig if not luS[t, i]]
    sig_rows.append(dict(t=t, date=days[t], gate=gate, elig_prev=int(elig[t - 1].sum()),
                         mask_prev=int(mask[t - 1].sum()), cand=[int(i) for i in cand],
                         sig_n=len(sig), lu_n=len(lu), feas_n=len(feas),
                         lu_syms=[syms[i] for i in lu], ew_r=float(mret[t])))
gate_days = sum(r["gate"] for r in sig_rows)
mask_pos = sum(r["mask_prev"] > 0 for r in sig_rows)
sig_days = sum(r["sig_n"] > 0 for r in sig_rows)
print(f"SIG30 days=30 gate_open={gate_days} mask_prev_pos_days={mask_pos} "
      f"mask_prev_med={np.median([r['mask_prev'] for r in sig_rows]):.1f} "
      f"mask_prev_max={max(r['mask_prev'] for r in sig_rows)} "
      f"cand_days_total={sum(len(r['cand']) for r in sig_rows)} signal_days={sig_days} "
      f"signal_cand_total={sum(r['sig_n'] for r in sig_rows)} "
      f"lu_blocked_total={sum(r['lu_n'] for r in sig_rows)} "
      f"feasible_total={sum(r['feas_n'] for r in sig_rows)} "
      f"elig_prev_med={np.median([r['elig_prev'] for r in sig_rows]):.0f}")

# ---------- continuation + fresh NAV ----------
ew30 = np.cumprod(1 + mret[w_start:e_end + 1])
results = {}
for mode in ["cont", "fresh"]:
    for prin in [10000.0, 100000.0]:
        if mode == "cont":
            cur, sts = run_cell(cands, "real_lot", (prin, 0.001), s0, e_end, force_exit_end=False)
            reb = cur[:, w_start - s0:e_end - s0 + 1] / cur[:, base - s0][:, None]
            off = w_start - s0
        else:
            cur, sts = run_cell(cands, "real_lot", (prin, 0.001), base, e_end,
                                entry_from=w_start, force_exit_end=False)
            reb = cur[:, 1:] / cur[:, 0][:, None]
            off = 1
        results[(mode, int(prin))] = dict(cur=cur, sts=sts, reb=reb, off=off)
        term = reb[:, -1]
        ext = np.hstack([np.ones((30, 1)), reb])
        mdd = (ext / np.maximum.accumulate(ext, 1) - 1).min(1)
        win_trades = [tr for st in sts for tr in st["trades"] if w_start <= tr["ent"] <= e_end]
        win_exits = [tr for st in sts for tr in st["trades"] if w_start <= tr["ex"] <= e_end]
        att_w = sum(int(st["day_att"][off:off + 30].sum()) for st in sts)
        blk_w = sum(int(st["day_blk"][off:off + 30].sum()) for st in sts)
        hold_sd = sum(int(st["day_hold"][off:off + 30].sum()) for st in sts)
        open_end = sum(1 for st in sts if st["state"]["hold"] >= 0)
        print(f"NAV30 mode={mode} prin={int(prin)} term_med={np.median(term):.4f} "
              f"p10={np.percentile(term,10):.4f} p90={np.percentile(term,90):.4f} "
              f"min={term.min():.4f} max={term.max():.4f} frac_gt1={(term>1).mean():.4f} "
              f"frac_gt_ew={(term>ew30[-1]).mean():.4f} mdd30_med={np.median(mdd):.4f} "
              f"mdd30_worst={mdd.min():.4f} ew_term={ew30[-1]:.4f} "
              f"excess_med_minus_ew={np.median(term)-ew30[-1]:.4f} "
              f"attempts_pooled={att_w} blk_pooled={blk_w} entries_pooled={len(win_trades)} "
              f"exits_pooled={len(win_exits)} hold_seed_days={hold_sd}/900 open_at_end_seeds={open_end}/30")
print(f"EW30 term={ew30[-1]:.4f} ret={ew30[-1]-1:.4f} "
      f"mdd={(np.concatenate([[1.0],ew30])/np.maximum.accumulate(np.concatenate([[1.0],ew30]))-1).min():.4f} "
      f"up_days={int((mret[w_start:e_end+1]>0).sum())}/30")

# daily table (continuation NAV; holding/entry/exit pooled over 30 seeds, 10k)
c10 = results[("cont", 10000)]; c100 = results[("cont", 100000)]; f10 = results[("fresh", 10000)]
for j, r in enumerate(sig_rows):
    nav10 = c10["reb"][:, j]; nav100 = c100["reb"][:, j]
    hold10 = sum(bool(st["day_hold"][c10["off"] + j]) for st in c10["sts"])
    hold100 = sum(bool(st["day_hold"][c100["off"] + j]) for st in c100["sts"])
    ent10 = sum(bool(st["day_entry"][c10["off"] + j]) for st in c10["sts"])
    exit10 = sum(bool(st["day_exit"][c10["off"] + j]) for st in c10["sts"])
    att10 = sum(bool(st["day_att"][c10["off"] + j]) for st in c10["sts"])
    blk10 = sum(bool(st["day_blk"][c10["off"] + j]) for st in c10["sts"])
    print(f"DAY {r['date']} gate={int(r['gate'])} elig_prev={r['elig_prev']} mask_prev={r['mask_prev']} "
          f"cand={len(r['cand'])} cand_syms={','.join(syms[i] for i in r['cand']) or '-'} "
          f"signal={r['sig_n']} lu_blocked={r['lu_n']} feasible={r['feas_n']} "
          f"att_seeds={att10} blk_seeds={blk10} entry_seeds={ent10} exit_seeds={exit10} "
          f"hold_seeds_1w={hold10} hold_seeds_10w={hold100} "
          f"nav1w_med={np.median(nav10):.4f} nav1w_p10={np.percentile(nav10,10):.4f} "
          f"nav1w_p90={np.percentile(nav10,90):.4f} nav10w_med={np.median(nav100):.4f} "
          f"fresh1w_med={np.median(f10['reb'][:,j]):.4f} ew={ew30[j]:.4f} ew_r={r['ew_r']:.4f}")

# pooled distinct trades touching the window (continuation, 10k): entry in window or carried in
touch = []
for k, st in enumerate(c10["sts"]):
    for tr in st["trades"]:
        if tr["ent"] <= e_end and (tr["ex"] == -1 or tr["ex"] >= w_start) and tr["ent"] >= w_start - 15:
            touch.append((k, tr))
grp = Counter((tr["ent"], tr["sym"], tr["ex"]) for _, tr in touch)
for (ent, sym, ex), cnt in sorted(grp.items()):
    t1 = P[ent + 1, sym] / P[ent, sym] - 1 if ent + 1 <= e_end else np.nan
    cum = P[ex, sym] / P[ent, sym] - 1 if ex > 0 else P[e_end, sym] / P[ent, sym] - 1
    print(f"TRADE ent={days[ent]} sym={syms[sym]} seeds={cnt} ex={days[ex] if ex>0 else 'open'} "
          f"entry_px_raw={RAW[ent,sym]:.2f} ret_t1={t1:.4f} cum_r_to_exit_or_end={cum:.4f}")

# ---------- 2026-12-09..11 extension from data-3y (NAV only, signal unverified) ----------
f3 = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(f3, usecols=["date", "symbol", "high", "low", "close", "volume",
                              "amount", "prev_close", "isST"], dtype={"symbol": str})
df = df[df["date"] >= "2026-12-08"].copy()
df["ret"] = df["close"] / df["prev_close"] - 1
ext_dates = ["2026-12-09", "2026-12-10", "2026-12-11"]
for dt in ["2026-12-08"] + ext_dates:
    g = df[df["date"] == dt]
    gg = g[(g["volume"] > 0) & (g["ret"].abs() <= 0.25)]
    print(f"EXTDATA {dt} rows={len(g)} ew_n={len(gg)} ew_ret={gg['ret'].mean():.6f} "
          f"amount_nonnull={int(g['amount'].notna().sum())} isST_nonnull={int(g['isST'].notna().sum())} "
          f"lu_sealed_proxy={int(((g['ret']>=0.095)&(g['close']>=g['high']*0.999)).sum())}")
print(f"EXTCHECK ew_ret_2026-12-08 cache={mret[e_end]:.6f} (data-3y line above; signal 12-09..11 unverified: amount/isST missing)")

ret_map = {(r.date, r.symbol): r for r in df.itertuples()}
def extend(mode, prin):
    res = results[(mode, prin)]
    base_eq = res["cur"][:, base - s0] if mode == "cont" else res["cur"][:, 0]
    # per-seed state at 2026-12-08, value in currency = eq * prin
    states = []
    for k, st in enumerate(res["sts"]):
        s = dict(st["state"]); s["nav_ccy"] = float(res["cur"][k, -1] * prin)
        s["pos"] = s["pos_value"]; states.append(s)
    ew_ext = ew30[-1]
    out = []
    for j, dt in enumerate(ext_dates):
        g = df[df["date"] == dt]
        gg = g[(g["volume"] > 0) & (g["ret"].abs() <= 0.25)]
        ew_ext *= (1 + gg["ret"].mean())
        exits = 0; missing = 0; dn_defer = 0
        navs = []
        for s in states:
            if s["hold"] >= 0:
                row = ret_map.get((dt, syms[s["hold"]]))
                if row is None or not np.isfinite(row.ret):
                    missing += 1; r = 0.0; dn = False
                else:
                    r = float(row.ret)
                    dn = bool(r <= -0.095 and row.close <= row.low * 1.001)
                s["pos"] *= (1 + r)
                due = (e_end + 1 + j) >= s["exd"]
                if due and not dn and row is not None:
                    sn = s["pos"] * (1 - 0.001)
                    s["cash"] = s["leftover"] + sn - sell_fees(sn, dt)
                    s["hold"] = -1; s["pos"] = 0.0; exits += 1
                elif due and dn:
                    dn_defer += 1
                s["nav_ccy"] = s["cash"] if s["hold"] < 0 else s["leftover"] + s["pos"]
            navs.append(s["nav_ccy"] / prin / base_eq[len(navs)])
        navs = np.array(navs)
        hold_n = sum(1 for s in states if s["hold"] >= 0)
        out.append((dt, navs, ew_ext))
        print(f"EXTNAV mode={mode} prin={prin} {dt} nav_med={np.median(navs):.4f} "
              f"p10={np.percentile(navs,10):.4f} p90={np.percentile(navs,90):.4f} "
              f"min={navs.min():.4f} max={navs.max():.4f} ew={ew_ext:.4f} "
              f"excess_med_minus_ew={np.median(navs)-ew_ext:.4f} hold_seeds={hold_n}/30 "
              f"exits={exits} dn_defer={dn_defer} missing_holding_rows={missing} new_entries=0(signal_unverified)")
    return out

for mode in ["cont", "fresh"]:
    for prin in [10000, 100000]:
        extend(mode, prin)

# checks
checks = []
checks.append(("anchor_all", anchor_ok))
checks.append(("sig30_30rows", len(sig_rows) == 30))
checks.append(("feasible_plus_lu_eq_signal",
               all(r["feas_n"] + r["lu_n"] == r["sig_n"] for r in sig_rows)))
checks.append(("signal_zero_when_gate_closed",
               all(r["sig_n"] == 0 for r in sig_rows if not r["gate"])))
checks.append(("ew30_len30", len(ew30) == 30))
print("CHECKS1770 " + " ".join(f"{k}={v}" for k, v in checks)
      + f" pass={sum(v for _, v in checks)}/{len(checks)}")
print("NOTE1770 paper only, no orders; no split-half in this item, no passing-candidate claim (292); "
      "12-09..11 signal unverified (amount/isST missing in data-3y), extension takes no new entries; "
      "open holdings at window end marked to market, not force-sold.")
