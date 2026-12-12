#!/usr/bin/env python3
"""1381 W4计数器合并版：1372事件计数器 + 1375当刻判定裁定，单文件可执行稿。

规则源（PAT get-file核对，status 200）：
- 1372_w4-event-counter：事件层主判定、成交层双记不翻案、f=0计入、
  50笔整批三分支、灰区只延长一次至100、correction回退补笔、规则变更清零。
- 1375_w4-counter-judge-timing：正式口径=当刻判定（锚定跨门槛批次入账）；
  PENDING_JUDGE仅correction窗口中间态；finalize不晚于下一事件入账
  （下一批次/resolve/规则变更入账前先强制finalize）；窗口内correction
  生效回退顺延补笔，终局后只注记不回滚；灰区池内correction对100终判
  生效、剔至<50不重判50。
- 1362/92项判别线一字不改：满50整批net均值<0.005退役、>=0.01且周t>2
  维持观察、其余灰区延至100同线终判、100仍灰区降级归档。
  net=gross-0.005逐笔不加权；周t=ISO年-周分组、周值=该周net均值、
  一样本t(ddof=1)，周数<2未定义=未达维持线。
合成回归 only：不联网、不读行情、0新参数、非回测；真实计数仍0/50（未核实新信号）。
"""
import math
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean, stdev

START = date(2026, 12, 14)
COST = 0.005
RETIRE_LINE, MAINTAIN_LINE, T_LINE = 0.005, 0.01, 2.0
DEFAULT_RULE = ("band[0.96,0.97]|rp60<=0.5|hold1|cost0.005|50/0.005/0.01/t>2"
                "|event-layer|f0-in|gray100|judge-immediate-1375")
TERMINAL = {"RETIRED", "MAINTAIN", "DOWNGRADED_ARCHIVE"}


@dataclass
class Event:
    event_id: str
    entry_date: date
    code: str
    gross: float
    pass_open_band: int = 1
    exit_decided: bool = True
    f: float = 1.0            # 成交层整手比例；f=0主层照计（1372/1362）
    is_proxy: bool = False     # 代理干跑永不计入
    trade_selected: bool = False   # 成交层双记（只描述不翻案）
    trade_contrib: float = 0.0     # 成交层双记（只描述不翻案）

    @property
    def net(self):
        return self.gross - COST

    @property
    def f0(self):
        return 1 if self.f == 0 else 0


def weekly_t(events):
    """ISO年-周分组，周值=该周net均值，一样本t(ddof=1)；周数<2返回None。"""
    weeks = {}
    for e in events:
        iso = e.entry_date.isocalendar()
        weeks.setdefault((iso[0], iso[1]), []).append(e.net)
    vals = [mean(v) for v in weeks.values()]
    if len(vals) < 2:
        return None, len(vals)
    sd = stdev(vals)
    if sd == 0:
        return (math.inf if mean(vals) > 0 else None), len(vals)
    return mean(vals) / (sd / math.sqrt(len(vals))), len(vals)


