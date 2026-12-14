#!/usr/bin/env python3
"""2871 合并门合跑: 2866放大600股夹具 + 2861单位守卫合并门同跑负例全集.

2866遗留未核实项: 合并门(2856六项 + 2861 turnover_unit第七键/中位sanity/
占比/广度)下600股负例全集(2856十二例 + 2861七例)合跑未做. 本项以2866
run.py为底(600股夹具/六项判据/三守卫/真实自检不改), 并入单位守卫层同跑
对照2例(percent对照 + fraction转换对照, 2861例5)与负例19例, 逐例与单门
结果对比判无互扰: 合并门FAIL项集 == 2866单门FAIL项集 并 单位守卫FAIL项集,
无漏拦(负例全拦截)、无对照误杀、合并门不新增union外FAIL项、不丢失单门FAIL项.

2861本地目录不存在, 单位守卫按2857方案 + 2867确认清单重建(重建口径):
  第七键 provenance.turnover_unit in {percent,fraction}大小写敏感无别名无默认,
  双挂ITEM6(声明检查)+ITEM2(量级层) fail-closed(2867 C01/C02, 2861例1/2
  缺失/"pct"均4/6 FAIL项=2,6); 阈值引2857面板中位M=1.6773推导
  lo=M/10=0.16773, hi=M*10=16.773, frac_lo=M/1000=0.0016773, 占比层
  turnover<lo行占比<=10%, 广度distinct symbols>=500(草案参数); 分支顺序与
  2857 guard()一致: 声明 -> 空/负 -> 广度 -> 中位量级 -> 占比; fraction且
  中位在[frac_lo,lo)才x100转换+留痕(turnover_transform=fraction_x100, 前后
  中位/最大值)+转换后复检(中位带内/最大值<=100/占比), 原始落盘不回写;
  声明不符拒转/超尺度/过低/混合行均FAIL挂ITEM2. 守卫取值面=补数ext_fields
  去重后turnover值(面板/合并回退值不入批次中位; 补数turnover全空如P4c则
  EMPTY_OR_NONFINITE_OR_NEGATIVE挂ITEM2, 与原门同项).
2861七例负例重建映射(据2867引用): 例1单位缺失/例2 "pct"/例3小数误填声明
percent/例4声明不符fraction拒转/例6混合30%小数行/例7超尺度x100/例8广度
不足(本项以400股子集构造); 例5 fraction诚实声明转换6/6作对照. 例号与
2861原构造细节未核实(见report).
合成夹具SYNTHETIC非真实补数, 临时目录测后删; 草案不替换正式版, 不解除
BLOCKED, formal_pass恒0, 不联网, trials=0_new, paper-only.
用法: python3 run.py [--supp-dir DIR]  exit0=对照PASS且19例全拦截且逐例
无互扰(union等式)且清理干净.
"""
import argparse, copy, csv, gzip, json, math, os, statistics, sys, tempfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser('~/workspace')
ANCHOR = '2026-12-08'
SYN = 'SYNTHETIC_FIXTURE_NOT_REAL_2871'
TURNOVER_MAX_PCT = 100.0
COLS = ['date', 'symbol', 'isST', 'isST_source', 'amount', 'amount_source',
        'turnover', 'turnover_source', 'cf', 'cf_source',
        'close_bs', 'close_bs_source']
EXT_DATES = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']
N_SYM = 600  # 2866放大: 2856原40股与广度>=500冲突(2861), 放大至600
BREADTH_MIN = 500  # 2857/2861广度下限, 合并门下挂ITEM2(2866仅核验夹具规模)
# 单位守卫阈值引2857(面板中位M=1.6773推导, 本项不重算面板分布)
UNIT_M = 1.6773
UNIT_LO = 0.16773       # M/10
UNIT_HI = 16.773        # M*10
UNIT_FRAC_LO = 0.0016773  # M/1000
SHARE_BELOW_LO_MAX = 0.10  # 占比层上限(草案参数, 2857/2867 C09二选一未决)
PANEL = f'{W}/18w-work/data/cache_full5_v2.npz'
BS = f'{W}/18w-work/bs_aligned_v2.npz'
TURN = f'{W}/18w-work/turn_aligned_v2.npz'
MERGED = f'{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
FIN_BS = f'{W}/18w-work/data/fin_bs.csv.gz'


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def dedup_guard(raw_rows, per_symbol_order=False):
    """原始行序 -> (首行dict, duplicate_keys, date_order_violations).
    per_symbol_order=True时乱序按每symbol自身行序判(合并csv追加块布局)。"""
    uniq, dup = {}, 0
    for r in raw_rows:
        k = (r.get('date', ''), r.get('symbol', ''))
        if k in uniq:
            dup += 1
        else:
            uniq[k] = r
    if per_symbol_order:
        last, viol = {}, 0
        for r in raw_rows:
            sym, d = r.get('symbol', ''), r.get('date', '')
            if sym in last and d < last[sym]:
                viol += 1
            last[sym] = d
    else:
        seq = [r.get('date', '') for r in raw_rows]
        viol = sum(1 for a, b in zip(seq, seq[1:]) if b < a)
    return uniq, dup, viol


