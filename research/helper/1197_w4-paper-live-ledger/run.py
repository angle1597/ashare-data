#!/usr/bin/env python3
"""1197: W4 paper-live ledger alignment. Paper only, offline, no orders.

Aligns the 09:32 paper-signal log (daily-pick-log.md, 2 entries only:
2026-12-11 and 2026-12-12) against backtest W4 signals recomputed on the
942 extended panel for entry days 2026-12-01..2026-12-11.
W4 rule (981 engine, verbatim): prev day limit-up and day before not,
main board, valid, non-ST (PIT isST at prev day), prev close >= 3,
rp60(prev) <= 0.5, entry-day open/prev-close in [0.96, 0.97], buy at open,
sell next close (deferred if limit-down/suspended), 10000 CNY lot
fraction f = shares*open/10000, shares = floor(10000/(open*100))*100.
Entry 2026-12-11 has no next close in panel (ends 2026-12-11): signal is
listed with exit pending / unverified, and is NOT in the 255 anchor
(w4_events en < b, last entry 2026-12-10, exit <= 2026-12-11).
Panel isST 2026-12-09..11 placeholder False, unverified.
W4 full-window curve numbers are carried from 1182, NOT recomputed here
(ALONG1182 line). trials=0, no parameter search, no new rule.
Privacy: only W4-related log lines are extracted, e-mail patterns are
redacted and asserted absent from output; no holdings/tokens printed.
"""
import os, re, hashlib, warnings, importlib.util
from datetime import date, timedelta
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel = h.Panel

CACHE = os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz")
BS = os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz")
LOG = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/daily-pick-log.md")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")


def sha(f):
    return hashlib.sha256(open(f, 'rb').read()).hexdigest()


def candidates(p, en):
    """Pre-open candidate pool, identical mask to 981 w4_events."""
    return np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1]
                    & ~p.ISST[en-1] & (p.Cf[en-1] >= 3)
                    & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1] <= 0.5))[0]


