#!/usr/bin/env python3
"""1375 W4 counter judge-timing ruling: synthetic validation only.

Ruling implemented:
- Formal caliber = immediate judgment anchored at the threshold-crossing
  batch posting (1362). PENDING_JUDGE is only the intermediate state in
  the correction window between that posting and finalize.
- finalize must happen before the next event batch is posted; posting a
  next batch while PENDING auto-finalizes first (ledger-sequence order).
- Correction submitted in the window (before finalize / before next
  event posting): effective; dropping below threshold rolls back to
  counting and later batches fill in (1364). Correction after finalize:
  final branch (RETIRED/MAINTAIN/DOWNGRADED) -> note only, no rollback,
  no fill (1362); GRAY_EXTEND (non-final) -> effective for the 100 pool,
  fill to 100, no re-judging of 50 (1372 case12).
- Thresholds unchanged: 50/100, net mean <0.005 retire, >=0.01 and
  weekly t>2 maintain, else gray. net = gross - 0.005, unweighted.
Synthetic sequences only; no market data, no backtest, 0 new parameters.
"""
import math
from datetime import date, timedelta

START = date(2026, 12, 14)  # Monday


def weekly_t(events):
    """1362: ISO year-week groups, week value = mean net, one-sample t."""
    weeks = {}
    for e in events:
        iso = e["entry"].isocalendar()
        weeks.setdefault((iso[0], iso[1]), []).append(e["net"])
    vals = [sum(v) / len(v) for v in weeks.values()]
    if len(vals) < 2:
        return None
    m = sum(vals) / len(vals)
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
    if sd == 0:
        return math.inf if m > 0 else (-math.inf if m < 0 else 0.0)
    return m / (sd / math.sqrt(len(vals)))


def judge(events, threshold):
    n = len(events)
    mean = sum(e["net"] for e in events) / n
    t = weekly_t(events)
    if mean < 0.005:
        branch = "RETIRED"
    elif mean >= 0.01 and t is not None and t > 2:
        branch = "MAINTAIN"
    elif threshold == 50:
        branch = "GRAY_EXTEND"
    else:
        branch = "DOWNGRADED_ARCHIVE"
    return {"n": n, "mean": mean, "weekly_t": t, "branch": branch,
            "threshold": threshold}


class Counter:
    """Ledger-sequence ordered counter with PENDING correction window."""

    def __init__(self, immediate=False):
        self.events = []          # counted events (dicts)
        self.state = "COUNTING"   # COUNTING/PENDING_JUDGE/GRAY_EXTEND/FINAL
        self.threshold = 50
        self.snapshot = None      # last finalized judgment
        self.notes = []
        self.seq = 0
        self.immediate = immediate  # finalize in same posting operation

    def _next_seq(self):
        self.seq += 1
        return self.seq

    def post_batch(self, events):
        """Post one entry_date batch. Next-event posting forces finalize."""
        seq = self._next_seq()
        if self.state == "PENDING_JUDGE":
            self.finalize()  # deadline: before next event enters the pool
        if self.state == "FINAL":
            self.notes.append(f"seq{seq}: batch after FINAL ignored")
            return "IGNORED_FINAL"
        self.events.extend(events)
        if len(self.events) >= self.threshold:
            self.state = "PENDING_JUDGE"
            if self.immediate:
                self.finalize()
            return "PENDING_JUDGE" if self.state == "PENDING_JUDGE" else self.state
        return self.state

    def finalize(self):
        assert self.state == "PENDING_JUDGE", self.state
        self.snapshot = judge(self.events, self.threshold)
        if self.snapshot["branch"] == "GRAY_EXTEND":
            self.state = "GRAY_EXTEND"
            self.threshold = 100
        else:
            self.state = "FINAL"
        return self.snapshot

    def correction(self, event_id):
        """Returns disposition string. Sequence order decides the window."""
        seq = self._next_seq()
        if self.state == "PENDING_JUDGE":
            # In-window: before finalize and before next event posting.
            before = len(self.events)
            self.events = [e for e in self.events if e["id"] != event_id]
            if len(self.events) == before:
                return "NOT_FOUND"
            if len(self.events) < self.threshold:
                self.state = "COUNTING" if self.threshold == 50 else "GRAY_EXTEND"
                return "EFFECTIVE_ROLLBACK_FILL_LATER"
            return "EFFECTIVE_STILL_PENDING"
        if self.state == "GRAY_EXTEND":
            # 50 judgment finalized but non-final: effective for 100 pool.
            before = len(self.events)
            self.events = [e for e in self.events if e["id"] != event_id]
            if len(self.events) == before:
                return "NOT_FOUND"
            return "EFFECTIVE_GRAY_POOL_FILL_TO_100"
        if self.state == "FINAL":
            self.notes.append(f"seq{seq}: late correction {event_id} note only")
            return "NOTE_ONLY_NO_ROLLBACK"
        # COUNTING: ordinary pre-threshold removal
        before = len(self.events)
        self.events = [e for e in self.events if e["id"] != event_id]
        return "EFFECTIVE_COUNTING" if len(self.events) < before else "NOT_FOUND"