def validate(ext_raw, merged_raw, prov, anchor_isst, anchor_cf, anchor_cbs,
             panel_maps, liqa_hist, unit_guard=True):
    """移植版六项校验. panel_maps: field->{date:{sym:val}} 面板回退(同源).
    liqa_hist: sym->[(pubDate,liqaShare)]已排序, PIT取pubDate<=信号日最新."""
    ev = []
    supp, dup_ext, viol_ext = dedup_guard(ext_raw)
    rows, dup_merged, viol_merged = dedup_guard(merged_raw, per_symbol_order=True)
    guard = {'ext_raw_rows': len(ext_raw), 'ext_unique_keys': len(supp),
             'duplicate_keys_ext': dup_ext, 'duplicate_keys_merged': dup_merged,
             'date_order_violations_ext': viol_ext,
             'date_order_violations_merged_per_symbol': viol_merged,
             'turnover_max_pct': TURNOVER_MAX_PCT}
    struct_ok = dup_ext == 0 and dup_merged == 0 and viol_ext == 0 and viol_merged == 0

    # 2871单位守卫层(2861重建, 见模块docstring): 双挂ITEM2量级层+ITEM6声明键.
    # 取值面=补数ext_fields去重后turnover值; fraction转换只改内存supp副本供
    # ITEM2复检, 原始落盘文件不回写, 转换留痕记入guard['unit'].
    unit = {'enabled': bool(unit_guard), 'declared': (prov or {}).get('turnover_unit'),
            'verdict': 'DISABLED', 'action': 'UNIT_GUARD_OFF', 'fail_items': [],
            'distinct_symbols': len({s for _, s in supp}), 'n_values': 0,
            'median': None, 'share_below_lo': None, 'transform': None}
    if unit_guard:
        vals = [num(r.get('turnover')) for r in supp.values()]
        vals = [v for v in vals if v is not None]
        unit['n_values'] = len(vals)

        def ufail(action, items=(2,)):
            unit.update(verdict='FAIL', action=action, fail_items=sorted(items))

        if unit['declared'] not in ('percent', 'fraction'):
            ufail('MISSING_OR_INVALID_DECLARATION', (2, 6))
        elif not vals or any(v < 0 for v in vals):
            ufail('EMPTY_OR_NONFINITE_OR_NEGATIVE')
        elif unit['distinct_symbols'] < BREADTH_MIN:
            unit['median'] = statistics.median(vals)
            ufail('INDETERMINATE_SMALL_OR_NARROW_BATCH')
        else:
            med = statistics.median(vals)
            unit['median'] = med
            unit['share_below_lo'] = sum(1 for v in vals if v < UNIT_LO) / len(vals)
            if unit['declared'] == 'percent':
                if med < UNIT_LO:
                    ufail('SUSPECT_FRACTION_MISFILL')
                elif med > UNIT_HI:
                    ufail('SUSPECT_X100_OVERSCALE')
                elif unit['share_below_lo'] > SHARE_BELOW_LO_MAX:
                    ufail('SUSPECT_MIXED_UNIT_ROWS')
                else:
                    unit.update(verdict='PASS', action='NO_CONVERSION')
            else:  # fraction: 量级确为小数才转换+复检, 否则拒转
                if med >= UNIT_LO:
                    ufail('DECLARATION_MISMATCH_NO_CONVERSION')
                elif med < UNIT_FRAC_LO:
                    ufail('TOO_LOW_EVEN_FOR_FRACTION')
                else:
                    conv = [v * 100.0 for v in vals]
                    cmed = statistics.median(conv)
                    cshare = sum(1 for v in conv if v < UNIT_LO) / len(conv)
                    if not (UNIT_LO <= cmed <= UNIT_HI):
                        ufail('CONVERTED_MEDIAN_OUT_OF_BAND')
                    elif max(conv) > TURNOVER_MAX_PCT:
                        ufail('CONVERTED_EXCEEDS_CAP100')
                    elif cshare > SHARE_BELOW_LO_MAX:
                        ufail('SUSPECT_MIXED_UNIT_ROWS')
                    else:
                        unit.update(verdict='PASS', action='CONVERT_FRACTION_X100_LOGGED',
                                    transform='fraction_x100', median_before=med,
                                    median_after=cmed, max_before=max(vals),
                                    max_after=max(conv))
                        for r in supp.values():
                            nv = num(r.get('turnover'))
                            if nv is not None:
                                r['turnover'] = nv * 100.0
    guard['unit'] = unit

    # 2824分母: 合并csv延段行=期望宇宙; 合并缺失才回退补数键
    ext_keys = sorted(k for k in rows if k[0] > ANCHOR)
    if not ext_keys and supp:
        ext_keys = sorted(k for k in supp if k[0] > ANCHOR)
    ext_dates = sorted({d for d, _ in ext_keys})
    n_ext = len(ext_keys)
    guard['expected_ext_rows'] = n_ext
    guard['ext_dates'] = ext_dates
    results = {}

    def get(date, sym, field, src_field):
        s = supp.get((date, sym), {})
        if s.get(field, '') not in ('', None):
            return s[field], bool(str(s.get(src_field, '')).strip())
        r = rows.get((date, sym), {})
        if r.get(field, '') not in ('', None):
            return r[field], bool(str(r.get(src_field, '')).strip())
        pm = panel_maps.get(field, {})
        if sym in pm.get(date, {}):
            return pm[date][sym], True  # 面板延段同源口径(2824)
        return None, False

    # ITEM1 isST
    ok = src_ok = isst1 = changed = changed_src = 0
    for d, s in ext_keys:
        v, has_src = get(d, s, 'isST', 'isST_source')
        if v is not None and str(v).strip().lower() in ('0', '1', '0.0', '1.0', 'true', 'false'):
            ok += 1
            is1 = str(v).strip().lower() in ('1', '1.0', 'true')
            isst1 += is1
            src_ok += bool(has_src)
            a = anchor_isst.get(s, '')
            if a in ('0', '1') and is1 != (a == '1'):
                changed += 1
                changed_src += bool(has_src)
    results[1] = n_ext > 0 and ok == n_ext and src_ok == n_ext and changed == changed_src
    ev.append(f"ITEM1 isST {'PASS' if results[1] else 'FAIL'} evidence: ext_rows={n_ext} "
              f"isST_valid={ok} isST_with_source={src_ok} isST1={isst1} "
              f"changed_vs_anchor={changed} changed_with_source={changed_src}")

    # ITEM2 amount/turnover + G2上限(含面板回退值, get统一取值后判)
    amt_ok = amt_src = turn_ok = turn_src = turn_over = 0
    for d, s in ext_keys:
        v, has_src = get(d, s, 'amount', 'amount_source')
        nv = num(v)
        if nv is not None and nv >= 0:
            amt_ok += 1
            amt_src += bool(has_src)
        v, has_src = get(d, s, 'turnover', 'turnover_source')
        nv = num(v)
        if nv is not None and nv > TURNOVER_MAX_PCT:
            turn_over += 1
        if nv is not None and 0 <= nv <= TURNOVER_MAX_PCT:
            turn_ok += 1
            turn_src += bool(has_src)
    results[2] = (n_ext > 0 and amt_ok == amt_src == n_ext and turn_ok == turn_src == n_ext
                  and (not unit_guard or unit['verdict'] == 'PASS'))
    ev.append(f"ITEM2 amount_turnover {'PASS' if results[2] else 'FAIL'} evidence: "
              f"ext_rows={n_ext} amount_valid={amt_ok} amount_with_source={amt_src} "
              f"amount_missing_or_negative={n_ext - amt_ok} turnover_valid={turn_ok} "
              f"turnover_with_source={turn_src} turnover_over_cap={turn_over} "
              f"turnover_max_pct={TURNOVER_MAX_PCT} "
              f"unit_declared={unit['declared']} unit_verdict={unit['verdict']} "
              f"unit_action={unit['action']} unit_median={unit['median']} "
              f"unit_share_below_lo={unit['share_below_lo']} "
              f"unit_distinct_symbols={unit['distinct_symbols']} "
              f"unit_n_values={unit['n_values']} unit_transform={unit['transform']}")

    # ITEM3 Cf + 锚点连续性
    cf, cf_ok, cf_src = {}, 0, 0
    for d, s in ext_keys:
        v, has_src = get(d, s, 'cf', 'cf_source')
        nv = num(v)
        if nv is not None and nv > 0:
            cf[(d, s)] = nv
            cf_ok += 1
            cf_src += bool(has_src)
    ratios = [anchor_cf[s] / anchor_cbs[s] for s in anchor_cf
              if s in anchor_cbs and anchor_cbs[s] > 0]
    share = sum(1 for r in ratios if abs(r - 1) < 0.001) / len(ratios) if ratios else None
    anchor_ok = bool(ratios) and share == 1.0
    results[3] = n_ext > 0 and cf_ok == cf_src == n_ext and anchor_ok
    ev.append(f"ITEM3 Cf {'PASS' if results[3] else 'FAIL'} evidence: ext_rows={n_ext} "
              f"cf_valid={cf_ok} cf_with_source={cf_src} "
              f"anchor_C_over_close_bs_n={len(ratios)} anchor_share_|r-1|<0.001={share}")

    # ITEM4 valid finite(Cf)&|R|<=0.25
    computable = bad = valid_n = no_prev = 0
    if cf_ok == n_ext and n_ext > 0:
        by_sym = defaultdict(list)
        for (d, s), v in cf.items():
            by_sym[s].append((d, v))
        for s, lst in by_sym.items():
            prev = anchor_cf.get(s)
            for d, v in sorted(lst):
                if prev is not None and prev > 0:
                    computable += 1
                    if abs(v / prev - 1) > 0.25:
                        bad += 1
                    else:
                        valid_n += 1
                else:
                    no_prev += 1
                    valid_n += 1
                prev = v
    results[4] = n_ext > 0 and cf_ok == n_ext and valid_n + bad == n_ext
    ev.append(f"ITEM4 valid {'PASS' if results[4] else 'FAIL'} evidence: ext_rows={n_ext} "
              f"cf_chain_computable={computable} no_prev_cf={no_prev} "
              f"bad_|R|>0.25={bad} valid={valid_n}")

    # ITEM5 close_bs + 合格宇宙>=30/日, CAP=prev close_bs*liqa PIT
    cbs, cbs_ok, cbs_src = {}, 0, 0
    for d, s in ext_keys:
        v, has_src = get(d, s, 'close_bs', 'close_bs_source')
        nv = num(v)
        if nv is not None and nv > 0:
            cbs[(d, s)] = nv
            cbs_ok += 1
            cbs_src += bool(has_src)

    def liqa(sym, date):
        best = None
        for pub, lv in liqa_hist.get(sym, []):
            if pub <= date:
                best = lv
            else:
                break
        return best

    universe = {}
    if results[1] and results[3] and results[4] and cbs_ok == cbs_src == n_ext > 0:
        prev_cbs, prev_cf = dict(anchor_cbs), dict(anchor_cf)
        for d in ext_dates:
            cnt = 0
            syms_d = [s for dd, s in ext_keys if dd == d]
            for s in syms_d:
                v, _ = get(d, s, 'isST', 'isST_source')
                is1 = str(v).strip().lower() in ('1', '1.0', 'true')
                cfv, pcbs, pcf = cf.get((d, s)), prev_cbs.get(s), prev_cf.get(s)
                lv = liqa(s, d)
                cap = pcbs * lv if (pcbs and lv) else None
                r_ok = pcf is None or pcf <= 0 or abs(cfv / pcf - 1) <= 0.25
                if (not is1) and cfv is not None and cfv >= 3 and r_ok \
                        and cap is not None and math.isfinite(cap) and cap > 0:
                    cnt += 1
            universe[d] = cnt
            for s in syms_d:
                if (d, s) in cbs:
                    prev_cbs[s] = cbs[(d, s)]
                if (d, s) in cf:
                    prev_cf[s] = cf[(d, s)]
    results[5] = (n_ext > 0 and cbs_ok == cbs_src == n_ext and bool(universe)
                  and all(v >= 30 for v in universe.values()))
    ev.append(f"ITEM5 close_bs_universe {'PASS' if results[5] else 'FAIL'} evidence: "
              f"ext_rows={n_ext} close_bs_valid={cbs_ok} close_bs_with_source={cbs_src} "
              f"eligible_universe_per_date={universe if universe else '不可构建'}")

    # ITEM6 provenance六键 + G1/G3结构守卫(ext+merged)
    p = prov or {}
    checks = {
        'funnel_nonempty_dict': isinstance(p.get('funnel'), dict) and bool(p['funnel']),
        'sources': bool(p.get('sources')),
        'fetched_at': bool(p.get('fetched_at')),
        'http_403_429_record': bool(p.get('http_403_429_record')),
        'no_new_data_no_commit': p.get('no_new_data_no_commit') is True,
        'blocked_rows_not_formal': p.get('blocked_rows_not_formal') is True,
    }
    if unit_guard:  # 第七键声明检查挂ITEM6(2867 C02双挂)
        checks['turnover_unit_valid'] = p.get('turnover_unit') in ('percent', 'fraction')
    results[6] = all(checks.values()) and struct_ok
    ev.append(f"ITEM6 process {'PASS' if results[6] else 'FAIL'} evidence: "
              f"provenance_checks={checks} ext_raw_rows={len(ext_raw)} "
              f"duplicate_keys_ext={dup_ext} duplicate_keys_merged={dup_merged} "
              f"date_order_violations_ext={viol_ext} "
              f"date_order_violations_merged_per_symbol={viol_merged}")
    return results, ev, guard


