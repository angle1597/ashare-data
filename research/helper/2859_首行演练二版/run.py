#!/usr/bin/env python3
"""2859 明日首行演练二版: 2854命令包 + 2856移植版验收门串联干跑(临时副本).

门逻辑: 验收 items_pass==0 才写双轨BLOCKED(26字段v2); ==6 停(转正式流程另议,
不写BLOCKED行); 1..5 部分通过停人工核。任一步FAIL即停不出信号。
验收计数取自2856 output.txt实测(对照6/6、负例5/6等、真实0/6), 不重跑2856全量;
writer为2853合并writer核心逻辑的干跑版(26字段+去重+表头守卫), 只写临时目录。
2856为草案不替换正式版; 2858示台账定版BLOCKED 6项, 本演练不启用正式台账。
"""
import csv, os, pathlib, re, shutil, tempfile

HERE = pathlib.Path(__file__).resolve().parent
F19 = ['row_type','track','date','signal_date','entry_date','exit_date','code',
       'settled_n','nav_025','nav_05','nav_10','net_mean_05','win_rate','max_dd',
       'verdict','blocked_reason','acceptance_items_pass','criteria_version','note']
NEW7 = ['strong_evidence_n','strong_evidence_net_mean','strong_evidence_net_mean_line',
        'strong_evidence_wins','strong_evidence_wins_line',
        'strong_evidence_sd_assumption','strong_evidence_flag']
F = F19 + NEW7

def parse_2856():
    p = HERE.parent / '2856_验收器移植版' / 'output.txt'
    if not p.exists():
        return None
    txt = p.read_text(encoding='utf-8')
    m = re.search(r'OVERALL negative_retest=PASS .*?real_items_pass=(\d)/6', txt)
    c = re.search(r'0_control=(\d)/6', txt)
    neg = re.findall(r'(2836\w+|2843\w+|P4\w+)=(\d)/6', txt.split('OVERALL')[-1])
    return {'real': int(m.group(1)) if m else None,
            'control': int(c.group(1)) if c else None,
            'negatives': [(k, int(v)) for k, v in neg]}

def writer(ledger, date, acc):
    """2853合并writer核心: 建表头/去重/双轨BLOCKED行。返回(exit,msg)。"""
    assert acc == '0/6'
    rows = []
    for track, ver in [('COLD62','2821-v1'), ('W4_MID','2743-v1.1')]:
        r = dict.fromkeys(F, '')
        r.update(row_type='BLOCKED', track=track, date=date, settled_n='0',
                 verdict='BLOCKED',
                 blocked_reason='isST_missing_acceptance_0of6_fail_closed',
                 acceptance_items_pass=acc, criteria_version=ver,
                 note='DRYRUN_2859_not_in_formal_ledger_no_signal')
        rows.append(r)
    need_header = not os.path.exists(ledger) or os.path.getsize(ledger) == 0
    existing = []
    if not need_header:
        with open(ledger, newline='', encoding='utf-8') as f:
            rd = csv.DictReader(f)
            if rd.fieldnames != F:
                return 2, 'REJECT_HEADER_MISMATCH'
            existing = list(rd)
    by = {(r['track'], r['date']) for r in existing if r['row_type'] == 'BLOCKED'}
    if all((r['track'], r['date']) in by for r in rows):
        return 3, 'REJECT_DUPLICATE'
    mode = 'w' if need_header else 'a'
    with open(ledger, mode, newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=F)
        if need_header:
            w.writeheader()
        w.writerows(rows)
    return 0, f'WROTE rows=2 header_created={int(need_header)}'

def tail_check(ledger, date):
    with open(ledger, newline='', encoding='utf-8') as f:
        rd = csv.DictReader(f)
        rows = list(rd)
    tail = [r for r in rows if r['date'] == date]
    ok = (rd.fieldnames == F and len(tail) == 2
          and {r['track'] for r in tail} == {'COLD62','W4_MID'}
          and all(r['verdict'] == 'BLOCKED' and r['code'] == ''
                  and r['acceptance_items_pass'] == '0/6'
                  and 'DRYRUN' in r['note'] for r in tail))
    return ok, len(rows)

def pipeline(label, items_pass, tmp):
    ledger = str(tmp / 'paper_ledger.csv')
    steps = [f'STEP1_accept2856={items_pass}/6']
    if items_pass == 6:
        steps.append('STOP_accept_full_no_BLOCKED_row_formal_flow_separate')
        return label, steps, not os.path.exists(ledger)
    if items_pass != 0:
        steps.append('STOP_accept_partial_manual_review_no_write')
        return label, steps, not os.path.exists(ledger)
    code, msg = writer(ledger, '2026-12-15', '0/6')
    steps.append(f'STEP2_writer_exit={code} {msg}')
    if code != 0:
        steps.append('STOP_writer_fail')
        return label, steps, False
    ok, n = tail_check(ledger, '2026-12-15')
    steps.append(f'STEP3_tail_check_ok={int(ok)} total_rows={n} cols=26')
    # 同日重跑应拒绝且不变
    before = pathlib.Path(ledger).read_bytes()
    code2, msg2 = writer(ledger, '2026-12-15', '0/6')
    unchanged = pathlib.Path(ledger).read_bytes() == before
    steps.append(f'STEP4_rerun_exit={code2} {msg2} unchanged={int(unchanged)}')
    return label, steps, ok and code2 == 3 and unchanged

def main():
    info = parse_2856()
    lines = [f'INPUT 2856_output_present={int(info is not None)} '
             f'real_items_pass={info["real"] if info else "NA"}/6 '
             f'control={info["control"] if info else "NA"}/6 '
             f'negatives={info["negatives"] if info else []}']
    assert info and info['real'] == 0 and info['control'] == 6 and len(info['negatives']) == 12
    cases = [('A_real_accept0', info['real']),
             ('B_control_accept6', info['control']),
             ('C_negative_accept5', info['negatives'][2][1]),   # 2836c 5/6
             ('D_negative_accept1', info['negatives'][3][1])]   # 2836d 1/6
    all_ok = True
    for label, ap in cases:
        tmp = pathlib.Path(tempfile.mkdtemp(prefix='dryrun2859_'))
        try:
            _, steps, ok = pipeline(label, ap, tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        all_ok &= ok
        lines.append(f'{label} ' + ' '.join(steps) + f' case_ok={int(ok)} temp_deleted=1')
    lines.append('NOTE 2856移植版为草案不替换正式版(2852/2856); 台账定版BLOCKED6项未清(2858: '
                 'C02/C04/C11/C12/C13/C14), 明日当日验收未核实, 本演练不启用正式台账')
    lines.append(f'VERDICT pipeline_gate_ok={int(all_ok)} 0/6才写双轨BLOCKED, 6/6停, '
                 '部分通过停人工核, 任一步FAIL即停')
    lines.append('signals_emitted=0 formal_pass=0 paper=0/30 dryrun_only=1 '
                 'formal_ledger_written=0 trials=0_new')
    out = '\n'.join(lines) + '\n'
    (HERE / 'output.txt').write_text(out, encoding='utf-8')
    print(out, end='')
    return 0 if all_ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