def make_events(start_id, nets, start_week=0):
    """One event per weekday, 5 per week, from START + start_week weeks."""
    evs = []
    for i, net in enumerate(nets):
        wk, dow = divmod(i, 5)
        evs.append({"id": start_id + i, "net": net,
                    "entry": START + timedelta(weeks=start_week + wk, days=dow)})
    return evs


def post_in_batches(c, events, size=5):
    for i in range(0, len(events), size):
        c.post_batch(events[i:i + size])


results = []


def check(name, cond, detail):
    results.append((name, bool(cond), detail))
    print(f"{'PASS' if cond else 'FAIL'} {name}: {detail}")


# Case 1: equivalence, no in-window correction.
# Weekly means alternate 0.03/0.01 -> mean 0.02, weekly t large.
nets = [0.03] * 5 + [0.01] * 5
nets = nets * 5  # 50 events, 10 weeks
a, b = Counter(immediate=True), Counter(immediate=False)
post_in_batches(a, make_events(0, nets))
post_in_batches(b, make_events(0, nets))
assert b.state == "PENDING_JUDGE"
snap_b = b.finalize()
check("case1_equivalence_no_correction",
      a.snapshot == snap_b and snap_b["branch"] == "MAINTAIN"
      and snap_b["n"] == 50,
      f"immediate={a.snapshot} pending_finalize={snap_b}")

# Case 2: correction in window drops 50->49, rollback, fill 1, re-judge.
c = Counter()
post_in_batches(c, make_events(0, [0.0] * 50))
assert c.state == "PENDING_JUDGE"
disp = c.correction(7)
check("case2a_in_window_rollback",
      disp == "EFFECTIVE_ROLLBACK_FILL_LATER" and c.state == "COUNTING"
      and len(c.events) == 49 and c.snapshot is None,
      f"disp={disp} state={c.state} n={len(c.events)}")
c.post_batch(make_events(100, [0.0], start_week=10))
snap = c.finalize()
check("case2b_fill_then_judge",
      snap["n"] == 50 and snap["branch"] == "RETIRED",
      f"after fill snap={snap}")

# Case 3: correction after next event posting -> auto-finalize first,
# late correction note only, judged batch not rolled back.
c = Counter()
post_in_batches(c, make_events(0, [0.0] * 50))
assert c.state == "PENDING_JUDGE"
ret = c.post_batch(make_events(200, [0.5], start_week=10))  # next event
disp = c.correction(3)
check("case3_late_correction_no_rollback",
      ret == "IGNORED_FINAL" and c.snapshot["n"] == 50
      and c.snapshot["branch"] == "RETIRED"
      and disp == "NOTE_ONLY_NO_ROLLBACK" and len(c.events) == 50,
      f"next_post={ret} snap={c.snapshot} disp={disp} n={len(c.events)}")

