#!/usr/bin/env python3
"""2864: archive-check 2856 disorder criterion on local panel (read-only).
Global date regressions vs per-symbol regressions; layout evidence;
synthetic boundary fixtures for ext_fields criterion applicability.
No criterion changed. formal_pass=0.
"""
import csv, gzip, collections, pathlib

PANEL = pathlib.Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"

def check_seq(seq):
    """seq: list[(symbol,date)] in file order -> (global_reg, per_symbol_reg, per_symbol_eq)"""
    g = p = e = 0
    prev_d = None; last = {}
    for s, d in seq:
        if prev_d is not None and d < prev_d: g += 1
        if s in last:
            if d < last[s]: p += 1
            elif d == last[s]: e += 1
        last[s] = d; prev_d = d
    return g, p, e

def main():
    rows = 0; symbols = set(); dates = set()
    src_count = collections.Counter(); src_dates = {}
    global_reg = 0; reg_pairs = collections.Counter(); reg_src = collections.Counter()
    first_reg = last_reg = None
    per_reg = per_eq = per_transitions = 0; last_by_sym = {}
    seen_keys = set(); dup_keys = 0
    prev = None  # (date, symbol, source)
    # layout: contiguous source runs; symbol runs inside sina tail before final date block
    source_runs = []  # [source, start, end, first_date, last_date]
    local_date_reg = 0  # global date regressions whose row is local_v2_cache
    prev_local_date = None
    sina_rows = []  # (idx, date, symbol) only tail, ~12.8k rows
    with gzip.open(PANEL, "rt", newline="") as f:
        r = csv.DictReader(f)
        header = r.fieldnames
        for i, row in enumerate(r):
            d, s, src = row["date"], row["symbol"], row["source"]
            rows += 1; symbols.add(s); dates.add(d)
            src_count[src] += 1
            lo_hi = src_dates.setdefault(src, [d, d])
            lo_hi[0] = min(lo_hi[0], d); lo_hi[1] = max(lo_hi[1], d)
            if prev is not None and d < prev[0]:
                global_reg += 1; reg_pairs[(prev[0], d)] += 1; reg_src[src] += 1
                if first_reg is None: first_reg = (i, prev, (d, s, src))
                last_reg = (i, prev, (d, s, src))
            if s in last_by_sym:
                per_transitions += 1
                if d < last_by_sym[s]: per_reg += 1
                elif d == last_by_sym[s]: per_eq += 1
            last_by_sym[s] = d
            key = (s, d)
            if key in seen_keys: dup_keys += 1
            seen_keys.add(key)
            if source_runs and source_runs[-1][0] == src:
                source_runs[-1][2] = i; source_runs[-1][4] = d
            else:
                source_runs.append([src, i, i, d, d])
            if src == "local_v2_cache":
                if prev_local_date is not None and d < prev_local_date: local_date_reg += 1
                prev_local_date = d
            else:
                sina_rows.append((i, d, s))
            prev = (d, s, src)

    # sina tail structure: split final single-date (max date) block from symbol-major append
    sina_max = max(d for _, d, _ in sina_rows)
    tail_final = [x for x in sina_rows if x[1] == sina_max]
    sina_append = [x for x in sina_rows if x[1] != sina_max]
    # symbol runs in append part (contiguous same symbol)
    runs = []
    for idx, d, s in sina_append:
        if runs and runs[-1][0] == s:
            runs[-1][2].append(d); runs[-1][3] = idx
        else:
            runs.append([s, idx, [d], idx])
    run_size = collections.Counter(len(x[2]) for x in runs)
    run_patterns = collections.Counter(tuple(x[2]) for x in runs)
    run_sym_sorted_viol = sum(1 for a, b in zip(runs, runs[1:]) if b[0] < a[0])
    run_internal_reg = sum(1 for x in runs for a, b in zip(x[2], x[2][1:]) if b < a)
    final_sym_sorted_viol = sum(1 for a, b in zip(tail_final, tail_final[1:]) if b[2] < a[2])
    sina_date_count = collections.Counter(d for _, d, _ in sina_rows)

    print(f"panel={PANEL}")
    print(f"header={header}")
    print(f"rows={rows} symbols={len(symbols)} dates={len(dates)} date_range={min(dates)}..{max(dates)}")
    print(f"source_count={dict(src_count)}")
    print(f"source_date_range={ {k: tuple(v) for k, v in src_dates.items()} }")
    print(f"source_runs={ [tuple(x) for x in source_runs] }")
    print(f"local_block_date_reg={local_date_reg}")
    print(f"GLOBAL_reg(date[i]<date[i-1])={global_reg}")
    print(f"global_reg_pairs(prev->cur)={dict(reg_pairs)} reg_row_source={dict(reg_src)}")
    print(f"first_reg idx={first_reg[0]} prev={first_reg[1]} cur={first_reg[2]}")
    print(f"last_reg idx={last_reg[0]} prev={last_reg[1]} cur={last_reg[2]}")
    print(f"PER_SYMBOL_reg={per_reg} per_symbol_eq={per_eq} per_symbol_transitions={per_transitions} symbols_checked={len(symbols)}")
    print(f"duplicate_(symbol,date)_keys={dup_keys}")
    print(f"sina_date_count={dict(sorted(sina_date_count.items()))}")
    print(f"sina_append_rows={len(sina_append)} symbol_runs={len(runs)} run_size_dist={dict(run_size)}")
    print(f"sina_append_run_date_patterns={ {str(k): v for k, v in run_patterns.most_common()} }")
    print(f"sina_append_run_symbol_order_violations={run_sym_sorted_viol} run_internal_reg={run_internal_reg}")
    print(f"sina_append_first_run={runs[0]} last_run={runs[-1]}")
    print(f"final_block date={sina_max} rows={len(tail_final)} idx={tail_final[0][0]}..{tail_final[-1][0]} symbol_sorted_violations={final_sym_sorted_viol}")
    print(f"identity_vs_2856: global_reg==3191 -> {global_reg == 3191}; per_symbol_reg==0 -> {per_reg == 0}")
    print()
    print("=== synthetic boundary fixtures (symbol,date) file order ===")
    fixtures = {
        # date-major, clean: both criteria pass
        "date_major_clean": [("A","2026-12-09"),("B","2026-12-09"),("A","2026-12-10"),("B","2026-12-10")],
        # symbol-major append blocks (panel tail layout): global false-kills, per-symbol clean
        "symbol_major_append": [("A","2026-12-09"),("A","2026-12-10"),("B","2026-12-09"),("B","2026-12-10")],
        # within-symbol disorder: both catch
        "within_symbol_disorder": [("A","2026-12-10"),("A","2026-12-09"),("B","2026-12-09"),("B","2026-12-10")],
        # disjoint-symbol blocks out of global order: global catches, per-symbol misses (keyed join unaffected; sorted-stream consumer affected)
        "disjoint_blocks_global_only": [("A","2026-12-10"),("B","2026-12-09")],
        # duplicate equal date: neither reg criterion catches; needs dup-key guard
        "duplicate_equal_date": [("A","2026-12-09"),("A","2026-12-09")],
    }
    for name, seq in fixtures.items():
        g, p, e = check_seq(seq)
        print(f"{name}: global_reg={g} per_symbol_reg={p} per_symbol_eq={e}")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
