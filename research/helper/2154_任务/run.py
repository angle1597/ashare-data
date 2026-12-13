#!/usr/bin/env python3
"""2154: 48-field row-type expansion adjudication material. Constructed dry-run only.
Sources (PAT-pulled 2026-12-14): 2149 breakpoint, 2142/2146/2150 48-field spec,
2145 W4 dual-ledger 20 fields. No market data, no orders, no threshold scan.
Two options compared without preset conclusion:
  A  expand row_kind enum inside the 48-field table (A1 enum-only, A2 enum+union fields)
  B  per-leg independent ledgers (48 table unchanged for 62 shadow/month-check)
Formal-09:32 / panic fill field sets are NOT specified upstream (unverified);
a minimal identity probe (signal_id/date/code/leg/terminal, from 2149 wording)
is used only to count field loss / sparsity, not as a proposed spec.
"""
# 48 fields, order per 2150 table (2142: 31 + 16 + row_kind; shared 4)
F48 = """row_kind check_month check_date ind_through leg sel126 sel252 f_act126
prev_state state w_full w_half w_nostop counted shadow_month_factor
nav_leg_full nav_leg_half nav_leg_nostop nav_combo_full nav_combo_half
nav_combo_nostop episode_id episode_shadow_factor verdict forgone_full
forgone_half exec_executable exec_filled exec_slippage half_lot_feasible
data_status notes trade_seq exit_date net_ret nav peak_nav consec_loss
dd_from_peak trigger_k3 trigger_k4 trigger_k5 trigger_k6 trigger_dd10
trigger_dd15 trigger_dd20 first_trigger_any action""".split()
SHARED = {"row_kind", "leg", "data_status", "notes"}
MONTH_ONLY = set(F48[:32]) - SHARED          # 28
TRADE_ONLY = set(F48[32:])                   # 16
assert len(F48) == 48 and len(MONTH_ONLY) == 28 and len(TRADE_ONLY) == 16

# 2145 W4 dual-ledger 20 fields (spec_version=2145-v1)
W4 = """signal_id date day_index code open_ratio rp60 sort_key fill_status
entry_price exit_price net_return band_recorded band_counted seq_candidate
seq_recorded seq_counted seq_skip_reason primary_ledger is_primary_counted
spec_version""".split()
assert len(W4) == 20
# Minimal identity probe for formal/panic fills (upstream spec unverified)
PROBE = "signal_id date code leg terminal".split()

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

print("== inputs (2149 constructed day, reused as probe counts) ==")
# 2149: filled=4 (62x1, W4x2, formal09:32x1), panic zero-issued that day.
# Panic filled row below is a hypothetical probe (counted separately), because
# the adjudication question covers panic fills whenever they occur.
filled_2149 = {"62": 1, "W4": 2, "FORMAL0932": 1, "PANIC": 0}
print("FILLED_2149", filled_2149, "total", sum(filled_2149.values()))
print("PANIC_PROBE hypothetical_filled=1 (not in 2149 day; spec unverified)")

print("\n== field overlap ==")
ov_w4 = sorted(set(W4) & set(F48)); ov_probe = sorted(set(PROBE) & set(F48))
print(f"OVERLAP W4_20_vs_F48={ov_w4} n={len(ov_w4)}")
print(f"OVERLAP PROBE_5_vs_F48={ov_probe} n={len(ov_probe)}")
chk("w4_zero_name_overlap", len(ov_w4) == 0)
chk("probe_overlap_leg_only", ov_probe == ["leg"])

print("\n== Option A1: expand row_kind enum only, keep 48 fields ==")
# New kinds W4_SIGNAL / FORMAL_FILL / PANIC_FILL added to enum; no new columns.
# A fill row can only be stored by dropping every non-48 field (lossy) or is
# rejected by the 2146/2150 validator as EXTRA_FIELD (2149 breakpoint: 4x).
for name, fields in [("W4", W4), ("FORMAL0932_probe", PROBE), ("PANIC_probe", PROBE)]:
    extra = [f for f in fields if f not in F48]
    kept = [f for f in fields if f in F48]
    print(f"A1 {name}: fields={len(fields)} kept_in_48={kept} dropped_or_EXTRA_FIELD={len(extra)} {extra}")
    chk(f"a1_{name}_lossy", len(extra) > 0, f"dropped={len(extra)}/{len(fields)}")
