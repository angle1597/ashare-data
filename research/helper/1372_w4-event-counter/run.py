#!/usr/bin/env python3
"""1372 W4事件计数器逻辑校验（合成序列，非回测）。

规则源：1362主判定层预注册 + 92项判别线。
- 主判定层=事件层；成交层双记只描述不翻案。
- 计数单位：entry_date>=2026-12-14、pass_open_band=1、离场已决的事件；同日多只全计，
  同股同日一笔；累计首次>=50的入场日整批纳入（n_judge>=50，可51-54），100同理整批。
- net=gross-0.005逐笔不加权；f=0事件计入主层并标f0。
- 50笔判定三分支：均值<0.005退役；>=0.01且周t>2维持观察；其余灰区只延长一次至100同线终判，
  100仍灰区降级归档。周t：entry_date的ISO年-周分组、周值=该周net均值、一样本t(ddof=1)，
  周数<2则t未定义=未达维持线。
- correction（isST占位更正等）：终局判定前剔除生效、计数回退、须补笔再达门槛；
  终局判定后只作注记不翻案（1362§3）。
- 任一冻结规则变更=新预注册、计数清零重起、旧段归档（1362§4）；指纹不变不清零。
两阶段判定：批次入账使计数首次>=门槛时进入PENDING_JUDGE（整批已纳入），
finalize_judgment()才执行判定；PENDING期间correction剔除使计数<门槛则回退到计数态等补笔。
"""
import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from statistics import mean, stdev

START = date(2026, 12, 14)
COST = 0.005
RETIRE_LINE, MAINTAIN_LINE, T_LINE = 0.005, 0.01, 2.0
DEFAULT_RULE = "band[0.96,0.97]|rp60<=0.5|hold1|cost0.005|50/0.005/0.01/t>2|event-layer|f0-in|gray100"
TERMINAL = {"RETIRED", "MAINTAIN", "DOWNGRADED_ARCHIVE"}


@dataclass
class Event:
    event_id: str
    entry_date: date
    code: str
    gross: float
    pass_open_band: int = 1
    exit_decided: bool = True
    f: float = 1.0            # 成交层整手比例；f=0主层照计
    is_proxy: bool = False     # 1356代理干跑永不计入
    trade_selected: bool = False   # 成交层双记（只描述）
    trade_contrib: float = 0.0     # 成交层双记（只描述）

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


