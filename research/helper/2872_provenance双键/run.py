"""2872 provenance双新键版本核(草案): turnover_unit(2857/2861)与sort_declaration(2869)
同为第七键候选 -> 键集版本草案 v1六键 / v2八键, 无七键正式版, 兼容旧六键判读.
只草案不改判据: 合成provenance样例(SYNTHETIC)验证判读矩阵, 不联网不推仓库.
判读语义(草案):
  PASS    = 八键齐全且值合法(仅声明层; turnover量级sanity/排序全局判不在本核)
  BLOCKED = 可读但不可放行: 旧六键兼容(v1可读/v2未声明)、七键半成品、
            声明非date_major、sort声明版本不支持; 不猜、不降级放行
  FAIL    = 缺v1键/v1值非法/未知多余键/新键值非法或自相矛盾, fail-closed
对照列 current2856 = 2856移植版ITEM6键部现行读法(至少六键, 多余键忽略, 复刻其checks).
exit0 = 全部样例判读与草案期望一致.
"""
import copy, os

HERE = os.path.dirname(os.path.abspath(__file__))
SYN = 'SYNTHETIC_2872'
V1_KEYS = {'funnel', 'sources', 'fetched_at', 'http_403_429_record',
           'no_new_data_no_commit', 'blocked_rows_not_formal'}
V2_NEW = {'turnover_unit', 'sort_declaration'}
KNOWN = V1_KEYS | V2_NEW
SORT_KEYS = {'ext_fields_order', 'ext_fields_keys',
             'ext_fields_date_global_non_decreasing',
             'ext_fields_same_date_symbol_ascending',
             'merged_csv_order', 'declared_by', 'declaration_version'}


def v1_checks(p):
    # 与2856 run.py ITEM6 checks逐项同口径(不改判据数值/宽严)
    return {
        'funnel_nonempty_dict': isinstance(p.get('funnel'), dict) and bool(p['funnel']),
        'sources': bool(p.get('sources')),
        'fetched_at': bool(p.get('fetched_at')),
        'http_403_429_record': bool(p.get('http_403_429_record')),
        'no_new_data_no_commit': p.get('no_new_data_no_commit') is True,
        'blocked_rows_not_formal': p.get('blocked_rows_not_formal') is True,
    }


def current2856(p):
    """2856现行读法: 至少六键且checks全过; 多余/新键一律忽略."""
    if not isinstance(p, dict):
        return 'FAIL'
    return 'PASS' if all(v1_checks(p).values()) else 'FAIL'


def sort_state(sd):
    """返回 (state, reason): ok / blocked / fail."""
    if not isinstance(sd, dict):
        return 'fail', 'sort_declaration_not_dict'
    if set(sd) != SORT_KEYS:
        return 'fail', f'sort_subkeys_missing={sorted(SORT_KEYS - set(sd))}_extra={sorted(set(sd) - SORT_KEYS)}'
    dv = sd['declaration_version']
    if isinstance(dv, bool) or not isinstance(dv, int):
        return 'fail', 'declaration_version_not_int'
    if dv != 1:
        return 'blocked', f'sort_declaration_version_unsupported={dv}'
    if sd['ext_fields_keys'] != ['date', 'symbol']:
        return 'fail', 'ext_fields_keys_not_[date,symbol]'
    if sd['merged_csv_order'] != 'per_symbol_non_decreasing':
        return 'fail', 'merged_csv_order_not_per_symbol_non_decreasing'
    if not (isinstance(sd['declared_by'], str) and sd['declared_by']):
        return 'fail', 'declared_by_empty_or_not_str'
    for k in ('ext_fields_date_global_non_decreasing',
              'ext_fields_same_date_symbol_ascending'):
        if not isinstance(sd[k], bool):
            return 'fail', f'{k}_not_bool'
    if sd['ext_fields_order'] != 'date_major':
        # 2869语义: 非date_major=布局口径未定, fail-closed不放行但归因分开
        return 'blocked', f"ext_fields_order_not_date_major={sd['ext_fields_order']!r}"
    if not (sd['ext_fields_date_global_non_decreasing']
            and sd['ext_fields_same_date_symbol_ascending']):
        return 'fail', 'date_major_but_flags_false_contradiction'
    return 'ok', 'sort_declaration_ok'


