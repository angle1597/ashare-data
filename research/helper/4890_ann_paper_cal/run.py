#!/usr/bin/env python3
"""4890: 公告窄门3组纸面跟踪日历与可记账判定 (续4881/4885). 不测收益."""
import csv, gzip
from collections import defaultdict
from pathlib import Path

DATA = Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
CODES = ["001239", "001365", "002146"]
ENTRY = "2026-12-08"
HOLD = 10
TODAY = "2026-12-16"  # 盘前, 无12-16日线(任务给定)

def missing(v): return v is None or str(v).strip() == ""

rows = defaultdict(list)
all_dates = set()
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    fields = r.fieldnames
    for row in r:
        if row["date"] >= ENTRY:
            all_dates.add(row["date"])
        if row["code"] in CODES and row["date"] >= ENTRY:
            rows[row["code"]].append(row)

print("=== 4890 公告窄门3组纸面跟踪日历与可记账判定 ===")
print(f"data={DATA}")
print(f"fields={fields}")
print(f"entry={ENTRY} hold_trading_days={HOLD} today={TODAY} (盘前)")
print(f"local_daily_dates>={ENTRY}: {sorted(all_dates)}")
print(f"max_date_in_file>={ENTRY}: {max(all_dates) if all_dates else 'NONE'}")
print()
print("--- 漏斗: 逐组逐日 (行存在/isST缺失/amount缺失/close在场) ---")
summary = {}
for code in CODES:
    rs = sorted(rows[code], key=lambda x: x["date"])
    entry_rows = [x for x in rs if x["date"] == ENTRY]
    post = [x for x in rs if x["date"] > ENTRY]
    print(f"[{code}] rows>={ENTRY}={len(rs)} entry_rows={len(entry_rows)} post_entry_rows={len(post)}")
    for x in rs:
        print(f"  {x['date']} row=1 isST={'MISSING' if missing(x['isST']) else x['isST']} "
              f"amount={'MISSING' if missing(x['amount']) else 'present'} "
              f"turnover={'MISSING' if missing(x['turnover']) else 'present'} "
              f"close={'present' if not missing(x['close']) else 'MISSING'} source={x['source']}")
    e_isst_miss = sum(missing(x["isST"]) for x in entry_rows)
    e_amt_miss = sum(missing(x["amount"]) for x in entry_rows)
    p_isst_miss = sum(missing(x["isST"]) for x in post)
    p_amt_miss = sum(missing(x["amount"]) for x in post)
    p_close = sum(not missing(x["close"]) for x in post)
    # 已走持有日: 以日线实际有行日期为准, 入场后交易日数
    elapsed_post = len({x["date"] for x in post})
    elapsed_incl = len({x["date"] for x in rs})  # 含入场日
    # fail-closed: 入场后任一持有日 isST/amount 缺失 -> 不可记账
    bookable = (len(entry_rows) == 1 and e_isst_miss == 0 and e_amt_miss == 0
                and p_isst_miss == 0 and p_amt_miss == 0 and p_close == len(post) and len(post) > 0)
    summary[code] = dict(entry=len(entry_rows), post=len(post), elapsed_post=elapsed_post,
                         elapsed_incl=elapsed_incl, e_isst_miss=e_isst_miss, e_amt_miss=e_amt_miss,
                         p_isst_miss=p_isst_miss, p_amt_miss=p_amt_miss, p_close=p_close,
                         bookable=bookable)
    print(f"  -> elapsed_post_entry_trading_days={elapsed_post} elapsed_incl_entry={elapsed_incl} "
          f"remaining_if_exit_is_10th_post_entry_day={HOLD-elapsed_post} "
          f"remaining_if_exit_is_10th_day_incl_entry={HOLD-elapsed_incl}")
    print(f"  -> entry_isST_missing={e_isst_miss}/{len(entry_rows)} entry_amount_missing={e_amt_miss}/{len(entry_rows)} "
          f"post_isST_missing={p_isst_miss}/{len(post)} post_amount_missing={p_amt_miss}/{len(post)} "
          f"post_close_present={p_close}/{len(post)}")
    print(f"  -> bookable={'YES' if bookable else 'NO'} reason="
          f"{'complete' if bookable else 'fail-closed: post-entry isST/amount missing, cannot verify non-ST/liquidity; close presence alone insufficient'}")
    print()

tot_post = sum(s["post"] for s in summary.values())
tot_p_isst = sum(s["p_isst_miss"] for s in summary.values())
tot_p_amt = sum(s["p_amt_miss"] for s in summary.values())
tot_p_close = sum(s["p_close"] for s in summary.values())
tot_entry = sum(s["entry"] for s in summary.values())
print("--- 汇总 ---")
print(f"groups=3 entry_rows_total={tot_entry}/3 post_entry_rows_total={tot_post} (3组x每组{tot_post//3 if tot_post else 0})")
print(f"post_entry_isST_missing={tot_p_isst}/{tot_post} post_entry_amount_missing={tot_p_amt}/{tot_post} post_entry_close_present={tot_p_close}/{tot_post}")
print(f"isST_coverage_post_entry={(tot_post-tot_p_isst)}/{tot_post} amount_coverage_post_entry={(tot_post-tot_p_amt)}/{tot_post}")
print(f"elapsed_post_entry_days_per_group={[summary[c]['elapsed_post'] for c in CODES]}")
print(f"bookable_groups={sum(s['bookable'] for s in summary.values())}/3")
print("exit_date: UNVERIFIED - future trading calendar has no local source in daily file; "
      "do NOT infer by weekday; exit day cannot be fixed as verified until those dates have rows")
print("paper_NAV_bookable: NO (all 3 groups fail-closed) ; paper_HOLD_0/30 unchanged per 4885 background")
print("returns_tested: NO ; formal_pass=0 ; paper_only=YES")

# 自检断言 (与4885背景一致性, 若数据回填则此处会响亮失败而非静默改口径)
assert fields == ['date','code','symbol','open','high','low','close','volume','amount','prev_close','isST','turnover','source'], fields
assert tot_entry == 3, tot_entry
assert all(summary[c]["elapsed_post"] == 5 for c in CODES), summary
assert tot_post == 15 and tot_p_isst == 15 and tot_p_amt == 15 and tot_p_close == 15, (tot_post, tot_p_isst, tot_p_amt, tot_p_close)
assert sum(s["bookable"] for s in summary.values()) == 0
assert max(all_dates) == "2026-12-15", max(all_dates)
print("ASSERTIONS: PASS")
