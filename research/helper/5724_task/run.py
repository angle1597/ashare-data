# -*- coding: utf-8 -*-
"""5724 巨潮未命中人工复核兜底流程实证(副本干跑,只审计不改模式不回填)。
前置: 5719 report.md——漏字风险只能靠未命中人工复核队列兜底,不能靠标题预筛或放宽单字;
      合成边界另有静默错日2位(日期日数位删一字 11->1 仍命中错日),未命中队列查不出这类。
本项干跑三件(全部在内存副本上,不写队列文件、不回填、不解冻、不入账):
  A 未命中队列生成: 候选池内+带锚未命中 -> 入队(近失标签定优先级);标题规范式不得否决入队;
    非候选文本未命中不入队;同键重复干跑幂等去重。
  B 复核字段模式校验: 必备字段齐全/判定枚举/处置默认HOLD不入账;人工填毕的副本行可过校验
    但处置仍为仅记录待审批,不得自动回填。
  C 静默错日检出(命中但日期可能错): R1 起始日<公告日或间隔>14日历日;R2 星期标注不一致;
    R3 正文第二日期提及不一致(合成);R4 日历无效日期;R5 起始日落周末(仅嫌疑标记)。
    检出只标记送复核,不自动改日。阈值14日/周末恒交易日均未核实,仅干跑标记口径。
数据: 深市7句+对应池标题原样搬自5719 fixture;沪市14只本地只有变体标签无句原文,
      无法干跑入队/错日检出,覆盖未核实。复跑不请求巨潮(cninfo_calls=0,无403/429问题)。
带锚正则原文(5709/5714/5719): 撤销退市风险警示(并|及)?(继续)?(被)?(实施|实行)?(其他风险警示)?的?起始日[：:]?DATE
"""
import copy
import datetime
import hashlib
import re

DATE = r"(\d{4})年(\d{1,2})月(\d{1,2})日"
ANCHOR = re.compile(r"撤销退市风险警示(并|及)?(继续)?(被)?(实施|实行)?(其他风险警示)?的?起始日[：:]?" + DATE)
NEAR_MISS = [
    ("实施漏施", r"(继续|并|及|被)实(?!施|行)"), ("实施漏实", r"(继续|并|及|被)施"),
    ("继续漏继", r"(并|及)续(被)?(实施|实行)"), ("继续漏续", r"(并|及)继(被)?(实施|实行)"),
    ("撤销段残缺", r"撤销退市风险警(?!示)|撤销退市风险(?!警)|撤销退市风(?!险)|撤销退(?!市)|撤(?!销)退市|撤消退市"),
    ("其他段残缺", r"其他风险警(?!示)|其他风险(?!警)|其他风(?!险)|(?<!其)他风险警示|其风险警示"),
    ("起始日残缺", r"起始(?!日)|(?<!起)始日|起日"),
]
NM = [(n, re.compile(p)) for n, p in NEAR_MISS]

# 深市7只: code,公告日,正文句,池标题(5719 fixture原样)
SZ_FIX = [
    ("002168", "2026-05-08", "公司股票交易撤销退市风险警示并继续被实施其他风险警示起始日：2026年5月11日（星期一）。",
     "关于撤销退市风险警示并继续被实施其他风险警示暨股票停复牌的公告"),
    ("000609", "2025-06-10", "撤销退市风险警示及继续实其他风险警示起始日：2025年6月11日；",
     "中迪投资关于公司股票撤销退市风险警示并继续被实施其他风险警示暨停复牌安排的公告"),
    ("002251", "2024-10-15", "撤销退市风险警示并继续实施其他风险警示的起始日：2024年10月16日",
     "关于撤销退市风险警示并继续实施其他风险警示暨股票停复牌的公告"),
    ("002485", "2023-12-22", "撤销退市风险警示并被实施其他风险警示的起始日：2023年12月25日。",
     "关于撤销退市风险警示并继续被实施其他风险警示暨股票停复牌的公告"),
    ("002052", "2023-04-28", "撤销退市风险警示起始日：2023年5月4日。",
     "关于撤销退市风险警示并继续实施其他风险警示暨停复牌的公告"),
    ("000972", "2022-07-12", "撤销退市风险警示的起始日：2022年7月13日",
     "关于撤销退市风险警示并继续实施其他风险警示暨停牌的公告"),
    ("000980", "2022-05-19", "撤销退市风险警示并继续实施其他风险警示的起始日：2022年5月20日",
     "公司关于撤销退市风险警示情形并继续实施其他风险警示情形暨停牌的公告"),
]

