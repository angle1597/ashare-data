#!/usr/bin/env python3
"""1386 W4合并计数器接入台账干跑：1381计数器 + 1371三表真实串联。

真实串联方式（非1377式合成join）：
- import 1381_w4-counter-merged/run.py 的 W4Counter/Event（当刻判定强制
  finalize / PENDING仅correction窗口 / 终局只注记），不重写计数逻辑；
- 读 1371_eps-ledger-day1-generator 的 daily/trades/signals.csv 三表
  （45/37/30字段、基日2026-12-11净值1.0、seed=0预填）为台账底表；
- W4合成事件逐批入计数器，同步落 signals/trades 行与 daily 累计字段，
  每步以「trades.counts_toward_discrimination 之和 == 计数器count ==
  daily.w4_cum_events_since_20261214」三方对账；
- correction窗口回退、补笔、finalize终局、终局后correction只注记，
  均校验落表（计数位/notes/correction_of）与计数器状态一致。
合成事件 only：不联网、不读行情、0新参数、非回测；真实计数仍0/50。
路径解析兼容本地hidden_files布局与research/helper/同级布局。
"""
import csv
import importlib.util
import sys
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_dir(name, extra):
    for cand in [HERE.parent / name] + [HERE / p / name for p in extra]:
        if cand.is_dir():
            return cand
    raise FileNotFoundError(f"{name} not found near {HERE}")


DIR_1381 = find_dir("1381_w4-counter-merged", ["../../helper-loop", "../.."])
DIR_1371 = find_dir("1371_eps-ledger-day1-generator", ["../..", "../../.."])

