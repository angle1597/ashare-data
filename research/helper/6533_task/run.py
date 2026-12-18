#!/usr/bin/env python3
"""HELPER 6533: scoreboard exclusion-list daily accumulation ledger, first build.
Mechanism: low-score first-board exclusion list cannot be carried across days
(6528: 12-16 vs 12-18 <60 mainboard overlap 1/26), so each edition must be
logged day by day. Ledger rows: edition date / T day / rows / <60 / <60
mainboard / overlap vs previous on-file edition / status (on-file/missing).
Sources: 12-16 board = research/helper/4647_topic/output.txt (T=2026-12-15,
42 rows); 12-18 board = local score-board-20261218.md collected 2026-12-18
09:08-09:09 (T=2026-12-17, 50 rows); 12-17 edition missing, never backfilled.
Guard same as 6522: date-level append-only; replay / same-day edit / missing-
day backfill / future date / before decision time all rejected (tested on a
copy). Decision time = edition day ~09:00 board update (12-18 edition
collected 09:08-09:09); a row may only be appended after that.
Composition only, no returns; score = exclusion only, never a buy signal."""
import csv, io, os
B1216=[(1,'镇海股份','603637',75),(2,'利仁科技','001259',74),(3,'贵州燃气','600903',73),(4,'新筑股份','002480',71.5),(5,'电科芯片','600877',70.5),(6,'大港股份','002077',70),(7,'德龙汇能','000593',69),(8,'福莱新材','605488',69),(9,'诚邦股份','603316',68),(10,'赛力斯','601127',67.5),(11,'浙江荣泰','603119',67),(12,'华昌达','300278',65.5),(13,'华之杰','603400',63),(14,'上海洗霸','603200',62.5),(15,'万向钱潮','000559',59),(16,'紫竹高科','002058',56),(17,'兆威机电','003021',56),(18,'汉马科技','600375',55),(19,'兴业科技','002674',53),(20,'上海贝岭','600171',53),(21,'巨轮智能','002031',52.5),(22,'通达动力','002576',52),(23,'铁流股份','603926',51),(24,'广宇集团','002133',50.5),(25,'首开股份','600376',50.5),(26,'先导基电','600641',50),(27,'华新精科','603370',50),(28,'中旗新材','001212',49.5),(29,'大有能源','600403',49.5),(30,'南宁百货','600712',48.5),(31,'中恒电气','002364',48),(32,'华阳智能','301502',48),(33,'尚水智能','301513',48),(34,'德昌股份','605555',48),(35,'中重科技','603135',47),(36,'海马汽车','000572',46.5),(37,'快克智能','603203',46),(38,'春兰股份','600854',45),(39,'大连热电','600719',42.5),(40,'法尔胜','000890',41.5),(41,'电子城','600658',39.5),(42,'*ST美丽','000010',31.5)]
B1218=[(1, '华菱线缆', '001208', 74.0), (2, '茂硕电源', '002660', 71.5), (3, '粤宏远Ａ', '000573', 68.0), (4, '千里科技', '601777', 67.0), (5, '国光电器', '002045', 65.5), (6, '新大正', '002968', 63.0), (7, '生物股份', '600201', 62.0), (8, '天龙股份', '603266', 60.0), (9, '秦安股份', '603758', 59.0), (10, '魅视科技', '001229', 58.0), (11, '惠威科技', '002888', 58.0), (12, '金杨精密', '301210', 57.0), (13, '北特科技', '603009', 57.0), (14, '鹿山新材', '603051', 57.0), (15, 'ST新元', '300472', 56.5), (16, '中广核技', '000881', 56.0), (17, '新亚电缆', '001382', 56.0), (18, '安妮股份', '002235', 56.0), (19, '电科网安', '002268', 56.0), (20, '美格智能', '002881', 56.0), (21, '嘉美包装', '002969', 56.0), (22, '超研股份', '301602', 56.0), (23, '电科数字', '600850', 56.0), (24, '慧为智能', '920876', 56.0), (25, '中安科', '600654', 55.0), (26, '电科芯片', '600877', 54.5), (27, '汇源通信', '000586', 53.5), (28, '三羊马', '001317', 53.0), (29, '海能达', '002583', 53.0), (30, '海洋王', '002724', 53.0), (31, '祖名股份', '003030', 53.0), (32, '百利电气', '600468', 53.0), (33, '迪生力', '603335', 53.0), (34, '思特奇', '300608', 52.5), (35, '天奥电子', '002935', 52.0), (36, '兰石重装', '603169', 51.5), (37, '国机通用', '600444', 51.0), (38, '襄阳轴承', '000678', 50.5), (39, '太极股份', '002368', 50.5), (40, '新华百货', '600785', 50.0), (41, '华之杰', '603400', 50.0), (42, '广和通', '300638', 49.0), (43, '青海春天', '600381', 48.5), (44, '三星新材', '603578', 48.5), (45, '鸣志电器', '603728', 48.0), (46, '东方通信', '600776', 47.0), (47, '首开股份', '600376', 43.5), (48, '证通电子', '002197', 43.0), (49, '二六三', '002467', 38.0), (50, '*ST宝馨', '002514', 32.5)]
def is_main(c): return c[:3] in ("600","601","603","605","000","001","002","003")
def excl(board): return {c:(n,s) for _,n,c,s in board if s<60 and is_main(c)}
def stats(board): return len(board), sum(s<60 for *_,s in board), len(excl(board))
a,b=excl(B1216),excl(B1218)
ov=sorted(set(a)&set(b)); new=sorted(set(b)-set(a)); out=sorted(set(a)-set(b))
r16=stats(B1216); r18=stats(B1218)
HEADER=["版次日期","T日","行数","<60","<60主板","与上一在册版重叠","状态","备注"]
ROWS=[
 ["2026-12-16","2026-12-15",*r16,"","在册","首版在册;无上一在册版,重叠不适用"],
 ["2026-12-17","","","","","","缺版","本地无此版,不补采不回填;T日/计数未核实留空"],
 ["2026-12-18","2026-12-17",*r18,len(ov),"在册",
  f"重叠{ov[0]}首开股份;新增{len(new)}退出{len(out)}(对12-16版,间隔一版)"],
]
buf=io.StringIO(); w=csv.writer(buf,lineterminator="\n"); w.writerow(HEADER); w.writerows(ROWS)
ledger=buf.getvalue()
# first-build write: refuse to overwrite a ledger that already differs (append-only)
path=os.path.join(os.path.dirname(os.path.abspath(__file__)),"scoreboard_ledger.csv")
if os.path.exists(path) and open(path,encoding="utf-8").read()!=ledger:
    print("ledger_exists_differs=REFUSE_OVERWRITE_append_only_use_append_row_guard")
