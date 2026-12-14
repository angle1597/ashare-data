#!/usr/bin/env python3
"""2687 isST延段补数通道验证（诊断非回测，不改面板）。

背景：延段2026-12-09/10/11/14 amount/isST/turnover全缺（2671/2679），
fail-closed整日门拦正式信号（2677/2682）。原isST源=baostock
query_history_k_data_plus（ashare-data/fetch_bs.py，字段含isST/turn/amount/preclose）。
本项只验证候选补数通道的可得性/字段/覆盖与一致性，判fail-closed何时可解除：
  通道A baostock（原源）：13只小样本查2026-12-01..14，对面板已知日12-07/08逐值核isST，
        延段核行/isST/amount/turn可得性、close与新浪段一致性。
  通道B 新浪hq名称：1次批量请求，名称ST前缀=当前状态（非点时历史），仅作交叉核对。
  通道C 东财push2：单次探针（历史已知沙箱阻断），403/429即停、不绕过。
串行限速>=1.0s/请求；403/429立即停该通道。写output.txt/results.json。
前置：pip install baostock（缺失时自动装到/tmp/bs_pkg，不入仓）。
"""
import csv, gzip, json, os, subprocess, sys, time, urllib.request, urllib.error
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
# 样本：漏检3只ST + 12-08已知ST 3只 + 非ST对照5只 + 覆盖边缘2只（2671/manifest）
SAMPLE = [
    ("sh.603378", "漏检ST"), ("sz.002743", "漏检ST"), ("sz.002816", "漏检ST"),
    ("sh.600053", "已知ST"), ("sh.600079", "已知ST"), ("sh.600238", "已知ST"),
    ("sh.600000", "非ST对照"), ("sz.000001", "非ST对照"), ("sz.001234", "非ST对照"),
    ("sh.603900", "非ST对照"), ("sz.002999", "非ST对照"),
    ("sz.000972", "边缘:12-08有行12-11无行"), ("sh.603778", "边缘:12-08无行12-11有行"),
]
DATES = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
EXT = DATES[2:]
FIELDS = "date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg"
res = {"formal_pass": 0, "trials": 1, "network_calls": 0}
log = []
def say(s=""):
    print(s, flush=True); log.append(s)

# ---------- 本地延段缺口复核 + 样本面板值 ----------
panel = {}   # (sym,date) -> row
funnel = defaultdict(lambda: [0, 0, 0, 0, 0])  # rows,isST_nn,isST1,amt_nn,turn_nn
sample_syms = {c.replace(".", "") for c, _ in SAMPLE}
if os.path.exists(PANEL):
    with gzip.open(PANEL, "rt") as f:
        for row in csv.DictReader(f):
            d = row["date"]
            if d >= "2026-12-07":
                k = funnel[d]; k[0] += 1
                k[1] += row["isST"] != ""; k[2] += row["isST"] == "1"
                k[3] += row["amount"] != ""; k[4] += row["turnover"] != ""
                if row["symbol"] in sample_syms:
                    panel[(row["symbol"], d)] = row
    say("== 本地data-3y缺口复核 ==")
    for d in sorted(funnel):
        k = funnel[d]
        say(f"{d} rows={k[0]} isST_nonnull={k[1]} isST1={k[2]} amount_nonnull={k[3]} turnover_nonnull={k[4]}")
    res["panel_funnel"] = {d: funnel[d] for d in sorted(funnel)}
else:
    say("本地面板不存在，面板对照未核实"); res["panel_funnel"] = None

# ---------- 通道A baostock ----------
say("\n== 通道A baostock query_history_k_data_plus ==")
try:
    import baostock as bs
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "--target", "/tmp/bs_pkg", "baostock"],
                   check=False, capture_output=True)
    sys.path.insert(0, "/tmp/bs_pkg")
    import baostock as bs
say(f"baostock version={getattr(bs, '__version__', '未核实')}")
A = {"per_stock": {}, "login_error_code": None}
t0 = time.time()
A["login_attempts"] = []
for att in range(2):
    if att: time.sleep(5)
    lg = bs.login(); res["network_calls"] += 1
    A["login_attempts"].append([lg.error_code, lg.error_msg])
    say(f"login attempt{att+1} error_code={lg.error_code} error_msg={lg.error_msg}")
    if lg.error_code == "0": break
