#!/usr/bin/env python3
"""5734 S-digit 路由人工复核量实证: 队列量测算(外推标假设)+复核字段+裸盲区处置副本干跑.
只审计不改模式不回填; 不请求巨潮(0次,无403/429); fixture 数字来自 5729/5724 report.
"""
import hashlib, math
from copy import deepcopy

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}")

# ---- 真实输入 (5729/5724 report 原样) ----
TRUE_N, TRUE_MISROUTE = 6, 1          # 真句6, S-digit误路由1 (002052 真值5月4日)
TRUE_LAGS = [1, 1, 1, 3, 3, 6]
ESCAPE = {0: 0, 7: 0, 14: 2, 21: 4, 30: 2}   # 14例删位候选五规则逃逸(合成提前)
ESCAPE_DEN = 14
WEEKDAY_COVER, SECOND_COVER = (1, 6), (0, 6)
TITLES_N = 78                          # 标题含数字/日期/星期 0/78

print("== A 队列量测算 ==")
print(f"实测(fixture): 真句 {TRUE_N} 只, S-digit 路由(单数字日) {TRUE_MISROUTE} 只, "
      f"误路由率 {TRUE_MISROUTE}/{TRUE_N}={TRUE_MISROUTE/TRUE_N:.4f}; 双数字日不路由 {TRUE_N-TRUE_MISROUTE} 只")
print(f"实测(合成逃逸): 提前21日逃逸 {ESCAPE[21]}/{ESCAPE_DEN}, S-digit 覆盖 {ESCAPE[21]}/{ESCAPE[21]} (逃逸例全单数字日,5729)")
print(f"信号覆盖: 星期 {WEEKDAY_COVER[0]}/{WEEKDAY_COVER[1]}, 第二提及 {SECOND_COVER[0]}/{SECOND_COVER[1]}, 标题信号 0/{TITLES_N}")

# 1/6 的不确定性: Wilson + Clopper-Pearson(精确,二项CDF二分)
def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    h = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return max(0.0, c-h), min(1.0, c+h)
def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p**i * (1-p)**(n-i) for i in range(k+1))
def clopper_pearson(k, n, alpha=0.05):
    lo, hi = 0.0, 1.0
    if k > 0:
        a, b = 0.0, 1.0
        for _ in range(80):
            m = (a+b)/2
            if 1 - binom_cdf(k-1, n, m) < alpha/2: a = m
            else: b = m
        lo = (a+b)/2
    if k < n:
        a, b = 0.0, 1.0
        for _ in range(80):
            m = (a+b)/2
            if binom_cdf(k, n, m) > alpha/2: a = m
            else: b = m
        hi = (a+b)/2
    return lo, hi
wlo, whi = wilson(TRUE_MISROUTE, TRUE_N)
clo, chi = clopper_pearson(TRUE_MISROUTE, TRUE_N)
print(f"误路由率95%CI: Wilson [{wlo:.4f},{whi:.4f}]  Clopper-Pearson [{clo:.4f},{chi:.4f}]  (n=6,区间极宽,点估计不可当真实率)")

print("\n队列量外推 [假设/未核实: 真实命中量/年、真实单数字日占比均未核实,下表仅为情景测算]")
print("情景1 点估计率1/6 与 CI上下限, 每N条命中入队量:")
for N in (30, 60, 100, 300, 1000):
    print(f"  N={N:>4}: 点估计 {N*TRUE_MISROUTE/TRUE_N:7.1f}  WilsonCI [{N*wlo:6.1f},{N*whi:6.1f}]  CP-CI [{N*clo:6.1f},{N*chi:6.1f}]")
print("情景2 日历均匀假设 [假设: 起始日在月内均匀分布,单数字日=9/30=0.3000,未核实起始日分布]:")
for N in (100, 1000):
    print(f"  N={N:>4}: 入队 {N*0.30:.1f} (vs 点估计 {N/6:.1f}, 比值 {0.30/(1/6):.2f}x)")
print("情景3 复核工时 [假设: 单条 2/5/10 分钟,未核实真实耗时], 每100条命中:")
for rate_name, rate in (("点估计1/6", 1/6), ("日历均匀0.30", 0.30)):
    q = 100 * rate
    print(f"  {rate_name}: 入队 {q:.1f} 条, 工时 " + "/".join(f"{q*m/60:.2f}h@{m}min" for m in (2, 5, 10)))

