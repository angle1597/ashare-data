#!/usr/bin/env python3
"""1037 paper signal-table + next-day tradability checker (paper only, no orders, no email).

Usage: python3 run.py [--date YYYY-MM-DD] [--capital 10000]
  --date = signal morning / intended entry day S (09:32 table). Default: last
  panel day that still has a next trading day in panel (complete demo day).
Signal table uses ONLY data indexed <= cutoff day S-1 close (field timing noted
per section; no S or S+1 values enter signal generation -> no lookahead).
Check table is POST-HOC backfill with entry-day S and next-day S+1 actuals:
it was NOT knowable at signal time (sealed-limit status is end-of-day).
Auction (09:25) snapshot fields are left BLANK / unverified: pre-open auction
repair not yet live-verified (HELPER 124); daily open price in check table is
the post-hoc daily-bar open, not an auction snapshot. Do not fabricate.
Engine: import ~/workspace/helper981/run.py (Panel, panic_picks; legs frozen
945/949/955). Panel: ~/workspace/helper942/{cache_full5,bs_aligned}_v3_ext.npz
to 2026-12-11; 2026-12-09..11 isST placeholder False / amount,turnover missing,
unverified (942). Offline, no new data fetched. trials=1 (tool, zero search).
"""
import argparse, importlib.util, os
import numpy as np

spec = importlib.util.spec_from_file_location(
    "engine981", os.path.expanduser("~/workspace/helper981/run.py"))
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
EXT = os.path.expanduser("~/workspace/helper942")

