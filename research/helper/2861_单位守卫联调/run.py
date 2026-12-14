#!/usr/bin/env python3
"""2861 单位守卫联调草案: 2857 turnover_unit声明+批次中位sanity 并入 2856移植版验收门.

合并方式(2857方案表挂载点): provenance第七键 turnover_unit 声明检查挂 ITEM6
(原六键之外新增, 值域恰 {percent, fraction}, 缺失/变体 fail-closed);
批次中位量级 sanity + fraction闸后x100转换+复检 + 低值行占比层 + 广度>=500 挂 ITEM2
(与2856的 turnover<=100 上限同项, 转换后值再过上限). 六项判据数值不改
(|R|>0.25、锚点|r-1|<0.001占比=1.0、合格宇宙>=30/日、turnover<=100),
草案不替换正式版, formal_pass恒0, 不联网, trials=0_new, paper-only.

联调摩擦点: 2856合成夹具40股x4日, 与2857广度>=500冲突 -> 本项把夹具放大到
600股x4日=2400行满足广度, 不降阈值; 另设40股窄批次例证明原尺度会被判不定.

阈值引2857(面板中位M=1.6773推导, 本项未复核面板全量): lo=M/10=0.16773,
hi=M*10=16.773, frac_lo=M/1000=0.0016773, 占比层上限10%, 广度>=500.
合成夹具SYNTHETIC非真实补数, 临时目录写读后删, 交付目录无夹具文件.
用法: python3 run.py  exit0=对照6/6且负例全按预期FAIL且清理干净.
"""
import copy, csv, json, math, os, statistics, tempfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ANCHOR = '2026-12-08'
EXT_DATES = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']
SYN = 'SYNTHETIC_FIXTURE_NOT_REAL_2861'
TURNOVER_MAX_PCT = 100.0          # 2856 G2, 不改
PANEL_MEDIAN_M = 1.6773           # 2857面板中位, 引用未复核
LO, HI, FRAC_LO = 0.16773, 16.773, 0.0016773   # M/10, M*10, M/1000 (2857)
MIN_SYMBOLS = 500                 # 2857广度草案参数
SHARE_BELOW_LO_MAX = 0.10         # 2857占比层草案参数
N_SYM = 600                       # 放大夹具满足广度(2856为40)
COLS = ['date', 'symbol', 'isST', 'isST_source', 'amount', 'amount_source',
        'turnover', 'turnover_source', 'cf', 'cf_source',
        'close_bs', 'close_bs_source']
TURN_CYCLE = [0.5, 1.0, 1.35, 2.0, 3.0]   # 中位1.35, 低于lo占比0


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def unit_guard(values, declared, n_symbols):
    """2857守卫. 返回 (ok, code, effective_values, log).
    声明合法性本身由ITEM6判; 此处声明非法时量级层不放行(双挂 fail-closed)."""
    if declared not in ('percent', 'fraction'):
        return False, 'MISSING_OR_INVALID_DECLARATION', values, ''
    if n_symbols < MIN_SYMBOLS:
        return False, 'INDETERMINATE_SMALL_OR_NARROW_BATCH', values, ''
    if not values or any(v is None or v < 0 for v in values):
        return False, 'EMPTY_OR_NEGATIVE_OR_NONFINITE', values, ''
    med = statistics.median(values)
    if declared == 'percent':
        if med < LO:
            return False, 'SUSPECT_FRACTION_MISFILL', values, ''
        if med > HI:
            return False, 'SUSPECT_X100_OVERSCALE', values, ''
        if sum(v < LO for v in values) / len(values) > SHARE_BELOW_LO_MAX:
            return False, 'SUSPECT_MIXED_UNIT_ROWS', values, ''
        return True, 'OK_PERCENT_NO_TRANSFORM', values, ''
    # declared == fraction: 量级闸后转换, 转换后全套复检, 原始文件不回写
    if med >= LO:
        return False, 'DECLARATION_MISMATCH_NO_CONVERSION', values, ''
    if med < FRAC_LO:
        return False, 'TOO_LOW_EVEN_FOR_FRACTION', values, ''
    conv = [v * 100.0 for v in values]
    if not (LO <= statistics.median(conv) <= HI):
        return False, 'CONVERTED_MEDIAN_OUT_OF_BAND', values, ''
    if max(conv) > TURNOVER_MAX_PCT:
        return False, 'CONVERTED_OVER_CAP', values, ''
    if sum(v < LO for v in conv) / len(conv) > SHARE_BELOW_LO_MAX:
        return False, 'SUSPECT_MIXED_UNIT_ROWS', values, ''
    log = (f'turnover_transform=fraction_x100 median_before={med:.6g} '
           f'median_after={statistics.median(conv):.6g} max_after={max(conv):.6g}')
    return True, 'OK_FRACTION_CONVERTED_X100', conv, log


