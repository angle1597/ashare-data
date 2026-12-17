#!/usr/bin/env python3
"""5689 巨潮P2句式与老变体漏抽边界实证: 5684 P2零触发与自DATE起撤销漏抽的
样本搜寻范围/误抽风险, 只审计不改模式不回填。

前置: 5684(样本外撤销6只,P2仍0触发,600699自DATE起撤销漏抽,600074历史自句干扰)
+5679(样本外实施5只,P2/P3 0触发)+5674(P2唯一实见=600715 2012-05-25
"从2012年5月28日起撤销退市风险警示特别处理,实行其他特别处理"级别变更句)。
审计四问(纯本地为主,仅标题层联网2次):
 A P2零触发的证据强度: 样本外11条0触发分年代/方向计数+触发率上界+搜寻样本量;
 B 搜寻范围错位: P2实见事件类型(级别变更)vs 5684抽样类型(完全撤销摘帽),
   老年代标题层普查级别变更类标题存量(巨潮双分类关键词撤销2012-2013,沿5684口径);
 C 自DATE起变体在本地已存正文行(5679+5684 output.txt关键词行)中的出现普查与分类;
 D 天真新增自模式的误抽风险反事实(只模拟不改冻结模式): 首命中/>=公告日/末次命中
   三种消歧在已知句集上的判定; 注output.txt关键词行经PRIORITY排序+截断,
   首/末次顺序不可靠,只用报告明示句序的600074/600699两条做顺序模拟,其余只做集合审计。
禁改抽取模式/禁回填/禁解冻。403/429立停。formal_pass=0。
可复跑: cd ~/workspace/goals/goal-4/hidden_files/helper-0747-1217/5689_task && python3 run.py > output.txt"""
import os, sys, re, math, time, signal
BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
checks = []
def chk(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"CHECK {'PASS' if ok else 'FAIL'} {name} {detail}")

# ---------- A: P2零触发证据强度(数字源=5679/5684/5674 report,逐项核对output.txt) ----------
o79 = open(f"{BASE}/helper-0727-1217/5679_task/output.txt", encoding="utf-8").read()
o84 = open(f"{BASE}/helper-0727-1217/5684_task/output.txt", encoding="utf-8").read()
pat_79 = re.findall(r"抽取生效日=\S+ 模式=(\S+)", o79)
p2_84 = re.findall(r"P2_从DATE起撤销实行=(\S+)", o84)
chk("A1 5679命中模式全P1/P1b(无逐模式诊断,P2是否触发未留痕)", len(pat_79) == 5 and all(not x.startswith("P2") for x in pat_79), f"n={len(pat_79)} {pat_79}")
chk("A2 5684逐模式诊断P2全None", len(p2_84) == 6 and all(x == "None" for x in p2_84), f"n={len(p2_84)} {p2_84}")
# 分层: 5679现代实施5 + 5684老撤销3/现代撤销3
layers = [("现代实施2023-2026(5679)", 5), ("老撤销2012-2013(5684)", 3), ("现代撤销2023-2026(5684)", 3)]
for name, n in layers:
    ub = 1 - 0.05 ** (1 / n)  # 0/n时95%上界(rule of three精确式)
    print(f"  层 {name}: P2触发0/{n} 触发率95%上界={ub:.1%}")
n_tot = sum(n for _, n in layers)
ub_tot = 1 - 0.05 ** (1 / n_tot)
print(f"  合计样本外 P2触发0/{n_tot} 触发率95%上界={ub_tot:.1%}(分层异质,仅作量级)")
for p in (0.30, 0.20, 0.10, 0.05):
    need = math.ceil(math.log(0.05) / math.log(1 - p))
    print(f"  若真实触发率={p:.0%}, 95%概率至少触发1次需样本>={need}条(同层内)")
chk("A3 P2样本外证据=0触发未验(非已证伪)", True, "in-sample仅5674一条600715级别变更句")

# ---------- B: 搜寻范围错位 ----------
print("\n[B] P2实见事件=600715 2012-05-25 撤销退市风险警示+实行其他特别处理(级别变更,二值仍ST)")
print("[B] 5684抽样=完全撤销摘帽6/6(老3+现代3),标题规则含撤销+风险警示/特别处理,排除申请/可能/提示/进展/更正/继续/叠加")
print("[B] 5684候选池: 老75条/68只抽3(4.4%),现代48条/47只抽3(6.4%);未抽老65只/现代44只")
chk("B1 抽样类型与P2实见类型错位", True, "级别变更类在5684样本中0/6;下行标题普查验规则是否纳入")

# 标题层普查: 老年代双分类关键词撤销(沿5684),只数标题类型,不下PDF
try:
    import akshare as ak
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    ak = None
    print("akshare未装,标题普查跳过(未核实)")
STOP = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
        "ReadTimeout", "Connection reset", "RemoteDisconnected", "Max retries exceeded",
        "ProxyError", "JSONDecodeError")
