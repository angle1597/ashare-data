#!/usr/bin/env python3
"""2145 W4 dual-ledger recorder spec + same-day multi-signal dry run.

Spec only. Does not change item-92 discriminant lines:
  retire if full-50 net mean (after 0.5% cost) < 0.005
  maintain if >= 0.01 and weekly t > 2   (2125, quoted unchanged)
  middle zone: unspecified in 92 -- recorded, no action invented here.
No orders, no live fetching. Synthetic signals only.
Sources pulled via PAT: 2141 report (dual-ledger/single-primary advice),
2125 report (92 lines). Unverified items are flagged, not guessed.
"""
from dataclasses import dataclass, field, asdict
from typing import Optional

# ---- 92 lines: frozen, quoted from 2125, NOT modified by this spec ----
LINE92 = {"n_full": 50, "cost": 0.005, "retire_below": 0.005,
          "maintain_at_least": 0.01, "maintain_weekly_t_gt": 2,
          "middle_zone_action": "UNSPECIFIED_UNVERIFIED"}

# ---- Recorder field spec (定版) ----
# One row per emitted signal. Both ledgers are flags on the same row,
# so the two accounts can never drift into different signal universes.
FIELD_SPEC = {
    # identity / signal (known at decision time, no lookahead fields)
    "signal_id": "str, unique, f'{date}_{code}'",
    "date": "str YYYY-MM-DD, entry (buy) date",
    "day_index": "int, trading-day index (slot arithmetic; calendar mapping unverified)",
    "code": "str, 6-digit main-board code",
    "open_ratio": "float, open/prev_close, must be in [0.96,0.97] for W4 band",
    "rp60": "float, 60d relative position, must be <=0.5",
    "sort_key": "tuple (date, code) ascending -- deterministic, known pre-open; "
                "2141 said sort key was unspecified, this spec fixes code-asc; "
                "changing it = new version, new count (2117 discipline via 2141)",
    # outcome (filled later; None until known, never back-filled by guess)
    "fill_status": "filled|unfilled|sealed|missing (missing = not ready/403/429, record only)",
    "entry_price": "float|None", "exit_price": "float|None (next-day close)",
    "net_return": "float|None, after 0.5% cost; None if unfilled/missing -- "
                  "whether unfilled counts in 92 numerator / as 0 / excluded: UNVERIFIED (2141)",
    # ledger A: full band -- every emitted in-band signal
    "band_recorded": "bool, True for every emitted in-band signal",
    "band_counted": "bool, counts toward band-ledger 50 (filled only in this spec; "
                    "unfilled treatment UNVERIFIED, default False + flag)",
    # ledger B: sequential single-ticket -- single slot, first signal only
    "seq_candidate": "bool, first by sort_key on a day when slot is free",
    "seq_recorded": "bool, == seq_candidate (attempt recorded even if unfilled)",
    "seq_counted": "bool, counts toward seq-ledger 50 (filled candidate only)",
    "seq_skip_reason": "None|same_day_not_first|slot_busy|unfilled_no_promotion",
    # single primary judge mark (2141: dual record, single primary, no switching)
    "primary_ledger": "config-level single value: 'band'|'seq'|None; exactly one or unset",
    "is_primary_counted": "bool, derived: counted flag of the primary ledger only; "
                          "all False while primary_ledger is None (2141: record, do not count, "
                          "until fixed before first counted entry)",
    "spec_version": "str, bump on any rule/sort-key/source change = new count",
}
SPEC_VERSION = "2145-v1"

@dataclass
class Signal:
    date: str; day_index: int; code: str; open_ratio: float; rp60: float
    fill_status: str = "filled"
    entry_price: Optional[float] = None; exit_price: Optional[float] = None
    band_recorded: bool = False; band_counted: bool = False
    seq_candidate: bool = False; seq_recorded: bool = False; seq_counted: bool = False
    seq_skip_reason: Optional[str] = None
    is_primary_counted: bool = False
    spec_version: str = SPEC_VERSION
    @property
    def signal_id(self): return f"{self.date}_{self.code}"
    @property
    def net_return(self):
        if self.fill_status != "filled" or not self.entry_price or not self.exit_price:
            return None
        return self.exit_price / self.entry_price - 1 - LINE92["cost"]