def main():
    p = Panel(CACHE, BS)
    for f in (CACHE, BS):
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    print("ALONG1182 source=1182_report_not_recomputed signal_n=255 "
          "signal_days=191 exec_med_n_per_seed=158 indep_weeks=297 "
          "range=2021-01-04..2026-12-11 days=1440 "
          "cost_terminal_med_0.25/0.5/1pct=4.8644/3.4146/1.6782 "
          "terminal_0.5pct_med_p10_p90=3.4146/2.6376/4.2434 "
          "maxdd_med_0.25/0.5/1pct=-0.3189/-0.3526/-0.4493 "
          "seg_2021_23/2024_26_0.5pct=2.6825/1.2574 "
          "yearly_0.5pct=1.5208/1.2967/1.3429/1.1454/1.3436/0.8550 "
          "weekly_t_med=1.51 ew_terminal=1.3572 ew_maxdd=-0.3080 "
          "w4_vs_ew_weekly_diff_t_med=1.17 "
          "rolling24m_0.5pct=1.9239/1.7639/1.5403/1.5255 seeds=30")
    print("CALIBER1197 panel942_extended mainboard3446 incl_delisted "
          "PIT_isST_excluded_at_prev_day prev_close>=3 rp60<=0.5 "
          "entry=prev_limitup_and_day_before_not "
          "next_open_ratio_[0.960,0.970]_buy_at_open "
          "sell_next_close_deferred_if_limitdown_or_suspended "
          "single_stock_10000_lot_fraction_f cap=1+f*(r-cost) "
          "isST_2026-12-09..11_placeholder_False_unverified "
          "auction_fill_unverified delisted_crash_completeness_unverified")

    # ---- anchor: full window, 1182/1192 caliber ----
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    by = h.w4_events(p, a, b)
    anchor_n = sum(len(v) for v in by.values())
    anchor_days = len(by)
    print(f"ANCHOR1197 range=2021-01-04..2026-12-11 signal_n={anchor_n} "
          f"signal_days={anchor_days} expected_n=255 expected_days=191 "
          f"match={anchor_n == 255 and anchor_days == 191} "
          f"last_entry_day={p.days[max(by)] if by else 'none'}")

    # ---- Dec 2026 daily signals ----
    dec_days = [d for d in p.days if "2026-12-01" <= d <= "2026-12-11"]
    sig_by_date = {}
    total_known = 0
    total_pending = 0
    for d in dec_days:
        en = p.di[d]
        cnd = candidates(p, en)
        if en < b:
            lst = by.get(en, [])          # (i, open_ratio, exit_idx)
            pending = False
        else:
            # 2026-12-11: open known, next close not in panel.
            lst = []
            for i in cnd:
                if not np.isfinite(p.O[en, i]) or p.O[en, i] <= 0:
                    continue
                op = p.O[en, i] / p.Cf[en-1, i]
                if 0.96 <= op <= 0.97:
                    lst.append((int(i), float(op), None))
            pending = True
        rows = []
        for i, op, x in lst:
            px = float(p.O[en, i])
            sh = int(10000 // (px * 100)) * 100
            f = sh * px / 10000 if sh > 0 else 0.0
            if x is None:
                r = None; xdate = "pending_unverified"; deferred = "unknown"
                tradable = ("entry_judgeable_exit_unverified" if f > 0
                            else "not_tradable_lot_f0")
            else:
                r = float(p.Cf[x, i] / px - 1)
                xdate = p.days[x]
                deferred = str(x != en + 1).lower()
                tradable = ("backtest_tradable" if f > 0 and p.traded[en, i]
                            else "not_tradable")
            rows.append(dict(sym=str(p.syms[i])[-6:], op=float(op),
                             prev_close=float(p.Cf[en-1, i]), open=px,
                             rp60=float(p.rp60[en-1, i]), shares=sh, f=f,
                             r=r, xdate=xdate, deferred=deferred,
                             tradable=tradable))
            print(f"SIG1197 entry={d} sym={rows[-1]['sym']} "
                  f"prev_close={rows[-1]['prev_close']:.4f} "
                  f"open={px:.4f} open_ratio={op:.4f} "
                  f"rp60_prev={rows[-1]['rp60']:.4f} shares={sh} "
                  f"f={f:.4f} exit={xdate} deferred={deferred} "
                  f"exit_close_ret={r:.4f}" if r is not None else
                  f"SIG1197 entry={d} sym={rows[-1]['sym']} "
                  f"prev_close={rows[-1]['prev_close']:.4f} "
                  f"open={px:.4f} open_ratio={op:.4f} "
                  f"rp60_prev={rows[-1]['rp60']:.4f} shares={sh} "
                  f"f={f:.4f} exit={xdate} deferred={deferred} "
                  f"exit_close_ret=unverified tradable={tradable}")
            if r is not None:
                print(f"SIG1197B entry={d} sym={rows[-1]['sym']} "
                      f"net_ret_cost0.5pct={r - 0.005:.4f} "
                      f"cap_factor_f={1 + f * (r - 0.005):.4f} "
                      f"tradable={tradable}")
        sig_by_date[d] = rows
        if pending:
            total_pending += len(rows)
        else:
            total_known += len(rows)
        print(f"DAY1197 date={d} prev_day={p.days[en-1]} "
              f"candidate_preopen_n={len(cnd)} signal_n={len(rows)} "
              f"syms={','.join(r['sym'] for r in rows) if rows else 'none'} "
              f"exit_known={str(not pending).lower()}")

    # ---- paper log: count entries, extract W4 lines only ----
    text = open(LOG, encoding="utf-8").read()
    heads = list(re.finditer(r"^## (\d{4}-\d{2}-\d{2})", text, re.M))
    sections = {}
    for k, m in enumerate(heads):
        end = heads[k+1].start() if k + 1 < len(heads) else len(text)
        sections[m.group(1)] = text[m.start():end]
    paper = {}
    w4_trade_recorded = 0
    for d in sorted(sections):
        sec = sections[d]
        w4_lines = [ln.strip() for ln in sec.splitlines() if "W4" in ln]
        # redact any e-mail pattern before printing; assert none remains
        w4_lines = [EMAIL_RE.sub("<redacted>", ln) for ln in w4_lines]
        assert not any(EMAIL_RE.search(ln) for ln in w4_lines)
        non_trading = "非交易日" in sec
        unverified = any("未核实" in ln for ln in w4_lines)
        # a recorded W4 paper trade would need an explicit buy/fill verb
        # on a W4 line; "核 W4 开盘条件" (to-check) does not count.
        trade = any(re.search(r"W4.*(买入|成交|已买|下单)", ln)
                    for ln in w4_lines)
        w4_trade_recorded += int(trade)
        paper[d] = dict(non_trading=non_trading, unverified=unverified,
                        trade=trade, w4_lines=w4_lines)
        print(f"PAPER1197 date={d} non_trading={str(non_trading).lower()} "
              f"w4_line_n={len(w4_lines)} "
              f"w4_unverified={str(unverified).lower()} "
              f"w4_trade_recorded={str(trade).lower()}")
        for ln in w4_lines:
            # keep only the W4 clause, capped, no other log content
            print(f"PAPER1197W4 date={d} line={ln[:160]}")
    print(f"PAPER1197SUM entries={len(sections)} "
          f"dates={','.join(sorted(sections))} "
          f"w4_trade_recorded_n={w4_trade_recorded}")

    # ---- alignment calendar 2026-12-01..12-12 ----
    paired = 0
    d0 = date(2026, 12, 1)
    for k in range(12):
        d = (d0 + timedelta(days=k)).isoformat()
        if d in sig_by_date:
            rows = sig_by_date[d]
            bt = (f"signal_n={len(rows)} "
                  f"syms={','.join(r['sym'] for r in rows) if rows else 'none'}")
        elif d == "2026-12-12":
            bt = "outside_panel_non_trading_per_log"
        else:
            bt = "non_trading_day_no_panel_row"
        if d in paper:
            pr = paper[d]
            pp = ("non_trading_no_signal" if pr["non_trading"]
                  else "w4_unverified_no_trade_recorded"
                  if pr["unverified"] else "entry_no_w4_trade_recorded")
        else:
            pp = "no_paper_record"
        if d in sig_by_date and d in paper and not paper[d]["non_trading"]:
            gap = "paper_unverified_vs_backtest_computable_record_gap"
        elif d in sig_by_date and d not in paper:
            gap = "no_paper_record_deviation_unverified"
        elif d == "2026-12-12":
            gap = "consistent_non_trading_no_deviation_measurable"
        else:
            gap = "non_trading_no_deviation_measurable"
        # paired = paper W4 trade that can be matched to a backtest signal
        if d in paper and paper[d]["trade"]:
            paired += 1
        print(f"ALIGN1197 date={d} backtest={bt} paper={pp} gap={gap}")

    print(f"SUMMARY1197 dec_trading_days={len(dec_days)} "
          f"dec01_10_signal_n={total_known} "
          f"dec11_signal_pending_exit_n={total_pending} "
          f"paper_entries={len(sections)} "
          f"paper_w4_trades={w4_trade_recorded} paired_n={paired} "
          f"deviation_estimate=unverified_no_paired_sample "
          f"first_possible_paper_day=2026-12-14_per_log")
    print("TRIALS1197 trials=0 descriptive_alignment_only "
          "no_search_no_new_rule_no_filter")


if __name__ == "__main__":
    main()