def judge(p):
    """草案判读: 返回 (verdict, reason)."""
    if not isinstance(p, dict):
        return 'FAIL', 'provenance_not_dict'
    keys = set(p)
    unknown = keys - KNOWN
    if unknown:
        return 'FAIL', f'unknown_extra_keys={sorted(unknown)}'
    missing_v1 = V1_KEYS - keys
    if missing_v1:
        return 'FAIL', f'missing_v1_keys={sorted(missing_v1)}'
    bad_v1 = [k for k, ok in v1_checks(p).items() if not ok]
    if bad_v1:
        return 'FAIL', f'v1_value_invalid={bad_v1}'
    present_new = keys & V2_NEW
    # 新键只要出现就必须合法, 非法不许降级回v1兼容读
    if 'turnover_unit' in p and p['turnover_unit'] not in ('percent', 'fraction'):
        return 'FAIL', f"turnover_unit_invalid={p['turnover_unit']!r}"
    if 'sort_declaration' in p:
        st, why = sort_state(p['sort_declaration'])
        if st == 'fail':
            return 'FAIL', why
        if st == 'blocked':
            return 'BLOCKED', why
    if len(present_new) == 2:
        return 'PASS', 'v2_eight_keys_declaration_layer_ok'
    if len(present_new) == 1:
        return 'BLOCKED', f"partial_v2_seven_keys_missing={sorted(V2_NEW - present_new)}_no_seven_key_version"
    return 'BLOCKED', 'compat_v1_six_keys_readable_v2_undeclared'


def base():
    return {'funnel': {'synthetic_rows': 1, 'note': SYN}, 'sources': [SYN],
            'fetched_at': SYN, 'http_403_429_record': 'none_synthetic_no_network',
            'no_new_data_no_commit': True, 'blocked_rows_not_formal': True}


def sort_ok():
    return {'ext_fields_order': 'date_major', 'ext_fields_keys': ['date', 'symbol'],
            'ext_fields_date_global_non_decreasing': True,
            'ext_fields_same_date_symbol_ascending': True,
            'merged_csv_order': 'per_symbol_non_decreasing',
            'declared_by': SYN, 'declaration_version': 1}