class W4EventCounter:
    def __init__(self, rule=DEFAULT_RULE):
        self.rule = rule
        self.epoch = 1
        self.state = "COUNTING_50"      # COUNTING_50/PENDING_JUDGE/GRAY_EXTEND_100/终局三态
        self.threshold = 50
        self.active = {}                # event_id -> Event（已计数）
        self.undecided = {}             # event_id -> Event（离场未决，暂不计）
        self.pending_checkpoint = None  # 50 or 100
        self.verdict = None
        self.judged_snapshot = None     # 终局判定时的冻结快照
        self.notes = []                 # 判定后correction注记等
        self.archives = []              # 规则变更归档的旧段
        self.history = []

    @property
    def count(self):
        return len(self.active)

    def _eligibility(self, e):
        if e.entry_date < START:
            return "entry_before_2026-12-14"
        if e.is_proxy:
            return "proxy_dryrun_never_counts"
        if e.pass_open_band != 1:
            return "out_of_band_or_no_open"
        if e.event_id in self.active or e.event_id in self.undecided:
            return "duplicate_event_id"
        if any(a.entry_date == e.entry_date and a.code == e.code for a in self.active.values()):
            return "duplicate_code_same_day"
        if any(a.entry_date == e.entry_date and a.code == e.code for a in self.undecided.values()):
            return "duplicate_code_same_day"
        return None

    def add_day_batch(self, events):
        """整批入账：同一入场日的事件整批纳入，禁日内挑笔凑恰好50/100。"""
        if self.state in TERMINAL:
            return {"accepted": 0, "rejected": [(e.event_id, "terminal_state") for e in events]}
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
        return {"accepted": accepted, "rejected": rejected, "count": self.count, "state": self.state}

    def _maybe_pending(self):
        if self.state in ("COUNTING_50", "GRAY_EXTEND_100") and self.count >= self.threshold:
            self.pending_checkpoint = self.threshold
            self.state = "PENDING_JUDGE"
            self.history.append(f"reach>={self.threshold} count={self.count} -> PENDING_JUDGE(整批纳入)")

    def resolve_undecided(self, event_id, gross):
        """离场决后按原entry_date归入计数；终局后只注记。"""
        e = self.undecided.pop(event_id, None)
        if e is None:
            return "not_found"
        if self.state in TERMINAL:
            self.notes.append(f"resolve_after_terminal:{event_id}")
            return "note_only_terminal"
        e.exit_decided, e.gross = True, gross
        self.active[event_id] = e
        self._maybe_pending()
        return f"counted count={self.count} state={self.state}"

    def apply_correction(self, event_id, reason="isST_correction"):
        """判定前剔除生效计数回退须补笔；终局后只注记不翻案。"""
        if self.state in TERMINAL:
            self.notes.append(f"correction_after_terminal:{event_id}:{reason}")
            return "note_only_no_reversal"
        if event_id in self.undecided:
            del self.undecided[event_id]
            return "removed_undecided"
        if event_id not in self.active:
            return "not_found"
        del self.active[event_id]
        if self.state == "PENDING_JUDGE" and self.count < self.pending_checkpoint:
            # 回退到计数态（50或灰区100），等后续批次补笔再达门槛
            self.state = "COUNTING_50" if self.pending_checkpoint == 50 else "GRAY_EXTEND_100"
            self.history.append(f"correction {event_id} count->{self.count} <{self.pending_checkpoint} 回退等补笔")
            self.pending_checkpoint = None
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
        self.history.append(f"judge@{cp} {rec}")
        self.pending_checkpoint = None
        if verdict == "GRAY_EXTEND":
            self.state, self.threshold = "GRAY_EXTEND_100", 100
        else:
            self.state = self.verdict = verdict
            self.judged_snapshot = rec
        return rec

    def change_rule(self, new_rule, reason=""):
        if new_rule == self.rule:
            return "same_fingerprint_no_reset"
        self.archives.append({"epoch": self.epoch, "rule": self.rule, "count": self.count,
                              "state": self.state, "verdict": self.verdict, "reason": reason})
        self.epoch += 1
        self.rule = new_rule
        self.state, self.threshold = "COUNTING_50", 50
        self.active, self.undecided = {}, {}
        self.pending_checkpoint = self.verdict = self.judged_snapshot = None
        return f"reset epoch={self.epoch} count=0 archived={len(self.archives)}"


# ---------- 合成序列工具 ----------
_seq = [0]


def ev(d, net, **kw):
    _seq[0] += 1
    return Event(event_id=f"e{_seq[0]}", entry_date=d, code=f"sz{100000 + _seq[0]}",
                 gross=net + COST, **kw)


def feed_weeks(c, week_nets, per_week=5, start_week=0):
    """week_nets: 每周net均值列表；每周per_week笔同值，入场日为该周周一至周五。"""
    for wi, wn in enumerate(week_nets):
        monday = START + timedelta(days=7 * (start_week + wi))
        for k in range(per_week):
            c.add_day_batch([ev(monday + timedelta(days=k), wn)])


RESULTS = []


def check(name, cond, detail):
    RESULTS.append((name, bool(cond), detail))
    print(f"{'PASS' if cond else 'FAIL'} {name}: {detail}")


