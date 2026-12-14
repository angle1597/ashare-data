"""4022 回购正文解析可行性小闭环: 只验字段可解析率, 不测收益.
样本: 本地04公告分类表 category=buyback & stage=plan (2646行), 剔除独立董事/核查/法律等意见类标题114行后2532行,
按announce_date年份2021-2026分层, 每年等距抽10篇共60篇 (样本清单内嵌, 可复跑不依赖本地分片).
正文源: 东方财富公告正文接口 np-cnotice-stock.eastmoney.com/api/content/ann?art_code=... (与04表art_code同源),
正文每页5000字, 按page_size抓全分页; 限速0.5s/请求, 403/429立刻停并记录, 不绕验证.
解析字段: 回购金额下限/上限(万元), 回购价上限(元/股). 规则见 parse_amount/parse_price.
"""
import json, re, time, urllib.request, urllib.error
from collections import Counter, defaultdict

SAMPLE = [
 [
  "2021-01-04",
  "603301",
  "AN202012311445950040",
  "603301:振德医疗用品股份有限公司关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2021-01-19",
  "002266",
  "AN202101181451901786",
  "浙富控股:关于回购公司股份方案的公告"
 ],
 [
  "2021-02-06",
  "603936",
  "AN202102051459276672",
  "603936:博敏电子关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2021-03-16",
  "002233",
  "AN202103151472153781",
  "塔牌集团:关于回购公司股份方案的公告"
 ],
 [
  "2021-04-20",
  "600261",
  "AN202104191486445930",
  "600261:阳光照明关于以集中竞价交易方式回购公司股份预案的公告"
 ],
 [
  "2021-06-21",
  "002129",
  "AN202106201498911125",
  "中环股份:关于回购公司股份方案的公告"
 ],
 [
  "2021-08-10",
  "603331",
  "AN202108091509035883",
  "603331:百达精工关于以集中竞价交易方式回购公司股份方案的回购报告书"
 ],
 [
  "2021-09-11",
  "601360",
  "AN202109101515403831",
  "601360:三六零安全科技股份有限公司关于以集中竞价方式回购股份方案的公告"
 ],
 [
  "2021-11-01",
  "603369",
  "AN202110311526193042",
  "603369:江苏今世缘酒业股份有限公司关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2021-12-28",
  "600062",
  "AN202112271537047332",
  "600062:华润双鹤关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2022-01-08",
  "601686",
  "AN202201071539009302",
  "601686:关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2022-03-08",
  "002885",
  "AN202203071551205059",
  "京泉华:关于调整公司回购股份方案的公告"
 ],
 [
  "2022-03-23",
  "002568",
  "AN202203221554277916",
  "百润股份:回购公司股份方案"
 ],
 [
  "2022-04-26",
  "002132",
  "AN202204251561529728",
  "恒星科技:关于董事长提议回购公司股份的提示性公告"
 ],
 [
  "2022-05-05",
  "600052",
  "AN202205041563495565",
  "600052:浙江东望时代科技股份有限公司关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2022-05-25",
  "600186",
  "AN202205241567591976",
  "600186:莲花健康关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2022-08-05",
  "002493",
  "AN202208041576898224",
  "荣盛石化:关于回购公司股份方案的公告"
 ],
 [
  "2022-10-21",
  "601966",
  "AN202210201579314417",
  "601966:山东玲珑轮胎股份有限公司关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2022-11-04",
  "603995",
  "AN202211031579893472",
  "603995:关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2022-12-31",
  "002645",
  "AN202212301581521210",
  "华宏科技:关于回购公司股份方案的公告"
 ],
 [
  "2023-01-04",
  "603166",
  "AN202301031581662069",
  "福达股份:福达股份关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2023-04-15",
  "002550",
  "AN202304141585463152",
  "千红制药:关于回购公司股份方案的公告"
 ],
 [
  "2023-06-14",
  "600382",
  "AN202306131590911071",
  "广东明珠:广东明珠集团股份有限公司关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2023-08-26",
  "002543",
  "AN202308251595853682",
  "万和电气:关于回购公司股份方案的公告"
 ],
 [
  "2023-09-08",
  "601666",
  "AN202309071598028443",
  "平煤股份:平煤股份关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2023-10-27",
  "002998",
  "AN202310261604001869",
  "优彩资源:关于提议回购公司股份的公告"
 ],
 [
  "2023-10-31",
  "000651",
  "AN202310301605878995",
  "格力电器:关于回购部分社会公众股份方案的公告暨回购报告书"
 ],
 [
  "2023-11-30",
  "002588",
  "AN202311291612735539",
  "史丹利:关于收到实际控制人、董事长兼总经理提议回购公司股份的提示性公告"
 ],
 [
  "2023-12-14",
  "600219",
  "AN202312131614080894",
  "南山铝业:山东南山铝业股份有限公司以集中竞价交易方式回购股份方案公告"
 ],
 [
  "2023-12-30",
  "002384",
  "AN202312291615491569",
  "东山精密:关于回购公司股份方案的公告"
 ],
 [
  "2024-01-02",
  "603379",
  "AN202401011615910823",
  "三美股份:浙江三美化工股份有限公司关于以集中竞价交易方式回购公司股份方案的公告暨回购报告书"
 ],
 [
  "2024-02-02",
  "600222",
  "AN202402011620014232",
  "太龙药业:太龙药业关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2024-02-07",
  "603399",
  "AN202402061620960649",
  "吉翔股份:吉翔股份关于回购股份方案的公告"
 ],
 [
  "2024-02-19",
  "003004",
  "AN202402181622348373",
  "声迅股份:关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2024-02-29",
  "603005",
  "AN202402281623988640",
  "晶方科技:苏州晶方半导体科技股份有限公司关于推动公司“提质增效重回报”暨以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2024-04-26",
  "000757",
  "AN202404251631333180",
  "浩物股份:关于回购公司股份方案的公告暨回购报告书"
 ],
 [
  "2024-06-26",
  "600231",
  "AN202406251636878168",
  "凌钢股份:凌源钢铁股份有限公司关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2024-08-22",
  "002925",
  "AN202408211639384023",
  "盈趣科技:关于公司以集中竞价方式回购股份的方案的公告"
 ],
 [
  "2024-10-29",
  "600186",
  "AN202410281640542035",
  "莲花控股:莲花控股股份有限公司关于收到董事长提议回购公司股份的提示性公告"
 ],
 [
  "2024-12-31",
  "002050",
  "AN202412301641480481",
  "三花智控:关于回购公司股份方案的公告"
 ],
 [
  "2025-01-02",
  "000526",
  "AN202501011641501570",
  "学大教育:关于回购公司股份方案的公告"
 ],
 [
  "2025-02-21",
  "003010",
  "AN202502201643328370",
  "若羽臣:关于2025年度第一期回购公司股份方案的公告"
 ],
 [
  "2025-04-09",
  "002725",
  "AN202504081653271526",
  "跃岭股份:关于董事长提议回购公司股份的提示性公告"
 ],
 [
  "2025-04-11",
  "002913",
  "AN202504101654230277",
  "奥士康:关于回购公司股份方案的公告"
 ],
 [
  "2025-04-19",
  "600010",
  "AN202504181658526860",
  "包钢股份:包钢股份关于以集中竞价方式回购公司股份方案的公告"
 ],
 [
  "2025-04-29",
  "002968",
  "AN202504281664035630",
  "新大正:关于公司回购股份方案的公告"
 ],
 [
  "2025-06-11",
  "002601",
  "AN202506101688313376",
  "龙佰集团:关于实施2025年第一季度权益分派方案后调整股份回购价格上限的公告"
 ],
 [
  "2025-08-23",
  "600055",
  "AN202508221732403234",
  "万东医疗:万东医疗关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2025-10-30",
  "003025",
  "AN202510291771368023",
  "思进智能:关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2025-12-31",
  "002475",
  "AN202512311812092993",
  "立讯精密:关于以集中竞价交易方式回购公司股份方案的公告"
 ],
 [
  "2026-01-05",
  "002675",
  "AN202601041814692281",
  "东诚药业:关于以集中竞价方式回购股份方案的公告"
 ],
 [
  "2026-04-21",
  "002026",
  "AN202604201821336115",
  "山东威达:关于回购公司股份方案的公告"
 ],
 [
  "2026-06-10",
  "600567",
  "AN202606091823396332",
  "山鹰国际:关于董事长提议回购公司股份的提示性公告"
 ],
 [
  "2026-07-15",
  "002929",
  "AN202607141826962308",
  "润建股份:关于回购公司股份方案的公告"
 ],
 [
  "2026-07-28",
  "002931",
  "AN202607271827390532",
  "锋龙股份:关于回购公司股份方案的公告"
 ],
 [
  "2026-08-29",
  "002815",
  "AN202608281828639155",
  "崇达技术:关于回购公司股份方案的公告"
 ],
 [
  "2026-10-29",
  "002989",
  "AN202610281831125070",
  "中天精装:关于回购公司股份方案的公告"
 ],
 [
  "2026-11-12",
  "603409",
  "AN202611111831633113",
  "汇通控股:关于以集中竞价交易方式回购股份方案的公告"
 ],
 [
  "2026-11-24",
  "601686",
  "AN202611231831956335",
  "友发集团:关于“共富一号”员工持股计划部分股份回购注销实施公告"
 ],
 [
  "2026-11-28",
  "001313",
  "AN202611271832118530",
  "粤海饲料:关于回购公司股份方案的公告"
 ]
]

HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
NUM = r"([\d,]+(?:\.\d+)?)"
UNIT = r"(亿元|万元|元(?!/股))"


def to_wan(v, unit):
    v = float(v.replace(",", ""))
    return v * 10000 if unit == "亿元" else v if unit == "万元" else v / 10000


def parse_amount(text):
    """返回 (low_wan, high_wan, rule) 任一可为None."""
    t = re.sub(r"\s+", "", text)
    # 1) 不低于X 且/、 不超过Y (金额语境: 前120字含资金/金额)
    for m in re.finditer(r"不低于\s*(?:人民币)?\s*" + NUM + r"\s*" + UNIT +
                         r"[^。；]{0,60}?不超过\s*(?:人民币)?\s*" + NUM + r"\s*" + UNIT, t):
        ctx = t[max(0, m.start() - 120):m.start()]
        if any(k in ctx for k in ("资金", "金额", "回购")):
            return to_wan(m.group(1), m.group(2)), to_wan(m.group(3), m.group(4)), "range_budi_buchao"
    # 2) 资金总额/回购金额 ... X unit 至/到/-/— Y unit
    m = re.search(r"(?:资金总额|回购金额|回购资金)[^。；]{0,60}?" + NUM + r"\s*" + UNIT +
                  r"\s*(?:至|到|-|—|~)\s*(?:人民币)?\s*" + NUM + r"\s*" + UNIT, t)
    if m:
        return to_wan(m.group(1), m.group(2)), to_wan(m.group(3), m.group(4)), "range_zhi"
    # 3) 资金总额 X-Y (同单位在后, 如 12,000-16,000 万元) 限资金总额语境
    m = re.search(r"(?:资金总额|回购金额)[^。；]{0,80}?" + NUM + r"\s*(?:-|—|~)\s*" + NUM + r"\s*" + UNIT, t)
    if m:
        return to_wan(m.group(1), m.group(3)), to_wan(m.group(2), m.group(3)), "range_dash"
    # 3b) 资金总额上限/回购金额上限 X unit
    m = re.search(r"(?:资金总额上限|回购金额上限|回购资金上限)(?:为|是|：|:)?(?:人民币)?" + NUM + UNIT, t)
    if m:
        return None, to_wan(m.group(1), m.group(2)), "only_high_capword"
    # 4) 单边上限: (资金总额|回购金额|回购资金) ... 不超过 X unit
    m = re.search(r"(?:资金总额|回购金额|回购资金|拟回购)[^。；]{0,80}?不超过\s*(?:人民币)?\s*" + NUM + r"\s*" + UNIT, t)
    if m:
        return None, to_wan(m.group(1), m.group(2)), "only_high"
    # 5) 单边下限
    m = re.search(r"(?:资金总额|回购金额|回购资金|拟回购)[^。；]{0,80}?不低于\s*(?:人民币)?\s*" + NUM + r"\s*" + UNIT, t)
    if m:
        return to_wan(m.group(1), m.group(2)), None, "only_low"
    # 6) 资金总额为/是 X unit (定额)
    m = re.search(r"(?:资金总额|回购金额)(?:为|是|：|:)\s*(?:人民币)?\s*" + NUM + r"\s*" + UNIT, t)
    if m:
        v = to_wan(m.group(1), m.group(2))
        return v, v, "fixed"
    return None, None, "miss"