def lot_f(px, capital):
    if not np.isfinite(px) or px <= 0: return 0, 0.0
    sh = int(capital // (px * 100)) * 100
    return sh, (sh * px / capital if sh > 0 else 0.0)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None, help="signal/entry day S; default last day with next day in panel")
    ap.add_argument("--capital", type=float, default=10000.0)
    args = ap.parse_args()
    p = E.Panel(f"{EXT}/cache_full5_v3_ext.npz", f"{EXT}/bs_aligned_v3_ext.npz")
    s = p.di[args.date] if args.date else p.T - 2  # last complete: S+1 exists
    c, n = s - 1, s + 1
    assert 2 <= s < p.T, "need cutoff S-1 and (for check) next day; S out of range"
    print(f"CONV1037 signal_day S={p.days[s]} 09:32 table; data cutoff={p.days[c]} close; "
          f"entry_day={p.days[s]}; next_day_check={p.days[n] if n < p.T else 'NA-未核实'}; "
          f"capital={args.capital:.0f}; panel {p.days[0]}..{p.days[-1]} N={p.N} main={int(p.main.sum())}; "
          "signal fields indexed <=cutoff only; check fields post-hoc S/S+1 actuals, not knowable at signal time; "
          "auction_0925 fields blank=未核实 (HELPER124竞价快照未验证); "
          "2026-12-09..11 isST placeholder False unverified (942) if cutoff/entry in that range")
    if p.days[c] >= "2026-12-09":
        print("WARN1037 cutoff in 2026-12-09..11: isST占位False、amount/turnover缺失，未核实；信号计数须待真实isST复核")

    # ---------- signal table (cutoff-only) ----------
    cold = [int(i) for i in np.where(p.maskA[c])[0]]
    gate = bool(p.above[c])
    print(f"\n[SIGNAL cold] timing: maskA/above/close/isST all @{p.days[c]} close; "
          f"gate_above_MA20={gate} (engine: gate closed -> no cold entry on S); candidates={len(cold)}")
    print("sym close_cutoff isST_cutoff intended_entry")
    for i in cold:
        print(f"{p.syms[i]} {p.Cf[c,i]:.4f} {bool(p.ISST[c,i])} {p.days[s]}_close_if_gate_open")

    w4pre = [int(i) for i in np.where(p.LU[c] & ~p.LU[c-1] & p.main & p.valid[c]
             & ~p.ISST[c] & (p.Cf[c] >= 3) & np.isfinite(p.rp60[c]) & (p.rp60[c] <= 0.5))[0]]
    print(f"\n[SIGNAL w4_pre] timing: LU@{p.days[c]}, no LU@{p.days[c-1]}, rp60/close/isST @{p.days[c]} close; "
          f"pre_candidates={len(w4pre)}; entry conditional on S open ratio in [0.960,0.970] "
          "(09:25 auction snapshot 未核实 -> auction fields blank, band prices from cutoff close only)")
    print("sym close_cutoff rp60_cutoff band_low band_high auction_open auction_ratio")
    for i in w4pre:
        print(f"{p.syms[i]} {p.Cf[c,i]:.4f} {p.rp60[c,i]:.4f} {0.96*p.Cf[c,i]:.4f} {0.97*p.Cf[c,i]:.4f}  未核实")

    ndn = int(p.nDN[c]); trig = ndn >= 50
    picks = E.panic_picks(p, c)[:10] if trig else []
    print(f"\n[SIGNAL panic] timing: nDN (main-board limit-down count) @{p.days[c]} close={ndn}; "
          f"trigger(>=50)={trig}; ranked picks (r20/vr @{p.days[c]} close, top10 shown, engine takes up to 3 free slots at S close)={len(picks)}")
    for r, i in enumerate(picks, 1):
        print(f"rank{r} {p.syms[i]} close_cutoff={p.Cf[c,i]:.4f} r20={p.r20[c,i]:.4f} vr={p.vr[c,i]:.4f}")

    # ---------- post-hoc tradability check (S and S+1 actuals) ----------
    print(f"\n[CHECK post-hoc] entry-day {p.days[s]} actuals + next-day "
          f"{p.days[n] if n < p.T else 'NA'} actuals backfilled AFTER the fact; "
          "sealed/suspended/close<3/lot-f were NOT all knowable at 09:32 on S; "
          "open_ratio uses daily-bar open (post-hoc), NOT 09:25 auction snapshot (未核实)")
    print("leg sym entry_traded entry_sealed_LU entry_close entry_lt3 entry_px lot_shares lot_f "
          "open_ratio_actual w4_in_band next_traded next_sealed_LD next_close verdict")
    rows = ([("cold", i, "close") for i in cold] + [("w4", i, "open") for i in w4pre]
            + [("panic", i, "close") for i in picks])
    verdicts = {}
    for leg, i, pxkind in rows:
        px = p.O[s, i] if pxkind == "open" else p.C[s, i]
        sh, f = lot_f(px if np.isfinite(px) else np.nan, args.capital)
        op_ratio = p.O[s, i] / p.Cf[c, i] if np.isfinite(p.O[s, i]) else np.nan
        in_band = (0.96 <= op_ratio <= 0.97) if leg == "w4" and np.isfinite(op_ratio) else None
        nxt_ok = n < p.T
        if not p.traded[s, i]: v = "不可成交-停牌/无成交"
        elif leg in ("cold", "panic") and p.luS[s, i]: v = "不可成交-涨停封板(引擎剔除)"
        elif leg == "cold" and not gate: v = "门关-不入场"
        elif leg == "w4" and not in_band: v = "未触发-开盘比不在[0.960,0.970]"
        elif np.isfinite(p.C[s, i]) and p.C[s, i] < 3: v = "价<3-剔除"
        elif f == 0: v = "整手f=0-1万买不进一手"
        elif leg == "w4" and nxt_ok and (not p.traded[n, i] or p.dnS[n, i]): v = "可入场-次日跌停/停牌离场顺延"
        else: v = "可成交(事后核对)"
        verdicts[v] = verdicts.get(v, 0) + 1
        print(f"{leg} {p.syms[i]} {bool(p.traded[s,i])} {bool(p.luS[s,i])} "
              f"{p.C[s,i]:.4f}" if np.isfinite(p.C[s,i]) else f"{leg} {p.syms[i]} {bool(p.traded[s,i])} {bool(p.luS[s,i])} NA",
              f"{bool(np.isfinite(p.C[s,i]) and p.C[s,i]<3)} "
              f"{px:.4f}" if np.isfinite(px) else "NA",
              f"{sh} {f:.4f} {op_ratio:.4f}" if np.isfinite(op_ratio) else f"{sh} {f:.4f} NA",
              f"{in_band} "
              f"{bool(p.traded[n,i]) if nxt_ok else 'NA'} {bool(p.dnS[n,i]) if nxt_ok else 'NA'} "
              f"{p.C[n,i]:.4f}" if nxt_ok and np.isfinite(p.C[n,i]) else "NA",
              v)
    w4_hit = [p.syms[i] for i in w4pre if np.isfinite(p.O[s,i]) and 0.96 <= p.O[s,i]/p.Cf[c,i] <= 0.97]
    print(f"\nSUMMARY1037 S={p.days[s]} cutoff={p.days[c]} cold_candidates={len(cold)} gate_open={gate} "
          f"w4_pre={len(w4pre)} w4_in_band_actual_open={len(w4_hit)} {w4_hit} "
          f"panic_nDN={ndn} panic_trigger={trig} panic_picks_shown={len(picks)} "
          f"check_rows={len(rows)} verdicts={verdicts}")
    print("NOTE1037 paper only, no orders, no email; auction snapshot unverified (blank, not fabricated); "
          "isST 2026-12-09..11 placeholder unverified; sealed-limit proxy luS/dnS from daily bars, "
          "intraday queue fill unverified; slippage beyond lot-f unverified. trials=1 tool script, zero new parameters/search.")
    print("DONE1037")

if __name__ == "__main__":
    main()