spec = importlib.util.spec_from_file_location("counter1381", DIR_1381 / "run.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
W4Counter, Event, START, COST = mod.W4Counter, mod.Event, mod.START, mod.COST

CHECKS = []


def check(name, cond, detail):
    CHECKS.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'} {name}: {detail}")


def load_ledger():
    """读1371三表CSV为台账底表（表头+预填行原样）。"""
    tables, headers = {}, {}
    for fname in ("daily.csv", "trades.csv", "signals.csv"):
        with open(DIR_1371 / fname, newline="", encoding="utf-8") as fh:
            rd = csv.DictReader(fh)
            headers[fname] = rd.fieldnames
            tables[fname] = list(rd)
    return headers, tables


class Ledger:
    """三表台账：W4事件落行 + 与计数器三方对账。eps预填行不动。"""

    def __init__(self):
        self.headers, self.t = load_ledger()
        self.daily, self.trades, self.signals = (
            self.t["daily.csv"], self.t["trades.csv"], self.t["signals.csv"])

    def _row(self, fname, **kw):
        r = {f: "" for f in self.headers[fname]}
        for k, v in kw.items():
            assert k in r, f"{fname} unknown field {k}"
            r[k] = str(v)
        return r

    def w4_trades(self):
        return [r for r in self.trades if r["line"] == "w4"]

    def counted_sum(self):
        return sum(int(r["counts_toward_discrimination"] or 0)
                   for r in self.w4_trades())

    def daily_cum(self):
        return int(self.daily[-1]["w4_cum_events_since_20261214"])

    def reconcile(self, counter):
        return (self.counted_sum() == counter.count == self.daily_cum())

    def _sync_counts(self, counter):
        """计数位以计数器active集为准：correction剔除自动落0，
        终局注记时active不变故计数位保持1（只注记不回滚）。"""
        for r in self.w4_trades():
            eid = r["source_snapshot"].split("event_id=")[-1]
            r["counts_toward_discrimination"] = "1" if eid in counter.active else "0"

    def post_batch(self, counter, events, ratios):
        """整批入计数器并落表：signals每候选一行；trades每落带事件一行
        （带外不建trade行）；daily追加当日行（同日已存在则更新累计）。"""
        res = counter.add_day_batch(events)
        if res["accepted"] == 0 and counter.state in mod.TERMINAL:
            self.daily[-1]["notes"] += ";terminal_batch_rejected_no_new_rows"
            return res
        for e in events:
            ratio = ratios.get(e.event_id)
            self.signals.append(self._row(
                "signals.csv", signal_id=f"{e.entry_date:%Y%m%d}-w4-{e.code}",
                date=e.entry_date, line="w4", code=e.code,
                prev_limit_up=1, pass_no_lu_before=1, pass_rp60_le05=1,
                open_ratio="" if ratio is None else f"{ratio:.3f}",
                pass_open_band=e.pass_open_band,
                selected=1 if e.pass_open_band == 1 else 0,
                reject_reason="" if e.pass_open_band == 1 else "out_of_band",
                source_snapshot=f"1386_dryrun;event_id={e.event_id}",
                notes="synthetic_dryrun"))
            if e.pass_open_band == 1:
                self.trades.append(self._row(
                    "trades.csv",
                    trade_id=f"{e.entry_date:%Y%m%d}-w4-{e.code}-1",
                    line="w4", code=e.code, entry_date=e.entry_date,
                    entry_timepoint="open", exit_timepoint="next_close",
                    fill_fraction_f=e.f, gross_ret=f"{e.gross:.4f}",
                    cost_rate_primary="0.005",
                    net_ret_primary=f"{e.net:.4f}",
                    status="closed" if e.exit_decided else "exit_undecided",
                    counts_toward_discrimination=0,
                    discrimination_layer="event",
                    source_snapshot=f"1386_dryrun;event_id={e.event_id}",
                    notes="synthetic_dryrun"))
        self._sync_counts(counter)
        day = str(events[0].entry_date)
        band_today = sum(1 for e in events if e.pass_open_band == 1)
        if self.daily[-1]["date"] == day:
            # 同日更新（含首日1371预填行原地更新，不重复建行）
            d = self.daily[-1]
            d["w4_candidates_today"] = str(int(d["w4_candidates_today"] or 0) + len(events))
            d["w4_band_events_today"] = str(int(d["w4_band_events_today"] or 0) + band_today)
            d["w4_signal_day"] = "1" if int(d["w4_band_events_today"]) else "0"
            d["notes"] += ";1386_synthetic_dryrun"
        else:
            d = deepcopy(self.daily[0])  # 沿首日预填净值/权重，改当日字段
            d.update(date=day, data_status="synthetic_dryrun",
                     eps_candidates_tminus1="",
                     w4_candidates_today=str(len(events)),
                     w4_band_events_today=str(band_today),
                     w4_signal_day="1" if band_today else "0",
                     notes="1386_synthetic_dryrun")
            self.daily.append(d)
        self.daily[-1]["w4_cum_events_since_20261214"] = str(counter.count)
        return res

    def apply_correction(self, counter, event_id, reason="isST_correction"):
        """correction入计数器后落表：窗口内计数位落0+notes+correction_of；
        终局后只注记（计数位/快照不变）。"""
        out = counter.apply_correction(event_id, reason)
        self._sync_counts(counter)
        for r in self.w4_trades():
            if r["source_snapshot"].endswith(f"event_id={event_id}"):
                r["notes"] += f";correction:{reason}:{out}"
                if out == "note_only_no_reversal":
                    r["notes"] += ";terminal_note_only_counts_unchanged"
        for r in self.signals:
            if r["source_snapshot"].endswith(f"event_id={event_id}"):
                r["notes"] += f";correction:{reason}:{out}"
        d = self.daily[-1]
        d["w4_cum_events_since_20261214"] = str(counter.count)
        d["correction_of"] = event_id
        d["notes"] += f";correction:{event_id}:{out}"
        return out

    def note_verdict(self, counter, rec):
        self.daily[-1]["notes"] += (
            f";judge@{rec['checkpoint']}={rec['verdict']}"
            f";n={rec['n_judge']};net_mean={rec['net_mean']}")


_seq = [0]


def ev(d, net, code=None, **kw):
    _seq[0] += 1
    return Event(event_id=f"s{_seq[0]}", entry_date=d,
                 code=code or f"sz{200000 + _seq[0]}",
                 gross=net + COST, **kw)


def main():
    # ---- 底表与计数器装载 ----
    led = Ledger()
    widths = {k: len(v) for k, v in led.headers.items()}
    d0, t0, s0 = led.daily[0], led.trades[0], led.signals[0]
    check("ledger_load_1371",
          widths == {"daily.csv": 45, "trades.csv": 37, "signals.csv": 30}
          and len(led.daily) == len(led.trades) == len(led.signals) == 1
          and d0["date"] == "2026-12-14" and d0["w4_nav_close_cost050"] == "1.0"
          and d0["w4_cum_events_since_20261214"] == "0"
          and t0["code"] == "sz001234" and t0["rng_seed"] == "0"
          and t0["name"] == "" and s0["eps_ttm"] == "",
          f"fields={widths} rows=1/1/1 base_nav=1.0 seed=0 eps_prefill_intact")
    c = W4Counter()
    check("counter_import_1381",
          "judge-immediate-1375" in c.rule and c.count == 0
          and c.state == "COUNTING_50",
          f"rule_tail=judge-immediate-1375 count=0/50 state={c.state}")

    # ---- 场景A 首日小批：落带3（含f=0）+带外1+离场未决1 ----
    batch = [ev(START, 0.015, code="sz900001"),
             ev(START, -0.005, code="sz900002", f=0.0),
             ev(START, -0.015, code="sz900003"),
             ev(START, 0.0, code="sz900004", pass_open_band=0)]
    ratios = {batch[0].event_id: 0.965, batch[1].event_id: 0.960,
              batch[2].event_id: 0.970, batch[3].event_id: 0.990}
    res = led.post_batch(c, batch, ratios)
    check("day1_band3_ledger",
          res["accepted"] == 3 and c.count == 3 and led.reconcile(c)
          and len(led.w4_trades()) == 3 and len(led.signals) == 1 + 4
          and sum(1 for r in led.w4_trades()
                  if float(r["fill_fraction_f"]) == 0) == 1
          and led.daily[-1]["w4_band_events_today"] == "3",
          f"accepted=3 counter=3/50 counted_sum={led.counted_sum()} "
          f"daily_cum={led.daily_cum()} f0_rows=1 out_of_band_no_trade_row")
    und = ev(START, 0.0, code="sz900005", exit_decided=False)
    led.post_batch(c, [und], {und.event_id: 0.966})
    ok_und = c.count == 3 and led.counted_sum() == 3
    out = c.resolve_undecided(und.event_id, gross=0.005)
    for r in led.w4_trades():
        if r["source_snapshot"].endswith(f"event_id={und.event_id}"):
            r["status"], r["gross_ret"] = "closed", "0.0050"
            r["net_ret_primary"] = "0.0000"
    led._sync_counts(c)
    led.daily[-1]["w4_cum_events_since_20261214"] = str(c.count)
    check("undecided_then_resolve_ledger",
          ok_und and c.count == 4 and led.reconcile(c),
          f"undecided_counts0={ok_und} resolve->{out} counter=4 "
          f"counted_sum={led.counted_sum()} daily_cum={led.daily_cum()}")

    # ---- 场景B 全程：50整批PENDING→correction回退49→补笔50→终局→终局注记 ----
    led, c = Ledger(), W4Counter()
    first_id = None
    for wi in range(10):
        monday = START + timedelta(days=7 * wi)
        for k in range(5):
            e = ev(monday + timedelta(days=k), 0.0)
            first_id = first_id or e.event_id
            led.post_batch(c, [e], {e.event_id: 0.965})
    check("reach50_pending_ledger",
          c.state == "PENDING_JUDGE" and c.count == 50 and led.reconcile(c)
          and len(led.w4_trades()) == 50 and len(led.signals) == 51
          and len(led.daily) == 50,
          f"state={c.state} counter=50 counted_sum={led.counted_sum()} "
          f"daily_cum={led.daily_cum()} trades_w4=50 signals=51 daily_rows=50")
    out = led.apply_correction(c, first_id)
    corr_row = [r for r in led.w4_trades()
                if r["source_snapshot"].endswith(f"event_id={first_id}")][0]
    check("correction_rollback_ledger",
          out.startswith("effective_rollback") and c.count == 49
          and c.state == "COUNTING_50" and led.reconcile(c)
          and corr_row["counts_toward_discrimination"] == "0"
          and "correction:isST_correction" in corr_row["notes"]
          and led.daily[-1]["correction_of"] == first_id,
          f"{out} counted_sum={led.counted_sum()} daily_cum={led.daily_cum()} "
          f"corr_row_counts=0 correction_of={first_id}")
    refill = ev(START + timedelta(days=70), 0.0)
    led.post_batch(c, [refill], {refill.event_id: 0.965})
    check("refill50_pending_ledger",
          c.count == 50 and c.state == "PENDING_JUDGE" and led.reconcile(c),
          f"counter=50 state={c.state} counted_sum={led.counted_sum()} "
          f"daily_cum={led.daily_cum()}")
    rec = c.finalize_judgment()
    led.note_verdict(c, rec)
    snap_before = deepcopy(c.judged_snapshot)
    check("finalize_terminal_ledger_note",
          rec["verdict"] == "RETIRED" and rec["n_judge"] == 50
          and f"judge@50=RETIRED" in led.daily[-1]["notes"]
          and led.reconcile(c),
          f"verdict={rec['verdict']} n={rec['n_judge']} net_mean={rec['net_mean']} "
          f"daily_note=judge@50=RETIRED counted_sum={led.counted_sum()}")
    victim = refill.event_id
    out = led.apply_correction(c, victim)
    vrow = [r for r in led.w4_trades()
            if r["source_snapshot"].endswith(f"event_id={victim}")][0]
    check("terminal_correction_note_only_ledger",
          out == "note_only_no_reversal" and c.count == 50
          and c.judged_snapshot == snap_before and led.reconcile(c)
          and vrow["counts_toward_discrimination"] == "1"
          and "terminal_note_only_counts_unchanged" in vrow["notes"]
          and c.notes and "correction_after_terminal" in c.notes[-1],
          f"{out} counter=50 snapshot_unchanged counted_sum={led.counted_sum()} "
          f"daily_cum={led.daily_cum()} victim_row_counts=1 note_in_trade+daily")
    n_trades = len(led.trades)
    late = ev(START + timedelta(days=77), 0.5)
    res = led.post_batch(c, [late], {late.event_id: 0.965})
    check("terminal_batch_rejected_no_rows",
          res["accepted"] == 0 and len(led.trades) == n_trades
          and led.reconcile(c),
          f"accepted=0 trades_rows_unchanged={len(led.trades)} "
          f"counted_sum={led.counted_sum()}")
    eps_ok = (led.trades[0]["code"] == "sz001234"
              and led.trades[0]["rng_seed"] == "0"
              and led.signals[0]["eps_ttm"] == ""
              and led.daily[0]["w4_nav_close_cost050"] == "1.0")
    ids = [r["trade_id"] for r in led.trades]
    sids = [r["signal_id"] for r in led.signals]
    check("eps_prefill_untouched_no_dup_ids",
          eps_ok and len(ids) == len(set(ids)) and len(sids) == len(set(sids)),
          f"eps_row_intact trade_ids={len(ids)}_unique signal_ids={len(sids)}_unique")
    print(f"TABLES daily_rows={len(led.daily)} trades_rows={len(led.trades)} "
          f"signals_rows={len(led.signals)} w4_counted={led.counted_sum()} "
          f"counter={c.count}/50 state={c.state} verdict={c.verdict}")
    n_pass = sum(CHECKS)
    print(f"SUMMARY {n_pass}/{len(CHECKS)} PASS "
          f"(1381计数器+1371三表串联干跑，合成非回测；真实计数仍0/50，"
          f"未核实项见report)")
    return 0 if n_pass == len(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main())