A["login_error_code"] = lg.error_code
if lg.error_code == "0":
    for code, tag in SAMPLE:
        time.sleep(1.0)  # 串行限速
        rs = bs.query_history_k_data_plus(code, FIELDS, start_date="2026-12-01",
                                          end_date="2026-12-14", frequency="d", adjustflag="3")
        res["network_calls"] += 1
        rows = []
        while rs.error_code == "0" and rs.next():
            rows.append(dict(zip(FIELDS.split(","), rs.get_row_data())))
        A["per_stock"][code] = {"tag": tag, "error_code": rs.error_code,
                                "error_msg": rs.error_msg, "rows": rows}
        ext_rows = [r for r in rows if r["date"] in EXT]
        say(f"{code}({tag}) err={rs.error_code} rows={len(rows)} "
            f"dates={[r['date'][5:] for r in rows]} ext_isST={[r['isST'] for r in ext_rows]} "
            f"ext_tradestatus={[r['tradestatus'] for r in ext_rows]}")
    bs.logout()
A["elapsed_s"] = round(time.time() - t0, 2)
say(f"通道A elapsed_s={A['elapsed_s']}")

# 一致性核对
chk = {"known_isst_match": 0, "known_isst_total": 0, "known_mismatch": [],
       "ext_close_match": 0, "ext_close_total": 0, "ext_close_maxdiff": 0.0,
       "ext_cells": 0, "ext_isst_nonnull": 0, "ext_amt_nonnull": 0, "ext_turn_nonnull": 0,
       "ext_preclose_nonnull": 0, "ext_rows_by_date": defaultdict(int),
       "ext_isst1_by_date": defaultdict(int)}
for code, tag in SAMPLE:
    sym = code.replace(".", "")
    for r in A["per_stock"].get(code, {}).get("rows", []):
        d = r["date"]; p = panel.get((sym, d))
        if d in ("2026-12-07", "2026-12-08") and p and p["isST"] != "":
            chk["known_isst_total"] += 1
            if r["isST"] == p["isST"]:
                chk["known_isst_match"] += 1
            else:
                chk["known_mismatch"].append([sym, d, p["isST"], r["isST"]])
        if d in EXT:
            chk["ext_cells"] += 1
            chk["ext_rows_by_date"][d] += 1
            chk["ext_isst_nonnull"] += r["isST"] in ("0", "1")
            chk["ext_isst1_by_date"][d] += r["isST"] == "1"
            chk["ext_amt_nonnull"] += r["amount"] not in ("", None)
            chk["ext_turn_nonnull"] += r["turn"] not in ("", None)
            chk["ext_preclose_nonnull"] += r["preclose"] not in ("", None)
            if p and r["close"]:
                chk["ext_close_total"] += 1
                diff = abs(float(r["close"]) - float(p["close"]))
                chk["ext_close_maxdiff"] = max(chk["ext_close_maxdiff"], diff)
                chk["ext_close_match"] += diff < 0.005
chk["ext_rows_by_date"] = dict(chk["ext_rows_by_date"])
chk["ext_isst1_by_date"] = dict(chk["ext_isst1_by_date"])
say(f"已知日isST一致 {chk['known_isst_match']}/{chk['known_isst_total']} mismatch={chk['known_mismatch']}")
say(f"延段样本格 ext_cells={chk['ext_cells']} isST_nonnull={chk['ext_isst_nonnull']} "
    f"amount_nonnull={chk['ext_amt_nonnull']} turn_nonnull={chk['ext_turn_nonnull']} "
    f"preclose_nonnull={chk['ext_preclose_nonnull']}")
say(f"延段逐日行数(样本13只) {chk['ext_rows_by_date']} isST1 {chk['ext_isst1_by_date']}")
say(f"延段close对新浪段一致 {chk['ext_close_match']}/{chk['ext_close_total']} maxdiff={chk['ext_close_maxdiff']}")
res["channelA_baostock"] = {"login_error_code": A["login_error_code"], "elapsed_s": A["elapsed_s"],
                            "checks": chk,
                            "per_stock_rows": {c: A["per_stock"].get(c, {}).get("rows", []) for c, _ in SAMPLE}}