print("\n队列精度敏感性 [假设/未核实: 静默删位错日真实发生率未知,下为假设发生率p下的每1000命中]")
print("  假设: 删位错日必单数字日必入队(TP=p*1000); 真句单数字率取点估计1/6(FP=(1-p)*1000/6)")
for p in (0.001, 0.01, 0.05):
    tp, fp = p*1000, (1-p)*1000/6
    print(f"  p={p:.3f}: TP={tp:.1f} FP={fp:.1f} 队列={tp+fp:.1f} 精度={tp/(tp+fp):.4f} 每抓1例需复核={(tp+fp)/tp:.1f}条")
print("抽查率与裸盲区抓获 [假设: 队列内随机抽查,未核实]: 抽查率100%/50%/25% -> 裸盲区被抽中概率同为100%/50%/25%; 全量复核才不漏裸盲区(在队列内)")

print("\n== B 复核字段 (S-digit 队列行, 干跑定义非已上线) ==")
FIELDS = ["queue_key","code","ann_date","title","body_excerpt","anchor_hit","route_reason",
          "extracted_date_raw","extracted_day","day_digit_count","lag_days",
          "weekday_flag","second_mention_flag","r6_flag","suspect_flags",
          "priority","queued_at","manual_verdict","manual_date","reviewer",
          "reviewed_at","disposition"]
VERDICTS = {"", "静默错日确认", "日期无误", "真无起始日", "误入池"}
DISPOSITIONS = {"HOLD_不入账", "仅记录待模式审批", "拒绝入账"}
print(f"必备字段 {len(FIELDS)} 个: {', '.join(FIELDS)}")
print(f"判定枚举: {sorted(v for v in VERDICTS if v)} (空=待复核); 处置白名单: {sorted(DISPOSITIONS)} (无直接入账回填)")
print("相对5724的16字段: 保留anchor_hit, 不带near_miss_labels(命中句入队近失不适用), 新增: route_reason/day_digit_count/extracted_day/lag_days/weekday_flag/second_mention_flag/r6_flag")
print("  (记录'为何入队+三类补检信号为何缺席', 否则复核人无法区分误路由与裸盲区)")

def make_row(code, ann, extracted, title="fixture", flags=()):
    y, m, d = map(int, extracted.split("-"))
    ay, am, ad = map(int, ann.split("-"))
    import datetime
    lag = (datetime.date(y, m, d) - datetime.date(ay, am, ad)).days
    return {
        "queue_key": hashlib.sha256(f"{code}|{ann}|{title}".encode()).hexdigest()[:16],
        "code": code, "ann_date": ann, "title": title,
        "body_excerpt": f"fixture句 抽得{extracted}", "anchor_hit": True, "route_reason": "S_DIGIT",
        "extracted_date_raw": extracted, "extracted_day": d,
        "day_digit_count": len(str(d)), "lag_days": lag,
        "weekday_flag": "无标注", "second_mention_flag": "无", "r6_flag": "交易日/弃权",
        "suspect_flags": list(flags), "priority": "P2_S_digit抽查",
        "queued_at": "2026-12-17T09:00:00+08:00", "manual_verdict": "",
        "manual_date": "", "reviewer": "", "reviewed_at": "",
        "disposition": "HOLD_不入账",
    }

def validate(row):
    errs = []
    for f in FIELDS:
        if f not in row: errs.append(f"缺字段:{f}")
    if errs: return errs
    if row["route_reason"] == "S_DIGIT" and row["day_digit_count"] != 1:
        errs.append("S_DIGIT路由但非单数字日")
    if row["manual_verdict"] not in VERDICTS: errs.append("判定越枚举")
    if row["disposition"] not in DISPOSITIONS: errs.append("处置越白名单")
    if row["manual_verdict"]:
        if not row["reviewer"] or not row["reviewed_at"]: errs.append("已判定缺复核人/时间")
        if row["manual_verdict"] == "静默错日确认" and not row["manual_date"]:
            errs.append("错日确认缺manual_date")
        if row["manual_verdict"] == "日期无误" and row["manual_date"] not in ("", row["extracted_date_raw"]):
            errs.append("日期无误但manual_date不一致")
    return errs