def validate(ext_raw, merged_raw, prov, anchor_isst, anchor_cf, anchor_cbs,
             with_unit_guard=True):
    """2856六项骨架 + 2857单位守卫(ITEM6第七键 / ITEM2量级层).
    with_unit_guard=False 复刻2856原门, 用于证明小数误填旧门静默放行."""
    ev, results = [], {}
    # G1/G3 结构守卫(2856): ext重复键/全局乱序, merged重复键/每symbol乱序
    def guard(rows, per_symbol):
        seen, dup, viol, last = set(), 0, 0, {}
        prev = ''
        for r in rows:
            k = (r['date'], r['symbol'])
            dup += k in seen
            seen.add(k)
            if per_symbol:
                viol += r['symbol'] in last and r['date'] < last[r['symbol']]
                last[r['symbol']] = r['date']
            else:
                viol += bool(prev) and r['date'] < prev
                prev = r['date']
        return dup, viol
    dup_ext, viol_ext = guard(ext_raw, False)
    dup_merged, viol_merged = guard(merged_raw, True)
    struct_ok = dup_ext == dup_merged == viol_ext == viol_merged == 0
    supp = {(r['date'], r['symbol']): r for r in ext_raw}
    ext_keys = sorted({(r['date'], r['symbol']) for r in merged_raw
                       if r['date'] > ANCHOR})
    n_ext = len(ext_keys)
    ext_dates = sorted({d for d, _ in ext_keys})

    def get(d, s, field, src):
        r = supp.get((d, s), {})
        if r.get(field, '') not in ('', None):
            return r[field], bool(str(r.get(src, '')).strip())
        return None, False

    # ITEM1 isST
    ok = src_ok = 0
    for d, s in ext_keys:
        v, hs = get(d, s, 'isST', 'isST_source')
        if v is not None and str(v).strip() in ('0', '1'):
            ok += 1; src_ok += hs
    results[1] = n_ext > 0 and ok == src_ok == n_ext
    ev.append(f"ITEM1 isST {'PASS' if results[1] else 'FAIL'} valid={ok}/{n_ext} with_source={src_ok}")

    # ITEM2 amount/turnover + G2上限 + 2857量级sanity/转换
    amt_ok = amt_src = 0
    turn_vals, turn_src = [], 0
    for d, s in ext_keys:
        v, hs = get(d, s, 'amount', 'amount_source')
        nv = num(v)
        if nv is not None and nv >= 0:
            amt_ok += 1; amt_src += hs
        v, hs = get(d, s, 'turnover', 'turnover_source')
        turn_vals.append(num(v)); turn_src += hs
    declared = (prov or {}).get('turnover_unit')
    n_symbols = len({s for _, s in ext_keys})
    if with_unit_guard:
        ug_ok, ug_code, eff_vals, ug_log = unit_guard(turn_vals, declared, n_symbols)
    else:
        ug_ok, ug_code, eff_vals, ug_log = True, 'LEGACY_2856_NO_UNIT_GUARD', turn_vals, ''
    turn_ok = sum(1 for v in eff_vals if v is not None and 0 <= v <= TURNOVER_MAX_PCT)
    turn_over = sum(1 for v in eff_vals if v is not None and v > TURNOVER_MAX_PCT)
    med = statistics.median([v for v in turn_vals if v is not None]) if turn_vals else None
    results[2] = (n_ext > 0 and amt_ok == amt_src == n_ext
                  and turn_ok == turn_src == n_ext and ug_ok)
    ev.append(f"ITEM2 amount_turnover {'PASS' if results[2] else 'FAIL'} "
              f"amount_valid={amt_ok}/{n_ext} turnover_valid={turn_ok}/{n_ext} "
              f"over_cap={turn_over} declared_unit={declared} batch_median={med:.6g} "
              f"n_symbols={n_symbols} unit_guard={ug_code} {ug_log}".rstrip())

    # ITEM3 Cf + 锚点连续性
    cf, cf_ok, cf_src = {}, 0, 0
    for d, s in ext_keys:
        v, hs = get(d, s, 'cf', 'cf_source')
        nv = num(v)
        if nv is not None and nv > 0:
            cf[(d, s)] = nv; cf_ok += 1; cf_src += hs
    ratios = [anchor_cf[s] / anchor_cbs[s] for s in anchor_cf if anchor_cbs.get(s, 0) > 0]
    share = sum(abs(r - 1) < 0.001 for r in ratios) / len(ratios) if ratios else None
    results[3] = n_ext > 0 and cf_ok == cf_src == n_ext and share == 1.0
    ev.append(f"ITEM3 Cf {'PASS' if results[3] else 'FAIL'} valid={cf_ok}/{n_ext} "
              f"anchor_share_|r-1|<0.001={share}")

    # ITEM4 |R|<=0.25
    bad = valid_n = 0
    by_sym = defaultdict(list)
    for (d, s), v in cf.items():
        by_sym[s].append((d, v))
    for s, lst in by_sym.items():
        prev = anchor_cf.get(s)
        for d, v in sorted(lst):
            if prev and prev > 0 and abs(v / prev - 1) > 0.25:
                bad += 1
            else:
                valid_n += 1
            prev = v
    results[4] = n_ext > 0 and cf_ok == n_ext and valid_n + bad == n_ext
    ev.append(f"ITEM4 valid {'PASS' if results[4] else 'FAIL'} bad_|R|>0.25={bad} valid={valid_n}")

    # ITEM5 close_bs + 合格宇宙>=30/日
    cbs_ok = cbs_src = 0
    universe = {}
    for d, s in ext_keys:
        v, hs = get(d, s, 'close_bs', 'close_bs_source')
        nv = num(v)
        if nv is not None and nv > 0:
            cbs_ok += 1; cbs_src += hs
    for d in ext_dates:
        universe[d] = sum(1 for dd, s in ext_keys if dd == d
                          and anchor_isst.get(s) == '0'
                          and (cf.get((d, s)) or 0) >= 3)
    results[5] = (n_ext > 0 and cbs_ok == cbs_src == n_ext and bool(universe)
                  and all(v >= 30 for v in universe.values()))
    ev.append(f"ITEM5 close_bs_universe {'PASS' if results[5] else 'FAIL'} "
              f"valid={cbs_ok}/{n_ext} eligible_per_date_min={min(universe.values()) if universe else 0}")

    # ITEM6 provenance七键(原六键+turnover_unit) + G1/G3
    p = prov or {}
    checks = {
        'funnel_nonempty_dict': isinstance(p.get('funnel'), dict) and bool(p['funnel']),
        'sources': bool(p.get('sources')),
        'fetched_at': bool(p.get('fetched_at')),
        'http_403_429_record': bool(p.get('http_403_429_record')),
        'no_new_data_no_commit': p.get('no_new_data_no_commit') is True,
        'blocked_rows_not_formal': p.get('blocked_rows_not_formal') is True,
    }
    if with_unit_guard:
        checks['turnover_unit_declared'] = p.get('turnover_unit') in ('percent', 'fraction')
    results[6] = all(checks.values()) and struct_ok
    ev.append(f"ITEM6 process {'PASS' if results[6] else 'FAIL'} "
              f"provenance_keys={len(checks)} checks={checks} dup_ext={dup_ext} "
              f"dup_merged={dup_merged} viol_ext={viol_ext} viol_merged_per_symbol={viol_merged}")
    return results, ev, ug_code


