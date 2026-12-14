#!/usr/bin/env python3
"""2866 夹具放大重跑: 2856移植版草案原判据, 夹具40股放大至600股.

2861暴露2856的40股夹具与2857广度>=500冲突(合并门下ITEM2判
INDETERMINATE_SMALL_OR_NARROW_BATCH), 本项只放大夹具至600股(>=500)
重跑2856负例12例全集+对照, 判据/阈值/守卫一字不改, 不并入2861单位
守卫, 广度仅作夹具规模核验(distinct symbols>=500)不新增ITEM判据,
若某例放大后不拦截如实报不改判据凑数. 以下为2856原说明:
2856 验收器移植版草案: 2824骨架 + 2846三守卫, 负例全集复测.

骨架保留2824: 合并csv延段行=期望宇宙分母(覆盖缺日不缩分母)、取值
补数ext_fields>合并csv(须源列)>面板延段回填、liqaShare PIT(pubDate<=信号日)、
--supp-dir CLI(真实自检用)、六项判据数值不改(|R|>0.25、锚点|r-1|<0.001占比=1.0、
合格宇宙>=30/日、provenance六键)、exit语义草案内为负例期望判定。
移植2846三守卫并按2852 P4扩围:
  G1 重复键: ext_fields原始行 + 合并csv载入行(>=ANCHOR)任一(date,symbol)重复
     -> ITEM6 FAIL(首行保留计数, 不静默覆盖)。
  G2 turnover<=100百分数: 对补数/合并csv/面板turn回退值一律适用 -> ITEM2。
     上限依据2851已核历史最大91.6783(见2852 report), 本脚本未复核全量。
  G3 日期乱序: ext_fields行序日期非单调不减 -> ITEM6 FAIL; 合并csv载入行按
     每symbol行序日期非单调不减 -> ITEM6 FAIL(真实合并csv为追加块布局, 全局
     单调有3191处块间回退但每symbol有序, 全局判会永久误杀, 故按symbol判)。
合成夹具SYNTHETIC非真实补数, 写临时目录测后删; 草案不替换正式版,
不解除BLOCKED, formal_pass恒0, 不联网, trials=0_new, paper-only。
真实自检: 读本地合并csv/面板/bs/turn + --supp-dir补数(缺失如实), 只报0/6等实测。
用法: python3 run.py [--supp-dir DIR]  exit0=对照6/6且负例全拦截且清理干净。
"""
import argparse, copy, csv, gzip, json, math, os, sys, tempfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser('~/workspace')
ANCHOR = '2026-12-08'
SYN = 'SYNTHETIC_FIXTURE_NOT_REAL_2866'
TURNOVER_MAX_PCT = 100.0
COLS = ['date', 'symbol', 'isST', 'isST_source', 'amount', 'amount_source',
        'turnover', 'turnover_source', 'cf', 'cf_source',
        'close_bs', 'close_bs_source']
EXT_DATES = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']
N_SYM = 600  # 2866放大: 2856原40股与广度>=500冲突(2861), 放大至600
BREADTH_MIN = 500  # 2857/2861广度下限, 本项仅核验夹具规模不新增判据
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
             panel_maps, liqa_hist):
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
    results[2] = n_ext > 0 and amt_ok == amt_src == n_ext and turn_ok == turn_src == n_ext
    ev.append(f"ITEM2 amount_turnover {'PASS' if results[2] else 'FAIL'} evidence: "
              f"ext_rows={n_ext} amount_valid={amt_ok} amount_with_source={amt_src} "
              f"amount_missing_or_negative={n_ext - amt_ok} turnover_valid={turn_ok} "
              f"turnover_with_source={turn_src} turnover_over_cap={turn_over} "
              f"turnover_max_pct={TURNOVER_MAX_PCT}")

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
            'no_new_data_no_commit': True, 'blocked_rows_not_formal': True}
    ctx = (anchor_isst, anchor_cf, anchor_cbs)
    return ext_rows, merged_rows, prov, ctx, liqa_hist