def build_base():
    syms = [f'SYN{i:06d}' for i in range(1, N_SYM + 1)]
    anchor_isst = {s: ('1' if i < 2 else '0') for i, s in enumerate(syms)}
    anchor_cf = {s: 10.0 for s in syms}
    anchor_cbs = {s: 10.0 for s in syms}
    liqa_hist = {s: [('2026-01-01', 1e8), ('2027-01-01', 1.0)] for s in syms}  # PIT后值不可用
    ext_rows, merged_rows = [], []
    for s in syms:  # 合并csv锚点行
        merged_rows.append({'date': ANCHOR, 'symbol': s, 'isST': anchor_isst[s]})
    for di, d in enumerate(EXT_DATES):
        for s in syms:
            close = 10.0 + 0.01 * di
            merged_rows.append({'date': d, 'symbol': s, 'isST': ''})  # 期望宇宙分母行
            ext_rows.append({'date': d, 'symbol': s, 'isST': anchor_isst[s],
                             'isST_source': SYN, 'amount': 1e7, 'amount_source': SYN,
                             'turnover': 1.35, 'turnover_source': SYN,
                             'cf': close, 'cf_source': SYN,
                             'close_bs': close, 'close_bs_source': SYN})
    prov = {'funnel': {'synthetic_rows': len(ext_rows), 'note': SYN},
            'sources': [SYN], 'fetched_at': SYN,
            'http_403_429_record': 'none_synthetic_fixture_no_network',
            'no_new_data_no_commit': True, 'blocked_rows_not_formal': True,
            'turnover_unit': 'percent'}  # 第七键(合并门对照声明)
    ctx = (anchor_isst, anchor_cf, anchor_cbs)
    return ext_rows, merged_rows, prov, ctx, liqa_hist


