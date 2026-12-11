#!/usr/bin/env python3
"""Item 286: paper-tracking script for rule 62 (cold D+gate lag1), daily 09:32.

Outputs candidate names + gate status and saves a log under research/helper/paper/.
Paper only: no orders, no cron setup in this script.

Timing honesty: backtest gate = entry-day close main-board EQW level > 20d MA.
At 09:32 on entry day that close is unknown, so this script reports the gate
as of the signal-day close (provisional, pending entry-close confirmation) and
lists candidates from mask[signal_day]; entry-day eligibility recheck
(traded / non-ST / not sealed limit-up / price>=3) is also pending at 09:32.

Rule 62 (identical selection to items 62/246/284):
  elig: main-board prefix, traded, listed>=120 traded days, no |R|>25% in 61d,
        price>=3, real daily isST excluded
  mask: r20 pct>0.6 AND amt20 pct<=0.2 AND off60 pct<=0.2 (pct within elig)
  entry: signal T, buy T+1 close (paper), 8 slots, hold 10d (backtest form)

Usage:
  python3 run.py                      # latest panel day as signal day
  python3 run.py --signal-date 2026-12-08
  python3 run.py --log-dir ../paper   # default: <script_dir>/../paper
Data (local, not in repo): ~/workspace/18w-work/data/cache_full5_v2.npz,
  ~/workspace/18w-work/bs_aligned_v2.npz, ~/workspace/18w-work/data/meta.csv
  Override with --data-dir (expects same three files; bs/meta may sit beside).
"""
import argparse, os, sys, warnings
import numpy as np, pandas as pd

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--signal-date", default=None, help="signal day YYYY-MM-DD (default: last panel day)")
    ap.add_argument("--data-dir", default=os.path.expanduser("~/workspace/18w-work"))
    ap.add_argument("--log-dir", default=None, help="default <script_dir>/../paper (=research/helper/paper in repo)")
    ap.add_argument("--seed", type=int, default=0, help="deterministic paper pick seed (backtest picks randomly)")
    a = ap.parse_args()
    W = a.data_dir
    d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    t = days.index(a.signal_date) if a.signal_date else len(days) - 1
    assert t >= 130, "need >=130 panel days before signal day"
    lo = 0  # full panel: gate lvl/MA identical to backtest, no slice warm-up approx
    C = d["C"][:t+1].astype(float); H = d["H"][:t+1].astype(float)
    V = d["V"][:t+1].astype(float)
    bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
    assert list(bs["days"]) == days and list(bs["syms"]) == syms
    ISST = bs["isST"][lo:t+1].astype(bool)
    # full-history traded count for listed>=120 (cheap: V>0 over full panel)
    nhist_full = np.cumsum(np.isfinite(d["C"]) & (np.nan_to_num(d["V"]) > 0), 0)[t]
    meta = pd.read_csv(f"{W}/data/meta.csv")
    name = {str(c).replace(".", ""): str(n) for c, n in zip(meta["code"], meta["name"])}

    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    Cf = C.copy()
    for i in range(1, len(Cf)):
        Cf[i] = np.where(np.isfinite(Cf[i]), Cf[i], Cf[i-1])
    R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0
    bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
    mainb = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
    s = len(C) - 1  # signal-day row in slice
    amt20 = (np.where(traded, Cf*np.nan_to_num(V), 0.0)[s-19:s+1]).sum(0)/20
    r20 = Cf[s]/Cf[s-20] - 1
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        hi60 = np.nanmax(np.where(np.isfinite(H), H, Cf)[s-59:s+1], 0)
    off60 = Cf[s]/hi60 - 1
    bad61 = bad[s-60:s+1].sum(0)

    funnel = []
    elig = mainb.copy(); funnel.append(("main_board", int(elig.sum())))
    for label, cond in [("traded_signal_day", traded[s]), ("listed>=120", nhist_full >= 120),
                        ("no_|R|>25%_61d", bad61 == 0), ("price>=3", Cf[s] >= 3),
                        ("non_ST_real_isST", ~ISST[s]), ("amt20>0", amt20 > 0),
                        ("r20_off60_finite", np.isfinite(r20) & np.isfinite(off60))]:
        elig &= cond; funnel.append((label, int(elig.sum())))
    idx = np.where(elig)[0]
    def pct(x):
        o = np.argsort(np.argsort(x[idx])); p = np.full(len(syms), np.nan)
        p[idx] = (o + 0.5)/len(idx); return p
    p_r20, p_amt, p_off = pct(r20), pct(amt20), pct(off60)
    cand_mask = elig & (p_r20 > 0.6) & (p_amt <= 0.2) & (p_off <= 0.2)
    funnel.append(("mask_r20>0.6&amt20<=0.2&off60<=0.2", int(cand_mask.sum())))
    cands = np.where(cand_mask)[0]

    # gate: main EQW lvl vs 20d MA, as of signal close (provisional for entry day)
    m = mainb & traded & ~bad; m[0] = False
    mret = np.array([Rc[i, m[i]].mean() if m[i].any() else 0 for i in range(len(C))])
    lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values
    gate_open = bool(lvl[s] > ma20[s]); gate_ratio = float(lvl[s]/ma20[s] - 1)

    rng = np.random.default_rng(a.seed)
    picks = list(rng.choice(cands, min(8, len(cands)), replace=False)) if len(cands) else []
    entry_label = days[t+1] if t + 1 < len(days) else "next_trading_day(未核实:不在面板内)"
    lines = []
    lines.append(f"PAPER62 signal_date={days[t]} entry_day={entry_label} run_time_target=09:32 paper_only=no_order")
    lines.append(f"PANEL days={days[0]}..{days[-1]} T={len(days)} N={len(syms)} data_asof={days[-1]}")
    lines.append("FUNNEL " + " -> ".join(f"{k}={v}" for k, v in funnel))
    lines.append(f"GATE provisional_signal_close={'OPEN' if gate_open else 'CLOSED'} "
                 f"mainEQW_lvl/MA20-1={gate_ratio:+.4%} note=backtest_gate_is_entry_day_close,pending_confirmation_at_0932")
    lines.append(f"CANDIDATES n={len(cands)} entry_recheck_pending=traded/nonST/not_sealed_limitup/price>=3_at_entry_close")
    for i in sorted(cands, key=lambda i: amt20[i]):
        lines.append(f"  CAND {syms[i]} {name.get(syms[i], '名称未核实')} close={Cf[s,i]:.2f} "
                     f"r20={r20[i]:+.2%} amt20={amt20[i]:.3e} off60={off60[i]:+.2%} "
                     f"pct_r20={p_r20[i]:.3f} pct_amt20={p_amt[i]:.3f} pct_off60={p_off[i]:.3f}")
    lines.append(f"PAPER_PICK seed={a.seed} slots=8 n={len(picks)} "
                 f"action={'paper_buy_entry_close_if_gate_confirmed_open' if gate_open else 'NO_ENTRY_gate_closed_record_only'}")
    for i in picks:
        lines.append(f"  PICK {syms[i]} {name.get(syms[i], '名称未核实')}")
    lines.append("EXIT_RULE hold_10_trading_days_then_close_sell_defer_if_halt_or_sealed_limitdown(284)")
    out = "\n".join(lines) + "\n"
    print(out, end="")
    log_dir = a.log_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "paper")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, f"paper62_{days[t]}_0932.log")
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"LOG_SAVED {os.path.abspath(log_path)}")

if __name__ == "__main__":
    main()