def cases():
    out = []
    def add(name, prov, expect):
        out.append((name, prov, expect))
    b = base()
    add('01_v1_six_only', copy.deepcopy(b), 'BLOCKED')
    add('02_six+turnover_percent', {**b, 'turnover_unit': 'percent'}, 'BLOCKED')
    add('03_six+turnover_fraction', {**b, 'turnover_unit': 'fraction'}, 'BLOCKED')
    add('04_six+sort_declaration', {**b, 'sort_declaration': sort_ok()}, 'BLOCKED')
    add('05_v2_eight_percent', {**b, 'turnover_unit': 'percent',
                                'sort_declaration': sort_ok()}, 'PASS')
    add('06_v2_eight_fraction', {**b, 'turnover_unit': 'fraction',
                                 'sort_declaration': sort_ok()}, 'PASS')
    p = {**b, 'turnover_unit': 'percent', 'sort_declaration': sort_ok()}
    del p['funnel']; add('07_v2_missing_funnel', p, 'FAIL')
    p = copy.deepcopy(b); del p['sources']; add('08_v1_missing_sources', p, 'FAIL')
    add('09_no_new_data_false', {**b, 'no_new_data_no_commit': False}, 'FAIL')
    add('10_no_new_data_string_true', {**b, 'no_new_data_no_commit': 'true'}, 'FAIL')
    add('11_funnel_empty_dict', {**b, 'funnel': {}}, 'FAIL')
    add('12_v2+unknown_note_key', {**b, 'turnover_unit': 'percent',
                                   'sort_declaration': sort_ok(), 'note': SYN}, 'FAIL')
    add('13_typo_turnover_units+sort', {**b, 'turnover_units': 'percent',
                                        'sort_declaration': sort_ok()}, 'FAIL')
    add('14_turnover_unit_pct', {**b, 'turnover_unit': 'pct',
                                 'sort_declaration': sort_ok()}, 'FAIL')
    add('15_turnover_unit_Percent_case', {**b, 'turnover_unit': 'Percent',
                                          'sort_declaration': sort_ok()}, 'FAIL')
    add('16_turnover_unit_none', {**b, 'turnover_unit': None,
                                  'sort_declaration': sort_ok()}, 'FAIL')
    add('17_sort_as_string', {**b, 'turnover_unit': 'percent',
                              'sort_declaration': 'date_major'}, 'FAIL')
    sd = sort_ok(); del sd['declared_by']
    add('18_sort_missing_declared_by', {**b, 'turnover_unit': 'percent',
                                        'sort_declaration': sd}, 'FAIL')
    sd = sort_ok(); sd['ext_fields_keys'] = ['symbol', 'date']
    add('19_sort_keys_reversed', {**b, 'turnover_unit': 'percent',
                                  'sort_declaration': sd}, 'FAIL')
    sd = sort_ok(); sd['declaration_version'] = 2
    add('20_sort_version_2_unsupported', {**b, 'turnover_unit': 'percent',
                                          'sort_declaration': sd}, 'BLOCKED')
    sd = sort_ok(); sd['ext_fields_order'] = 'symbol_major'
    sd['ext_fields_date_global_non_decreasing'] = False
    add('21_sort_symbol_major_declared', {**b, 'turnover_unit': 'percent',
                                          'sort_declaration': sd}, 'BLOCKED')
    sd = sort_ok(); sd['ext_fields_date_global_non_decreasing'] = False
    add('22_sort_date_major_flag_false', {**b, 'turnover_unit': 'percent',
                                          'sort_declaration': sd}, 'FAIL')
    add('23_provenance_not_dict', [SYN], 'FAIL')
    add('24_empty_dict', {}, 'FAIL')
    return out


def main():
    lines = ['2872 provenance双键版本草案判读矩阵 SYNTHETIC非真实补数 只草案不改判据',
             f'v1_keys={sorted(V1_KEYS)}', f'v2_new_keys={sorted(V2_NEW)}',
             'seven_key_version=none_draft(两候选合并直达八键,七键=BLOCKED半成品)']
    n_ok = 0
    tally = {'PASS': 0, 'BLOCKED': 0, 'FAIL': 0}
    delta = 0
    for name, prov, expect in cases():
        verdict, reason = judge(prov)
        cur = current2856(prov)
        ok = verdict == expect
        n_ok += ok
        tally[verdict] += 1
        if cur != verdict:
            delta += 1
        lines.append(f'CASE {name} n_keys={len(prov) if isinstance(prov, dict) else "n/a"} '
                     f'draft={verdict} expect={expect} match={int(ok)} '
                     f'current2856_item6_keypart={cur} reason={reason}')
    total = len(cases())
    lines.append(f'MATRIX total={total} match={n_ok}/{total} '
                 f"PASS={tally['PASS']} BLOCKED={tally['BLOCKED']} FAIL={tally['FAIL']} "
                 f'draft_vs_current2856_delta_cases={delta}')
    lines.append('NOTE draft_PASS=声明层而已 turnover量级sanity(2857 ITEM2)/排序全局判(2856 G3)不在本核 未核实')
    lines.append('OVERALL item=2872 formal_pass=0 trials=0_new paper_only=1 '
                 'draft_only=1 criteria_changed=0 formal_replaced=0')
    text = '\n'.join(lines) + '\n'
    print(text, end='')
    with open(os.path.join(HERE, 'output.txt'), 'w', encoding='utf-8') as f:
        f.write(text)
    return 0 if n_ok == total else 1


if __name__ == '__main__':
    raise SystemExit(main())
