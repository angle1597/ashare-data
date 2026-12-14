#!/usr/bin/env python3
"""2443 已证伪方向清单: parse HELPER_TODO check conclusions, tier + manual direction taxonomy.
Inputs (same dir): HELPER_TODO.md (PAT snapshot, sha verified vs API), LESSONS.md (PAT get-file).
Optional sibling inputs: ../helper2393/output.txt, ../helper2390/output.txt (key lines only).
No backtest, no new market data; counts depend on keyword definitions frozen below (1 definition, no scan).
"""
import hashlib, os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))

def read(name):
    p = os.path.join(HERE, name)
    return open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else None

todo = read('HELPER_TODO.md')
assert todo, 'HELPER_TODO.md missing next to run.py'
lines = todo.splitlines()
items = []  # (num, title_part, conclusion_part)
for ln in lines:
    m = re.match(r'^(\d+)\.\s+(.*)', ln)
    if not m:
        continue
    body = m.group(2)
    if '✅' in body:
        title, concl = body.split('✅', 1)
    else:
        title, concl = body, ''
    items.append((int(m.group(1)), title.strip(), concl.strip()))
done = [x for x in items if x[2]]

print('== 2443 falsified-direction inventory ==')
print(f"INPUT HELPER_TODO.md sha256={hashlib.sha256(todo.encode()).hexdigest()} bytes={len(todo.encode())}")
print(f"FUNNEL total_lines={len(lines)} numbered_items={len(items)} unique_numbers={len(set(i for i,_,_ in items))} max_number={max(i for i,_,_ in items)} done_with_conclusion={len(done)} not_done={len(items)-len(done)}")

# Tier definitions (conclusion text only, frozen; priority strong>closed>downgrade>nopass)
TIERS = [
    ('strong_falsified', r'证伪|全灭'),
    ('closed', r'关闭'),
    ('downgraded', r'降级'),
    ('nopass', r'未过线|不过线|不报新过线|不称过线|无一过线|无过线候选|未达标|五线未全过|五线不过|分半不过'),
]
tier_of = {}
for name, pat in TIERS:
    hits = [i for i, t, c in done if re.search(pat, c)]
    print(f"TIER_RAW {name}={len(hits)}")
    for i, t, c in done:
        if i not in tier_of and re.search(pat, c):
            tier_of[i] = name
# duplicate numbers: tier keyed by (num,title) to avoid collisions
tier_key = {}
for name, pat in TIERS:
    for i, t, c in done:
        k = (i, t)
        if k not in tier_key and re.search(pat, c):
            tier_key[k] = name
sel = [(i, t, c, tier_key[(i, t)]) for i, t, c in done if (i, t) in tier_key]
cnt = collections.Counter(x[3] for x in sel)
print(f"TIER_EXCLUSIVE strong_falsified={cnt['strong_falsified']} closed={cnt['closed']} downgraded={cnt['downgraded']} nopass={cnt['nopass']} union={len(sel)}")
assert sum(cnt.values()) == len(sel)
print(f"FORMAL_PASS0_mentions_in_done_conclusions={sum('正式过线0' in c for _,_,c in done)}")

# Manual direction taxonomy, ordered: first match on title+conclusion wins.
DIRECTIONS = [
    ('meta_governance_procedural', r'判据|模板|执行单|演练|干跑|定版表|检查单|动作表|执行卡|判定标准|裁定表|修订稿|逐行稿'),
    ('timing_calendar_weekday', r'择时|情绪指标|日历效应|周内效应|星期|月内效应|节前|节后|风格开关|宏观|大盘状态|状态切分'),
    ('data_unavailable_closed', r'互动易|新闻情绪|数据卡点清仓'),
    ('announcement_r2', r'公告窄口|R2(?![0-9–])|控股权|业绩预增|业绩预告|预增|扭亏|回购|buyback|增持|股权激励|解禁|高送转|除权|重大合同|资产重组|问询函|立案|减持公告|事件研究|41 号|41 与大盘'),
    ('cold_pool_variants', r'卖出规则|仓位扫描|换手周期|冷门.*纸面|冷门池v2最终规则'),
    ('chase_limitup_firstboard_r1', r'池内分流|观察池＋分流|R1(?![0-9–])|涨停|首板|连板|龙头|跟风|爆发周|追高|top ?30|强势|打板|接力|离场细化'),
    ('sector_industry_rotation', r'板块|行业|轮动|申万|市值分档'),
    ('lhb_north_margin_holders', r'龙虎榜|北向|融资余额|两融|股东户数|户数|人气榜|机构调研|调研突增'),
    ('w4_firstboard_lowopen_downgraded', r'W4|首板低开|低开窄带'),
    ('tail_auction_intraday', r'尾盘|竞价|开盘5分钟|分钟数据|9:35|10:00|14:50|日内|开盘价成交'),
    ('panic_leg', r'恐慌'),
    ('technical_pattern_oversold', r'均线|布林|横盘|突破|形态|RSI|超跌|粘合|放量买入|启动前'),
    ('combo_multileg', r'组合|三合一|多腿|双腿|三腿|相关性矩阵|风险平价|两线合成'),
    ('score_ml_model', r'打分|机器学习|LightGBM|模型排雷|排雷器|统一打分'),
    ('public_strategy_replication', r'公开.*策略|公开回测|复测.*公开|低波|高股息|低PE|聪明动量|小盘价值|failed-squeeze|reversal'),
    ('cold_pool_variants', r'冷门|62|1860|卖出规则|仓位扫描|换手周期|单票|财报不亏过滤|蒙特卡洛|信号衰减'),
    ('execution_cost_capacity', r'滑点|容量|参与率|冲击|成交额分层'),
    ('meta_governance_procedural', r'清单|索引|总览|阶段总结|本批|总结|周报|台账|DAILY|00_index|工作流|触发日历|未打勾|倒计时|决策包|风险清单|核查|审计|预注册|对账|数据源|gate|mask|簇状|相位|多重检验|滚动样本外|补跑|补提取|翻转频率|观察清单|平衡成本补齐|清仓分类|NEGATIVE|DEAD_ENDS|graveyard|总表|复盘|final-candidate|纸面跟踪|汇总|排程|baostock'),
    ('other', r'.*'),
]
def direction(title, concl):
    s = re.sub(r'【[^】]*】', '', title)  # title-only, bracket notes stripped
    for name, pat in DIRECTIONS:
        if re.search(pat, s):
            return name
    return 'other'