def parse_price(text):
    """返回 (cap_yuan, rule)."""
    t = re.sub(r"\s+", "", text)
    # 调整价格上限: 调整为/调整后... X元/股 优先
    m = re.search(r"价格上限[^。；]{0,80}?(?:调整为|调整后[^。；]{0,30}?为)\s*" + NUM + r"\s*元\s*/\s*股", t)
    if m:
        return float(m.group(1).replace(",", "")), "adj_cap"
    m = re.search(r"(?:回购价格|价格上限|回购股份的价格)[^。；]{0,60}?不超过\s*(?:人民币)?\s*" + NUM + r"\s*元\s*/\s*股", t)
    if m:
        return float(m.group(1).replace(",", "")), "price_buchao"
    m = re.search(r"不超过\s*(?:人民币)?\s*" + NUM + r"\s*元\s*/\s*股", t)
    if m:
        return float(m.group(1).replace(",", "")), "any_buchao_per_share"
    m = re.search(r"(?:回购价格上限|价格上限)(?:为|是|：|:)\s*(?:人民币)?\s*" + NUM + r"\s*元\s*/\s*股", t)
    if m:
        return float(m.group(1).replace(",", "")), "cap_is"
    return None, "miss"


def title_kind(title):
    if "提议" in title:
        return "提议"
    if "调整" in title and "价格上限" in title:
        return "调整价上限"
    if "注销" in title:
        return "注销实施"
    return "方案/报告书"