def main():
    # 用例1 退役分支：50笔net均值0<0.005（成交层双记为正也不翻案）
    c = W4EventCounter()
    for wi in range(10):
        monday = START + timedelta(days=7 * wi)
        for k in range(5):
            c.add_day_batch([ev(monday + timedelta(days=k), 0.0, trade_selected=True, trade_contrib=0.03)])
    check("case1_pending_at_50", c.state == "PENDING_JUDGE" and c.count == 50, f"count={c.count} state={c.state}")
    r = c.finalize_judgment()
    check("case1_retire_trade_layer_no_reversal", r["verdict"] == "RETIRED" and r["trade_contrib_mean_descriptive_only"] == 0.03,
          f"net_mean={r['net_mean']} verdict={r['verdict']} trade_contrib={r['trade_contrib_mean_descriptive_only']}(只描述)")

    # 用例2 维持分支：均值0.02、周均值稳定为正->周t>2
    c = W4EventCounter()
    feed_weeks(c, [0.018, 0.019, 0.020, 0.021, 0.022] * 2)
    r = c.finalize_judgment()
    check("case2_maintain", r["verdict"] == "MAINTAIN" and r["net_mean"] >= 0.01 and r["weekly_t"] > 2,
          f"n={r['n_judge']} net_mean={r['net_mean']} weekly_t={r['weekly_t']} n_weeks={r['n_weeks']}")

    # 用例3 灰区延长至100后维持：前50均值0.0075灰区，后50均值0.02->总均值0.01375
    c = W4EventCounter()
    feed_weeks(c, [0.0075] * 10)
    r50 = c.finalize_judgment()
    check("case3_gray_at_50", r50["verdict"] == "GRAY_EXTEND" and c.state == "GRAY_EXTEND_100" and c.threshold == 100,
          f"net_mean={r50['net_mean']} state={c.state}")
    feed_weeks(c, [0.019, 0.020, 0.021, 0.020, 0.020] * 2, start_week=10)
    r100 = c.finalize_judgment()
    check("case3_maintain_at_100", r100["checkpoint"] == 100 and r100["verdict"] == "MAINTAIN",
          f"n={r100['n_judge']} net_mean={r100['net_mean']} weekly_t={r100['weekly_t']}")

    # 用例4 灰区延长至100仍灰区->降级归档（不宣称边际为零）
    c = W4EventCounter()
    feed_weeks(c, [0.0075] * 10)
    c.finalize_judgment()
    feed_weeks(c, [0.0075] * 10, start_week=10)
    r = c.finalize_judgment()
    check("case4_downgrade_at_100", r["verdict"] == "DOWNGRADED_ARCHIVE" and r["n_judge"] == 100,
          f"net_mean={r['net_mean']} verdict={r['verdict']}")

    # 用例5 均值>=0.01但周t<=2（周间剧烈交替）->灰区不维持
    c = W4EventCounter()
    feed_weeks(c, [0.06, -0.03] * 5)
    r = c.finalize_judgment()
    check("case5_high_mean_low_t_gray", r["net_mean"] >= 0.01 and r["weekly_t"] <= 2 and r["verdict"] == "GRAY_EXTEND",
          f"net_mean={r['net_mean']} weekly_t={r['weekly_t']} verdict={r['verdict']}")

    # 用例6 f=0计入主层：49笔正常+1笔f=0=50触发判定，f0_n=1
    c = W4EventCounter()
    feed_weeks(c, [0.0] * 9)                                   # 45
    monday = START + timedelta(days=63)
    for k in range(4):
        c.add_day_batch([ev(monday + timedelta(days=k), 0.0)])
    check("case6_before_f0_49", c.count == 49 and c.state == "COUNTING_50", f"count={c.count}")
    c.add_day_batch([ev(monday + timedelta(days=4), 0.0, f=0.0)])
    r = c.finalize_judgment()
    check("case6_f0_counted", r["n_judge"] == 50 and r["f0_n"] == 1, f"n={r['n_judge']} f0_n={r['f0_n']}")

    # 用例7 correction剔除回退/补笔：满50待判时剔1笔->49回退，补1笔->50再判；终局后correction只注记
    c = W4EventCounter()
    feed_weeks(c, [0.0] * 10)
    victim = next(iter(c.active))
    out = c.apply_correction(victim)
    check("case7_correction_rollback", c.count == 49 and c.state == "COUNTING_50",
          f"{out} count={c.count} state={c.state}")
    c.add_day_batch([ev(START + timedelta(days=70), 0.0)])    # 补笔（新入场日整批）
    check("case7_refill_to_50", c.count == 50 and c.state == "PENDING_JUDGE", f"count={c.count} state={c.state}")
    r = c.finalize_judgment()
    survivor = next(iter(c.active))
    out2 = c.apply_correction(survivor)
    check("case7_post_terminal_note_only", out2 == "note_only_no_reversal" and c.verdict == r["verdict"] == "RETIRED"
          and c.judged_snapshot["n_judge"] == 50, f"{out2} verdict={c.verdict} notes={c.notes}")

    # 用例8 整批规则：48笔后同日整批5笔->n_judge=53，禁挑笔凑50
    c = W4EventCounter()
    feed_weeks(c, [0.0] * 9)                                   # 45
    monday = START + timedelta(days=63)
    for k in range(3):
        c.add_day_batch([ev(monday + timedelta(days=k), 0.0)])
    batch_day = monday + timedelta(days=3)
    c.add_day_batch([ev(batch_day, 0.0) for _ in range(5)])
    r = c.finalize_judgment()
    check("case8_whole_day_batch_53", r["n_judge"] == 53, f"n_judge={r['n_judge']} (48+整批5)")

    # 用例9 不计数情形+离场未决后决计入：带外/代理/12-14前/同股同日重复不计，未决决后计
    c = W4EventCounter()
    d = START
    res = c.add_day_batch([
        ev(d, 0.0, pass_open_band=0), ev(d, 0.0, is_proxy=True),
        Event("dup1", d, "sz000001", 0.005), Event("dup2", d, "sz000001", 0.005),
        Event("und1", d, "sz000002", 0.0, exit_decided=False),
    ])
    res0 = c.add_day_batch([ev(START - timedelta(days=3), 0.0)])
    check("case9_ineligible_rejected", c.count == 1 and len(res["rejected"]) == 4 and res0["accepted"] == 0,
          f"count={c.count} rejected={res['rejected']} before_start={res0['rejected']}")
    out = c.resolve_undecided("und1", gross=0.005)
    check("case9_undecided_resolved_counts", c.count == 2, f"{out} count={c.count}")

    # 用例10 规则变更清零：同指纹不清，变更清零归档旧段
    c = W4EventCounter()
    feed_weeks(c, [0.0] * 6)                                   # 30
    same = c.change_rule(DEFAULT_RULE)
    check("case10_same_rule_no_reset", c.count == 30 and same == "same_fingerprint_no_reset", f"{same} count={c.count}")
    out = c.change_rule(DEFAULT_RULE + "|band[0.955,0.97]", reason="synthetic_change")
    check("case10_rule_change_reset", c.count == 0 and c.epoch == 2 and c.state == "COUNTING_50"
          and c.archives[0]["count"] == 30, f"{out} archives={c.archives}")

    # 用例11 周t未定义：50笔全在同一周、均值0.02->t=None->灰区不维持
    c = W4EventCounter()
    for k in range(5):
        c.add_day_batch([ev(START + timedelta(days=k), 0.02) for _ in range(10)])
    r = c.finalize_judgment()
    check("case11_single_week_t_undefined_gray", r["weekly_t"] is None and r["n_weeks"] == 1
          and r["verdict"] == "GRAY_EXTEND", f"net_mean={r['net_mean']} weekly_t={r['weekly_t']} verdict={r['verdict']}")

    # 用例12 灰区延长中correction：60笔时剔1->59仍延长态，补至100终判n=100
    c = W4EventCounter()
    feed_weeks(c, [0.0075] * 10)
    c.finalize_judgment()
    feed_weeks(c, [0.0075] * 2, start_week=10)                 # 60
    victim = next(iter(c.active))
    c.apply_correction(victim)
    ok_mid = c.count == 59 and c.state == "GRAY_EXTEND_100"
    feed_weeks(c, [0.0075] * 8, start_week=12)                 # 99
    c.add_day_batch([ev(START + timedelta(days=7 * 20), 0.0075)])  # 补笔100
    r = c.finalize_judgment()
    check("case12_correction_during_gray", ok_mid and r["n_judge"] == 100 and r["verdict"] == "DOWNGRADED_ARCHIVE",
          f"mid_ok={ok_mid} n_judge={r['n_judge']} verdict={r['verdict']}")

    n_pass = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"SUMMARY {n_pass}/{len(RESULTS)} PASS (12合成用例/逻辑校验，非回测；真实计数仍0/50，未核实项见report)")
    raise SystemExit(0 if n_pass == len(RESULTS) else 1)


if __name__ == "__main__":
    main()