by_dir = collections.defaultdict(list)
for i, t, c, tier in sel:
    by_dir[direction(t, c)].append((i, tier))
uniq_dirs=list(dict.fromkeys(d for d,_ in DIRECTIONS))
print(f"DIRECTIONS n={len([d for d in uniq_dirs if by_dir[d]])} (incl meta/other; strategy directions excl meta/other below)")
for name in dict.fromkeys(d for d, _ in DIRECTIONS):
    lst = by_dir[name]
    if not lst:
        continue
    tc = collections.Counter(tier for _, tier in lst)
    nums = [i for i, _ in lst]
    print(f"DIR {name} total={len(lst)} strong={tc['strong_falsified']} closed={tc['closed']} downgraded={tc['downgraded']} nopass={tc['nopass']} numbers={nums}")
strat = [d for d in uniq_dirs if d not in ('meta_governance_procedural', 'other') and by_dir[d]]
print(f"STRATEGY_DIRECTIONS n={len(strat)} items={sum(len(by_dir[d]) for d in strat)} meta_items={len(by_dir['meta_governance_procedural'])} other_items={len(by_dir['other'])}")
assert sum(len(by_dir[d]) for d in dict.fromkeys(x for x, _ in DIRECTIONS)) == len(sel)

# Representative evidence items (manual pick; conclusion copied verbatim from TODO)
REPS = {
    'chase_limitup_firstboard_r1': [9, 46, 850, 2432],
    'w4_firstboard_lowopen_downgraded': [116, 1637, 2428],
    'announcement_r2': [7, 8, 103, 936, 2395],
    'timing_calendar_weekday': [48, 49, 2433, 2436],
    'sector_industry_rotation': [45, 500, 1281],
    'lhb_north_margin_holders': [15, 18, 52],
    'tail_auction_intraday': [14, 36, 53],
    'technical_pattern_oversold': [78, 79, 26],
    'score_ml_model': [19, 55, 56],
    'panic_leg': [11, 47, 2017],
    'public_strategy_replication': [20, 58],
    'combo_multileg': [57, 87, 88, 1624],
    'cold_pool_variants': [25, 27, 28, 535, 2423],
    'execution_cost_capacity': [1773],
    'data_unavailable_closed': [83, 97],
}
by_num = {}
for i, t, c in done:
    by_num.setdefault(i, []).append((t, c))
for dname, nums in REPS.items():
    for n in nums:
        for t, c in by_num.get(n, []):
            print(f"REP {dname} item={n} title={t[:60]} conclusion={c}")

# LESSONS falsified list (PAT get-file research/all/LESSONS.md)
lessons = read('LESSONS.md')
if lessons:
    sec = lessons.split('## 二、已证伪的方向（不要再花时间）', 1)
    bullets = []
    if len(sec) == 2:
        for ln in sec[1].splitlines():
            if ln.startswith('## '):
                break
            if ln.startswith('- '):
                bullets.append(ln[2:])
    print(f"LESSONS falsified_bullets={len(bullets)}")
    for b in bullets:
        print(f"LESSONS_BULLET {b}")
else:
    print('LESSONS missing=未核实')

# 2393 governance + 2390 multiple-testing key lines (sibling outputs, if present)
for label, rel, keys in [
    ('GOV2393', '../helper2393/output.txt', ['GOV count=', 'CONCLUSIONS', 'LONGEST_CONTIGUOUS']),
    ('MULT2390', '../helper2390/output.txt', ['m_extracted_hypotheses=', 'bonferroni_survive=', 'bh_survive=', 'uncorrected_p<0.05=']),
]:
    p = os.path.join(HERE, rel)
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8', errors='replace'):
            if any(k in ln for k in keys):
                print(f"{label} {ln.strip()}")
    else:
        print(f"{label} missing=未核实")

print('NOTE keyword-tier counts are wording counts in check conclusions, not independent trials; same direction retested many times (e.g. R1/R2) inflates item counts; formal passing candidates unchanged=0 per source conclusions')
print('TRIALS 1 keyword definition + 1 manual taxonomy, no parameter search, no threshold scan')
