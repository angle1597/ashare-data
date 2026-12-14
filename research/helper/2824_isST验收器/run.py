#!/usr/bin/env python3
"""2824 isST延段六项验收器 (fail-closed): 2816六项解除条件脚本化.

只读本地数据, 不联网、不伪造。任一项FAIL或缺文件/缺源 => 总体FAIL(退出码1);
六项全PASS才输出 acceptance=PASS(退出码0)。验收通过 != 策略过线, formal_pass恒0。

检查对象(2816所指路径):
  面板  ~/workspace/18w-work/data/cache_full5_v2.npz (C=qfq, Cf=C前填, 2742冻结)
        ~/workspace/18w-work/bs_aligned_v2.npz (amt/close_bs/isST)
        ~/workspace/18w-work/turn_aligned_v2.npz (turn)
  合并  ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
  gap   ~/workspace/data-3y/gap_sina.csv, gap_20261214.csv
补数约定(补数到位后一键判定, 二选一或并用):
  A) 把延段字段填回合并csv的延段行(amount/isST/turnover), 且面板/bs/turn延段同步延长;
  B) 放补数文件到补数目录(默认 ~/workspace/data-3y/supplement/, --supp-dir 或
     环境变量 ISST_SUPP_DIR 可改):
       ext_fields.csv 列: date,symbol,isST,isST_source,amount,amount_source,
                          turnover,turnover_source,cf,cf_source,close_bs,close_bs_source
       provenance.json 键: funnel(dict), sources, fetched_at, http_403_429_record,
                          no_new_data_no_commit=true, blocked_rows_not_formal=true
  无来源标注的值一律不算数(fail-closed): isST_source/amount_source/turnover_source/
  cf_source/close_bs_source 须逐行非空(面板延段自带同源口径, 视为有源)。
锚点日 ANCHOR=2026-12-08(2816实测面板末日); 延段=合并csv中 >ANCHOR 的日期。
"""
import argparse, csv, gzip, json, math, os, sys
from collections import defaultdict

W = os.path.expanduser('~/workspace')
ANCHOR = '2026-12-08'
PANEL = f'{W}/18w-work/data/cache_full5_v2.npz'
BS = f'{W}/18w-work/bs_aligned_v2.npz'
TURN = f'{W}/18w-work/turn_aligned_v2.npz'
MERGED = f'{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
GAPS = [f'{W}/data-3y/gap_sina.csv', f'{W}/data-3y/gap_20261214.csv']
FIN_BS = f'{W}/18w-work/data/fin_bs.csv.gz'


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def load_npz(path):
    if not os.path.exists(path):
        return None, 'MISSING'
    try:
        import numpy as np
        return np.load(path, allow_pickle=True), 'OK'
    except Exception as e:  # 缺文件/损坏只记FAIL证据, 不崩溃
        return None, f'UNREADABLE({type(e).__name__})'