print("\n== C 裸盲区处置副本干跑 + 负对照 ==")
# 裸盲区 (5729): 公告2025-05-30, 真值假设06-13删十位抽得06-03 周二交易日 lag=4 无星期无第二提及
bare = make_row("BARE00", "2025-05-30", "2025-06-03", title="裸盲区fixture(真值假设2025-06-13)")
print(f"裸盲区行: extracted={bare['extracted_date_raw']} day={bare['extracted_day']} digits={bare['day_digit_count']} lag={bare['lag_days']} route={bare['route_reason']} disposition={bare['disposition']}")
chk("裸盲区单数字日入S队列", bare["day_digit_count"] == 1 and bare["route_reason"] == "S_DIGIT")
chk("裸盲区lag=4(5729原样)", bare["lag_days"] == 4)
chk("裸盲区待复核行校验过", validate(bare) == [])
chk("裸盲区默认HOLD不入账", bare["disposition"] == "HOLD_不入账")

filled = deepcopy(bare)
filled.update(manual_verdict="静默错日确认", manual_date="2025-06-13",
              reviewer="fixture复核人", reviewed_at="2026-12-17T09:05:00+08:00",
              disposition="仅记录待模式审批")
chk("人工填毕副本校验过且只到仅记录待模式审批", validate(filled) == [] and filled["disposition"] == "仅记录待模式审批")
chk("原队列行未被副本污染(不回填)", bare["manual_verdict"] == "" and bare["manual_date"] == "" and bare["disposition"] == "HOLD_不入账")

# 真句误路由负对照: 002052 真值5月4日单数字日入队, 复核判日期无误
mis = make_row("002052", "2025-04-30", "2025-05-04", title="真句误路由fixture(公告日为干跑占位,未核实)")
mis_filled = deepcopy(mis)
mis_filled.update(manual_verdict="日期无误", manual_date="2025-05-04",
                  reviewer="fixture复核人", reviewed_at="2026-12-17T09:06:00+08:00",
                  disposition="仅记录待模式审批")
chk("误路由真句入队但可判日期无误关闭", validate(mis_filled) == [])
print(f"  误路由行 lag={mis['lag_days']} (公告日占位,仅演示字段;真实公告日未核实,不用于lag判读)")

# 数字替换型盲区: 抽得06-10双数字日, 不路由(已知漏)
repl_day = 10
chk("替换型盲区06-10双数字日不入S队列(已知漏,不假装覆盖)", len(str(repl_day)) == 2)
bad_route = make_row("REPL00", "2025-05-30", "2025-06-10", title="替换型盲区")
chk("双数字日硬塞S_DIGIT路由被校验拒", any("非单数字日" in e for e in validate(bad_route)))

# 双数字真句不入队; 幂等
chk("双数字真句不路由(6真句中5只)", TRUE_N - TRUE_MISROUTE == 5)
queue = {}
for r in (bare, deepcopy(bare), mis):
    queue[r["queue_key"]] = r
chk("同键幂等: 裸盲区重复入队合并后队列2行", len(queue) == 2)

# 校验负对照
neg_cases = []
r = deepcopy(bare); del r["route_reason"]; neg_cases.append(("缺route_reason字段", r))
r = deepcopy(filled); r["disposition"] = "直接入账回填"; neg_cases.append(("处置越白名单:直接入账回填", r))
r = deepcopy(filled); r["manual_verdict"] = "大概没问题"; neg_cases.append(("判定越枚举", r))
r = deepcopy(filled); r["reviewer"] = ""; neg_cases.append(("已判定缺复核人", r))
r = deepcopy(filled); r["manual_date"] = ""; neg_cases.append(("错日确认缺manual_date", r))
r = deepcopy(mis_filled); r["manual_date"] = "2025-05-14"; neg_cases.append(("日期无误但manual_date不一致", r))
for name, r in neg_cases:
    errs = validate(r)
    chk(f"负对照被拒: {name}", len(errs) > 0)
    print(f"    -> {errs}")

print("\n== D 漏斗 ==")
print(f"真句 {TRUE_N} -> S队列 {TRUE_MISROUTE} (误路由) / 不入队 {TRUE_N-TRUE_MISROUTE}")
print(f"提前21日逃逸 {ESCAPE[21]} -> S队列 {ESCAPE[21]} / 不入队 0")
print("裸盲区 1 -> S队列 1 (唯一通道); 替换型盲区 1 -> S队列 0 (全漏)")
print("纸面 62/548/632 各 0/30 HOLD 维持; 入账 0 笔; 巨潮请求 0 次 (无403/429)")
print("formal_pass=0")

passed = sum(1 for _, ok in checks if ok)
print(f"\nchecks={passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
raise SystemExit(0 if passed == len(checks) else 1)
