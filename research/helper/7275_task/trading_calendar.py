#!/usr/bin/env python3
"""A-share trading-day calendar, coverage 2026-12-23..2027-12-31 (7275).

Source: State Council General Office holiday notices.
- 2026: 国办发明电〔2025〕7号 (2025-11-04); last 2026 block is National
  Day Oct 1-7, so 2026-12-23..31 has no weekday closure (Dec 25 Fri is
  a trading day in mainland China).
- 2027: 国办发明电〔2026〕10号 (2026-11-05, gov.cn via gd.gov.cn
  repost): 元旦 Jan1-3, 春节 Feb5-13, 清明 Apr3-5, 劳动 May1-5,
  端午 Jun9, 中秋 Sep15, 国庆 Oct1-7. Weekday closures below = 18.
  Make-up workdays (Jan31, Feb14, May8, Sep26, Oct9) are Sundays/
  Saturdays: exchanges stay shut, weekend rule already covers them.
Exchange-specific extra closures, if any, are NOT in this file:
未核实. Fail-closed outside coverage: callers must refuse booking
rather than guess; update this file when the 2028 notice lands
(usually November) before 2027-12-31.
"""
import datetime as dt

COVER_START = dt.date(2026, 12, 23)
COVER_END = dt.date(2027, 12, 31)
HOLIDAYS_2027 = {
    "2027-01-01",
    "2027-02-05", "2027-02-08", "2027-02-09", "2027-02-10",
    "2027-02-11", "2027-02-12",
    "2027-04-05",
    "2027-05-03", "2027-05-04", "2027-05-05",
    "2027-06-09",
    "2027-09-15",
    "2027-10-01", "2027-10-04", "2027-10-05", "2027-10-06",
    "2027-10-07",
}


def in_coverage(d):
    return COVER_START <= d <= COVER_END


def is_trading_day(d):
    """True/False inside coverage; None outside (unknown, fail-closed)."""
    if not in_coverage(d):
        return None
    return d.weekday() < 5 and d.isoformat() not in HOLIDAYS_2027


def prev_trading_day(d):
    """Last trading day strictly before d; None if walks out of coverage
    (2026-12-23's prev is outside coverage, callers fall back)."""
    x = d - dt.timedelta(days=1)
    while in_coverage(x):
        if is_trading_day(x):
            return x
        x -= dt.timedelta(days=1)
    return None


def next_trading_day(d):
    """First trading day strictly after d; None beyond coverage."""
    x = d + dt.timedelta(days=1)
    while in_coverage(x):
        if is_trading_day(x):
            return x
        x += dt.timedelta(days=1)
    return None


def notice_lookback_dates(today):
    """EM notice dates a preopen run must fetch: at least today-3..today
    (7274), extended back to the previous trading day so disclosures
    from the last trading evening and the whole break are covered
    (Spring Festival: 2027-02-15 needs 02-04..02-15, 12 dates; the
    7274 fixed 4-day lookback missed 02-05..02-11 notices)."""
    start = today - dt.timedelta(days=3)
    prev = prev_trading_day(today)
    if prev is not None and prev < start:
        start = prev
    out, x = [], start
    while x <= today:
        out.append(x.isoformat())
        x += dt.timedelta(days=1)
    return out