def run_recorder(signals, primary_ledger):
    """Dual-ledger recording. Slot: buy day d open, sell d+1 close, so the
    slot is busy through day d+1 and free again on d+2."""
    if primary_ledger not in ("band", "seq", None):
        raise ValueError(f"primary_ledger must be band|seq|None, got {primary_ledger!r}")
    rows = sorted(signals, key=lambda s: (s.date, s.code))  # fixed sort_key
    slot_free_from = -10**9  # day_index from which slot is free
    seen_day = None
    for s in rows:
        in_band = 0.96 <= s.open_ratio <= 0.97 and s.rp60 <= 0.5
        s.band_recorded = in_band
        s.band_counted = in_band and s.fill_status == "filled"
        if not in_band:
            s.seq_skip_reason = "out_of_band"; continue
        if seen_day == s.date:
            s.seq_skip_reason = "same_day_not_first"
        elif s.day_index < slot_free_from:
            s.seq_skip_reason = "slot_busy"
        else:
            # first signal of a free-slot day: the one sequential candidate.
            # Unfilled candidate is recorded, slot NOT promoted to next signal
            # (conservative; promotion rule UNVERIFIED in 2141, flagged here).
            s.seq_candidate = s.seq_recorded = True
            seen_day = s.date
            if s.fill_status == "filled":
                s.seq_counted = True
                slot_free_from = s.day_index + 2
            else:
                s.seq_skip_reason = "unfilled_no_promotion"
        if primary_ledger == "band":
            s.is_primary_counted = s.band_counted
        elif primary_ledger == "seq":
            s.is_primary_counted = s.seq_counted
        else:
            s.is_primary_counted = False
    return rows

def synthetic():
    # Deliberately unsorted input; day0 has 3 same-day signals, day1 slot busy,
    # day2 free with 2 signals, day4 first-by-code unfilled + second filled.
    return [
        Signal("2026-12-14", 0, "600003", 0.965, 0.40, entry_price=10.0, exit_price=10.20),
        Signal("2026-12-14", 0, "000001", 0.962, 0.30, entry_price=10.0, exit_price=10.10),
        Signal("2026-12-14", 0, "600002", 0.968, 0.45, entry_price=10.0, exit_price=9.90),
        Signal("2026-12-15", 1, "000004", 0.964, 0.20, entry_price=10.0, exit_price=10.30),
        Signal("2026-12-16", 2, "600006", 0.966, 0.35, entry_price=10.0, exit_price=10.05),
        Signal("2026-12-16", 2, "000005", 0.961, 0.25, entry_price=10.0, exit_price=10.15),
        Signal("2026-12-18", 4, "000007", 0.963, 0.30, fill_status="unfilled"),
        Signal("2026-12-18", 4, "600008", 0.967, 0.30, entry_price=10.0, exit_price=10.40),
        Signal("2026-12-21", 5, "600009", 0.980, 0.30, entry_price=10.0, exit_price=10.10),  # out of band
    ]