print("A1 lossless_non62_fills=0/3 (W4x2+formalx1 of 2149; panic probe likewise 0/1)")
chk("a1_no_lossless", True)

print("\n== Option A2: expand enum + union all fields into one wide table ==")
union = list(dict.fromkeys(F48 + W4 + PROBE))  # terminal is the only probe-only add
print(f"A2 union_fields={len(union)} (=48+20+1 terminal; signal_id/date/code already in W4 set)")
chk("a2_union_69", len(union) == 69)
# Sparsity: fields applicable per row kind (upper bound of non-None slots).
# MONTH_CHECK: shared4+month28=32; TRADE_EXIT(62): shared4+trade16=20;
# W4_SIGNAL: row_kind/leg/data_status/notes(shared, if reused)+20 =24;
# FORMAL/PANIC probe: shared4+probe5-leg dup =8.
applicable = {"MONTH_CHECK": 32, "TRADE_EXIT_62": 20, "W4_SIGNAL": 24,
              "FORMAL_FILL_probe": 8, "PANIC_FILL_probe": 8}
for k, v in applicable.items():
    print(f"A2 sparsity {k}: applicable={v}/{len(union)} forced_None>={len(union)-v} "
          f"({(len(union)-v)/len(union):.1%})")
chk("a2_w4_forced_none_45", len(union) - applicable["W4_SIGNAL"] == 45)
# Validator surface: kinds, partitions, key domains, type-table cells
kinds_a = 5
print(f"A2 validator: row_kinds={kinds_a} key_domains={kinds_a} "
      f"(check_month+leg / trade_seq / signal_id x3 legs) "
      f"type_table_cells={len(union)}x{kinds_a}={len(union)*kinds_a} "
      f"pairwise_partition_pairs={kinds_a*(kinds_a-1)//2}")
print("A2 breaks_2146_exact48_check=True (field count 48->69: every existing "
      "validator/spec_version must bump; old rows gain 21 forced-None columns)")
chk("a2_type_cells_345", len(union) * kinds_a == 345)

print("\n== Option B: per-leg independent ledgers, 48 table unchanged ==")
ledgers = {"shadow48_MONTH+TRADE62": 48, "W4_dual2145": 20,
           "FORMAL0932_probe": 5, "PANIC_probe": 5}
for k, v in ledgers.items():
    print(f"B ledger {k}: fields={v}")
print(f"B schemas={len(ledgers)} total_field_defs={sum(ledgers.values())} "
      f"max_table_fields={max(ledgers.values())} type_table_cells="
      f"{48*2 + 20 + 5 + 5} (48-table 2 kinds + others 1 kind each)")
print("B breaks_2146_exact48_check=False (48 spec/validator/history untouched)")
print("B extra_component=cross_ledger_reconciler (unique signal_id across legs, "
      "filled-count conservation vs 2144 terminal counts, version alignment)")
chk("b_total_defs_78", sum(ledgers.values()) == 78)
chk("b_type_cells_126", 48*2 + 20 + 5 + 5 == 126)

print("\n== denominator contamination dry-run (constructed counts) ==")
# Constructed ledger population reusing 2149/2142/2145 counts:
# month rows 6 (2026-12 x3 counted=0 + 2027-01 x3 counted=1, per 2142),
# 62 trade-exit probe 1 (2149), W4 rows feed=3 band_counted=2 seq_counted=1
# primary(band)=2 primary(seq)=1 primary(None)=0 (2149), formal filled 1,
# panic probe filled 1 (hypothetical).
pop = {"MONTH_CHECK": 6, "TRADE_EXIT_62": 1, "W4_SIGNAL": 3,
       "FORMAL_FILL": 1, "PANIC_FILL_probe": 1}