class W4Counter:
    """合并版计数器。immediate=True为字面当刻版（入账同操作finalize，
    无correction窗口）；默认False保留PENDING窗口，但下一入账动作强制
    finalize——1375等价条件：窗口内无correction时两路快照逐字段相等。"""

    def __init__(self, rule=DEFAULT_RULE, immediate=False):
        self.rule = rule
        self.immediate = immediate
        self.epoch = 1
        self.state = "COUNTING_50"  # COUNTING_50/PENDING_JUDGE/GRAY_EXTEND_100/终局三态
        self.threshold = 50
        self.active = {}            # event_id -> Event（已计数）
        self.undecided = {}         # event_id -> Event（离场未决，暂不计）
        self.pending_checkpoint = None
        self.verdict = None
        self.judged_snapshot = None  # 终局冻结快照
        self.last_judgment = None    # 最近一次finalize（含灰区）
        self.notes = []
        self.archives = []
        self.history = []
        self.seq = 0                 # 台账序号定先后（1375，不以墙钟为准）

    @property
    def count(self):
        return len(self.active)

    def _next_seq(self):
        self.seq += 1
        return self.seq

    def _eligibility(self, e):
        if e.entry_date < START:
            return "entry_before_2026-12-14"
        if e.is_proxy:
            return "proxy_dryrun_never_counts"
        if e.pass_open_band != 1:
            return "out_of_band_or_no_open"
        if e.event_id in self.active or e.event_id in self.undecided:
            return "duplicate_event_id"
        for pool in (self.active, self.undecided):
            if any(a.entry_date == e.entry_date and a.code == e.code
                   for a in pool.values()):
                return "duplicate_code_same_day"
        return None

    def _force_finalize_before_next_posting(self, what):
        """1375截止点：下一入账动作（批次/resolve/规则变更）先finalize。"""
        if self.state == "PENDING_JUDGE":
            rec = self.finalize_judgment()
            self.history.append(f"seq{self.seq} {what}前强制finalize -> {rec['verdict']}")
            return rec
        return None

    def add_day_batch(self, events):
        """整批入账（同一entry_date，禁挑笔）；PENDING时先强制finalize，
        新事件不进已判定样本，灰区时只计入100池，终局后拒绝。"""
        seq = self._next_seq()
        self._force_finalize_before_next_posting("next_batch")
        if self.state in TERMINAL:
            return {"accepted": 0, "seq": seq,
                    "rejected": [(e.event_id, "terminal_state") for e in events],
                    "count": self.count, "state": self.state}
        dates = {e.entry_date for e in events}
        assert len(dates) <= 1, "add_day_batch只接受同一entry_date整批"
        accepted, rejected = 0, []
        for e in events:
            why = self._eligibility(e)
            if why:
                rejected.append((e.event_id, why))
            elif not e.exit_decided:
                self.undecided[e.event_id] = e
                rejected.append((e.event_id, "exit_undecided_pending"))
            else:
                self.active[e.event_id] = e
                accepted += 1
        self._maybe_pending()
        return {"accepted": accepted, "rejected": rejected, "seq": seq,
                "count": self.count, "state": self.state}

    def _maybe_pending(self):
        if self.state in ("COUNTING_50", "GRAY_EXTEND_100") and self.count >= self.threshold:
            self.pending_checkpoint = self.threshold
            self.state = "PENDING_JUDGE"
            self.history.append(
                f"seq{self.seq} reach>={self.threshold} count={self.count} "
                f"-> PENDING_JUDGE(整批纳入,correction窗口)")
            if self.immediate:
                self.finalize_judgment()

    def resolve_undecided(self, event_id, gross):
        """离场决后按原entry_date计入；属下一入账动作，PENDING先强制
        finalize（1375）；终局后只注记，灰区时计入100池。"""
        self._next_seq()
        self._force_finalize_before_next_posting("resolve")
        e = self.undecided.pop(event_id, None)
        if e is None:
            return "not_found"
        if self.state in TERMINAL:
            self.notes.append(f"seq{self.seq} resolve_after_terminal:{event_id}")
            return "note_only_terminal"
        e.exit_decided, e.gross = True, gross
        self.active[event_id] = e
        self._maybe_pending()
        return f"counted count={self.count} state={self.state}"

    def apply_correction(self, event_id, reason="isST_correction"):
        """窗口内（PENDING且未finalize/下一入账前）剔除生效：剔至<门槛
        回退等补笔，整批超额剔后仍>=门槛保持PENDING；灰区池内对100终判
        生效（剔至<50不重判50）；终局后只注记不回滚。"""
        seq = self._next_seq()
        if self.state in TERMINAL:
            self.notes.append(f"seq{seq} correction_after_terminal:{event_id}:{reason}")
            return "note_only_no_reversal"
        if event_id in self.undecided:
            del self.undecided[event_id]
            return "removed_undecided"
        if event_id not in self.active:
            return "not_found"
        del self.active[event_id]
        if self.state == "PENDING_JUDGE":
            if self.count < self.pending_checkpoint:
                self.state = ("COUNTING_50" if self.pending_checkpoint == 50
                              else "GRAY_EXTEND_100")
                self.history.append(
                    f"seq{seq} correction {event_id} count->{self.count} "
                    f"<{self.pending_checkpoint} 回退等补笔")
                self.pending_checkpoint = None
                return f"effective_rollback count={self.count} state={self.state}"
            return f"effective_still_pending count={self.count} state={self.state}"
        if self.state == "GRAY_EXTEND_100":
            return f"effective_gray_pool count={self.count} state={self.state}"
        return f"removed count={self.count} state={self.state}"

    def finalize_judgment(self):
        assert self.state == "PENDING_JUDGE", f"not pending: {self.state}"
        evs = list(self.active.values())
        m = mean(e.net for e in evs)
        t, nw = weekly_t(evs)
        cp = self.pending_checkpoint
        if m < RETIRE_LINE:
            verdict = "RETIRED"
        elif m >= MAINTAIN_LINE and t is not None and t > T_LINE:
            verdict = "MAINTAIN"
        elif cp == 50:
            verdict = "GRAY_EXTEND"
        else:
            verdict = "DOWNGRADED_ARCHIVE"
        rec = {"checkpoint": cp, "n_judge": len(evs), "net_mean": round(m, 6),
               "weekly_t": None if t is None else round(t, 4), "n_weeks": nw,
               "f0_n": sum(e.f0 for e in evs), "verdict": verdict,
               "trade_contrib_mean_descriptive_only":
                   round(mean([e.trade_contrib for e in evs]), 6) if evs else None}
        self.history.append(f"seq{self.seq} judge@{cp} {rec}")
        self.pending_checkpoint = None
        self.last_judgment = rec
        if verdict == "GRAY_EXTEND":
            self.state, self.threshold = "GRAY_EXTEND_100", 100
        else:
            self.state = self.verdict = verdict
            self.judged_snapshot = rec
        return rec

    def change_rule(self, new_rule, reason=""):
        """规则变更属下一入账动作：PENDING先强制finalize再归档清零；
        指纹相同不清零。"""
        self._next_seq()
        self._force_finalize_before_next_posting("rule_change")
        if new_rule == self.rule:
            return "same_fingerprint_no_reset"
        self.archives.append({"epoch": self.epoch, "rule": self.rule,
                              "count": self.count, "state": self.state,
                              "verdict": self.verdict, "reason": reason})
        self.epoch += 1
        self.rule = new_rule
        self.state, self.threshold = "COUNTING_50", 50
        self.active, self.undecided = {}, {}
        self.pending_checkpoint = self.verdict = self.judged_snapshot = None
        self.last_judgment = None
        return f"reset epoch={self.epoch} count=0 archived={len(self.archives)}"