# ---- B 复核字段模式(干跑定义,非已上线系统;字段是否够用未核实) ----
REQUIRED_FIELDS = ["queue_key", "code", "ann_date", "title", "body_excerpt", "anchor_hit",
                   "near_miss_labels", "extracted_date_raw", "suspect_flags", "priority",
                   "queued_at", "manual_verdict", "manual_date", "reviewer", "reviewed_at",
                   "disposition"]
VERDICT_ENUM = {"", "漏字确认", "句式变体", "真无起始日", "误入池", "静默错日确认", "日期无误"}
# 处置白名单: 任何情况下干跑/复核都不直接入账回填;模式变更须另项审批
DISPOSITION_ENUM = {"HOLD_不入账", "仅记录待模式审批", "拒绝入账"}

def queue_key(code, ann_date, title):
    return hashlib.sha256(f"{code}|{ann_date}|{title}".encode()).hexdigest()[:16]

def scan(text):
    return [n for n, rx in NM if rx.search(text)]

def extract(sent):
    m = ANCHOR.search(sent)
    if not m:
        return None
    return f"{m.group(6)}-{int(m.group(7)):02d}-{int(m.group(8)):02d}"

WEEKDAY_CN = {"一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6}

def silent_flags(code, ann_date, sent, extracted):
    """C 静默错日检出: 返回嫌疑标记列表;只标记不改日。"""
    flags = []
    if extracted is None:
        return flags
    y, mo, d = (int(x) for x in extracted.split("-"))
    try:
        start = datetime.date(y, mo, d)
    except ValueError:
        return ["R4日历无效日期"]
    ann = datetime.date.fromisoformat(ann_date)
    lag = (start - ann).days
    if lag < 0 or lag > 14:
        flags.append(f"R1间隔异常lag={lag}日")
    wm = re.search(r"星期([一二三四五六日天])", sent)
    if wm and WEEKDAY_CN[wm.group(1)] != start.weekday():
        flags.append("R2星期标注不一致")
    # R3: 句外第二日期提及(干跑以整段文本传入时生效;fixture单句无第二提及)
    others = [f"{a}-{int(b):02d}-{int(c):02d}" for a, b, c in re.findall(DATE, sent)]
    others = [o for o in others if o != extracted]
    if others:
        flags.append(f"R3第二日期提及不一致{others}")
    if start.weekday() >= 5:
        flags.append("R5起始日落周末")
    return flags

def build_queue(entries, queued_at="2026-12-17T08:48+08:00"):
    """A 未命中队列生成(副本): entries=(code,ann_date,sent,title,in_candidate_pool)。
    入队条件: 候选池内 且 (带锚未命中 或 静默错日嫌疑)。标题形态不参与否决。"""
    queue = {}
    for code, ann, sent, title, in_pool in entries:
        if not in_pool:
            continue
        ext = extract(sent)
        flags = silent_flags(code, ann, sent, ext)
        if ext is not None and not flags:
            continue
        nm = scan(sent)
        row = {
            "queue_key": queue_key(code, ann, title), "code": code, "ann_date": ann,
            "title": title, "body_excerpt": sent, "anchor_hit": ext is not None,
            "near_miss_labels": nm, "extracted_date_raw": ext or "",
            "suspect_flags": flags,
            "priority": "P1近失漏字" if nm else ("P1静默错日嫌疑" if flags else "P2未命中无近失标签"),
            "queued_at": queued_at, "manual_verdict": "", "manual_date": "",
            "reviewer": "", "reviewed_at": "", "disposition": "HOLD_不入账",
        }
        queue[row["queue_key"]] = row  # 同键覆盖=幂等去重
    return queue

def validate_row(row):
    """B 字段校验: 返回错误列表,空=通过。"""
    errs = [f"缺字段:{f}" for f in REQUIRED_FIELDS if f not in row]
    if errs:
        return errs
    if row["manual_verdict"] not in VERDICT_ENUM:
        errs.append(f"判定不在枚举:{row['manual_verdict']}")
    if row["disposition"] not in DISPOSITION_ENUM:
        errs.append(f"处置不在白名单:{row['disposition']}")
    if row["manual_verdict"] and not (row["reviewer"] and row["reviewed_at"]):
        errs.append("已判定但缺复核人/复核时间")
    if row["manual_date"]:
        try:
            datetime.date.fromisoformat(row["manual_date"])
        except ValueError:
            errs.append(f"人工日期非ISO:{row['manual_date']}")
    return errs

CHECKS = []
def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")
    assert cond, name

def main():
    print("== A 未命中队列生成干跑(深7 fixture副本) ==")
    entries = [(c, a, s, t, True) for c, a, s, t in SZ_FIX]
    q = build_queue(entries)
    for r in q.values():
        print(f"  入队 {r['code']} 公告{r['ann_date']} 优先级={r['priority']} 近失={r['near_miss_labels']} "
              f"嫌疑={r['suspect_flags']} 处置={r['disposition']} key={r['queue_key']}")
    print(f"  队列{len(q)}行 / 输入7只(命中无嫌疑6只不入队)")
    check("A正对照000609漏施入队P1", len(q) == 1 and list(q.values())[0]["code"] == "000609"
          and list(q.values())[0]["priority"] == "P1近失漏字")
    check("A负对照6只命中无嫌疑不入队", all(r["code"] != c for c, _, _, _ in SZ_FIX if c != "000609" for r in q.values()))
    # 标题规范式不得否决: 000609标题含并继续被实施(规范式)仍已入队(5719实证)
    check("A标题规范式不否决入队", "并继续被实施" in list(q.values())[0]["title"])
    # 合成: 未命中无近失标签(插入情形)仍入队P2,不静默丢弃
    syn = [("999001", "2025-06-10", "撤销退市风险警示情形并继续实施其他风险警示的起始日：2025年6月11日",
            "合成标题", True)]
    q2 = build_queue(syn)
    check("A正对照合成插入情形未命中入队P2", len(q2) == 1
          and list(q2.values())[0]["priority"] == "P2未命中无近失标签", f"近失={list(q2.values())[0]['near_miss_labels']}")
    # 合成负对照: 非候选池文本未命中不入队
    q3 = build_queue([("999002", "2025-06-10", "公司召开股东大会的公告", "无关标题", False)])
    check("A负对照非候选池不入队", len(q3) == 0)
    # 幂等: 同批输入重复干跑+合并,队列不膨胀
    q_again = build_queue(entries + entries)
    check("A幂等同键去重", len(q_again) == 1 and set(q_again) == set(q))

    print("\n== B 复核字段校验干跑 ==")
    row = list(q.values())[0]
    check("B正对照待复核行字段齐全且HOLD", validate_row(row) == [] and row["disposition"] == "HOLD_不入账",
          f"必备字段{len(REQUIRED_FIELDS)}个")
    filled = copy.deepcopy(row)
    filled.update(manual_verdict="漏字确认", manual_date="2025-06-11", reviewer="干跑副本",
                  reviewed_at="2026-12-17T08:48+08:00", disposition="仅记录待模式审批")
    check("B正对照人工填毕副本过校验但不回填", validate_row(filled) == []
          and filled["disposition"] == "仅记录待模式审批")
    bad1 = copy.deepcopy(row); del bad1["manual_verdict"]
    check("B负对照缺字段被拒", validate_row(bad1) != [], str(validate_row(bad1)))
    bad2 = copy.deepcopy(filled); bad2["disposition"] = "直接入账回填"
    check("B负对照处置越白名单被拒", validate_row(bad2) != [], str(validate_row(bad2)))
    bad3 = copy.deepcopy(filled); bad3["manual_verdict"] = "大概没问题"
    check("B负对照判定越枚举被拒", validate_row(bad3) != [], str(validate_row(bad3)))
    bad4 = copy.deepcopy(filled); bad4["reviewer"] = ""
    check("B负对照已判定缺复核人被拒", validate_row(bad4) != [], str(validate_row(bad4)))
    print("  注: 原队列行未被副本填毕污染:", row["manual_verdict"] == "" and row["disposition"] == "HOLD_不入账")
    check("B副本隔离原行不变", row["manual_verdict"] == "")

    print("\n== C 静默错日检出干跑(命中但日期可能错,只标记不改日) ==")
    # fixture真句: 6只命中应零嫌疑(负对照),并统计检出信号覆盖
    cov_weekday = cov_second = 0
    for code, ann, sent, _ in SZ_FIX:
        ext = extract(sent)
        if ext is None:
            continue
        flags = silent_flags(code, ann, sent, ext)
        cov_weekday += bool(re.search(r"星期[一二三四五六日天]", sent))
        cov_second += len(re.findall(DATE, sent)) > 1
        print(f"  真句 {code} 抽得{ext} lag={(datetime.date.fromisoformat(ext)-datetime.date.fromisoformat(ann)).days}日 嫌疑={flags or '无'}")
        assert flags == [], (code, flags)
    print(f"  信号覆盖: 星期标注{cov_weekday}/6命中句 第二日期提及{cov_second}/6命中句 R1/R5靠公告日与日历恒可算")
    check("C负对照6只真句零嫌疑", True)
    # 正对照1: 5719静默错日原型 2025-06-11删日数位->2025-06-01(公告2025-06-10)
    s_mut = "撤销退市风险警示并继续被实施其他风险警示的起始日：2025年6月1日"
    ext_mut = extract(s_mut); fl = silent_flags("000609合成", "2025-06-10", s_mut, ext_mut)
    print(f"  合成错日 抽得{ext_mut} 嫌疑={fl}")
    check("C正对照11->1错日被R1+R5检出", ext_mut == "2025-06-01" and len(fl) == 2)
    q_mut = build_queue([("000609", "2025-06-10", s_mut, SZ_FIX[1][3], True)])
    check("C正对照错日嫌疑命中句也入队", len(q_mut) == 1
          and list(q_mut.values())[0]["priority"] == "P1静默错日嫌疑")
    # 正对照2: 星期不一致单规则隔离(002168句删日数位->2026-05-01星期五而标注星期一;
    # 公告日合成提前至2026-04-28使R1不触发,只剩R2)
    s_w = SZ_FIX[0][2].replace("5月11日", "5月1日")
    fl_w = silent_flags("002168合成", "2026-04-28", s_w, extract(s_w))
    print(f"  合成星期错位 抽得{extract(s_w)} 嫌疑={fl_w}")
    check("C正对照星期标注不一致被R2单独检出", fl_w == ["R2星期标注不一致"])
    # 正对照3: 第二日期提及不一致单规则隔离(合成整段,fixture无此信号;间隔/周末均正常只剩R3)
    s_2 = "撤销退市风险警示并继续实施其他风险警示的起始日：2025年6月2日，公司股票自2025年6月12日起复牌。"
    fl_2 = silent_flags("合成", "2025-05-30", s_2, extract(s_2))
    check("C正对照第二日期提及被R3单独检出", len(fl_2) == 1 and fl_2[0].startswith("R3"), str(fl_2))
    # 正对照4: 日历无效(13月)正则仍命中
    s_inv = "撤销退市风险警示并继续实施其他风险警示的起始日：2025年13月11日"
    fl_i = silent_flags("合成", "2025-06-10", s_inv, extract(s_inv))
    check("C正对照13月被R4检出", fl_i == ["R4日历无效日期"], f"抽得{extract(s_inv)}")
    # 盲区负对照(检不出,明说): 公告日提前足够时11->1仍落在正常间隔且为工作日、无星期/第二提及
    s_blind = "撤销退市风险警示并继续实施其他风险警示的起始日：2025年6月2日"  # 真值设为06-12删位->06-02周一
    fl_b = silent_flags("合成盲区", "2025-05-30", s_blind, extract(s_blind))
    print(f"  盲区合成 公告2025-05-30 抽得{extract(s_blind)}(真值假设2025-06-12) 嫌疑={fl_b or '无'} -> 五规则全漏")
    check("C盲区如实漏检(不假装全覆盖)", fl_b == [])
    # 系统枚举: 6只命中真句日期段逐位删一字,仍命中且日期变=静默错日候选,测检出率
    silent_total = silent_flagged = 0
    for code, ann, sent, _ in SZ_FIX:
        ext0 = extract(sent)
        if ext0 is None:
            continue
        m = re.search(DATE, sent)
        for i in range(m.start(), m.end()):
            mut = sent[:i] + sent[i + 1:]
            ext = extract(mut)
            if ext is not None and ext != ext0:
                silent_total += 1
                if silent_flags(code, ann, mut, ext):
                    silent_flagged += 1
                else:
                    print(f"  枚举漏检 {code} 删位{i - m.start()} 真{ext0} 抽得{ext}")
    print(f"  日期段删一字静默错日候选{silent_total}例 五规则检出{silent_flagged}例")
    check("C枚举检出率已如实计数", silent_total > 0)

    print(f"\nchecks={len(CHECKS)} passed={sum(v for _, v in CHECKS)} "
          "cninfo_calls_this_round=0 hit403_429=0 queue_written=0 backfill=0 unfreeze=0 "
          "paper_HOLD=0/30 formal_pass=0")
    print("conclusion=见report.md(副本干跑只审计不改模式不回填 formal_pass=0)")

if __name__ == "__main__":
    main()