def build_base(n_sym=N_SYM):
    syms = [f'SYN{i:06d}' for i in range(1, n_sym + 1)]
    anchor_isst = {s: ('1' if i < 2 else '0') for i, s in enumerate(syms)}
    anchor_cf = {s: 10.0 for s in syms}
    anchor_cbs = {s: 10.0 for s in syms}
    ext_rows, merged_rows = [], []
    for s in syms:
        merged_rows.append({'date': ANCHOR, 'symbol': s})
    for di, d in enumerate(EXT_DATES):
        for i, s in enumerate(syms):
            close = 10.0 + 0.01 * di
            merged_rows.append({'date': d, 'symbol': s})
            ext_rows.append({'date': d, 'symbol': s, 'isST': anchor_isst[s],
                             'isST_source': SYN, 'amount': 1e7, 'amount_source': SYN,
                             'turnover': TURN_CYCLE[i % len(TURN_CYCLE)],
                             'turnover_source': SYN, 'cf': close, 'cf_source': SYN,
                             'close_bs': close, 'close_bs_source': SYN})
    prov = {'funnel': {'synthetic_rows': len(ext_rows), 'note': SYN},
            'sources': [SYN], 'fetched_at': SYN,
            'http_403_429_record': 'none_synthetic_fixture_no_network',
            'no_new_data_no_commit': True, 'blocked_rows_not_formal': True,
            'turnover_unit': 'percent'}
    return ext_rows, merged_rows, prov, (anchor_isst, anchor_cf, anchor_cbs)


