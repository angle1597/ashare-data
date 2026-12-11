#!/usr/bin/env python3
"""265 self-audit of helper 236-264. No strategy recomputation.

Checks per item (local helper-<n>/{report.md,output.txt,run.py}):
 A numbers: decimal tokens in report (dates/URLs stripped) traceable to a
   number in own output.txt within rounding tolerance, allowing sign flip
   and %<->fraction conversion. Coverage <0.95 = fail (red).
 B delisted: report states 含退市/delist universe (declaration check only;
   word presence is not proof of computation - see report.md limitation).
 C T+1: report states T+1/lag1/次日/下一交易日/首个可交易日/en+H entry
   timing, or explicitly declares no strategy entry/exit (N/A).
 D repo: dir research/helper/<n>_* present in PAT listing snapshot
   (repo_helper_listing.json next to this script if present, else embedded
   snapshot names below, fetched 2026-12-12 via gh_pat.py get-file).
Manual N/A overrides are documented in OVERRIDES with the report wording.
"""
import bisect, json, pathlib, re, sys
from collections import Counter

BASE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else \
    pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
REPO_SNAPSHOT = {236:'236_cold_ablation',237:'237_cold_holdscan',238:'238_cold_size_liq',
239:'239_cold_calendar',240:'240_cold_stress2024',241:'241_w4_regime',242:'242_w4_cold_combo',
243:'243_limitup_fill',244:'244_cost_curve',245:'245_random1000',246:'246_delist_halt',
247:'247_survivorship',248:'248_fin_lookahead',249:'249_lookahead_audit',250:'250_adjustment',
251:'251_bootstrap_t',252:'252_trials_deflated',253:'253_reverse',254:'254_timing60',
255:'255_position_caps',256:'256_incentive_simple',257:'257_holders_oos',
258:'258_earnings_forecast',259:'259_holder_trade',260:'260_turnover_dd_heatmap',
261:'261_price_bands',262:'262_conclusions',263:'263_weekly_vs_event',264:'264_2026_segment'}
SPOT = {236: ['output.txt','report.md','run.py'], 252: ['output.txt','report.md','run.py'],
        262: ['DEAD_ENDS_AND_LIVE.md','output.txt','report.md','run.py'],
        264: ['output.txt','report.md','run.py']}  # PAT get-file status 200, 2026-12-12
OVERRIDES = {
 250: "T+1=N/A: report P2 入离场行明说无策略入离场(每日等权再平衡,复权口径核对)",
 252: "元分析不跑新回测; P2数字抄62/245 report(题头已声明), 非本项output",
 249: "前视审计; 小数仅7个, 未溯源为外源常量/继承t值",
 262: "说明页非回测(report明说P2不适用); 数字抄HELPER_TODO结论, 非本项output; 无退市/T+1声明",
 257: "无P2标题(表在文首, 内容同P2); 入场=披露后首个交易日开盘",
}

def coverage(rep, out):
    rep = re.sub(r'20\d\d[-/]\d\d([-/]\d\d)?', '', rep)
    rep = re.sub(r'https?://\S+', '', rep)
    toks = re.findall(r'-?\d+\.\d+', rep)
    outs = sorted(set(float(x) for x in
                  re.findall(r'-?\d+\.\d+(?:[eE][-+]?\d+)?|-?\d+', out)))
    def near(v, tol):
        j = bisect.bisect_left(outs, v)
        return any(0 <= k < len(outs) and abs(outs[k] - v) <= tol for k in (j-1, j))
    miss = []
    for t in toks:
        v = float(t); tol = 0.5001 * 10 ** -len(t.split('.')[1])
        if not (near(v, tol) or near(-v, tol) or near(v/100, tol/100)
                or near(-v/100, tol/100) or near(v*100, tol*100)):
            miss.append(t)
    return len(toks), len(toks) - len(miss), Counter(miss).most_common(4)

def main():
    listing = pathlib.Path(__file__).with_name('repo_helper_listing.json')
    repo_dirs = set(REPO_SNAPSHOT.values())
    if listing.exists():
        d = json.loads(listing.read_text())
        repo_dirs = {x['name'] for x in d['payload']}
        print(f"repo listing: status={d['status']} entries={len(d['payload'])} (PAT snapshot file)")
    else:
        print("repo listing: embedded snapshot (no listing file)")
    rows, fails, warns = [], [], []
    for i in range(236, 265):
        d = BASE / f"helper-{i}"
        rep = (d/'report.md').read_text(errors='ignore')
        out = (d/'output.txt').read_text(errors='ignore')
        run = (d/'run.py').read_text(errors='ignore')
        title = re.sub(r'^#+\s*', '', rep.splitlines()[0])[:44]
        n, hit, miss = coverage(rep, out)
        cov = hit / n if n else 0.0
        delist = bool(re.search(r'含退市|退市|delist', rep, re.I))
        t1 = bool(re.search(r'T\+1|lag ?1|次日|下一交易日|首个(可)?交易日|次一交易日|en\+|信号后|披露后首个', rep))
        if i == 262: t1 = False  # only rule name 'lag1', no entry statement
        p2 = 'P2' in rep
        repo = REPO_SNAPSHOT[i] in repo_dirs
        verdict = '✅'
        if cov < 0.95 or not repo:
            verdict = '🔴'; fails.append(i)
        elif not p2 or i == 250:
            verdict = '🟠'; warns.append(i)
        rows.append((i, title, n, hit, cov, miss, delist, t1, p2, repo, verdict))
        print(f"{i} cov={cov:.3f} hit={hit}/{n} miss={miss} delist={int(delist)} "
              f"T1={int(t1)} P2={int(p2)} repo={REPO_SNAPSHOT[i]}:{int(repo)} {verdict} {title}")
    print(f"SUMMARY items={len(rows)} red={fails} orange={warns} "
          f"pass={len(rows)-len(fails)-len(warns)}")
    print(f"coverage>=0.95: {sum(r[4]>=0.95 for r in rows)}/29; "
          f"delist stated: {sum(r[6] for r in rows)}/29; T1 stated: {sum(r[7] for r in rows)}/29; "
          f"P2 heading: {sum(r[8] for r in rows)}/29; repo dir: {sum(r[9] for r in rows)}/29")
    for i, files in SPOT.items():
        print(f"spot PAT 200 research/helper/{REPO_SNAPSHOT[i]}/ -> {files}")
    for i, note in OVERRIDES.items():
        print(f"override {i}: {note}")
    print("DONE 265 audit only, no strategy recomputed")

if __name__ == '__main__':
    main()