else:
    open(path,"w",encoding="utf-8").write(ledger)
    print("ledger_written=scoreboard_ledger.csv rows=3 (2 on-file + 1 missing)")
for r in ROWS: print("ledger_row="+",".join(str(x) for x in r))
print(f"edition_1216 rows={r16[0]} lt60={r16[1]} lt60_mainboard={r16[2]}")
print(f"edition_1218 rows={r18[0]} lt60={r18[1]} lt60_mainboard={r18[2]}")
print("edition_1217=missing_no_backfill")
print(f"overlap_vs_prev_onfile={len(ov)} code={ov[0]} new={len(new)} exited={len(out)}")
# --- guard (same as 6522), tested on a copy only; real ledger untouched ---
def guard(rows,new_date,today,decision_time_ok=True):
    dates=[r[0] for r in rows]; status={r[0]:r[6] for r in rows}
    if status.get(new_date)=="缺版": return "REJECT missing_day_backfill(no-backfill)"
    if new_date in dates: return "REJECT duplicate_date(replay/same-day-edit)"
    if new_date < max(dates): return "REJECT backfill_before_last_date"
    if new_date > today: return "REJECT future_date"
    if not decision_time_ok: return "REJECT before_decision_time(edition-day ~09:00 board update)"
    return "ACCEPT append"
tests=[
 ("replay_existing_1218","2026-12-18","2026-12-18",True),
 ("same_day_edit_1216","2026-12-16","2026-12-18",True),
 ("backfill_missing_1217","2026-12-17","2026-12-18",True),
 ("future_date_1221","2026-12-21","2026-12-18",True),
 ("before_decision_time_1221","2026-12-21","2026-12-21",False),
 ("valid_next_1221","2026-12-21","2026-12-21",True),
]
for name,d,t,ok in tests: print(name,guard(ROWS,d,t,ok))
old=ledger.encode()
newb=old+"2026-12-21,2026-12-18,,,,,在册,copy-test-only\n".encode()
print("prefix_property=",newb.startswith(old),"old_bytes=",len(old),"new_bytes=",len(newb))
print("note=guard tested on copy only; ledger file untouched by tests; daily appends must pass guard(), no in-place edit path")
print("use=exclusion_only_never_buy_signal returns_not_run")
print("formal_pass=0")