def main():
    print(f"spec_version={SPEC_VERSION} line92={LINE92}")
    print(f"field_spec_fields={len(FIELD_SPEC)}")
    for k, v in FIELD_SPEC.items():
        print(f"FIELD {k}: {v}")
    results = {}
    for primary in ("seq", "band", None):
        rows = run_recorder(synthetic(), primary)
        results[primary] = rows
        print(f"\n-- dry run primary_ledger={primary} --")
        for s in rows:
            print(f"ROW {s.signal_id} day={s.day_index} fill={s.fill_status} "
                  f"band_rec={int(s.band_recorded)} band_cnt={int(s.band_counted)} "
                  f"seq_cand={int(s.seq_candidate)} seq_cnt={int(s.seq_counted)} "
                  f"skip={s.seq_skip_reason} primary_cnt={int(s.is_primary_counted)} "
                  f"net={s.net_return if s.net_return is None else round(s.net_return,6)}")
        print(f"SUMMARY primary={primary} band_recorded={sum(s.band_recorded for s in rows)} "
              f"band_counted={sum(s.band_counted for s in rows)} "
              f"seq_candidate={sum(s.seq_candidate for s in rows)} "
              f"seq_counted={sum(s.seq_counted for s in rows)} "
              f"primary_counted={sum(s.is_primary_counted for s in rows)}")
    seq_rows, band_rows, none_rows = results["seq"], results["band"], results[None]
    by = lambda rows, code: next(s for s in rows if s.code == code)
    checks = []
    def chk(name, cond): checks.append((name, bool(cond)))
    chk("band records all 8 in-band signals", sum(s.band_recorded for s in seq_rows) == 8)
    chk("out-of-band 600009 in neither ledger", not by(seq_rows,"600009").band_recorded and not by(seq_rows,"600009").seq_candidate)
    chk("day0 seq takes first by code-asc 000001 only",
        by(seq_rows,"000001").seq_counted and not by(seq_rows,"600002").seq_candidate and not by(seq_rows,"600003").seq_candidate)
    chk("day0 non-first marked same_day_not_first",
        by(seq_rows,"600002").seq_skip_reason == "same_day_not_first")
    chk("day1 slot_busy (sell at day1 close)", by(seq_rows,"000004").seq_skip_reason == "slot_busy" and by(seq_rows,"000004").band_counted)
    chk("day2 slot free, seq takes 000005 only", by(seq_rows,"000005").seq_counted and not by(seq_rows,"600006").seq_candidate)
    chk("unfilled first recorded, not counted, no promotion to 600008",
        by(seq_rows,"000007").seq_recorded and not by(seq_rows,"000007").seq_counted
        and not by(seq_rows,"600008").seq_candidate and by(seq_rows,"600008").band_counted)
    chk("seq_counted total == 2", sum(s.seq_counted for s in seq_rows) == 2)
    chk("band_counted total == 7 (8 in-band minus 1 unfilled)", sum(s.band_counted for s in seq_rows) == 7)
    chk("primary=seq: primary_counted == seq_counted set",
        [s.code for s in seq_rows if s.is_primary_counted] == [s.code for s in seq_rows if s.seq_counted])
    chk("primary=band: primary_counted == band_counted set",
        [s.code for s in band_rows if s.is_primary_counted] == [s.code for s in band_rows if s.band_counted])
    chk("primary unset: nothing primary-counted (2141 record-only)",
        sum(s.is_primary_counted for s in none_rows) == 0 and sum(s.band_recorded for s in none_rows) == 8)
    chk("primary mark unique: one config value, derived flag only",
        all(s.is_primary_counted <= s.band_counted or s.is_primary_counted <= s.seq_counted for s in seq_rows))
    try:
        run_recorder(synthetic(), "both"); bad = False
    except ValueError:
        bad = True
    chk("primary='both' rejected", bad)
    chk("92 lines unchanged (50/0.005/0.01/t>2)",
        LINE92["n_full"] == 50 and LINE92["retire_below"] == 0.005
        and LINE92["maintain_at_least"] == 0.01 and LINE92["maintain_weekly_t_gt"] == 2)
    chk("net_return deducts 0.5% (000001: +1% gross -> +0.5% net)",
        abs(by(seq_rows,"000001").net_return - 0.005) < 1e-12)
    chk("unfilled net_return is None, not 0", by(seq_rows,"000007").net_return is None)
    print()
    for name, ok in checks:
        print(f"CHECK {'PASS' if ok else 'FAIL'} {name}")
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)}")
    assert passed == len(checks)

if __name__ == "__main__":
    main()
