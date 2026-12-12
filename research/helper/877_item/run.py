#!/usr/bin/env python3
"""877: authoritative-params DRAFT for 875's two mismatches. Proposal only; no rule change, not ratified.
Evidence (PAT-fetched 2026-12-12): P1_frozen_rules/frozen_rules.json, 62_cold_final/{report.md,run.py},
787_cold_gate_caliber/report.md (git_blob 832c5ba8...); local 875_item, 866_item (G4).
Reads authoritative_params_draft.json beside this file, hashes it, prints evidence/impact constants
copied from those sources. No backtest rerun (787/62 numbers are quoted, not recomputed here).
"""
import hashlib, json, pathlib

HERE = pathlib.Path(__file__).resolve().parent
DRAFT = HERE / "authoritative_params_draft.json"

# --- evidence constants, copied verbatim from sources ---
# 875: consistency_checks=6 mismatches=2; frozen sha256_raw 33bd037b..., cold_A canonical 301ed582...,
#      62 descriptor 26694303..., 62 report ef92bbef..., 62 run.py 40a75b78...
# 787 (0.5% cost, 30 seeds, entry 2021-01-04..2026-11-30, 1430 entry days):
GATE = dict(entry_median=2.5349, signal_median=1.9272, paired_ratio_median=1.3104,
            entry_trades=675, signal_trades=686, flip_days=156, entry_days=1430,
            flip_share=0.1091, sig_open_entry_closed_days=78, sig_closed_entry_open_days=78,
            sig_only_event_mean=-0.0451, entry_only_event_mean=-0.0398,
            entry_weekly_t=1.11, signal_weekly_t=0.52, and_median=2.8739)
# 62定稿: epsTTM<0 execution-layer only, NOT in terminal backtest; first batch 3->2 after eps exclusion
#         (excluded name epsTTM=-0.0393, pubDate 2026-10-31); terminal median 0.5% = 2.535.
EPS = dict(in_62_execution=1, in_62_backtest_terminal=0, in_frozen_cold_A=0,
           first_batch_before=3, first_batch_after=2, excluded_epsTTM=-0.0393)

def main():
    raw = DRAFT.read_bytes()
    draft = json.loads(raw)
    assert draft["status"].startswith("DRAFT_NOT_RATIFIED"), "draft must not claim ratified"
    assert len(draft["decisions_proposed"]) == 2
    assert len(draft["pending_ratifier_confirmation"]) == 5
    canon = json.dumps(draft, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    print("item=877_authoritative_params_draft date=2026-12-12 proposal_only=1 rules_changed=0 ratified=0 backtest=none(787/62 quoted)")
    print(f"draft_file=authoritative_params_draft.json bytes={len(raw)} sha256_raw={hashlib.sha256(raw).hexdigest()}")
    print(f"draft_canonical_sha256={hashlib.sha256(canon).hexdigest()}")
    print(f"draft_id={draft['draft_id']} status={draft['status']}")
    print("mismatch1_gate frozen=signal_day(>MA20 on signal day) vs 62定稿=entry_day(t+1, run.py okday=above on entry day) -> PROPOSED signal_day, entry/AND shadow-only")
    print(f"gate_impact_787 entry_median={GATE['entry_median']} signal_median={GATE['signal_median']} paired_ratio_median={GATE['paired_ratio_median']} trades_entry={GATE['entry_trades']} trades_signal={GATE['signal_trades']}")
    print(f"gate_flip flip_days={GATE['flip_days']}/{GATE['entry_days']} share={GATE['flip_share']} sig_open_entry_closed={GATE['sig_open_entry_closed_days']}d event_mean={GATE['sig_only_event_mean']} sig_closed_entry_open={GATE['sig_closed_entry_open_days']}d event_mean={GATE['entry_only_event_mean']}")
    print(f"gate_significance weekly_t entry={GATE['entry_weekly_t']} signal={GATE['signal_weekly_t']} both_ns=1 and_gate_median_diagnostic_only={GATE['and_median']}")
    print("mismatch2_eps 62_execution=epsTTM<0 excluded(latest pubDate<=signal day,no record kept) vs frozen_cold_A=absent vs 62_backtest_terminal=absent -> PROPOSED include_as_formal_execution_filter+shadow_record_excluded")
    print(f"eps_impact in_execution={EPS['in_62_execution']} in_backtest_terminal={EPS['in_62_backtest_terminal']} in_frozen={EPS['in_frozen_cold_A']} first_batch {EPS['first_batch_before']}->{EPS['first_batch_after']} excluded_epsTTM={EPS['excluded_epsTTM']} paper_vs_backtest_2.535_directly_comparable=0")
    print("eps_impact_quantified_beyond_first_batch=未核实 (no eps-included terminal backtest exists in sources; do not fabricate)")
    print(f"decisions_proposed={len(draft['decisions_proposed'])} pending_ratifier_confirmation={len(draft['pending_ratifier_confirmation'])} (C1 gate,C2 eps,C3 eps data source,C4 seed/recorder id,C5 single-authoritative-file designation)")
    print("ratify_before=2026-12-14_first_record; if ratified update status/version/freeze_date and RE-HASH (draft hash != ratified hash); later edit=new version, old segment aborted, clock restart (866 G4), no retroactive fill")
    print("verdict=DRAFT_ONLY_单一权威参数件草案已交付(提案信号门+含eps过滤),两处证据与影响面列明,待定版人确认C1-C5,未改现行规则,无过线候选")

if __name__ == "__main__":
    main()
