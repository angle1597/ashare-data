#!/usr/bin/env python3
"""4654 Pre-register judgement table for 4564 H1-H4 before 2026-12-16 new data.
H1-H4 quoted from research/helper/4564_topic/report.md (read via PAT 2026-12-16).
Same-day consistency is NOT validation; no chasing."""
H = {
 "H1":"base pos60>0.5 entry-rate into future-10d main-board gain10 top20 > pos60<=0.5 (2026-12-15: 35% vs 14.8% share)",
 "H2":"base prior20>=0 entry-rate > prior20<0 (40% vs 25.7%)",
 "H3":"base close>=MA20 entry-rate > close<MA20 (45% vs 26.4%)",
 "H4":"base vol5/20>=1 entry-rate > vol5/20<1 (75% vs 64.2%)"}
JUDGE = {"window_trading_days":120,"top_slots_per_day":20,"base_lag_trading_days":10,
 "universe":"main-board, incl. delisted, point-in-time non-ST fail-closed, base price>=3 labelled",
 "support":"entry-rate difference (favoured minus other) > 0 over full 120d",
 "falsify":"entry-rate difference <= 0 over full 120d",
 "interim":"no verdict before 120 trading days; daily prints are bookkeeping only",
 "overlap_note":"10d windows overlap; report raw diff plus non-overlapping every-10d subsample diff, verdict on raw diff as pre-registered in 4564"}
for k,v in H.items(): print(k,v)
print("judgement=",JUDGE)
print(f"required_top20_slots={JUDGE['window_trading_days']*JUDGE['top_slots_per_day']} required_days={JUDGE['window_trading_days']}")
print("sample_so_far=1 descriptive day (2026-12-15) out_of_sample_days=0 verdict=NONE")
print("trial_count: 4564 descriptive=5; this freeze adds 0 new parameter trials; H1-H4 counted once")
print("formal_pass=0 no buy signal, chasing top20 historically falsified")