def run_case(label, ext_rows, merged_rows, prov, ctx, liqa_hist, panel_maps=None,
             unit_guard=True):
    with tempfile.TemporaryDirectory(prefix=f'2871_{label}_') as td:
        with open(os.path.join(td, 'ext_fields.csv'), 'w', newline='', encoding='utf-8') as f:
            wr = csv.DictWriter(f, fieldnames=COLS)
            wr.writeheader()
            wr.writerows(ext_rows)
        with open(os.path.join(td, 'merged.csv'), 'w', newline='', encoding='utf-8') as f:
            wr = csv.DictWriter(f, fieldnames=['date', 'symbol', 'isST'])
            wr.writeheader()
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
    results, ev, guard = validate(read_ext, read_merged, read_prov, *ctx,
                                  panel_maps or {}, liqa_hist, unit_guard=unit_guard)
    passed = sum(results.values())
    fail_items = sorted(n for n, v in results.items() if not v)
    lines = [f"--- CASE {label} ext_raw={guard['ext_raw_rows']} "
             f"expected_ext_rows={guard['expected_ext_rows']} "
             f"dup_ext={guard['duplicate_keys_ext']} dup_merged={guard['duplicate_keys_merged']} "
             f"viol_ext={guard['date_order_violations_ext']} "
             f"viol_merged_per_symbol={guard['date_order_violations_merged_per_symbol']} "
             f"items_pass={passed}/6 fail_items={fail_items} "
             f"unit_verdict={guard['unit']['verdict']} unit_action={guard['unit']['action']} "
             f"unit_fail_items={guard['unit']['fail_items']} temp_deleted={int(deleted)}"]
    lines += [f'    {x}' for x in ev]
    return {'label': label, 'passed': passed, 'fail_items': fail_items,
            'guard': guard, 'unit': guard['unit'], 'deleted': deleted, 'lines': lines}


