#!/usr/bin/env python3
"""2097 多重检验校正: TODO工单计数漏斗 + 2089随机分位换算单次p + Bonferroni两口径。
只读 HELPER_TODO.md 与 ~/workspace/2089_task/output.txt, 不改规则、不扫参。"""
import re, math, hashlib, collections, pathlib

TODO = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0117-1214/HELPER_TODO.md"
O2089 = pathlib.Path.home()/"workspace/2089_task/output.txt"
O2086 = pathlib.Path.home()/"workspace/2086_task/output.txt"

def sha(p):
    b = p.read_bytes(); return hashlib.sha256(b).hexdigest(), len(b)

lines = TODO.read_text(encoding="utf-8").splitlines()
num = [(int(m.group(1)), l) for l in lines if (m := re.match(r'^(\d+)\.\s', l))]
done = [(n, l) for n, l in num if '✅' in l]
undone = [(n, l) for n, l in num if '✅' not in l]
cnt = collections.Counter(n for n, _ in num)
dups = sorted(k for k, v in cnt.items() if v > 1)
missing = [i for i in range(1, max(cnt)+1) if i not in cnt]
pk = [l for l in lines if re.match(r'^[PK]\d+\s', l)]
pk_done = [l for l in pk if '✅' in l and not re.match(r'^P[123]\s(不许|每份|交付)', l)]

def title(l): return l.split('✅')[0]
DESC = ['只描述','只做对照','只登记','只干跑','只预注册','只诊断','只读','不立规则','不立过滤','禁立']
ADMIN = ['审计','核查','核对','校验','清单','汇总','登记','落地','复查','就绪','台账','SUMMARY','DAILY',
         '索引','模板','预注册','干跑','监控','探针','裁定','补齐','映射','记录器','工作流','采集','回填','爬虫']
desc = [x for x in done if any(k in title(x[1]) for k in DESC)]
rest1 = [x for x in done if x not in desc]
admin = [x for x in rest1 if any(k in title(x[1]) for k in ADMIN)]
resid = [x for x in rest1 if x not in admin]

# 407项记录的主族p值数(下限锚): 从TODO该行解析
line407 = next(l for n, l in num if n == 407)
m_low = int(re.search(r'主族(\d+)个p', line407).group(1))
m_resid = len(resid)
m_up = len(done)                 # 每张已✅工单算1次试次(上限口径, TODO内)
m_up_pk = len(done) + len(pk_done)
M_SCEN = [10, 50, 100, m_low, m_resid, 1000, m_up, m_up_pk, 15000]  # 15000=LESSONS记录的前帮手参数集量级,本轮未复算

# 解析2089 output: RAND2089 cost=0.005 各腿
txt = O2089.read_text(encoding="utf-8")
legs = {}
for m in re.finditer(r'RAND2089 cost=0\.005 leg=(\w+) n=(\d+) rand_med=([\d.]+).*?rand_max=([\d.]+).*?main_med=([\d.]+) main_med_pctile=([\d.]+) rand_ge_main_med=([\d.]+)', txt):
    leg, n, rmed, rmax, main, pct, ge = m.groups()
    legs[leg] = dict(n=int(n), rand_med=float(rmed), rand_max=float(rmax),
                     main_med=float(main), pctile=float(pct), exceed=int(round(float(ge)*int(n))))
assert set(legs) == {'62', 'W4', 'PANIC', 'COMBO'}, legs

def p_plus1(exceed, n): return (exceed + 1) / (n + 1)          # 置换p的+1校正(观测计入)
def p_upper95(exceed, n):                                       # exceed=0时rule-of-three精确式
    return 1 - 0.05 ** (1.0 / n) if exceed == 0 else float('nan')
def bonf(p, m): return min(1.0, m * p)
def fwer(p, m): return 1 - (1 - p) ** m                          # 白噪声独立族: min-p<=p的概率

