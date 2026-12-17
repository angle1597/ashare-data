# -*- coding: utf-8 -*-
"""5729 巨潮静默错日盲区补检路径实证(副本干跑,只审计不改模式不回填)。
前置: 5724——五规则(R1间隔/R2星期/R3第二提及/R4日历无效/R5周末)对真句零误报、
      日期段删一字静默候选14/14检出,但合成盲区(公告提前、错日落工作日且间隔正常、
      无星期/第二提及)五规则全漏;星期标注覆盖1/6、第二提及0/6(单句fixture)。
本项四件(内存副本,不写队列、不回填、不解冻、不入账,巨潮请求0次无403/429):
  A 覆盖扩样: 深7句(6命中)信号覆盖 + 5719深33/沪45共78条池标题信号覆盖(标题层扩样)。
  B 盲区量化: 公告日合成提前0/7/14/21/30日,14例删位静默候选的五规则逃逸数。
  C 补检规则干跑: R3'语义第二提及(扩形式+语义锚,治朴素R3误报)/R2'星期扩形式+邻近窗
     (治远处星期误报)/R6交易日历已知集(本地日线行数实证,未知日弃权)/
     S-digit单数字日优先抽查路由(只路由不检出)/R1阈值收紧死路量化。
  D 盲区终局: 裸盲区(交易日落点)与数字替换型盲区在全部补检下仍漏,明说不假装清零。
交易日历已知集来源: 本地 ~/workspace/data-3y 主板日线2026-12-17逐日行数核查
  (2025-06-02/2024-10-01为0行=非交易日,邻日约3160行;其余列示日为交易日)。
  未逐日核查的日期R6弃权不标记;完整交易日历覆盖未核实。
带锚正则原文(5709/5714/5719/5724): 撤销退市风险警示(并|及)?(继续)?(被)?(实施|实行)?(其他风险警示)?的?起始日[：:]?DATE
"""
import datetime
import re