def real_selfcheck(supp_dir):
    """当前真实数据自检(2824路径): 只读, 缺失如实, 不合成。"""
    lines = []
    merged_raw, merged_state = [], 'OK' if os.path.exists(MERGED) else 'MISSING'
    if merged_state == 'OK':
        try:
            with gzip.open(MERGED, 'rt', encoding='utf-8') as f:
                for x in csv.DictReader(f):
                    if x.get('date', '') >= ANCHOR:
                        merged_raw.append(x)
        except Exception as e:
            merged_state, merged_raw = f'UNREADABLE({type(e).__name__})', []
    ext_raw, supp_state = [], 'MISSING'
    supp_csv = os.path.join(supp_dir, 'ext_fields.csv')
    if os.path.exists(supp_csv):
        try:
            with open(supp_csv, encoding='utf-8') as f:
                ext_raw = [x for x in csv.DictReader(f)
                           if x.get('date', '') > ANCHOR and x.get('symbol')]
            supp_state = 'OK'
        except Exception as e:
            supp_state, ext_raw = f'UNREADABLE({type(e).__name__})', []
    prov, prov_state = None, 'MISSING'
    prov_json = os.path.join(supp_dir, 'provenance.json')
    if os.path.exists(prov_json):
        try:
            with open(prov_json, encoding='utf-8') as f:
                prov = json.load(f)
            prov_state = 'OK'
        except Exception as e:
            prov_state = f'UNREADABLE({type(e).__name__})'

    def load_npz(path):
        if not os.path.exists(path):
            return None, 'MISSING'
        try:
            import numpy as np
            return np.load(path, allow_pickle=True), 'OK'
        except Exception as e:
            return None, f'UNREADABLE({type(e).__name__})'

    panel, panel_state = load_npz(PANEL)
    bs, bs_state = load_npz(BS)
    turn, turn_state = load_npz(TURN)

    def series(z, key):
        if z is None or key not in z.files or 'days' not in z.files:
            return {}, []
        days = [str(x)[:10] for x in z['days']]
        syms = [str(x) for x in z['syms']]
        arr = z[key]
        out = {}
        for i, d in enumerate(days):
            if d >= ANCHOR:
                out[d] = {syms[j]: float(arr[i][j]) for j in range(len(syms))
                          if math.isfinite(float(arr[i][j]))}
        return out, days

    panel_c, panel_days = series(panel, 'C')
    bs_isst, bs_days = series(bs, 'isST')
    bs_amt, _ = series(bs, 'amt')
    bs_cbs, _ = series(bs, 'close_bs')
    turn_v, turn_days = series(turn, 'turn')
    panel_maps = {'isST': bs_isst, 'amount': bs_amt, 'turnover': turn_v,
                   'cf': panel_c, 'close_bs': bs_cbs}
    anchor_isst = {r['symbol']: r.get('isST', '') for r in merged_raw
                   if r.get('date') == ANCHOR}
    # liqa PIT史仅在宇宙可构建时需要; 为自检完整性按2824载入(失败则空)
    liqa_hist = defaultdict(list)
    if os.path.exists(FIN_BS):
        try:
            with gzip.open(FIN_BS, 'rt', encoding='utf-8') as f:
                for x in csv.DictReader(f):
                    lv = num(x.get('liqaShare'))
                    if lv is not None and lv > 0 and x.get('pubDate'):
                        liqa_hist[x['code'].replace('.', '')].append((x['pubDate'], lv))
            for v in liqa_hist.values():
                v.sort()
        except Exception:
            liqa_hist = defaultdict(list)
    results, ev, guard = validate(ext_raw, merged_raw, prov, anchor_isst,
                                  panel_c.get(ANCHOR, {}), bs_cbs.get(ANCHOR, {}),
                                  panel_maps, liqa_hist)
    passed = sum(results.values())
    lines.append(f'REAL_SELFCHECK merged={merged_state} panel={panel_state} bs={bs_state} '
                 f'turn={turn_state} supp_ext_fields={supp_state} supp_rows={len(ext_raw)} '
                 f'provenance={prov_state} supp_dir={supp_dir} '
                 f'panel_end={panel_days[-1] if panel_days else "NA"} '
                 f'bs_end={bs_days[-1] if bs_days else "NA"} '
                 f'turn_end={turn_days[-1] if turn_days else "NA"} anchor={ANCHOR}')
    global_viol = sum(1 for a, b in zip(merged_raw, merged_raw[1:])
                      if b.get('date', '') < a.get('date', ''))
    lines.append(f'REAL_EXT expected_rows={guard["expected_ext_rows"]} '
                 f'ext_dates={guard["ext_dates"]} dup_merged={guard["duplicate_keys_merged"]} '
                 f'viol_merged_per_symbol={guard["date_order_violations_merged_per_symbol"]} '
                 f'viol_merged_global_diagnostic_only={global_viol} '
                 f'merged_loaded_rows={len(merged_raw)}')
    lines += [f'REAL {x}' for x in ev]
    lines.append(f'REAL_OVERALL items_pass={passed}/6 acceptance={"PASS" if passed == 6 else "FAIL"} '
                 f'formal_pass=0')
    return lines, passed