# ---------- 通道B 新浪hq名称（当前状态，非点时） ----------
say("\n== 通道B 新浪hq.sinajs.cn名称ST前缀（当前状态） ==")
B = {"status": None, "names": {}}
try:
    time.sleep(1.0)
    syms = ",".join(c.replace(".", "") for c, _ in SAMPLE)
    req = urllib.request.Request(f"https://hq.sinajs.cn/list={syms}",
                                 headers={"Referer": "https://finance.sina.com.cn",
                                          "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        B["status"] = resp.status; res["network_calls"] += 1
        text = resp.read().decode("gbk", errors="replace")
    for line in text.strip().splitlines():
        # var hq_str_sh600000="名称,今开,...";
        sym = line.split("hq_str_")[1].split("=")[0]
        name = line.split('"')[1].split(",")[0] if '"' in line else ""
        B["names"][sym] = name
    say(f"http={B['status']} names={B['names']}")
except urllib.error.HTTPError as e:
    B["status"] = e.code; res["network_calls"] += 1
    say(f"http={e.code}（403/429即停，不绕过）")
except Exception as e:
    B["status"] = f"error:{type(e).__name__}:{e}"; res["network_calls"] += 1
    say(f"通道B失败 {B['status']}")
# 名称ST标记 vs baostock最新延段isST / 面板12-08
bchk = []
for code, tag in SAMPLE:
    sym = code.replace(".", ""); name = B["names"].get(sym, "")
    name_st = ("ST" in name.upper())
    bs_rows = [r for r in A["per_stock"].get(code, {}).get("rows", []) if r["date"] in EXT]
    bs_latest = bs_rows[-1]["isST"] if bs_rows else None
    p1208 = panel.get((sym, "2026-12-08"), {}).get("isST")
    bchk.append([sym, name, name_st, bs_latest, p1208])
    say(f"B核对 {sym} name={name} nameST={name_st} baostock延段末isST={bs_latest} 面板12-08isST={p1208}")
res["channelB_sina_name"] = {"status": B["status"], "checks": bchk}

# ---------- 通道C 东财push2单探针 ----------
say("\n== 通道C 东财push2单探针（历史已知沙箱阻断，403/429即停） ==")
C = {"status": None}
try:
    time.sleep(1.0)
    url = ("https://push2.eastmoney.com/api/qt/stock/get?secid=1.600000"
           "&fields=f57,f58,f43")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                               "Referer": "https://quote.eastmoney.com/"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        C["status"] = resp.status; res["network_calls"] += 1
        C["body_head"] = resp.read(500).decode("utf-8", errors="replace")
    say(f"http={C['status']} body_head={C.get('body_head','')[:200]}")
except urllib.error.HTTPError as e:
    C["status"] = e.code; res["network_calls"] += 1
    say(f"http={e.code}（停，不绕过、不重试）")
except Exception as e:
    C["status"] = f"error:{type(e).__name__}:{e}"; res["network_calls"] += 1
    say(f"通道C失败 {C['status']}")
res["channelC_eastmoney"] = C

# ---------- 通道D 腾讯qt名称（当前状态） ----------
say("\n== 通道D 腾讯qt.gtimg.cn名称（当前状态） ==")
D = {"status": None, "names": {}}
try:
    time.sleep(1.0)
    syms = ",".join(c.replace(".", "") for c, _ in SAMPLE)
    req = urllib.request.Request(f"https://qt.gtimg.cn/q={syms}",
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        D["status"] = resp.status; res["network_calls"] += 1
        text = resp.read().decode("gbk", errors="replace")
    for line in text.strip().splitlines():
        sym = line.split("v_")[1].split("=")[0]
        D["names"][sym] = line.split('"')[1].split("~")[1]
    say(f"http={D['status']} names={D['names']}")
    agree = sum(1 for k, v in D["names"].items() if B["names"].get(k) == v)
    say(f"腾讯/新浪名称一致 {agree}/{len(D['names'])}")
    D["agree_with_sina"] = [agree, len(D["names"])]
except urllib.error.HTTPError as e:
    D["status"] = e.code; res["network_calls"] += 1; say(f"http={e.code}（停）")
except Exception as e:
    D["status"] = f"error:{type(e).__name__}:{e}"; res["network_calls"] += 1
    say(f"通道D失败 {D['status']}")
res["channelD_tencent_name"] = D

# ---------- 通道E 新浪Market_Center（当前日amount/turnoverratio/name） ----------
say("\n== 通道E 新浪Market_Center.getHQNodeData（当前日快照） ==")
E = {"status": None}
try:
    time.sleep(1.0)
    url = ("https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           "Market_Center.getHQNodeData?page=1&num=5&sort=symbol&asc=1&node=hs_a&symbol=&_s_r_a=page")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                               "Referer": "https://finance.sina.com.cn"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        E["status"] = resp.status; res["network_calls"] += 1
        rows_e = json.loads(resp.read().decode("gbk", errors="replace"))
    E["sample_fields"] = sorted(rows_e[0].keys()) if rows_e else []
    E["sample"] = rows_e[:2]
    say(f"http={E['status']} fields={E['sample_fields']}")
    say(f"sample0={rows_e[0] if rows_e else None}")
except urllib.error.HTTPError as e:
    E["status"] = e.code; res["network_calls"] += 1; say(f"http={e.code}（停）")
except Exception as e:
    E["status"] = f"error:{type(e).__name__}:{e}"; res["network_calls"] += 1
    say(f"通道E失败 {E['status']}")
res["channelE_sina_marketcenter"] = E

# ---------- 通道F 巨潮公告事件（戴帽/摘帽枚举，seDate=公告日） ----------
say("\n== 通道F 巨潮hisAnnouncement风险警示事件 2026-12-08~14 ==")
import urllib.parse
F = {}
for kw in ["实施退市风险警示", "撤销退市风险警示", "实施其他风险警示", "撤销其他风险警示"]:
    for col in ["szse", "sse"]:
        time.sleep(1.0)
        try:
            data = urllib.parse.urlencode(
                {"pageNum": 1, "pageSize": 30, "column": col, "tabName": "fulltext",
                 "plate": "", "stock": "", "searchkey": kw, "secid": "", "category": "",
                 "trade": "", "seDate": "2026-12-08~2026-12-14", "sortName": "",
                 "sortType": "", "isHLtitle": "true"}).encode()
            req = urllib.request.Request(
                "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data,
                headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/",
                         "Content-Type": "application/x-www-form-urlencoded"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                status = resp.status; res["network_calls"] += 1
                payload = json.loads(resp.read().decode("utf-8", errors="replace"))
            anns = payload.get("announcements") or []
            items = [[a.get("secCode"), a.get("secName"),
                      (a.get("announcementTitle") or "").replace("<em>", "").replace("</em>", ""),
                      a.get("adjunctUrl")] for a in anns]
            F[f"{kw}|{col}"] = {"status": status,
                                "totalRecordNum": payload.get("totalRecordNum"), "items": items}
            say(f"{kw} col={col} http={status} total={payload.get('totalRecordNum')} items={items}")
        except urllib.error.HTTPError as e:
            F[f"{kw}|{col}"] = {"status": e.code}; res["network_calls"] += 1
            say(f"{kw} col={col} http={e.code}（停该通道）")
        except Exception as e:
            F[f"{kw}|{col}"] = {"status": f"error:{type(e).__name__}:{e}"}
            res["network_calls"] += 1; say(f"{kw} col={col} 失败 {e}")
res["channelF_cninfo"] = F
# 事件股面板行 + 当前名称核对
say("\n事件股面板行(12-07..14)与当前名称:")
ev = ["sh603778", "sz002305", "sh600735", "sh600818", "sh688130", "sz300167"]
import gzip as _gz
evrows = {}
if os.path.exists(PANEL):
    with _gz.open(PANEL, "rt") as f:
        for row in csv.DictReader(f):
            if row["date"] >= "2026-12-07" and row["symbol"] in ev:
                evrows.setdefault(row["symbol"], []).append(
                    [row["date"], row["close"], row["isST"]])
for sym in ev:
    say(f"{sym} panel_rows={evrows.get(sym, [])}")
try:
    time.sleep(1.0)
    req = urllib.request.Request("https://hq.sinajs.cn/list=" + ",".join(ev),
                                 headers={"Referer": "https://finance.sina.com.cn",
                                          "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        res["network_calls"] += 1
        text = resp.read().decode("gbk", errors="replace")
    evnames = {}
    for line in text.strip().splitlines():
        sym = line.split("hq_str_")[1].split("=")[0]
        evnames[sym] = line.split('"')[1].split(",")[0] if '"' in line else ""
    say(f"事件股当前名称 http=200 {evnames}")
    res["event_stock_names"] = evnames
except Exception as e:
    say(f"事件股名称失败 {type(e).__name__}:{e}"); res["event_stock_names"] = None
res["event_stock_panel_rows"] = evrows

say(f"\nnetwork_calls={res['network_calls']} formal_pass=0")
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as f:
    f.write("\n".join(log) + "\n")
say("WROTE output.txt results.json")
