#!/usr/bin/env python3
"""4148 北向持股数据源可用性复查（code9701状态）+替代源清单。
默认只做本地证据复查；PROBE=1 时对东财数据中心做最多1次探针
(pageSize=1)，403/429即停记录、不重试不绕。"""
import os, re
HOME = os.path.expanduser("~")
EVIDENCE = [
    ("goals/goal-4/hidden_files/helper-todo-log.md", r"北向|9701"),
    ("crawler-lane-A.md", r"north|北向"),
    ("ashare-data/research/crawl_draft/north.py", r"RPT_MUTUAL|2024-08-19|INTERVAL_TYPE"),
]
def main():
    print("4148 northbound holdings source check (local evidence; probe<=1)")
    for rel, pat in EVIDENCE:
        p = os.path.join(HOME, "workspace", rel)
        if not os.path.exists(p):
            print(f"evidence={rel} exists=0"); continue
        hits = [ln.strip() for ln in open(p, errors="ignore") if re.search(pat, ln)]
        print(f"evidence={rel} exists=1 hits={len(hits)}")
        for h in hits[:6]: print(f"  {h[:200]}")
    # 本地 north 数据文件盘点（限定已知目录，不全盘扫）
    found = []
    for base in ["ashare-data", "data-3y", "goals/goal/hidden_files/repo-data"]:
        bp = os.path.join(HOME, "workspace", base)
        for root, dirs, files in os.walk(bp):
            dirs[:] = [d for d in dirs if d not in (".venv", "site-packages", ".git")]
            for f in files:
                if re.match(r"north.*\.(parquet|csv|json)$", f): found.append(os.path.join(root, f))
    print(f"local_north_data_files={len(found)} {found[:5]}")
    if os.environ.get("PROBE") == "1":
        import datetime as dt, urllib.parse, urllib.request, json
        start = (dt.date(2026, 12, 15) - dt.timedelta(days=120)).isoformat()
        params = dict(reportName="RPT_MUTUAL_STOCK_NORTHSTA", columns="ALL",
                      filter=f'(INTERVAL_TYPE="1")(TRADE_DATE>=\'{start}\')',
                      pageNumber=1, pageSize=1, sortColumns="TRADE_DATE,SECURITY_CODE",
                      sortTypes="-1,-1", source="WEB", client="WEB")
        url = "https://datacenter-web.eastmoney.com/api/data/v1/get?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                body = r.read().decode("utf-8", "ignore")
                print(f"probe_http={r.status}")
                try:
                    j = json.loads(body)
                    res = j.get("result") or {}
                    print(f"probe_code={j.get('code')} probe_success={j.get('success')} probe_message={j.get('message')} "
                          f"probe_pages={res.get('pages')} probe_count={res.get('count')} probe_rows_page1={len(res.get('data') or [])}")
                    if res.get("data"): print(f"probe_first_row_keys={sorted(res['data'][0])[:12]} trade_date={res['data'][0].get('TRADE_DATE')}")
                except Exception as e:
                    print(f"probe_parse_err={e} body_head={body[:200]!r}")
        except Exception as e:
            print(f"probe_err={type(e).__name__}: {e} (403/429即停，不重试)")
    else:
        print("probe=skipped (set PROBE=1 for at most one probe)")
    print("alt_sources:")
    print("  1 东财数据中心 RPT_MUTUAL_STOCK_NORTHSTA (north.py现用; code9701服务器繁忙见本地证据; 2024-08-19后仅季度)")
    print("  2 港交所季度披露 (2024-08-19后北向持股官方口径; 本地未核实接口/文件格式)")
    print("  3 Tushare hk_hold (需token/积分; 频率与2024-08-19后口径本地未核实)")
    print("  4 AKShare 沪深股通持股接口 (封装东财等源; 本地未核实函数名与可用性)")
    print("  5 上交所/深交所互联互通持股披露 (官方; 本地未核实批量接口)")
    print("  6 Wind/Choice等付费终端 (需账号; 本地未核实)")
    print("conclusion: 日频北向持股信号不可构造(2024-08-19后仅季度+code9701历史卡点)，替代源均未核实可用性，先季度快照口径再谈信号")
    print("formal_pass=0")
if __name__ == "__main__":
    main()