DATE = r"(\d{4})年(\d{1,2})月(\d{1,2})日"
ANCHOR = re.compile(r"撤销退市风险警示(并|及)?(继续)?(被)?(实施|实行)?(其他风险警示)?的?起始日[：:]?" + DATE)
WD = {"一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6}

# 深市7只: code,公告日,正文句(5719/5724 fixture原样)
SZ_FIX = [
    ("002168", "2026-05-08", "公司股票交易撤销退市风险警示并继续被实施其他风险警示起始日：2026年5月11日（星期一）。"),
    ("000609", "2025-06-10", "撤销退市风险警示及继续实其他风险警示起始日：2025年6月11日；"),
    ("002251", "2024-10-15", "撤销退市风险警示并继续实施其他风险警示的起始日：2024年10月16日"),
    ("002485", "2023-12-22", "撤销退市风险警示并被实施其他风险警示的起始日：2023年12月25日。"),
    ("002052", "2023-04-28", "撤销退市风险警示起始日：2023年5月4日。"),
    ("000972", "2022-07-12", "撤销退市风险警示的起始日：2022年7月13日"),
    ("000980", "2022-05-19", "撤销退市风险警示并继续实施其他风险警示的起始日：2022年5月20日"),
]
# 5719深池33+沪池45标题原样(覆盖扩样用)
TITLES = ['关于撤销退市风险警示并继续被实施其他风险警示暨股票停复牌的公告', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的进展公告', '关于撤销退市风险警示并继续被实施其他风险警示暨股票停复牌的公告', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '关于撤销退市风险警示并继续实施其他风险警示暨股票停复牌的公告', '张家界旅游集团股份有限公司关于撤销退市风险警示并继续实施其他风险警示暨股票停复牌的公告', '关于撤销退市风险警示并继续实施其他风险警示暨临时停牌的公告', '关于撤销退市风险警示及部分其他风险警示并继续被实施其他风险警示暨股票停复牌的公告', '关于撤销退市风险警示及部分其他风险警示并继续被实施其他风险警示暨股票停复牌、变更公司简称的公告', '中迪投资关于公司股票撤销退市风险警示并继续被实施其他风险警示暨停复牌安排的公告', '关于撤销公司股票因重整而被实施退市风险警示并继续被实施退市风险警示及其他风险警示的公告', '关于公司股票交易撤销退市风险警示并继续被实施其他风险警示暨临时停牌的公告', '关于公司股票撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '奥园美谷科技股份有限公司关于公司股票交易撤销退市风险警示、其他风险警示并继续实施其他风险警示暨停牌一天的公告', '关于申请撤销退市风险警示并继续实施其他风险警示暨停复牌的公告', '关于公司股票交易撤销退市风险警示并继续实施其他风险警示暨停牌一天的公告', '关于申请撤销公司股票退市风险警示、其他风险警示并继续实施其他风险警示的公告', '关于公司股票交易撤销退市风险警示并被实施其他风险警示暨停复牌的公告', '关于公司股票撤销退市风险警示并继续实施其他风险警示暨停复牌的公告', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '关于撤销退市风险警示并继续实施其他风险警示暨停牌公告', '关于撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '关于撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '关于公司股票撤销退市风险警示并继续实施其他风险警示暨临时停牌的公告', '关于撤销其他风险警示并继续被实施退市风险警示的公告', '关于公司股票交易撤销退市风险警示和部分其他风险警示情形并继续被实施其他风险警示暨临时停牌的公告', '公司关于撤销退市风险警示情形并继续实施其他风险警示情形暨停牌的公告', '关于申请撤销其他风险警示并继续被实施退市风险警示的公告', '关于申请撤销退市风险警示及因大股东占用资金引起的其他风险警示并继续实施其他风险警示的公告', '沈阳机床股份有限公司关于撤销其他风险警示并实施退市风险警示的公告', '关于申请撤销退市风险警示并继续实施其他风险警示的公告', '关于撤销其他风险警示并继续被实施退市风险警示及其他风险警示的公告', '关于申请撤销其他风险警示并继续被实施退市风险警示及其他风险警示的公告', '江西沐邦高科股份有限公司关于撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '江西沐邦高科股份有限公司关于申请撤销公司股票退市风险警示并继续实施其他风险警示的进展公告', '*ST星农关于撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '正平股份关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '江西沐邦高科股份有限公司关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '*ST椰岛关于申请撤销退市风险警示并继续实施其他风险警示的公告', '*ST星农关于申请撤销退市风险警示并继续被实施其他风险警示及叠加实施其他风险警示的公告', '*ST宁科关于撤销退市风险警示并继续实施其他风险警示暨临时停牌的公告', '*ST宁科关于撤销退市风险警示并继续实施其他风险警示暨临时停牌的公告', '关于撤销退市风险警示并继续实施其他风险警示暨临时停牌的公告', '汉马科技集团股份有限公司关于撤销因重整而被实施的退市风险警示并继续被实施退市风险警示及叠加实施其他风险警示的公告', '汉马科技集团股份有限公司关于申请撤销因重整而被实施的退市风险警示并继续被实施退市风险警示及叠加实施其他风险警示的公告', '武汉当代明诚文化体育集团股份有限公司关于撤销退市风险警示并继续实施其他风险警示暨临时停牌的公告', '杭州天目山药业股份有限公司关于公司股票撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '西宁特殊钢股份有限公司关于撤销退市风险警示并继续实施其他风险警示暨临时停牌的公告', '关于公司股票撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '武汉当代明诚文化体育集团股份有限公司关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '杭州天目山药业股份有限公司关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '西宁特殊钢股份有限公司关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '沈阳商业城股份有限公司关于撤销公司股票因重整而被实施的退市风险警示并继续被实施退市风险警示及叠加实施其他风险警示的公告', '洲际油气股份有限公司关于撤销退市风险警示并继续实施其他风险警示暨临时停牌的公告', '武汉当代明诚文化体育集团股份有限公司关于撤销因重整而被实施的退市风险警示并继续被实施退市风险警示及其他风险警示的公告', '沈阳商业城股份有限公司关于申请撤销因重整而被实施的退市风险警示并继续被实施退市风险警示及叠加实施其他风险警示的公告', '关于撤销退市风险警示并实施其他风险警示暨停牌的公告', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '*ST瑞德关于撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '关于撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '*ST瑞德关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '*ST中安关于撤销因重整而被实施的退市风险警示并继续被实施退市风险警示及其他风险警示的公告', '关于公司股票撤销退市风险警示并继续实施其他风险警示暨停牌的公告', '福建实达集团股份有限公司关于撤销退市风险警示并被实施其他风险警示暨临时停牌的公告', '广东明珠集团股份有限公司关于撤销退市风险警示并继续被实施其他风险警示暨临时停牌的公告', '*ST海航：关于撤销退市风险警示及其他风险警示并继续被实施其他风险警示暨临时停牌的公告', '海南机场设施股份有限公司关于公司股票撤销退市风险警示和其他风险警示并继续实施其他风险警示暨临时停牌的公告', '云南城投置业股份有限公司关于撤销退市风险警示并实施其他风险警示暨停牌的公告', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '海南机场设施股份有限公司关于申请撤销股票交易退市风险警示和其他风险警示并继续实施其他风险警示的公告', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的请示', '关于申请撤销公司股票退市风险警示并继续实施其他风险警示的请示（第一页未定稿）', '云南城投置业股份有限公司关于申请撤销公司退市风险警示并实施其他风险警示的公告', '沈阳商业城股份有限公司关于撤销退市风险警示并实施其他风险警示暨停牌的公告', '沈阳商业城股份有限公司关于申请撤销公司股票退市风险警示并继续实施其他风险警示的公告', '河南中孚实业股份有限公司关于撤销退市风险警示并继续被实施其他风险警示暨临时停牌的公告']

# 本地日线逐日行数实证(2026-12-17核查);未列日期=未核实,R6弃权
TRADING_KNOWN = {"2023-12-25": 3191, "2024-09-30": 3166, "2024-10-08": 3164,
                 "2024-10-16": 3167, "2025-05-29": 3164, "2025-05-30": 3164,
                 "2025-06-03": 3158, "2025-06-10": 3167, "2025-06-12": 3168,
                 "2025-06-13": 3169, "2026-05-11": 3183}
NONTRADING_KNOWN = {"2024-10-01": 0, "2025-06-02": 0}

def extract(sent):
    m = ANCHOR.search(sent)
    if not m:
        return None
    return f"{m.group(6)}-{int(m.group(7)):02d}-{int(m.group(8)):02d}"

def flags5(ann_date, sent, ext):
    """5724五规则原样复刻(只标记不改日)。"""
    f = []
    if ext is None:
        return f
    y, mo, d = (int(x) for x in ext.split("-"))
    try:
        start = datetime.date(y, mo, d)
    except ValueError:
        return ["R4日历无效日期"]
    lag = (start - datetime.date.fromisoformat(ann_date)).days
    if lag < 0 or lag > 14:
        f.append(f"R1间隔异常lag={lag}日")
    wm = re.search(r"星期([一二三四五六日天])", sent)
    if wm and WD[wm.group(1)] != start.weekday():
        f.append("R2星期标注不一致")
    others = [f"{a}-{int(b):02d}-{int(c):02d}" for a, b, c in re.findall(DATE, sent)]
    if [o for o in others if o != ext]:
        f.append("R3第二日期提及不一致")
    if start.weekday() >= 5:
        f.append("R5起始日落周末")
    return f

# ---- C 补检规则(干跑定义,未上线;只标记/路由,不改日不回填) ----
MENTION_PATTERNS = [
    ("全式", re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日")),
    ("ISO式", re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")),
    ("斜杠式", re.compile(r"(\d{4})/(\d{1,2})/(\d{1,2})")),
    ("无年式", re.compile(r"(?<!\d)(\d{1,2})月(\d{1,2})日")),  # 年份借抽得年,跨年歧义未核实
]
SEMANTIC_ANCHORS = ("复牌", "起始", "实施其他风险警示", "撤销退市风险警示")

def r3_prime(sent, ext):
    """R3'语义第二提及: 扩形式解析 + 语义锚邻近窗(提及前后12字含复牌/起始等);
    与抽得日不一致才标记。无语义锚的异日提及(董事会/申请日)不标记,治朴素R3误报。"""
    if ext is None:
        return []
    anchor_m = ANCHOR.search(sent)
    date_span = (anchor_m.start(6), anchor_m.end(8)) if anchor_m else (-1, -1)
    out, taken = [], [date_span]
    for form, rx in MENTION_PATTERNS:
        for m in rx.finditer(sent):
            if any(m.start() < e and s < m.end() for s, e in taken):
                continue  # 锚句自身日期,或全式内部的无年式子串(重叠只计一次)
            if form == "无年式":
                val = f"{ext[:4]}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
            else:
                val = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
            taken.append((m.start(), m.end()))
            ctx = sent[max(0, m.start() - 12):m.end() + 12]
            if val != ext and any(a in ctx for a in SEMANTIC_ANCHORS):
                out.append(f"R3'语义第二提及不一致[{form}]{val}")
    return out

def second_mention_count(sent, ext):
    """锚句外第二提及数(扩形式,重叠去重),覆盖统计用。"""
    anchor_m = ANCHOR.search(sent)
    taken = [(anchor_m.start(6), anchor_m.end(8))] if anchor_m else []
    n = 0
    for form, rx in MENTION_PATTERNS:
        for m in rx.finditer(sent):
            if any(m.start() < e and s < m.end() for s, e in taken):
                continue
            taken.append((m.start(), m.end()))
            n += 1
    return n

def r2_prime(sent, ext):
    """R2'星期扩形式(星期X/周X/礼拜X)+邻近窗(标注须在抽得日期后8字内);
    远处星期(指停牌日等)不标记,治5724朴素R2全句搜索误报。"""
    if ext is None:
        return []
    m = ANCHOR.search(sent)
    if not m:
        return []
    tail = sent[m.end(8):m.end(8) + 8]
    wm = re.search(r"(?:星期|礼拜|周)([一二三四五六日天])", tail)
    if not wm:
        return []
    start = datetime.date.fromisoformat(ext)
    return ["R2'星期标注不一致"] if WD[wm.group(1)] != start.weekday() else []

def r6_calendar(ext):
    """R6交易日历已知集: 已知非交易日才标记;已知交易日放行;未核实日弃权。"""
    if ext in NONTRADING_KNOWN:
        return ["R6起始日为已知非交易日"]
    return []

def s_digit_route(sent):
    """S-digit单数字日优先抽查路由: 只路由送人工,不构成检出/嫌疑判定。"""
    m = ANCHOR.search(sent)
    return bool(m) and len(m.group(8)) == 1

def supplement_flags(ann_date, sent, ext):
    return flags5(ann_date, sent, ext) + r2_prime(sent, ext) + r3_prime(sent, ext) + r6_calendar(ext)

CHECKS = []
def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")
    assert cond, name

def main():
    hits = [(c, a, s) for c, a, s in SZ_FIX if extract(s)]
    print("== A 覆盖扩样(深6命中句 + 78条池标题) ==")
    cov_wd = sum(bool(re.search(r"星期[一二三四五六日天]", s)) for _, _, s in hits)
    cov_2nd = sum(len(re.findall(DATE, s)) > 1 for _, _, s in hits)
    cov_any = sum(second_mention_count(s, extract(s)) > 0 for _, _, s in hits)
    blind_eligible = sum(not re.search(r"星期[一二三四五六日天]", s)
                         and len(re.findall(DATE, s)) == 1 for _, _, s in hits)
    print(f"  命中句{len(hits)}只: 星期标注{cov_wd}/6 第二提及(全式){cov_2nd}/6 "
          f"第二提及(扩形式){cov_any}/6 无R2/R3信号盲区合格层{blind_eligible}/6")
    check("A句级覆盖星期1/6第二提及0/6", (cov_wd, cov_2nd, cov_any) == (1, 0, 0))
    check("A盲区合格层5/6(无星期无第二提及)", blind_eligible == 5)
    t_digit = sum(bool(re.search(r"\d", t)) for t in TITLES)
    t_wd = sum(bool(re.search(r"星期|周[一二三四五六日天]", t)) for t in TITLES)
    t_date = sum(bool(re.search(r"\d{4}年\d{1,2}月\d{1,2}日|\d{1,2}月\d{1,2}日", t)) for t in TITLES)
    t_ting = sum("停牌" in t for t in TITLES); t_fu = sum("复牌" in t for t in TITLES)
    print(f"  池标题{len(TITLES)}条(深33+沪45): 含数字{t_digit} 星期标注{t_wd} 日期{t_date} "
          f"含停牌{t_ting} 含复牌{t_fu}(有词无日,补检信号不可用)")
    check("A标题扩样78条零日期零星期信号", len(TITLES) == 78 and (t_digit, t_wd, t_date) == (0, 0, 0))
    check("A标题停复牌词在位但无日", (t_ting, t_fu) == (32, 10))

    print("\n== B 盲区量化(公告日合成提前,14例删位静默候选逃逸数) ==")
    escapes = {}
    for shift in (0, 7, 14, 21, 30):
        tot = esc = esc_routed = 0
        esc_list = []
        for code, ann, sent in hits:
            ext0 = extract(sent)
            ann2 = (datetime.date.fromisoformat(ann) - datetime.timedelta(days=shift)).isoformat()
            m = re.search(DATE, sent)
            for i in range(m.start(), m.end()):
                mut = sent[:i] + sent[i + 1:]
                ext = extract(mut)
                if ext and ext != ext0:
                    tot += 1
                    if not flags5(ann2, mut, ext):
                        esc += 1
                        esc_routed += s_digit_route(mut)
                        esc_list.append(f"{code}:{ext0}->{ext}")
        escapes[shift] = (tot, esc, esc_routed)
        print(f"  公告提前{shift:2d}日: 静默候选{tot} 五规则逃逸{esc} 其中单数字日可路由{esc_routed} {esc_list}")
    check("B逃逸数0/0/2/4/2(中间提前量最盲)", [escapes[s][1] for s in (0, 7, 14, 21, 30)] == [0, 0, 2, 4, 2])
    check("B提前21日逃逸4例全单数字日", escapes[21][2] == 4)
    print("  注: 提前30日逃逸回落=间隔>14被R1反抓;盲区是中间提前量窗口,非单调。")

    print("\n== C 补检规则干跑 ==")
    # C1 R3'语义第二提及: 正对照三形式(盲区句+复牌第二提及) / 负对照董事会异日与复牌一致
    blind = "撤销退市风险警示并继续实施其他风险警示的起始日：2025年6月3日"
    for label, txt in [("全式", blind + "，公司股票自2025年6月13日起复牌。"),
                       ("无年式", blind + "，公司股票自6月13日起复牌。"),
                       ("ISO式", blind + "，复牌日为2025-06-13。")]:
        fl = r3_prime(txt, extract(txt))
        print(f"  R3'{label}正对照: {fl}")
        check(f"C R3'{label}第二提及检出", len(fl) == 1)
    board = "公司于2025年5月28日召开董事会审议撤销事项。" + blind + "。"
    naive = flags5("2025-05-30", board, extract(board))
    print(f"  董事会异日: 朴素五规则={naive} R3'={r3_prime(board, extract(board))}")
    check("C朴素R3对董事会异日误报", any(x.startswith("R3") for x in naive))
    check("C R3'语义锚消除董事会误报", r3_prime(board, extract(board)) == [])
    agree = blind + "，公司股票自2025年6月3日起复牌。"
    check("C R3'复牌一致不标记", r3_prime(agree, extract(agree)) == [])
    # C2 R2'星期扩形式+邻近窗
    for label, txt in [("周X", blind + "（周五）。"), ("礼拜X", blind + "（礼拜五）。"),
                       ("星期X", blind + "（星期五）。")]:
        check(f"C R2'{label}邻近标注不一致检出", r2_prime(txt, extract(txt)) == ["R2'星期标注不一致"])
    check("C R2'标注一致不标记", r2_prime(blind + "（星期二）。", extract(blind)) == [])
    far = "公司股票停牌日为星期五。" + blind + "。"
    print(f"  远处星期: 朴素五规则={flags5('2025-05-30', far, extract(far))} R2'={r2_prime(far, extract(far))}")
    check("C朴素R2对远处星期误报", any(x.startswith("R2") for x in flags5("2025-05-30", far, extract(far))))
    check("C R2'邻近窗消除远处星期误报", r2_prime(far, extract(far)) == [])
    # C3 R6交易日历已知集
    orig_blind_ext = "2025-06-02"  # 5724原盲区抽得日
    print(f"  5724原盲区抽得{orig_blind_ext}: 本地日线0行(邻日2025-05-30为3164行/06-03为3158行) R6={r6_calendar(orig_blind_ext)}")
    check("C R6抓5724原盲区(非交易日)", r6_calendar(orig_blind_ext) == ["R6起始日为已知非交易日"])
    check("C R6抓提前14日逃逸002251落2024-10-01", r6_calendar("2024-10-01") != [])
    true_known = [extract(s) for _, _, s in hits if extract(s) in TRADING_KNOWN]
    check("C R6已知交易日真句不标记", len(true_known) == 3 and all(r6_calendar(d) == [] for d in true_known),
          f"已知集内真句{true_known}")
    check("C R6未核实日弃权不标记", r6_calendar("2022-07-01") == [] and "2022-07-01" not in TRADING_KNOWN)
    # C4 S-digit路由(只路由不检出)+ R1收紧死路
    true_routed = sum(s_digit_route(s) for _, _, s in hits)
    print(f"  S-digit: 真句路由{true_routed}/6(002052真值5月4日) 提前21日逃逸路由{escapes[21][2]}/4")
    check("C S-digit真句误路由1/6", true_routed == 1)
    lags = sorted((datetime.date.fromisoformat(extract(s)) - datetime.date.fromisoformat(a)).days
                  for _, a, s in hits)
    print(f"  真句lag={lags}; 阈值收紧至2日误报真句{sum(l > 2 for l in lags)}/6,阈值3日仍漏lag=4盲区")
    check("C R1收紧死路(阈2误报3/6)", sum(l > 2 for l in lags) == 3 and lags == [1, 1, 1, 3, 3, 6])

    print("\n== D 盲区终局(补检全开仍漏,明说) ==")
    # 裸盲区: 公告2025-05-30,真值假设2025-06-13删十位抽得06-03(周二,交易日3158行,lag=4)
    fl_blind = supplement_flags("2025-05-30", blind, extract(blind))
    print(f"  裸盲区 抽得{extract(blind)}(真值假设2025-06-13) 全补检标记={fl_blind or '无'} "
          f"S-digit路由={s_digit_route(blind)}")
    check("D裸盲区全补检仍漏(仅S-digit路由送人工)", fl_blind == [] and s_digit_route(blind))
    # 数字替换型盲区: 真值2025-06-13日数位替换抽得06-10(周二,交易日3167行,lag=11,双数字日)
    sub = "撤销退市风险警示并继续实施其他风险警示的起始日：2025年6月10日"
    fl_sub = supplement_flags("2025-05-30", sub, extract(sub))
    print(f"  替换型盲区 抽得{extract(sub)}(真值假设2025-06-13) 全补检标记={fl_sub or '无'} "
          f"S-digit路由={s_digit_route(sub)}")
    check("D替换型盲区全漏且不路由", fl_sub == [] and not s_digit_route(sub))
    # 负对照: 6只真句全补检零标记(R2'/R3'/R6不引入新误报;S-digit路由另计1/6)
    false_flags = [(c, supplement_flags(a, s, extract(s))) for c, a, s in hits
                   if supplement_flags(a, s, extract(s))]
    print(f"  真句全补检误标记: {false_flags or '无'}")
    check("D负对照6只真句全补检零标记", false_flags == [])

    print(f"\nchecks={len(CHECKS)} passed={sum(v for _, v in CHECKS)} "
          "cninfo_calls_this_round=0 hit403_429=0 queue_written=0 backfill=0 unfreeze=0 "
          "paper_HOLD=0/30 formal_pass=0")
    print("conclusion=见report.md(副本干跑只审计不改模式不回填 formal_pass=0)")

if __name__ == "__main__":
    main()