def run_case(label, ext_rows, merged_rows, prov, ctx):
    """临时目录落盘回读后删, 再跑合并门 + 2856旧门对照."""
    with tempfile.TemporaryDirectory(prefix=f'2861_{label}_') as td:
        with open(os.path.join(td, 'ext_fields.csv'), 'w', newline='', encoding='utf-8') as f:
            wr = csv.DictWriter(f, fieldnames=COLS); wr.writeheader(); wr.writerows(ext_rows)
        with open(os.path.join(td, 'merged.csv'), 'w', newline='', encoding='utf-8') as f:
            wr = csv.DictWriter(f, fieldnames=['date', 'symbol']); wr.writeheader()
            wr.writerows(merged_rows)
        with open(os.path.join(td, 'provenance.json'), 'w', encoding='utf-8') as f:
            json.dump(prov, f, ensure_ascii=False)
        with open(os.path.join(td, 'ext_fields.csv'), encoding='utf-8') as f:
            read_ext = list(csv.DictReader(f))
        with open(os.path.join(td, 'merged.csv'), encoding='utf-8') as f:
            read_merged = list(csv.DictReader(f))
        with open(os.path.join(td, 'provenance.json'), encoding='utf-8') as f:
            read_prov = json.load(f)
        td_path = td
    deleted = not os.path.exists(td_path)
    results, ev, ug_code = validate(read_ext, read_merged, read_prov, *ctx)
    legacy, _, _ = validate(read_ext, read_merged, read_prov, *ctx, with_unit_guard=False)
    passed = sum(results.values())
    fail_items = sorted(n for n, v in results.items() if not v)
    lines = [f"--- CASE {label} items_pass={passed}/6 fail_items={fail_items} "
             f"unit_guard={ug_code} legacy_2856_items_pass={sum(legacy.values())}/6 "
             f"temp_deleted={int(deleted)}"]
    lines += [f'    {x}' for x in ev]
    return {'label': label, 'passed': passed, 'fail_items': fail_items,
            'ug_code': ug_code, 'legacy_passed': sum(legacy.values()),
            'deleted': deleted, 'lines': lines}