def main():
    ap = argparse.ArgumentParser(description='isST延段六项fail-closed验收器')
    ap.add_argument('--supp-dir', default=os.environ.get(
        'ISST_SUPP_DIR', f'{W}/data-3y/supplement'))
    args = ap.parse_args()
    supp_csv = os.path.join(args.supp_dir, 'ext_fields.csv')
    prov_json = os.path.join(args.supp_dir, 'provenance.json')

    # ---- 载入合并csv锚点日+延段行 (缺失则空, 后续全FAIL) ----
    rows = {}          # (date,symbol) -> dict
    merged_state = 'OK' if os.path.exists(MERGED) else 'MISSING'
    if merged_state == 'OK':
        try:
            with gzip.open(MERGED, 'rt', encoding='utf-8') as f:
                for x in csv.DictReader(f):
                    if x.get('date', '') >= ANCHOR:
                        rows[(x['date'], x['symbol'])] = x
        except Exception as e:
            merged_state = f'UNREADABLE({type(e).__name__})'
            rows = {}
    ext_dates = sorted({d for d, _ in rows if d > ANCHOR})
    ext_keys = [(d, s) for (d, s) in rows if d > ANCHOR]
    anchor_isst = {s: r.get('isST', '') for (d, s), r in rows.items() if d == ANCHOR}

    # ---- 补数文件 ext_fields.csv (可选) ----
    supp = {}
    supp_state = 'OK' if os.path.exists(supp_csv) else 'MISSING'
    if supp_state == 'OK':
        try:
            with open(supp_csv, encoding='utf-8') as f:
                for x in csv.DictReader(f):
                    if x.get('date', '') > ANCHOR and x.get('symbol'):
                        supp[(x['date'], x['symbol'])] = x
        except Exception as e:
            supp_state = f'UNREADABLE({type(e).__name__})'
            supp = {}
    if not ext_dates and supp:  # 合并csv缺失时以补数日期为延段
        ext_dates = sorted({d for d, _ in supp})
        ext_keys = sorted(supp)

    # ---- 面板/bs/turn (延段延长则自带同源值) ----
    panel, panel_state = load_npz(PANEL)
    bs, bs_state = load_npz(BS)
    turn, turn_state = load_npz(TURN)

    def panel_series(z, key):
        """-> ({date:{sym:float}}, days) 或 ({}, [])"""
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

    panel_C, panel_days = panel_series(panel, 'C')
    bs_isst, bs_days = panel_series(bs, 'isST')
    bs_amt, _ = panel_series(bs, 'amt')
    bs_cbs, _ = panel_series(bs, 'close_bs')
    turn_v, turn_days = panel_series(turn, 'turn')

    def get(date, sym, field, src_field, panel_map=None):
        """取值+是否有源: 补数文件优先, 其次合并csv(须带源列), 其次面板延段(同源)."""
        s = supp.get((date, sym), {})
        if s.get(field, '') not in ('', None):
            return s[field], bool(str(s.get(src_field, '')).strip())
        r = rows.get((date, sym), {})
        if r.get(field, '') not in ('', None):
            return r[field], bool(str(r.get(src_field, '')).strip())
        if panel_map is not None and sym in panel_map.get(date, {}):
            return panel_map[date][sym], True
        return None, False

    n_ext = len(ext_keys)
    per_date = {d: sum(1 for dd, _ in ext_keys if dd == d) for d in ext_dates}
    print(f'INPUT merged={merged_state} panel={panel_state} bs={bs_state} turn={turn_state} '
          f'supp_ext_fields={supp_state} supp_rows={len(supp)} supp_dir={args.supp_dir}')
    print(f'PANEL_END panel={panel_days[-1] if panel_days else "NA"} '
          f'bs={bs_days[-1] if bs_days else "NA"} turn={turn_days[-1] if turn_days else "NA"} '
          f'anchor={ANCHOR}')
    print(f'EXT dates={ext_dates} rows_per_date={per_date} total_rows={n_ext}')
    for g in GAPS:
        if os.path.exists(g):
            try:
                with open(g, encoding='utf-8') as f:
                    rd = csv.DictReader(f)
                    cols = rd.fieldnames or []
                    grows = sum(1 for _ in rd)
                print(f'GAP {os.path.basename(g)} rows={grows} cols={cols} '
                      f'has_isST={"isST" in cols} has_amount={"amount" in cols} '
                      f'has_turnover={"turnover" in cols}')
            except Exception as e:
                print(f'GAP {os.path.basename(g)} UNREADABLE({type(e).__name__})')
        else:
            print(f'GAP {os.path.basename(g)} MISSING')

    results = {}

    # ---- 1 isST: 延段每行PIT isST+isST_source全覆盖, 未知不填False, 变更有据 ----
    ok = src_ok = isst1 = changed = changed_src = 0
    for d, s in ext_keys:
        v, has_src = get(d, s, 'isST', 'isST_source', bs_isst)
        if v is not None and str(v).strip().lower() in ('0', '1', '0.0', '1.0', 'true', 'false'):
            ok += 1
            is1 = str(v).strip().lower() in ('1', '1.0', 'true')
            isst1 += is1
            if has_src:
                src_ok += 1
            a = anchor_isst.get(s, '')
            if a in ('0', '1') and is1 != (a == '1'):
                changed += 1
                changed_src += bool(has_src)
    results[1] = (n_ext > 0 and ok == n_ext and src_ok == n_ext
                  and changed == changed_src)
    print(f'ITEM1 isST {"PASS" if results[1] else "FAIL"} evidence: ext_rows={n_ext} '
          f'isST_valid={ok} isST_with_source={src_ok} isST1={isst1} '
          f'changed_vs_anchor={changed} changed_with_source={changed_src} '
          f'anchor_isST1={sum(1 for v in anchor_isst.values() if v == "1")}')

    # ---- 2 amount/turnover: 同口径全覆盖+逐行源, 缺失逐只计数 ----
    amt_ok = amt_src = turn_ok = turn_src = 0
    for d, s in ext_keys:
        v, has_src = get(d, s, 'amount', 'amount_source', bs_amt)
        nv = num(v)
        if nv is not None and nv >= 0:
            amt_ok += 1
            amt_src += bool(has_src)
        v, has_src = get(d, s, 'turnover', 'turnover_source', turn_v)
        nv = num(v)
        if nv is not None and nv >= 0:
            turn_ok += 1
            turn_src += bool(has_src)
    results[2] = (n_ext > 0 and amt_ok == amt_src == n_ext
                  and turn_ok == turn_src == n_ext)
    print(f'ITEM2 amount_turnover {"PASS" if results[2] else "FAIL"} evidence: '
          f'ext_rows={n_ext} amount_valid={amt_ok} amount_with_source={amt_src} '
          f'amount_missing={n_ext - amt_ok} turnover_valid={turn_ok} '
          f'turnover_with_source={turn_src} turnover_missing={n_ext - turn_ok}')

    # ---- 3 Cf: qfq C延段值(面板延段或补数cf+cf_source)全覆盖 + 12-08锚点连续性 ----
    cf = {}
    cf_ok = cf_src = 0
    for d, s in ext_keys:
        v, has_src = get(d, s, 'cf', 'cf_source', panel_C)
        nv = num(v)
        if nv is not None and nv > 0:
            cf[(d, s)] = nv
            cf_ok += 1
            cf_src += bool(has_src)
    anchor_ratio_n = anchor_ratio_share = None
    if ANCHOR in panel_C and ANCHOR in bs_cbs:
        ratios = [panel_C[ANCHOR][s] / bs_cbs[ANCHOR][s] for s in panel_C[ANCHOR]
                  if s in bs_cbs[ANCHOR] and bs_cbs[ANCHOR][s] > 0]
        if ratios:
            anchor_ratio_n = len(ratios)
            anchor_ratio_share = sum(1 for r in ratios if abs(r - 1) < 0.001) / len(ratios)
    anchor_ok = (anchor_ratio_n is not None and anchor_ratio_n > 0
                 and anchor_ratio_share == 1.0)
    results[3] = n_ext > 0 and cf_ok == cf_src == n_ext and anchor_ok
    print(f'ITEM3 Cf {"PASS" if results[3] else "FAIL"} evidence: ext_rows={n_ext} '
          f'cf_valid={cf_ok} cf_with_source={cf_src} '
          f'anchor_C_over_close_bs_n={anchor_ratio_n} '
          f'anchor_share_|r-1|<0.001={anchor_ratio_share}')

    # ---- 4 valid: 冻结定义 finite(C)&|R|<=0.25 由Cf链重算, 打印剔除数 ----
    anchor_cf = panel_C.get(ANCHOR, {})
    # 冻结valid=finite(C)&~bad, bad=|R|>0.25; 无前值时R=NaN, bad=False(2742 numpy语义)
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
                    valid_n += 1  # finite(C)且bad=False
                prev = v
    results[4] = n_ext > 0 and cf_ok == n_ext and valid_n + bad == n_ext
    print(f'ITEM4 valid {"PASS" if results[4] else "FAIL"} evidence: ext_rows={n_ext} '
          f'cf_chain_computable={computable} no_prev_cf={no_prev} '
          f'bad_|R|>0.25={bad} valid={valid_n} (cf不齐则不可判, fail-closed)')

    # ---- 5 close_bs延段齐备 + 合格宇宙(valid&非ST&Cf>=3&CAP有限>0)>=30/日 ----
    cbs = {}
    cbs_ok = cbs_src = 0
    for d, s in ext_keys:
        v, has_src = get(d, s, 'close_bs', 'close_bs_source', bs_cbs)
        nv = num(v)
        if nv is not None and nv > 0:
            cbs[(d, s)] = nv
            cbs_ok += 1
            cbs_src += bool(has_src)
    universe = {}
    if results[1] and results[3] and results[4] and cbs_ok == cbs_src == n_ext > 0:
        # CAP_new=close_bs[s-1]*liqaShare(PIT: pubDate<=信号日最新); 仅前置全过才算
        liqa_hist = defaultdict(list)
        if os.path.exists(FIN_BS):
            try:
                with gzip.open(FIN_BS, 'rt', encoding='utf-8') as f:
                    for x in csv.DictReader(f):
                        lv = num(x.get('liqaShare'))
                        if lv is not None and lv > 0 and x.get('pubDate'):
                            liqa_hist[x['code'].replace('.', '')].append(
                                (x['pubDate'], lv))
                for v in liqa_hist.values():
                    v.sort()
            except Exception:
                liqa_hist = {}
        def liqa(sym, date):
            best = None
            for pub, lv in liqa_hist.get(sym, []):
                if pub <= date:
                    best = lv
                else:
                    break
            return best
        prev_cbs = dict(bs_cbs.get(ANCHOR, {}))
        prev_cf = dict(anchor_cf)
        for d in ext_dates:
            cnt = 0
            syms_d = [s for dd, s in ext_keys if dd == d]
            for s in syms_d:
                v, _ = get(d, s, 'isST', 'isST_source', bs_isst)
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
    print(f'ITEM5 close_bs_universe {"PASS" if results[5] else "FAIL"} evidence: '
          f'ext_rows={n_ext} close_bs_valid={cbs_ok} close_bs_with_source={cbs_src} '
          f'eligible_universe_per_date={universe if universe else "不可构建(前置项未全过或close_bs不齐)"}')

    # ---- 6 过程: 漏斗/来源/时点入账, 403/429停手记录, 无新数据不提交, BLOCKED不转正式 ----
    prov_state = 'OK' if os.path.exists(prov_json) else 'MISSING'
    prov_ok, prov_detail = False, prov_state
    if prov_state == 'OK':
        try:
            with open(prov_json, encoding='utf-8') as f:
                p = json.load(f)
            checks = {
                'funnel_nonempty_dict': isinstance(p.get('funnel'), dict) and bool(p['funnel']),
                'sources': bool(p.get('sources')),
                'fetched_at': bool(p.get('fetched_at')),
                'http_403_429_record': bool(p.get('http_403_429_record')),
                'no_new_data_no_commit': p.get('no_new_data_no_commit') is True,
                'blocked_rows_not_formal': p.get('blocked_rows_not_formal') is True,
            }
            prov_ok = all(checks.values())
            prov_detail = str(checks)
        except Exception as e:
            prov_detail = f'UNREADABLE({type(e).__name__})'
    results[6] = prov_ok
    print(f'ITEM6 process {"PASS" if results[6] else "FAIL"} evidence: '
          f'provenance_json={prov_state} path={prov_json} detail={prov_detail}')

    passed = sum(results.values())
    overall = passed == 6
    print(f'OVERALL {"PASS" if overall else "FAIL"} items_pass={passed}/6 '
          f'fail_closed={0 if overall else 1} acceptance={"PASS" if overall else "FAIL"} '
          f'formal_pass=0 trials=0_new paper_only=1 no_network=1')
    if not overall:
        print('VERDICT BLOCKED维持: 任一FAIL不解除, 已BLOCKED行永不转正式; '
              '补数后按report.md约定放文件再跑本脚本一键判定')
    return 0 if overall else 1


if __name__ == '__main__':
    sys.exit(main())