def run_case(label, ext_rows, merged_rows, prov, ctx, liqa_hist, panel_maps=None):
    with tempfile.TemporaryDirectory(prefix=f'2866_{label}_') as td:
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
                                  panel_maps or {}, liqa_hist)
    passed = sum(results.values())
    fail_items = sorted(n for n, v in results.items() if not v)
    lines = [f"--- CASE {label} ext_raw={guard['ext_raw_rows']} "
             f"expected_ext_rows={guard['expected_ext_rows']} "
             f"dup_ext={guard['duplicate_keys_ext']} dup_merged={guard['duplicate_keys_merged']} "
             f"viol_ext={guard['date_order_violations_ext']} "
             f"viol_merged_per_symbol={guard['date_order_violations_merged_per_symbol']} "
             f"items_pass={passed}/6 fail_items={fail_items} temp_deleted={int(deleted)}"]
    lines += [f'    {x}' for x in ev]
    return {'label': label, 'passed': passed, 'fail_items': fail_items,
            'guard': guard, 'deleted': deleted, 'lines': lines}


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
    ap = argparse.ArgumentParser(description='2866夹具放大600股重跑2856负例全集')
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
               f'synthetic_not_real_supplement=1 validator=2856_port_draft_2824_skeleton_plus_2846_guards '
               f'fixture_amplified_40_to_600=1 criteria_unchanged=1 not_formal_replacement=1')
    cases = []

    def add(label, ext, merged, prov, expect_pass, primary_fail=None, panel_maps=None):
        r = run_case(label, ext, merged, prov, ctx, liqa_hist, panel_maps)
        out.extend(r['lines'])
        if expect_pass:
            ok, intercepted = (r['passed'] == 6 and not r['fail_items']), None
        else:
            intercepted = int(r['passed'] < 6 and primary_fail in r['fail_items'])
            ok = bool(intercepted)
        r.update(expectation_met=int(ok), intercepted=intercepted,
                 primary_fail_item=primary_fail)
        out.append(f"    EXPECT {label}: {'6/6' if expect_pass else 'FAIL'} "
                   f"primary_fail_item={primary_fail} intercepted={intercepted} met={int(ok)}")
        cases.append(r)

    E = lambda: copy.deepcopy(base_ext)
    M = lambda: copy.deepcopy(base_merged)
    P = lambda: copy.deepcopy(base_prov)

    add('0_control', E(), M(), P(), expect_pass=True)
    # 2836四类
    rows = E()
    for r in rows:
        for c in ('isST_source', 'amount_source', 'turnover_source', 'cf_source', 'close_bs_source'):
            r[c] = ''
    add('2836a_source_empty', rows, M(), P(), False, primary_fail=1)
    rows = E(); rows[0]['isST'] = 2
    add('2836b_isST_eq_2', rows, M(), P(), False, primary_fail=1)
    prov = P(); prov['no_new_data_no_commit'] = False
    add('2836c_provenance_promise_false', E(), M(), prov, False, primary_fail=6)
    rows = [r for r in E() if r['date'] != EXT_DATES[-1]]  # 合并分母仍4日
    add('2836d_coverage_missing_day', rows, M(), P(), False, primary_fail=1)
    # 2843类(重复拆2例)
    rows = E(); rows.insert(1, copy.deepcopy(base_ext[0]))
    add('2843a_duplicate_exact_ext', rows, M(), P(), False, primary_fail=6)
    rows = E(); dup = copy.deepcopy(base_ext[0]); dup['amount'] = float(dup['amount']) * 10
    rows.insert(1, dup)
    add('2843b_duplicate_conflict_ext', rows, M(), P(), False, primary_fail=6)
    add('2843c_date_disorder_ext', list(reversed(E())), M(), P(), False, primary_fail=6)
    rows = E(); rows[0]['amount'] = -1
    add('2843d_amount_negative', rows, M(), P(), False, primary_fail=2)
    rows = E(); rows[0]['turnover'] = 10000
    add('2843e_turnover_10000', rows, M(), P(), False, primary_fail=2)
    # 2852 P4扩围三例
    merged = M(); merged.insert(1, copy.deepcopy(base_merged[0]))
    add('P4a_duplicate_merged', E(), merged, P(), False, primary_fail=6)
    add('P4b_date_disorder_merged', E(), list(reversed(M())), P(), False, primary_fail=6)
    rows = E()
    for r in rows:
        r['turnover'] = ''; r['turnover_source'] = ''
    syms = [f'SYN{i:06d}' for i in range(1, N_SYM + 1)]
    panel_turn = {d: {s: 1.35 for s in syms} for d in EXT_DATES}
    panel_turn[EXT_DATES[0]][syms[0]] = 10000  # 面板回退值越界
    add('P4c_turnover_panel_fallback_over_cap', rows, M(), P(), False,
        primary_fail=2, panel_maps={'turnover': panel_turn})

    real_lines, real_passed = real_selfcheck(args.supp_dir)
    out.extend(real_lines)

    no_fixture = not any(os.path.exists(os.path.join(HERE, n))
                         for n in ('ext_fields.csv', 'provenance.json', 'merged.csv'))
    all_deleted = all(c['deleted'] for c in cases)
    tampered = [c for c in cases if c['label'] != '0_control']
    intercepted = [c['label'] for c in tampered if c['intercepted']]
    leaks = [c['label'] for c in tampered if not c['intercepted']]
    out.append(f'CLEANUP temp_dirs_deleted={int(all_deleted)} '
               f'no_fixture_in_delivery_dir={int(no_fixture)}')
    funnel = {'n_sym': N_SYM, 'distinct_symbols': distinct_syms, 'breadth_min': BREADTH_MIN, 'breadth_ok': int(breadth_ok), 'synthetic_ext_rows': len(base_ext), 'tamper_cases': len(tampered),
              'intercepted': intercepted, 'leaks': leaks, 'real_items_pass': real_passed,
              'cases': [{'label': c['label'], 'items_pass': c['passed'],
                         'fail_items': c['fail_items'],
                         'expectation_met': c['expectation_met']} for c in cases]}
    out.append(f'FUNNEL {json.dumps(funnel, ensure_ascii=False)}')
    ok = all(c['expectation_met'] for c in cases) and all_deleted and no_fixture and breadth_ok
    summary = ' '.join(f"{c['label']}={c['passed']}/6" for c in cases)
    out.append(f'OVERALL negative_retest={"PASS" if ok else "FAIL"} {summary} '
               f'intercepted={len(intercepted)}/{len(tampered)} leaks={leaks} '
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
