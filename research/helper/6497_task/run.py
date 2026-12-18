#!/usr/bin/env python3
"""6497 top20容量首板线收口判定: scan local 6*_task reports for forward-return evidence.
No new backtest. Forward evidence = a line with numeric 终值/hit/对照收益/中位收益/中位终值
that is not negated by 未核实/未验 and is not the P2 template header row.
Descriptive medians (counts/day, turnover, ex-post winner gains) do not count.
Self (6497) excluded for idempotence."""
import glob, os, re

files = [f for f in sorted(glob.glob(os.path.expanduser('~/workspace/6*_task/report.md'))) if os.path.basename(os.path.dirname(f)) != '6497_task']
related, forward, explicit_no_return, other_desc, d500 = [], [], [], [], []
pat = re.compile(r'(终值|hit|对照收益|中位收益|中位终值)', re.I)
for f in files:
    num = os.path.basename(os.path.dirname(f)).split('_')[0]
    t = open(f, encoding='utf-8', errors='ignore').read()
    title = t.splitlines()[0] if t else ''
    if 'top20' not in title.lower() and '容量首板' not in title:
        continue
    related.append(num)
    if '500日' in title:
        d500.append(num)
    hits = [l for l in t.splitlines()
            if pat.search(l) and re.search(r'\d', l)
            and '未核实' not in l and '未验' not in l
            and '入场离场/成本三列' not in l]
    if hits:
        forward.append((num, hits[0][:120]))
    elif '未验收益' in t:
        explicit_no_return.append(num)
    else:
        other_desc.append(num)

print(f"scanned_report_md {len(files)} related_top20_or_capacity_firstboard {len(related)}")
print(f"related_500d {len(d500)} sample_500d {','.join(d500[:5])}...{','.join(d500[-5:])}")
print(f"forward_return_evidence {len(forward)} samples {forward if forward else 'none'}")
print(f"denominator_only_explicit_unverified_return {len(explicit_no_return)} sample {','.join(explicit_no_return[:5])}...{','.join(explicit_no_return[-5:])}")
print(f"other_descriptive_or_prereg_no_forward {len(other_desc)} samples {','.join(other_desc)}")
print(f"denominator_or_descriptive_total {len(explicit_no_return)+len(other_desc)}")
print("criteria: numeric terminal/hit/control/median-return line, not negated, not P2 header; descriptive medians excluded")
print("decision: no forward-return evidence -> downgrade to observation, stop denominator-ratio continuation")
print("reopen_only_if: preregistered single forward test (entry/exit/cost0.5%/control/code-last-digit odd-even split-half, five-line + both halves) before any new denominator item")
print("formal_pass=0")