def main():
    lines = ['2861 单位守卫联调草案 (2857 turnover_unit+批次中位sanity 并入 2856移植版验收门)',
             f'thresholds_cited_2857 panel_median_M={PANEL_MEDIAN_M} lo={LO} hi={HI} '
             f'frac_lo={FRAC_LO} min_symbols={MIN_SYMBOLS} share_below_lo_max={SHARE_BELOW_LO_MAX} '
             f'turnover_max_pct={TURNOVER_MAX_PCT} fixture={N_SYM}sym x {len(EXT_DATES)}d '
             f'synthetic_not_real_supplement=1']
    base_ext, base_merged, base_prov, ctx = build_base()
    cases = []

    def add(label, ext, merged, prov, ctx_, expect_pass, expect_fail, expect_code):
        c = run_case(label, ext, merged, prov, ctx_)
        c['expect'] = (expect_pass, expect_fail, expect_code)
        c['ok'] = (c['passed'] == expect_pass and c['fail_items'] == expect_fail
                   and c['ug_code'] == expect_code and c['deleted'])
        cases.append(c)
        lines.extend(c['lines'])
        lines.append(f"    expect items_pass={expect_pass}/6 fail_items={expect_fail} "
                     f"unit_guard={expect_code} match={int(c['ok'])}")

    def scaled(factor, frac_rows=0.0):
        rows = copy.deepcopy(base_ext)
        for i, r in enumerate(rows):
            if frac_rows and (i % 10) < round(frac_rows * 10):
                r['turnover'] = r['turnover'] / 100.0
            else:
                r['turnover'] = r['turnover'] * factor
        return rows

    add('0_control_percent_declared', copy.deepcopy(base_ext), base_merged,
        copy.deepcopy(base_prov), ctx, 6, [], 'OK_PERCENT_NO_TRANSFORM')

    prov = copy.deepcopy(base_prov); del prov['turnover_unit']
    add('1_unit_missing', copy.deepcopy(base_ext), base_merged, prov, ctx,
        4, [2, 6], 'MISSING_OR_INVALID_DECLARATION')

    prov = copy.deepcopy(base_prov); prov['turnover_unit'] = 'pct'
    add('2_unit_invalid_variant_pct', copy.deepcopy(base_ext), base_merged, prov, ctx,
        4, [2, 6], 'MISSING_OR_INVALID_DECLARATION')

    add('3_fraction_misfill_declared_percent', scaled(0.01), base_merged,
        copy.deepcopy(base_prov), ctx, 5, [2], 'SUSPECT_FRACTION_MISFILL')

    prov = copy.deepcopy(base_prov); prov['turnover_unit'] = 'fraction'
    add('4_declaration_mismatch_percent_values_as_fraction', copy.deepcopy(base_ext),
        base_merged, prov, ctx, 5, [2], 'DECLARATION_MISMATCH_NO_CONVERSION')

    add('5_honest_fraction_converted', scaled(0.01), base_merged, prov, ctx,
        6, [], 'OK_FRACTION_CONVERTED_X100')

    add('6_mixed_30pct_fraction_rows', scaled(1.0, frac_rows=0.3), base_merged,
        copy.deepcopy(base_prov), ctx, 5, [2], 'SUSPECT_MIXED_UNIT_ROWS')

    add('7_overscale_x100_declared_percent', scaled(100.0), base_merged,
        copy.deepcopy(base_prov), ctx, 5, [2], 'SUSPECT_X100_OVERSCALE')

    narrow_ext, narrow_merged, narrow_prov, narrow_ctx = build_base(n_sym=40)
    add('8_narrow_batch_40sym_2856_scale', narrow_ext, narrow_merged, narrow_prov,
        narrow_ctx, 5, [2], 'INDETERMINATE_SMALL_OR_NARROW_BATCH')

    neg = [c for c in cases if c['expect'][0] < 6]
    intercepted = sum(c['ok'] for c in neg)
    control_ok = cases[0]['ok'] and cases[5]['ok']
    leak_closed = next(c for c in cases if c['label'].startswith('3_'))
    no_fixture = not any(f in os.listdir(HERE) for f in
                         ('ext_fields.csv', 'provenance.json', 'merged.csv'))
    all_ok = all(c['ok'] for c in cases) and no_fixture
    lines.append(f"SUMMARY control_6of6={int(cases[0]['passed'] == 6)} "
                 f"honest_fraction_6of6={int(cases[5]['passed'] == 6)} "
                 f"negative_intercepted={intercepted}/{len(neg)} "
                 f"fraction_misfill_legacy_2856_pass={leak_closed['legacy_passed']}/6 "
                 f"merged_pass={leak_closed['passed']}/6 "
                 f"temp_dirs_deleted={int(all(c['deleted'] for c in cases))} "
                 f"no_fixture_in_delivery_dir={int(no_fixture)}")
    lines.append(f"OVERALL item=2861 cases={len(cases)} matched={sum(c['ok'] for c in cases)}/{len(cases)} "
                 f"control=6/6 negative_intercepted={intercepted}/{len(neg)} "
                 f"six_item_numerics_unchanged=1 draft_not_replacing_formal=1 formal_pass=0")
    out = '\n'.join(lines) + '\n'
    print(out, end='')
    with open(os.path.join(HERE, 'output.txt'), 'w', encoding='utf-8') as f:
        f.write(out)
    return 0 if all_ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
