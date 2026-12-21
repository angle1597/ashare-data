#!/usr/bin/env python3
"""7163: 2026-12-21 limit-up board postclose intake check (read-only).
Board line landed 21:03 CST, after 7162 DAILY final (21:00); verify its
internal arithmetic and cross-check mainboard daily file. No order/ledger.
Usage: python run.py [limitup_board_daily_md] [main_csv_gz]
"""
import csv, gzip, os, re, sys, datetime
tz = datetime.timezone(datetime.timedelta(hours=8))
board_f = sys.argv[1] if len(sys.argv)>1 else os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/limitup-board-daily.md")
main_f = sys.argv[2] if len(sys.argv)>2 else os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
print("snapshot_cst", datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
lines=[l for l in open(board_f).read().splitlines() if l.startswith("2026-12-21")]
print("board_lines_1221", len(lines))
l=lines[-1]
def num(pat):
    m=re.search(pat,l); return float(m.group(1)) if m else None
up,up_st,broken,seal,down = num(r"涨停(\d+)"),num(r"含ST(\d+)"),num(r"炸板(\d+)"),num(r"封板率([\d.]+)%"),num(r"跌停(\d+)")
tiers=[int(x) for x in re.search(r"档位A(\d+) B(\d+) C(\d+) D(\d+) E(\d+)",l).groups()]
print(f"board_up={up:.0f} up_st={up_st:.0f} broken={broken:.0f} seal_pct={seal} down={down:.0f}")
print(f"seal_recalc={up/(up+broken)*100:.1f} tiers={tiers} tiers_sum={sum(tiers)}")
print(f"panic_R3_down_lt50={down<50}")
top5=re.findall(r"Top5 (.+?)；回避",l)[0]
codes=re.findall(r"(\d{6})",top5); print("top5_codes",codes)
rows={}
with gzip.open(main_f,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"] in ("2026-12-18","2026-12-21"):
            rows.setdefault(r["code"],{})[r["date"]]=r
lim=dn=0
for c,d in rows.items():
    if len(d)==2:
        pct=float(d["2026-12-21"]["close"])/float(d["2026-12-18"]["close"])-1
        lim+=pct>=0.098; dn+=pct<=-0.098
print(f"mainboard_rows1221={sum(1 for d in rows.values() if '2026-12-21' in d)} mainboard_up_ge9.8pct={lim} mainboard_down_le-9.8pct={dn}")
for c in codes+["002045"]:
    d=rows[c]; pc=float(d["2026-12-18"]["close"]); r=d["2026-12-21"]
    print(f"{c} close1221={r['close']} high={r['high']} pct={(float(r['close'])/pc-1)*100:.2f} turnover={r['turnover']} isST={r['isST']}")
ok = len(lines)==1 and abs(up/(up+broken)*100-seal)<0.05 and sum(tiers)==up
print("verdict=BOARD_INTAKE_OK formal_pass=0" if ok else "verdict=MISMATCH formal_pass=0")
print("note: board is all-market, mainboard recount is subset cross-check only; non-mainboard remainder unverified; no chase signal, no order")