print(f"TODO numbered_lines={len(num)} distinct_numbers={len(cnt)} max_number={max(cnt)} min_number={min(cnt)}")
print(f"TODO done_lines={len(done)} done_distinct={len(set(n for n,_ in done))} undone_lines={len(undone)} undone_numbers={[n for n,_ in undone]}")
print(f"TODO dup_numbers={dups} missing_numbers={missing} pk_lines={len(pk)} pk_done_tasks={len(pk_done)}")
print(f"FUNNEL done={len(done)} desc_only={len(desc)} admin_audit_data={len(admin)} residual={len(resid)} sum={len(desc)+len(admin)+len(resid)}")
print(f"FUNNEL desc_share={len(desc)/len(done):.4f} admin_share={len(admin)/len(done):.4f} residual_share={len(resid)/len(done):.4f}")
print(f"TRIALS m_low_407family={m_low} m_residual_funnel={m_resid} m_upper_done={m_up} m_upper_done_plus_pk={m_up_pk} m_scenario_prehelper_15000=15000(unverified_this_run)")
for leg in ['62', 'W4', 'PANIC', 'COMBO']:
    d = legs[leg]; p = p_plus1(d['exceed'], d['n'])
    print(f"LEG {leg} main_med05={d['main_med']:.4f} rand_med05={d['rand_med']:.4f} rand_max05={d['rand_max']:.4f} "
          f"pctile={d['pctile']:.2f} exceed={d['exceed']}/{d['n']} p_plus1={p:.6f} p_upper95={p_upper95(d['exceed'], d['n']):.6f}")
for leg in ['W4', 'COMBO', '62', 'PANIC']:
    d = legs[leg]; p = p_plus1(d['exceed'], d['n'])
    cells = " ".join(f"m{m}={bonf(p,m):.4f}" for m in M_SCEN)
    print(f"BONF {leg} p={p:.6f} {cells}")
    cells2 = " ".join(f"m{m}={fwer(p,m):.4f}" for m in M_SCEN)
    print(f"FWER_WHITENOISE {leg} {cells2}")
p_w4 = p_plus1(legs['W4']['exceed'], legs['W4']['n'])
print(f"THRESH alpha=0.05 max_m_for_bonf_lt_alpha={math.floor(0.05/p_w4 - 1e-12)} (0.05/p={0.05/p_w4:.2f})")
for m in [m_low, m_resid, m_up, 15000]:
    need = math.ceil(m / 0.05 - 1)  # 0超越时 (1/(n+1))*m<0.05 => n>m/0.05-1
    while bonf(1/(need+1), m) >= 0.05: need += 1
    print(f"REPS_NEEDED m={m} zero_exceed_reps_at_least={need} check_bonf={bonf(1/(need+1), m):.6f}")
# BH: 族内最小p的BH校正 = m*p_(1)/1, 与Bonferroni相同; BY再乘调和数
for m in [m_low, m_up]:
    harm = sum(1.0/i for i in range(1, m+1))
    print(f"BH_BY m={m} bh_adj_minp={bonf(p_w4,m):.4f} harmonic={harm:.4f} by_adj_minp={bonf(p_w4*harm,m):.4f}")
for name, p in [('HELPER_TODO.md', TODO), ('2089_output.txt', O2089), ('2086_output.txt', O2086)]:
    h, b = sha(p); print(f"MANIFEST2097 {name} sha256={h} bytes={b}")

checks = {
    'funnel_sum_eq_done': len(desc)+len(admin)+len(resid) == len(done),
    'done_plus_undone_eq_numbered': len(done)+len(undone) == len(num),
    'anchor_w4_3.7996': abs(legs['W4']['main_med']-3.7996) < 1e-9,
    'anchor_combo_3.0055': abs(legs['COMBO']['main_med']-3.0055) < 1e-9,
    'exceed_w4_combo_zero': legs['W4']['exceed'] == 0 and legs['COMBO']['exceed'] == 0,
    'bonf_monotone_in_m': all(bonf(p_w4, a) <= bonf(p_w4, b) for a, b in zip(M_SCEN, M_SCEN[1:])),
    'bonf_low_gt_alpha': bonf(p_w4, m_low) > 0.05,
    'bonf_upper_eq_1': bonf(p_w4, m_up) == 1.0,
    'm_low_lt_residual_lt_upper': m_low < m_resid < m_up,
}
for k, v in checks.items(): print(f"CHECK {k} {'PASS' if v else 'FAIL'}")
print(f"CHECKS all_pass={all(checks.values())} n={len(checks)} trials_param=0")