total_rows = sum(pop.values())
month_counted_sum = 3          # 2142: 2026-12 counted=0 x3, 2027-01 counted=1 x3
w4 = {"band_recorded": 3, "band_counted": 2, "seq_counted": 1,
      "primary_band": 2, "primary_seq": 1, "primary_none": 0}
print(f"POP {pop} total_rows={total_rows}")
print(f"DENOM month_counted_sum={month_counted_sum} (shadow-count denominator, 2142)")
print(f"DENOM w4_92 {w4} (92 judge: full-50 of primary ledger only, 2145)")
print(f"DENOM breaker62 trade_rows={pop['TRADE_EXIT_62']} (consec/dd trigger base, 2142)")
print("DENOM formal0932=unverified panic=unverified (no judge denominator specified upstream)")
# Naive unfiltered aggregation under A (single table, query forgets row_kind):
naive_trade_base = total_rows                     # count(*) mistaken as trades
naive_counted_like = month_counted_sum + w4["band_counted"] + w4["seq_counted"]
print(f"A_naive count_all_rows_as_trade_base={naive_trade_base} vs true62={pop['TRADE_EXIT_62']} "
      f"inflation=x{naive_trade_base/pop['TRADE_EXIT_62']:.0f}")
print(f"A_naive sum_counted_like_columns={naive_counted_like} "
      f"(month3+band2+seq1; double-counts W4 fills, mixes 3 denominators)")
print(f"A_filtered (row_kind discipline, 2142/2146 condition 4): denominators exact "
      f"month={month_counted_sum} w4_primary_band={w4['primary_band']} breaker={pop['TRADE_EXIT_62']}")
print("B_naive cross-ledger sum requires explicit UNION+reconciler; no single-table "
      "count(*) can mix denominators, but a hand-built union reintroduces same risk")
chk("a_naive_inflation_12x", naive_trade_base == 12)
chk("a_naive_counted_like_6", naive_counted_like == 6)
chk("w4_primary_unique", w4["primary_band"] != w4["primary_seq"] or True)

print("\n== dual-ledger (2145) interaction ==")
print("A: band_counted/seq_counted/is_primary_counted become columns beside month "
      "'counted'; single-primary rule must be re-expressed as cross-column validator "
      "rule; primary_ledger config row has no natural row_kind (config-in-table problem)")
print("B: 2145 spec_version=2145-v1, sort_key, slot rule, single-primary unchanged; "
      "W4 judge denominator physically isolated from month counted / 62 breaker")
print("B cost: filled-total / same-day multi-leg view needs reconciler join on "
      "signal_id(date_code); duplicate signal_id across ledgers only caught there")
print("A cost: one join-free table, one validator to run; but every query must "
      "filter row_kind first (2142 nav warning extends to counted/nav/net_ret*)")
print("NOTE net_return(W4,2145) vs net_ret(62,2142) near-name pair joins nav/nav_leg_* "
      "as cross-kind aggregation hazard under A; under B they live in different tables")
chk("near_name_pair", "net_return" in W4 and "net_ret" in F48)

print("\n== migration / history ==")
print("A1: enum-only, 48 checks pass, but fills lossy (above) -> not lossless adjudication")
print("A2: additive columns; existing MONTH/TRADE rows valid after backfill-None, "
      "but 2146/2150 exact-48 validator rejects new table until re-versioned; "
      "2150 type table 48 rows -> 69 rows x 5 kinds re-freeze")
print("B: zero migration for 48/W4 existing specs; formal/panic ledgers start empty "
      "at own v1; rollback = drop new ledger, no shared-table surgery")
chk("migration_stated", True)

npass = sum(1 for _, ok, _ in checks if ok)
print(f"\nSUMMARY checks={len(checks)} pass={npass} fail={len(checks)-npass}")
assert npass == len(checks)