def main():
    print("FUNNEL plan_rows=2646 excluded_opinion_titles=114 pool=2532 sample=60 (2021-2026 each 10, evenly spaced by announce_date)")
    rows, stopped = [], None
    for i, (date, code, art, title) in enumerate(SAMPLE):
        url = f"https://np-cnotice-stock.eastmoney.com/api/content/ann?art_code={art}&client_source=web&page_index=1"
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                status = r.status
                payload = json.loads(r.read().decode("utf-8", "ignore"))
            pages = int((payload.get("data") or {}).get("page_size") or 1)
            for pg in range(2, pages + 1):
                time.sleep(0.5)
                req2 = urllib.request.Request(url.replace("page_index=1", f"page_index={pg}"), headers=HEADERS)
                with urllib.request.urlopen(req2, timeout=20) as r2:
                    p2 = json.loads(r2.read().decode("utf-8", "ignore"))
                payload["data"]["notice_content"] = ((payload.get("data") or {}).get("notice_content") or "") + ((p2.get("data") or {}).get("notice_content") or "")
        except urllib.error.HTTPError as e:
            print(f"HTTP_ERROR status={e.code} at {date} {code} {art}")
            if e.code in (403, 429):
                stopped = e.code
                print(f"STOP_403_429 status={e.code} fetched={i} remaining={len(SAMPLE)-i}")
                break
            rows.append((date, code, art, title, e.code, 0, None, None, "http_err", None, "http_err"))
            time.sleep(0.5)
            continue
        except Exception as e:
            print(f"FETCH_ERR {type(e).__name__} at {date} {code} {art}: {e}")
            rows.append((date, code, art, title, -1, 0, None, None, "fetch_err", None, "fetch_err"))
            time.sleep(0.5)
            continue
        content = ((payload.get("data") or {}).get("notice_content")) or ""
        low, high, arule = parse_amount(content)
        cap, prule = parse_price(content)
        rows.append((date, code, art, title, status, len(content), low, high, arule, cap, prule))
        time.sleep(0.5)

    for date, code, art, title, status, clen, low, high, arule, cap, prule in rows:
        print(f"ROW {date} {code} {art} kind={title_kind(title)} http={status} chars={clen} "
              f"amt_low_wan={low} amt_high_wan={high} amt_rule={arule} cap_yuan={cap} cap_rule={prule} title={title[:50]}")

    n = len(rows)
    ok_body = [r for r in rows if r[4] == 200 and r[5] > 200]
    amt_any = [r for r in rows if r[6] is not None or r[7] is not None]
    amt_both = [r for r in rows if r[6] is not None and r[7] is not None]
    amt_high = [r for r in rows if r[7] is not None]
    cap_ok = [r for r in rows if r[9] is not None]
    both_fields = [r for r in rows if r[7] is not None and r[9] is not None]
    # sanity: 金额上限 100万~200亿(2000000万), 价上限 0.5~2000元, low<=high
    sane = [r for r in amt_high if 100 <= r[7] <= 2000000 and (r[6] is None or r[6] <= r[7])]
    cap_sane = [r for r in cap_ok if 0.5 <= r[9] <= 2000]
    print(f"SUMMARY attempted={n} stopped_403_429={stopped} body_ok={len(ok_body)}/{n}={len(ok_body)/n:.4f}" if n else "SUMMARY attempted=0")
    if n:
        print(f"PARSE amount_any={len(amt_any)}/{n}={len(amt_any)/n:.4f} amount_both={len(amt_both)}/{n}={len(amt_both)/n:.4f} "
              f"amount_high={len(amt_high)}/{n}={len(amt_high)/n:.4f} cap={len(cap_ok)}/{n}={len(cap_ok)/n:.4f} "
              f"both_fields_high_and_cap={len(both_fields)}/{n}={len(both_fields)/n:.4f}")
        print(f"SANITY amount_high_sane={len(sane)}/{len(amt_high)} cap_sane={len(cap_sane)}/{len(cap_ok)}")
        print(f"RULES amount={dict(Counter(r[8] for r in rows))} cap={dict(Counter(r[10] for r in rows))}")
        by_year = defaultdict(list)
        for r in rows:
            by_year[r[0][:4]].append(r)
        for y in sorted(by_year):
            g = by_year[y]
            print(f"YEAR {y} n={len(g)} amount_high={sum(r[7] is not None for r in g)} cap={sum(r[9] is not None for r in g)} "
                  f"both={sum(r[7] is not None and r[9] is not None for r in g)}")
        by_kind = defaultdict(list)
        for r in rows:
            by_kind[title_kind(r[3])].append(r)
        for k in sorted(by_kind):
            g = by_kind[k]
            print(f"KIND {k} n={len(g)} amount_high={sum(r[7] is not None for r in g)} cap={sum(r[9] is not None for r in g)} "
                  f"both={sum(r[7] is not None and r[9] is not None for r in g)}")
        print("MISSES amount_or_cap:")
        for r in rows:
            if r[7] is None or r[9] is None:
                print(f"  MISS {r[0]} {r[1]} kind={title_kind(r[3])} amt_rule={r[8]} cap_rule={r[10]} chars={r[5]} title={r[3][:60]}")
    print("formal_pass=0 (field feasibility only, no return test)")


if __name__ == "__main__":
    main()