def main():
    ap = argparse.ArgumentParser(description='2871合并门合跑: 2866六百股夹具+单位守卫负例全集')
    ap.add_argument('--supp-dir', default=os.environ.get(
        'ISST_SUPP_DIR', f'{W}/data-3y/supplement'))
    args = ap.parse_args()
    out = []
    base_ext, base_merged, base_prov, ctx, liqa_hist = build_base()
    distinct_syms = len({r['symbol'] for r in base_ext})
    breadth_ok = distinct_syms >= BREADTH_MIN
    out.append(f'BASE synthetic_ext_rows={len(base_ext)} merged_loaded_rows={len(base_merged)} '
               f'n_sym={N_SYM} distinct_symbols={distinct_syms} breadth_min={BREADTH_MIN} '
               f'breadth_ok={int(breadth_ok)} ext_dates={EXT_DATES} turnover_max_pct={TURNOVER_MAX_PCT} '
               f'unit_M={UNIT_M} unit_lo={UNIT_LO} unit_hi={UNIT_HI} unit_frac_lo={UNIT_FRAC_LO} '
               f'share_below_lo_max={SHARE_BELOW_LO_MAX} base_turnover=1.35 base_turnover_unit=percent '
               f'synthetic_not_real_supplement=1 merged_gate=2866_600sym_plus_2861_unit_guard_rebuilt '
               f'criteria_unchanged=1 not_formal_replacement=1')
    cases = []

    def add(label, group, ext, merged, prov, expect_pass, expected_merged_fail,
            panel_maps=None):
        """合并门跑一例 + 2866单门(unit_guard=False)同例对照, 判union无互扰."""
        r = run_case(label, ext, merged, prov, ctx, liqa_hist, panel_maps,
                     unit_guard=True)
        out.extend(r['lines'])
        a = run_case(label + '__gateA_only', ext, merged, prov, ctx, liqa_hist,
                     panel_maps, unit_guard=False)
        unit_fail = r['unit']['fail_items']
        union_fail = sorted(set(a['fail_items']) | set(unit_fail))
        no_interference = int(r['fail_items'] == union_fail)
        expected_met = int(r['fail_items'] == expected_merged_fail)
        if expect_pass:
            intercepted, ok = None, int(r['passed'] == 6 and not r['fail_items'])
        else:
            intercepted = int(r['passed'] < 6)
            ok = intercepted
        ok = int(bool(ok) and no_interference and expected_met)
        r.update(group=group, expect_pass=expect_pass,
                 expected_merged_fail=expected_merged_fail,
                 gateA_passed=a['passed'], gateA_fail_items=a['fail_items'],
                 unit_fail_items=unit_fail, union_fail_items=union_fail,
                 no_interference=no_interference, expected_met=expected_met,
                 intercepted=intercepted, expectation_met=ok,
                 gateA_deleted=a['deleted'])
        out.append(f"    COMPARE {label}: group={group} merged={r['passed']}/6 "
                   f"merged_fail={r['fail_items']} gateA_only={a['passed']}/6 "
                   f"gateA_fail={a['fail_items']} unit_verdict={r['unit']['verdict']} "
                   f"unit_action={r['unit']['action']} unit_fail={unit_fail} "
                   f"union_fail={union_fail} no_interference={no_interference} "
                   f"expected_merged_fail={expected_merged_fail} expected_met={expected_met} "
                   f"intercepted={intercepted} met={ok}")
        cases.append(r)

    E = lambda: copy.deepcopy(base_ext)
    M = lambda: copy.deepcopy(base_merged)
    P = lambda: copy.deepcopy(base_prov)

    # 对照2例: percent对照 + fraction诚实声明转换对照(2861例5)
    add('0_control_percent', 'control', E(), M(), P(), True, [])
    rows = E()
    for r in rows:
        r['turnover'] = 0.0135
    prov = P(); prov['turnover_unit'] = 'fraction'
    add('0b_control_fraction_convert', 'control', rows, M(), prov, True, [])

    # 2856负例十二例(与2866同篡改, 合并门下重跑; 对照声明percent随行)
    rows = E()
    for r in rows:
        for c in ('isST_source', 'amount_source', 'turnover_source', 'cf_source', 'close_bs_source'):
            r[c] = ''
    add('2836a_source_empty', '2856', rows, M(), P(), False, [1, 2, 3, 5])
    rows = E(); rows[0]['isST'] = 2
    add('2836b_isST_eq_2', '2856', rows, M(), P(), False, [1, 5])
    prov = P(); prov['no_new_data_no_commit'] = False
    add('2836c_provenance_promise_false', '2856', E(), M(), prov, False, [6])
    rows = [r for r in E() if r['date'] != EXT_DATES[-1]]  # 合并分母仍4日
    add('2836d_coverage_missing_day', '2856', rows, M(), P(), False, [1, 2, 3, 4, 5])
    rows = E(); rows.insert(1, copy.deepcopy(base_ext[0]))
    add('2843a_duplicate_exact_ext', '2856', rows, M(), P(), False, [6])
    rows = E(); dup = copy.deepcopy(base_ext[0]); dup['amount'] = float(dup['amount']) * 10
    rows.insert(1, dup)
    add('2843b_duplicate_conflict_ext', '2856', rows, M(), P(), False, [6])
    add('2843c_date_disorder_ext', '2856', list(reversed(E())), M(), P(), False, [6])
    rows = E(); rows[0]['amount'] = -1
    add('2843d_amount_negative', '2856', rows, M(), P(), False, [2])
    rows = E(); rows[0]['turnover'] = 10000
    add('2843e_turnover_10000', '2856', rows, M(), P(), False, [2])
    merged = M(); merged.insert(1, copy.deepcopy(base_merged[0]))
    add('P4a_duplicate_merged', '2856', E(), merged, P(), False, [6])
    add('P4b_date_disorder_merged', '2856', E(), list(reversed(M())), P(), False, [6])
    rows = E()
    for r in rows:
        r['turnover'] = ''; r['turnover_source'] = ''
    syms = [f'SYN{i:06d}' for i in range(1, N_SYM + 1)]
    panel_turn = {d: {s: 1.35 for s in syms} for d in EXT_DATES}
    panel_turn[EXT_DATES[0]][syms[0]] = 10000  # 面板回退值越界
    add('P4c_turnover_panel_fallback_over_cap', '2856', rows, M(), P(), False, [2],
        panel_maps={'turnover': panel_turn})

    # 2861单位守卫负例七例(重建映射见docstring; 例5转换已作对照0b)
    prov = P(); del prov['turnover_unit']
    add('2861_1_unit_missing', '2861', E(), M(), prov, False, [2, 6])
    prov = P(); prov['turnover_unit'] = 'pct'
    add('2861_2_unit_pct_invalid', '2861', E(), M(), prov, False, [2, 6])
    rows = E()
    for r in rows:
        r['turnover'] = 0.0135  # 小数误填, 声明percent(旧门静默)
    add('2861_3_fraction_misfill_declared_percent', '2861', rows, M(), P(), False, [2])
    prov = P(); prov['turnover_unit'] = 'fraction'  # 值仍百分数1.35, 拒转
    add('2861_4_declaration_mismatch_no_convert', '2861', E(), M(), prov, False, [2])
    rows = E()
    for i, r in enumerate(rows):
        if i % 10 < 3:  # 30%行小数口径, 中位仍1.35, 占比层拦截
            r['turnover'] = 0.0135
    add('2861_6_mixed_30pct_fraction_rows', '2861', rows, M(), P(), False, [2])
    rows = E()
    for r in rows:
        r['turnover'] = 135.0  # 百分数又x100超尺度(同时触ITEM2上限100)
    add('2861_7_x100_overscale', '2861', rows, M(), P(), False, [2])
    keep = set(syms[:400])  # 广度不足: 400股子集(ext+merged同缩, 其余项应过)
    rows = [r for r in E() if r['symbol'] in keep]
    merged = [r for r in M() if r['symbol'] in keep]
    add('2861_8_breadth_400_below_500', '2861', rows, merged, P(), False, [2])

    real_lines, real_passed = real_selfcheck(args.supp_dir)
    out.extend(real_lines)

    no_fixture = not any(os.path.exists(os.path.join(HERE, n))
                         for n in ('ext_fields.csv', 'provenance.json', 'merged.csv'))
    all_deleted = all(c['deleted'] and c['gateA_deleted'] for c in cases)
    controls = [c for c in cases if c['expect_pass']]
    tampered = [c for c in cases if not c['expect_pass']]
    intercepted = [c['label'] for c in tampered if c['intercepted']]
    leaks = [c['label'] for c in tampered if not c['intercepted']]
    control_kills = [c['label'] for c in controls if c['passed'] != 6]
    interference = [c['label'] for c in cases if not c['no_interference']]
    out.append(f'CLEANUP temp_dirs_deleted={int(all_deleted)} '
               f'no_fixture_in_delivery_dir={int(no_fixture)}')
    funnel = {'n_sym': N_SYM, 'distinct_symbols': distinct_syms,
              'breadth_min': BREADTH_MIN, 'breadth_ok': int(breadth_ok),
              'synthetic_ext_rows': len(base_ext), 'controls': len(controls),
              'tamper_cases': len(tampered),
              'tamper_2856': sum(1 for c in tampered if c['group'] == '2856'),
              'tamper_2861': sum(1 for c in tampered if c['group'] == '2861'),
              'intercepted': intercepted, 'leaks': leaks,
              'control_kills': control_kills, 'interference': interference,
              'real_items_pass': real_passed,
              'cases': [{'label': c['label'], 'group': c['group'],
                         'merged_passed': c['passed'],
                         'merged_fail_items': c['fail_items'],
                         'gateA_passed': c['gateA_passed'],
                         'gateA_fail_items': c['gateA_fail_items'],
                         'unit_verdict': c['unit']['verdict'],
                         'unit_action': c['unit']['action'],
                         'unit_fail_items': c['unit_fail_items'],
                         'union_fail_items': c['union_fail_items'],
                         'no_interference': c['no_interference'],
                         'expectation_met': c['expectation_met']} for c in cases]}
    out.append(f'FUNNEL {json.dumps(funnel, ensure_ascii=False)}')
    ok = (all(c['expectation_met'] for c in cases) and all_deleted
          and no_fixture and breadth_ok)
    summary = ' '.join(f"{c['label']}={c['passed']}/6" for c in cases)
    out.append(f'OVERALL merged_gate_retest={"PASS" if ok else "FAIL"} {summary} '
               f'controls_pass={len(controls) - len(control_kills)}/{len(controls)} '
               f'intercepted={len(intercepted)}/{len(tampered)} leaks={leaks} '
               f'control_kills={control_kills} interference={interference} '
               f'n_sym={N_SYM} distinct_symbols={distinct_syms} breadth_ok={int(breadth_ok)} '
               f'real_items_pass={real_passed}/6 synthetic_not_real_supplement=1 '
               f'draft_not_formal_replacement=1 blocked_maintained=1 formal_pass=0 '
               f'fail_closed={0 if ok else 1} trials=0_new paper_only=1 no_network=1')
    text = '\n'.join(out) + '\n'
    with open(os.path.join(HERE, 'output.txt'), 'w', encoding='utf-8') as f:
        f.write(text)
    sys.stdout.write(text)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
