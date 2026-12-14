# 2699 冷门纸面到期与退出预登记:读2685账本13只对账信号,按canonical冷门口径
# (2376/2394:入场t开盘、持10日、t+10收盘卖、跌停封死/停牌顺延)逐笔算到期日。
# 不看未来收益、不改账本口径;到期日为工作日推算,核对时以实际交易日历/面板为准。
import json, os, datetime as dt

# 2685账本快照(signal,sym,exec_date,entry_open_panel);本地有results.json时以其为准并断言一致
SNAP=[("2026-12-03","sz001234","2026-12-04",20.23),("2026-12-03","sz002942","2026-12-04",14.15),
("2026-12-08","sz001234","2026-12-09",20.00),("2026-12-09","sh603900","2026-12-10",4.86),
("2026-12-09","sz001234","2026-12-10",19.75),("2026-12-09","sz002999","2026-12-10",5.13),
("2026-12-10","sh603378","2026-12-11",3.60),("2026-12-10","sz002743","2026-12-11",3.53),
("2026-12-10","sz002816","2026-12-11",14.65),("2026-12-11","sh603378","2026-12-14",3.58),
("2026-12-11","sz001234","2026-12-14",20.53),("2026-12-11","sz002743","2026-12-14",3.60),
("2026-12-11","sz002816","2026-12-14",14.82)]
for cand in [os.path.expanduser("~/workspace/helper2685/results.json"),
             os.path.join(os.path.dirname(__file__),"..","2685_topic","results.json")]:
    if os.path.exists(cand):
        rows=json.load(open(cand))["recon_rows"]
        got=[(r["signal"],r["sym"],r["exec_date"],r["entry_open_panel"]) for r in rows]
        assert got==SNAP, (cand,got)
        print(f"source={cand} rows={len(rows)} snapshot_assert=OK")
        break
else:
    print("source=embedded_snapshot(2685) rows=13 未核实本地账本文件")

def add_wd(d,n):
    while n:
        d+=dt.timedelta(days=1)
        if d.weekday()<5: n-=1
    return d

print("idx signal sym entry_t entry_open t+1_sellable expiry_t+10_close check_timing defer_rule")
from collections import Counter
expiries=[]
for k,(sig,sym,ex,op) in enumerate(SNAP,1):
    t=dt.date.fromisoformat(ex); exp=add_wd(t,10); expiries.append(exp.isoformat())
    print(k,sig,sym,ex,f"{op:.2f}",add_wd(t,1).isoformat(),exp.isoformat(),
          "到期日收盘后数据落盘核对","停牌/无量或跌停封死(R<=-9.5%且收<=低*1.001)顺延至下一交易日收盘,逐日复核")
print("expiry_counts",dict(sorted(Counter(expiries).items())))
print("n=13 realized=0 trials=1(预登记,零调参) future_returns_read=0")
