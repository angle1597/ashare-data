#!/usr/bin/env python3
"""4691 isST 2026-07断点外部规则核查（续4687）。
检索于2026-12-16用browser.search/open完成，结果硬编码为带URL清单，本脚本做一致性检查，不联网、不回填151码。
"""
from datetime import date

TODAY = date(2026, 12, 16)
QUERIES = [
    "上交所 ST *ST 涨跌幅 5% 规则变更 2026",
    "深交所 ST股票 涨跌幅限制 2026 修改 交易规则",
    "证监会 ST 涨跌幅 10% 2026 生效",
    "ST股 涨跌停 5% 放宽 2026年7月",
    "site:sse.com.cn 交易规则 2026年修订 风险警示 涨跌幅",
    "site:szse.cn 深圳证券交易所交易规则 2026年修订 风险警示",
]
# grade: official=交易所/政府域名原文或转载, media=媒体/第三方
SOURCES = [
    dict(title="SSE Solicits Public Comments on Revision of the Trading Rules of Shanghai Stock Exchange",
         date="2026-04-13", url="https://english.sse.com.cn/news//newsrelease/c/c_20260413_10815006.shtml",
         grade="official", claim="上交所征求意见稿：主板风险警示股票涨跌幅5%->10%（日期取URL c_20260413，正文未显日期）"),
    dict(title="上交所修订发布《上海证券交易所交易规则》",
         date="2026-04-27", url="https://jrj.sh.gov.cn/ZXYW178/20260427/e46b0a60ba4e4eedba0da45ce43040bd.html",
         grade="official", claim="经证监会批准发布《上海证券交易所交易规则（2026年修订）》；主板风险警示5%->10%；2026-07-06起正式实施（页面日期取URL 20260427）"),
    dict(title="A股交易新规今起施行 投资者需注意三大变化",
         date="2026-07-06", url="https://jrj.sh.gov.cn/ZXYW178/20260706/e1b77e31afa84895b300ac96a45a2c1c.html",
         grade="official", claim="4月24日经证监会批准沪深北同步修订发布；7月6日起实施；沪深主板ST/*ST由5%放宽至10%，创业板/科创板20%、北交所30%不变"),
    dict(title="告别5%！沪深主板ST股涨跌幅调至10%，下周一正式实施（澎湃新闻转载）",
         date="2026-07-02", url="https://jrj.sh.gov.cn/ZXYW178/20260702/a8fb63ac6e9e49f9a47a4024a98fd7fb.html",
         grade="official", claim="2026-07-06起5%->10%；截至7月1日沪深主板ST或达157只（上证71+深市86）"),
    dict(title="SZSE Notice on Adjusting Price Limit Ratio for Risk-Warning Stocks on Main Board (Exposure Draft, English)",
         date="2025-11-06", url="https://www.szse.cn/English/about/news/szse/t20251106_617092.html",
         grade="official", claim="深交所征求意见：主板风险警示5%->10%（日期取URL t20251106）"),
    dict(title="5%调整至10%！A股迎交易新规！下周一，正式实施",
         date="2026-07-04", url="https://m.jinshuntch.com/articles/0412b2b0c9c0.html",
         grade="media", claim="沪深北4月24日同步发布2026年修订交易规则；7月6日施行；主板ST/*ST 5%->10%（日期未核实，仅作旁证）"),
]
PUBLISH, EFFECTIVE = date(2026, 4, 24), date(2026, 7, 6)
BG = dict(rows=1486, codes=151, h2_rate=9.4450, h1_rate=0.0120)  # 4687背景数字，本项不重算

def main():
    print("4691 isST 2026-07断点外部规则核查（续4687）")
    print(f"检索日期={TODAY} 检索式数={len(QUERIES)} 来源数={len(SOURCES)}")
    for i, q in enumerate(QUERIES, 1):
        print(f"Q{i}: {q}")
    for i, s in enumerate(SOURCES, 1):
        d = date.fromisoformat(s["date"])
        print(f"S{i} [{s['grade']}] {s['date']} future={d > TODAY} {s['title']}")
        print(f"    {s['url']}")
        print(f"    {s['claim']}")
    official = [s for s in SOURCES if s["grade"] == "official"]
    checks = {
        "all_dates_le_today": all(date.fromisoformat(s["date"]) <= TODAY for s in SOURCES),
        "official_sources_ge2": len(official) >= 2,
        "effective_after_publish": EFFECTIVE > PUBLISH,
        "effective_month_is_2026_07": (EFFECTIVE.year, EFFECTIVE.month) == (2026, 7),
        "urls_present": all(s["url"].startswith("https://") for s in SOURCES),
    }
    print(f"official_sources={len(official)} publish={PUBLISH} effective={EFFECTIVE} transition_days={(EFFECTIVE-PUBLISH).days}")
    print(f"4687背景: rows={BG['rows']} codes={BG['codes']} 7-12月={BG['h2_rate']:.4f}% 上半年={BG['h1_rate']:.4f}%")
    for k, v in checks.items():
        print(f"check {k}={int(v)}")
    verified = all(checks.values())
    print(f"verified_rule_change={int(verified)}")
    print("判定: 已核实公开变更——沪深主板ST/*ST涨跌幅5%->10%，2026-04-24发布、2026-07-06生效，与4687的2026-07断点时间吻合；"
          "2026-07-06后|ret|>5.5%不再是isST陈旧证据。未逐码核对151码、不回填、不改isST过滤（ST身份不变，仅涨跌幅放宽）。")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