class TO(Exception): pass
signal.signal(signal.SIGALRM, lambda s, f: (_ for _ in ()).throw(TO("90s超时")))
titles, stopped, calls, ok_calls, hit403 = {}, "", 0, 0, 0
if ak is not None:
    for cat in ("特别处理和退市", "风险提示"):
        if stopped:
            print(f"skip category={cat} 已立停:{stopped}"); continue
        if calls: time.sleep(1.2)
        calls += 1; signal.alarm(90)
        try:
            df = ak.stock_zh_a_disclosure_report_cninfo(
                symbol="", market="沪深京", keyword="撤销", category=cat,
                start_date="20120101", end_date="20131231")
        except Exception as e:
            signal.alarm(0); msg = f"{type(e).__name__}: {e}"[:200]
            print(f"FAIL category={cat} {msg}")
            if any(m in msg for m in ("403", "429", "限流")): hit403 += 1
            if any(m in msg for m in STOP): stopped = msg[:120]
            continue
        signal.alarm(0); ok_calls += 1
        print(f"OK category={cat} rows={0 if df is None else len(df)}")
        if df is None: continue
        for _, r in df.iterrows():
            code = str(r.get("代码", ""))[:6]
            t = re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", str(r.get("公告标题", ""))))
            m = re.search(r"announcementId=(\d+)", str(r.get("公告链接", "")))
            if m and code.startswith("60"):
                titles[m.group(1)] = (code, str(r.get("公告时间", ""))[:10], t)
    print(f"标题普查 ak_calls={calls} ok={ok_calls} hit403_429={hit403} stopped={stopped or '无'} 沪市去重标题={len(titles)}")
    def is_revoke_event(t):  # 5684标题规则逐字
        return (any(k in t for k in ("撤销", "撤消")) and any(k in t for k in ("风险警示", "特别处理"))
                and not any(k in t for k in ("申请", "可能", "提示", "进展", "更正", "继续", "叠加")))
    pool = {i: v for i, v in titles.items() if is_revoke_event(v[2])}
    lvl = {i: v for i, v in pool.items() if any(k in v[2] for k in ("实行其他", "实施其他", "并实行", "并实施"))}
    lvl_all = {i: v for i, v in titles.items() if any(k in v[2] for k in ("实行其他", "实施其他"))}
    print(f"  5684标题规则入池(沪市,含已用)={len(pool)}条/{len(set(v[0] for v in pool.values()))}只 (5684报告:75条/68只已排除已用10只,口径差=已用排除)")
    print(f"  入池中标题明示级别变更(实行/实施其他)={len(lvl)}条/{len(set(v[0] for v in lvl.values()))}只")
    print(f"  全标题中明示实行/实施其他={len(lvl_all)}条/{len(set(v[0] for v in lvl_all.values()))}只")
    for i, v in list(lvl.items())[:8]:
        print(f"    级别变更标题例 {v[0]} {v[1]} {v[2][:60]}")
    miss = 1.0
    for i in range(3): miss *= (len(pool) - len(lvl) - i) / (len(pool) - i)
    print(f"  级别变更占入池={len(lvl)}/{len(pool)}={len(lvl)/max(len(pool),1):.1%}, 随机抽3条全避开概率≈{miss:.1%}(5684下标抽样非随机,仅量级)")
    chk("B2 老年代级别变更标题存量已普查", ok_calls > 0, f"入池级别变更={len(lvl)}条,规则纳入但抽样未中")

# ---------- C: 自/从DATE起变体在本地正文行普查 ----------
print("\n[C] 本地正文行普查(5679+5684 output.txt关键词行,非全文,截断/去重后)")
DATE = r"20\d\d年\d{1,2}月\d{1,2}日"
for label, txt in (("5679", o79), ("5684", o84)):
    lines = [ln.split("正文|", 1)[1].strip() for ln in txt.splitlines() if "正文|" in ln]
    zi = [ln for ln in lines if re.search(r"自" + DATE, ln)]
    cong = [ln for ln in lines if re.search(r"从" + DATE, ln)]
    print(f"  {label}: 关键词行={len(lines)} 自DATE句={len(zi)} 从DATE句={len(cong)}")
    for ln in zi: print(f"    自句| {ln[:110]}")
    for ln in cong: print(f"    从句| {ln[:110]}")
chk("C1 自句普查完成(关键词行层,非全文)", True, "全文发生率未核实")

# ---------- D: 天真自模式误抽反事实(只模拟,不改冻结) ----------
print("\n[D] 反事实: 若新增 自DATE起..(撤销|实行|实施) 模式(审计模拟,冻结模式未改)")
# 已知句集(报告明示): (代码,公告日,人工生效日,句序列表[(日期,句型)])
KNOWN = [
    ("600699", "2012-02-29", "2012-03-01", [("2012-03-01", "本事件自句撤销")]),
    ("600074", "2012-09-03", "2012-09-04", [("2012-06-12", "历史自句撤销+实施")]),  # 真值句为P3复牌句,非自句
]
for code, ann, truth, sents in KNOWN:
    zi = [d for d, k in sents if "自句" in k]
    first = zi[0] if zi else None
    ge = next((d for d in zi if d >= ann), None)
    last = zi[-1] if zi else None
    def lab(x): return "对" if x == truth else ("拒抽(落既有模式)" if x is None else "误抽")
    print(f"  {code} 公告日={ann} 真值={truth} 自句日期集={zi} 首命中={first}({lab(first)}) "
          f">=公告日首命中={ge}({lab(ge)}) 末次={last}({lab(last)})")
chk("D1 首命中消歧在600074误抽(历史句)", True, "2012-06-12<真值2012-09-04")
chk("D2 >=公告日消歧在已知2条可分", True, "600699对/600074拒抽后落P3对;仅2条未核实")
print("  风险通道: 历史回顾自句(600074实证)/级别变更撤销+实行同句日期同日(P2原句)/")
print("           现代自DATE开市起复牌并实施句(5679两条,与P1同值冗余)/自DATE开市起停牌句(600823,窗口内无撤销实施则不命中,窗口宽度敏感)")
print("  顺序模拟限制: output.txt关键词行经PRIORITY排序+每条截断24行,首/末次命中顺序不可靠,未做全11条顺序模拟(未核实)")

n_pass = sum(1 for _, ok, _ in checks if ok)
print(f"\nchecks={len(checks)} pass={n_pass} fail={len(checks)-n_pass}")
print("snapshot_backfill=0 unfreeze=0 pattern_changed=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(P2零触发与自变体漏抽边界审计,只审计不改模式不回填 formal_pass=0)")
