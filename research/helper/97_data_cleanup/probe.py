#!/usr/bin/env python3
"""HELPER_TODO #97 数据卡点清仓: 四线公开源现状各探一次(无重试,403/429停记不绕).

A 北向季度快照: 东财 datacenter RPT_MUTUAL_STOCK_NORTHSTA INTERVAL_TYPE=2 (17/51 同端点)
B 回购三字段 / C 激励两字段 / D 公告方向: 巨潮 hisAnnouncement 公开查询各1次,
   只验公告正文附件(adjunctUrl)是否可达——三线缺的都是正文字段,正文可达=解析路径存在,
   不等于字段已补齐(覆盖率未核实,须按 report.md 门槛另行验收).
83/85 按工单直接关闭,不再探(证据见 83/85 report).
复跑: python3 research/helper/97_data_cleanup/probe.py
"""
import json, time
import requests

UA = {"User-Agent": "Mozilla/5.0"}
out = {}

def record(line, **kw):
    out[line] = kw
    print(line, json.dumps(kw, ensure_ascii=False))

# A 北向季度
try:
    r = requests.get("https://datacenter-web.eastmoney.com/api/data/v1/get",
                     headers={**UA, "Referer": "https://data.eastmoney.com/"}, timeout=30,
                     params=dict(reportName="RPT_MUTUAL_STOCK_NORTHSTA", columns="ALL",
                                 filter='(INTERVAL_TYPE="2")', pageNumber=1, pageSize=5,
                                 sortColumns="TRADE_DATE,SECURITY_CODE", sortTypes="-1,-1",
                                 source="WEB", client="WEB"))
    j = r.json(); res = j.get("result") or {}
    record("A_north_quarterly", http=r.status_code, success=j.get("success"),
           code=j.get("code"), message=j.get("message"),
           rows_page=len(res.get("data") or []), count=res.get("count"))
except Exception as e:
    record("A_north_quarterly", error=f"{type(e).__name__}: {str(e)[:200]}")

# B/C/D 巨潮公告查询(正文附件可达性)
for line, key in [("B_buyback_body", "回购股份方案"),
                  ("C_incentive_body", "股权激励计划草案"),
                  ("D_forecast_body", "业绩预告")]:
    time.sleep(1)
    try:
        r = requests.post("http://www.cninfo.com.cn/new/hisAnnouncement/query",
                          headers={**UA, "Referer": "http://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search"},
                          timeout=30,
                          data=dict(pageNum=1, pageSize=5, column="szse", tabName="fulltext",
                                    plate="", stock="", searchkey=key, secid="",
                                    category="", trade="", seDate="2026-11-01~2026-12-11",
                                    sortName="", sortType="", isHLtitle="true"))
        if r.status_code in (403, 429):
            record(line, http=r.status_code, note="STOP_403_429_no_retry")
            continue
        j = r.json(); anns = j.get("announcements") or []
        record(line, http=r.status_code, total=j.get("totalAnnouncement"),
               rows_page=len(anns),
               adjunct_urls=[a.get("adjunctUrl") for a in anns[:2]],
               titles=[(a.get("announcementTitle") or "")[:40] for a in anns[:2]])
    except Exception as e:
        record(line, error=f"{type(e).__name__}: {str(e)[:200]}")

print("SUMMARY", json.dumps(out, ensure_ascii=False))