# Case 4: correction after finalize (MAINTAIN) note only.
c = Counter(immediate=True)
post_in_batches(c, make_events(0, nets))
before = dict(c.snapshot)
disp = c.correction(0)
check("case4_post_finalize_note_only",
      disp == "NOTE_ONLY_NO_ROLLBACK" and c.snapshot == before
      and len(c.events) == 50,
      f"disp={disp} snap={c.snapshot}")

# Case 5: gray at 50, correction in extension effective, fill to 100.
c = Counter()
post_in_batches(c, make_events(0, ([0.007]*5+[0.008]*5)*5))
snap50 = c.finalize()
disp = c.correction(0)  # 50 -> 49 in gray pool, no re-judge of 50
post_in_batches(c, make_events(300, ([0.007]*5+[0.008]*5)*5+[0.0075], start_week=10))
snap100 = c.finalize()
check("case5_gray_correction_fill_100",
      snap50["branch"] == "GRAY_EXTEND"
      and disp == "EFFECTIVE_GRAY_POOL_FILL_TO_100"
      and snap100["n"] == 100
      and snap100["branch"] == "DOWNGRADED_ARCHIVE",
      f"snap50={snap50} disp={disp} snap100={snap100}")

# Case 6: next batch while PENDING(gray-bound) auto-finalizes gray first,
# then its events count toward 100 only (not into the 50 sample).
c = Counter()
post_in_batches(c, make_events(0, ([0.007]*5+[0.008]*5)*5))
assert c.state == "PENDING_JUDGE" and c.snapshot is None
ret = c.post_batch(make_events(400, [0.0075] * 5, start_week=10))
check("case6_next_event_forces_finalize",
      c.snapshot["n"] == 50 and c.snapshot["branch"] == "GRAY_EXTEND"
      and c.state == "GRAY_EXTEND" and len(c.events) == 55,
      f"ret={ret} snap50={c.snapshot} pool_n={len(c.events)}")

# Case 7: whole batch overshoot 48+5=53; in-window correction 53->52
# still >=50, stays PENDING, finalize n=52 (no picking to exactly 50).
c = Counter()
post_in_batches(c, make_events(0, [0.0] * 45))
c.post_batch(make_events(500, [0.0] * 3, start_week=9))   # 48
c.post_batch(make_events(510, [0.0] * 5, start_week=10))  # 53 whole batch
assert c.state == "PENDING_JUDGE" and len(c.events) == 53
disp = c.correction(510)
snap = c.finalize()
check("case7_overshoot_correction_still_pending",
      disp == "EFFECTIVE_STILL_PENDING" and snap["n"] == 52
      and snap["branch"] == "RETIRED",
      f"disp={disp} snap={snap}")

# Case 8: equivalence at the 100 threshold as well.
gray_then_good = ([0.007]*5+[0.008]*5)*5 + ([0.03] * 5 + [0.01] * 5) * 5
a, b = Counter(immediate=True), Counter(immediate=False)
post_in_batches(a, make_events(0, gray_then_good))
post_in_batches(b, make_events(0, gray_then_good))
# b: 50-batch auto-finalized by next posting; final batch left PENDING
assert b.state == "PENDING_JUDGE"
snap_b = b.finalize()
check("case8_equivalence_at_100",
      a.snapshot == snap_b and snap_b["n"] == 100
      and snap_b["branch"] == "MAINTAIN",
      f"immediate={a.snapshot} pending_finalize={snap_b}")

passed = sum(1 for _, ok, _ in results if ok)
print(f"SUMMARY {passed}/{len(results)} PASS")
print("RULING immediate-anchored; PENDING only correction window; "
      "finalize before next event posting; in-window correction "
      "rollback+fill; post-final note only; gray-pool correction "
      "effective to 100; thresholds 50/100 0.005/0.01/t>2 unchanged")
raise SystemExit(0 if passed == len(results) else 1)