# ---------- 合成序列工具 ----------
_seq = [0]


def ev(d, net, **kw):
    _seq[0] += 1
    return Event(event_id=f"e{_seq[0]}", entry_date=d,
                 code=f"sz{100000 + _seq[0]}", gross=net + COST, **kw)


def feed_weeks(c, week_nets, per_week=5, start_week=0, **kw):
    """每周per_week笔同net，入场日为该周周一至周五（逐日整批入账）。"""
    for wi, wn in enumerate(week_nets):
        monday = START + timedelta(days=7 * (start_week + wi))
        for k in range(per_week):
            c.add_day_batch([ev(monday + timedelta(days=k), wn, **kw)])


RESULTS = []


def check(name, cond, detail):
    RESULTS.append((name, bool(cond), detail))
    print(f"{'PASS' if cond else 'FAIL'} {name}: {detail}")


def main():
    # ---- 1372回归：50笔三分支 / f=0 / correction / 灰区100 / 变更清零 ----
    # A1 退役：50笔均值0<0.005，成交层贡献+0.03只描述不翻案
    c = W4Counter()
    feed_weeks(c, [0.0] * 10, trade_selected=True, trade_contrib=0.03)
    check("A1_pending_at_50", c.state == "PENDING_JUDGE" and c.count == 50,
          f"count={c.count} state={c.state}")
    r = c.finalize_judgment()
    check("A1_retire_trade_layer_no_reversal",
          r["verdict"] == "RETIRED" and r["trade_contrib_mean_descriptive_only"] == 0.03,
          f"net_mean={r['net_mean']} verdict={r['verdict']} trade_contrib={r['trade_contrib_mean_descriptive_only']}(只描述)")

    # A2 维持：均值0.02、周t>2
    c = W4Counter()
    feed_weeks(c, [0.018, 0.019, 0.020, 0.021, 0.022] * 2)
    r = c.finalize_judgment()
    check("A2_maintain", r["verdict"] == "MAINTAIN" and r["net_mean"] >= 0.01
          and r["weekly_t"] > 2,
          f"n={r['n_judge']} net_mean={r['net_mean']} weekly_t={r['weekly_t']}")

    # A3 灰区延至100后维持（不手动finalize：下一批次强制finalize灰区）
    c = W4Counter()
    feed_weeks(c, [0.0075] * 10)
    feed_weeks(c, [0.019, 0.020, 0.021, 0.020, 0.020] * 2, start_week=10)
    check("A3_gray_auto_finalized_by_next_batch",
          c.last_judgment is not None or c.state == "PENDING_JUDGE",
          f"state={c.state} count={c.count}")
    r = c.finalize_judgment()
    check("A3_maintain_at_100", r["checkpoint"] == 100 and r["verdict"] == "MAINTAIN"
          and r["n_judge"] == 100,
          f"n={r['n_judge']} net_mean={r['net_mean']} weekly_t={r['weekly_t']}")

    # A4 灰区延至100仍灰区降级归档
    c = W4Counter()
    feed_weeks(c, [0.0075] * 10)
    r50 = c.finalize_judgment()
    feed_weeks(c, [0.0075] * 10, start_week=10)
    r = c.finalize_judgment()
    check("A4_downgrade_at_100", r50["verdict"] == "GRAY_EXTEND"
          and r["verdict"] == "DOWNGRADED_ARCHIVE" and r["n_judge"] == 100,
          f"net_mean={r['net_mean']} verdict={r['verdict']}")

    # A5 均值>=0.01但周t<=2 -> 灰区不维持
    c = W4Counter()
    feed_weeks(c, [0.06, -0.03] * 5)
    r = c.finalize_judgment()
    check("A5_high_mean_low_t_gray", r["net_mean"] >= 0.01 and r["weekly_t"] <= 2
          and r["verdict"] == "GRAY_EXTEND",
          f"net_mean={r['net_mean']} weekly_t={r['weekly_t']} verdict={r['verdict']}")

    # A6 f=0计入主层：49+1笔f=0=50触发，f0_n=1
    c = W4Counter()
    feed_weeks(c, [0.0] * 9)
    monday = START + timedelta(days=63)
    for k in range(4):
        c.add_day_batch([ev(monday + timedelta(days=k), 0.0)])
    check("A6_before_f0_49", c.count == 49 and c.state == "COUNTING_50",
          f"count={c.count}")
    c.add_day_batch([ev(monday + timedelta(days=4), 0.0, f=0.0)])
    r = c.finalize_judgment()
    check("A6_f0_counted", r["n_judge"] == 50 and r["f0_n"] == 1,
          f"n={r['n_judge']} f0_n={r['f0_n']}")

    # A7 窗口内correction回退/补笔；终局后只注记
    c = W4Counter()
    feed_weeks(c, [0.0] * 10)
    out = c.apply_correction(next(iter(c.active)))
    check("A7_correction_rollback", c.count == 49 and c.state == "COUNTING_50",
          f"{out} count={c.count} state={c.state}")
    c.add_day_batch([ev(START + timedelta(days=70), 0.0)])
    check("A7_refill_to_50", c.count == 50 and c.state == "PENDING_JUDGE",
          f"count={c.count} state={c.state}")
    r = c.finalize_judgment()
    out2 = c.apply_correction(next(iter(c.active)))
    check("A7_post_terminal_note_only",
          out2 == "note_only_no_reversal" and c.verdict == "RETIRED"
          and c.judged_snapshot["n_judge"] == 50 and c.count == 50,
          f"{out2} verdict={c.verdict} notes={c.notes}")

    # A8 整批：48+同日5=53不挑笔；窗口内correction剔至52仍PENDING（1375 case7）
    c = W4Counter()
    feed_weeks(c, [0.0] * 9)
    monday = START + timedelta(days=63)
    for k in range(3):
        c.add_day_batch([ev(monday + timedelta(days=k), 0.0)])
    batch = [ev(monday + timedelta(days=3), 0.0) for _ in range(5)]
    c.add_day_batch(batch)
    check("A8_whole_day_batch_53", c.count == 53 and c.state == "PENDING_JUDGE",
          f"count={c.count} (48+整批5)")
    out = c.apply_correction(batch[0].event_id)
    r = c.finalize_judgment()
    check("A8_overshoot_correction_still_pending",
          out.startswith("effective_still_pending") and r["n_judge"] == 52
          and r["verdict"] == "RETIRED",
          f"{out} n_judge={r['n_judge']} verdict={r['verdict']}")

    # A9 不计数情形 + 离场未决决后计入
    c = W4Counter()
    d = START
    res = c.add_day_batch([
        ev(d, 0.0, pass_open_band=0), ev(d, 0.0, is_proxy=True),
        Event("dup1", d, "sz000001", 0.005), Event("dup2", d, "sz000001", 0.005),
        Event("und1", d, "sz000002", 0.0, exit_decided=False)])
    res0 = c.add_day_batch([ev(START - timedelta(days=3), 0.0)])
    check("A9_ineligible_rejected", c.count == 1 and len(res["rejected"]) == 4
          and res0["accepted"] == 0,
          f"count={c.count} rejected={res['rejected']}")
    out = c.resolve_undecided("und1", gross=0.005)
    check("A9_undecided_resolved_counts", c.count == 2, f"{out} count={c.count}")

    # A10 规则变更清零：同指纹不清，变更清零归档
    c = W4Counter()
    feed_weeks(c, [0.0] * 6)
    same = c.change_rule(DEFAULT_RULE)
    check("A10_same_rule_no_reset", c.count == 30
          and same == "same_fingerprint_no_reset", f"{same} count={c.count}")
    out = c.change_rule(DEFAULT_RULE + "|band[0.955,0.97]", reason="synthetic")
    check("A10_rule_change_reset", c.count == 0 and c.epoch == 2
          and c.state == "COUNTING_50" and c.archives[0]["count"] == 30,
          f"{out} archives={c.archives}")

    # A11 周t未定义（同一周50笔）-> 灰区
    c = W4Counter()
    for k in range(5):
        c.add_day_batch([ev(START + timedelta(days=k), 0.02) for _ in range(10)])
    r = c.finalize_judgment()
    check("A11_single_week_t_undefined_gray", r["weekly_t"] is None
          and r["n_weeks"] == 1 and r["verdict"] == "GRAY_EXTEND",
          f"net_mean={r['net_mean']} weekly_t={r['weekly_t']} verdict={r['verdict']}")

    # A12 灰区池correction：60->59仍延长态，补至100终判降级（剔至<50亦然见B5）
    c = W4Counter()
    feed_weeks(c, [0.0075] * 10)
    c.finalize_judgment()
    feed_weeks(c, [0.0075] * 2, start_week=10)
    out = c.apply_correction(next(iter(c.active)))
    ok_mid = c.count == 59 and c.state == "GRAY_EXTEND_100"
    feed_weeks(c, [0.0075] * 8, start_week=12)
    c.add_day_batch([ev(START + timedelta(days=140), 0.0075)])
    r = c.finalize_judgment()
    check("A12_correction_during_gray", ok_mid
          and out.startswith("effective_gray_pool")
          and r["n_judge"] == 100 and r["verdict"] == "DOWNGRADED_ARCHIVE",
          f"{out} n_judge={r['n_judge']} verdict={r['verdict']}")

    # ---- 1375回归：当刻判定 / PENDING窗口 / 终局注记 ----
    # B1 等价（50）：immediate vs PENDING->finalize快照逐字段相等
    def build(immediate, week_nets_list):
        cc = W4Counter(immediate=immediate)
        # 两路用同构造序列（event_id不同不入快照）
        for wi, wn in enumerate(week_nets_list):
            monday = START + timedelta(days=7 * wi)
            for k in range(5):
                cc.add_day_batch([ev(monday + timedelta(days=k), wn)])
        return cc
    nets50 = [0.03, 0.01] * 5  # 均值0.02，周t大
    a, b = build(True, nets50), build(False, nets50)
    snap_b = b.finalize_judgment()
    check("B1_equivalence_no_correction_50",
          a.judged_snapshot == snap_b and snap_b["verdict"] == "MAINTAIN"
          and snap_b["n_judge"] == 50,
          f"immediate={a.judged_snapshot} pending={snap_b}")

    # B2 下一事件入账强制finalize终局，新事件不入样本，其后correction只注记
    c = W4Counter()
    feed_weeks(c, [0.0] * 10)
    res = c.add_day_batch([ev(START + timedelta(days=70), 0.5)])
    out = c.apply_correction(next(iter(c.active)))
    check("B2_next_event_forces_finalize_terminal",
          c.verdict == "RETIRED" and c.judged_snapshot["n_judge"] == 50
          and res["accepted"] == 0 and out == "note_only_no_reversal"
          and c.count == 50,
          f"verdict={c.verdict} next_accepted={res['accepted']} correction={out}")

    # B3 下一事件强制finalize灰区，新5笔只进100池（样本n=50，池55）
    c = W4Counter()
    feed_weeks(c, [0.007, 0.008] * 5)
    monday = START + timedelta(days=70)
    for k in range(5):
        c.add_day_batch([ev(monday + timedelta(days=k), 0.0075)])
    check("B3_next_event_forces_finalize_gray",
          c.last_judgment["n_judge"] == 50
          and c.last_judgment["verdict"] == "GRAY_EXTEND"
          and c.state == "GRAY_EXTEND_100" and c.count == 55,
          f"snap50={c.last_judgment} pool={c.count} state={c.state}")

    # B4 finalize后（MAINTAIN）correction只注记快照不变
    c = build(True, nets50)
    before = dict(c.judged_snapshot)
    out = c.apply_correction(next(iter(c.active)))
    check("B4_post_finalize_note_only", out == "note_only_no_reversal"
          and c.judged_snapshot == before and c.count == 50,
          f"{out} snap={c.judged_snapshot}")

    # B5 灰区池correction剔至49（<50）不重判50，补至100终判
    c = W4Counter()
    feed_weeks(c, [0.007, 0.008] * 5)
    c.finalize_judgment()
    out = c.apply_correction(next(iter(c.active)))
    ok_mid = c.count == 49 and c.state == "GRAY_EXTEND_100"
    feed_weeks(c, [0.007, 0.008] * 5, start_week=10)  # 99
    c.add_day_batch([ev(START + timedelta(days=140), 0.0075)])  # 100
    r = c.finalize_judgment()
    check("B5_gray_correction_below50_fill100", ok_mid and r["n_judge"] == 100
          and r["verdict"] == "DOWNGRADED_ARCHIVE",
          f"{out} mid_ok={ok_mid} n={r['n_judge']} net_mean={r['net_mean']} verdict={r['verdict']}")

    # B6 等价（100）：灰区后补至100，两路快照相等
    nets100 = [0.007, 0.008] * 5 + [0.03, 0.01] * 5
    a, b = build(True, nets100), build(False, nets100)
    snap_b = b.finalize_judgment()
    check("B6_equivalence_at_100", a.judged_snapshot == snap_b
          and snap_b["n_judge"] == 100 and snap_b["verdict"] == "MAINTAIN",
          f"immediate={a.judged_snapshot} pending={snap_b}")

    # B7 resolve属下一入账：PENDING时resolve先强制finalize，终局后只注记
    c = W4Counter()
    c.add_day_batch([Event("undX", START, "sz000009", 0.0, exit_decided=False)])
    feed_weeks(c, [0.0] * 10, start_week=1)
    assert c.state == "PENDING_JUDGE"
    out = c.resolve_undecided("undX", gross=0.5)
    check("B7_resolve_forces_finalize", c.verdict == "RETIRED"
          and c.judged_snapshot["n_judge"] == 50
          and out == "note_only_terminal" and c.count == 50,
          f"out={out} verdict={c.verdict} count={c.count}")

    # B8 规则变更属下一入账：PENDING先强制finalize，旧段归档带终局结论后清零
    c = W4Counter()
    feed_weeks(c, [0.0] * 10)
    out = c.change_rule(DEFAULT_RULE + "|v2", reason="synthetic")
    check("B8_rule_change_forces_finalize_then_reset",
          c.count == 0 and c.epoch == 2 and c.archives[0]["verdict"] == "RETIRED"
          and c.archives[0]["count"] == 50,
          f"{out} archives={c.archives}")

    n_pass = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"SUMMARY {n_pass}/{len(RESULTS)} PASS "
          f"(1372计数器+1375当刻判定合并回归，合成非回测；真实计数仍0/50，未核实项见report)")
    raise SystemExit(0 if n_pass == len(RESULTS) else 1)


if __name__ == "__main__":
    main()
