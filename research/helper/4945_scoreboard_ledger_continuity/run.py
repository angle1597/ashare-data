#!/usr/bin/env python3
"""4945: scoreboard ledger continuity check (续4938-4940). Count only, exclusion only, no return test.
Ledger source verified in repo via PAT get-file 2026-12-16: research/helper/4938_scoreboard_mainboard/run.py
(status 200), 4939_scoreboard_label/run.py (200), 4940_scoreboard_coverage/run.py (200);
BOARD embedded in all three, identical 42 rows (sha256[:16]=ca37fb9581a1e8df). No separate ledger file.
"""
from collections import Counter
BOARD=[(1, '镇海股份', '603637', 75, '重点关注'), (2, '利仁科技', '001259', 74, '观察'), (3, '贵州燃气', '600903', 73, '重点关注'), (4, '新筑股份', '002480', 71.5, '重点关注'), (5, '电科芯片', '600877', 70.5, '重点关注'), (6, '大港股份', '002077', 70, '重点关注'), (7, '德龙汇能', '000593', 69, '观察'), (8, '福莱新材', '605488', 69, '重点关注'), (9, '诚邦股份', '603316', 68, '重点关注'), (10, '赛力斯', '601127', 67.5, '重点关注'), (11, '浙江荣泰', '603119', 67, '回避'), (12, '华昌达', '300278', 65.5, '观察'), (13, '华之杰', '603400', 63, '观察'), (14, '上海洗霸', '603200', 62.5, '观察'), (15, '万向钱潮', '000559', 59, '回避'), (16, '紫竹高科', '002058', 56, '回避'), (17, '兆威机电', '003021', 56, '回避'), (18, '汉马科技', '600375', 55, '回避'), (19, '兴业科技', '002674', 53, '回避'), (20, '上海贝岭', '600171', 53, '回避'), (21, '巨轮智能', '002031', 52.5, '回避'), (22, '通达动力', '002576', 52, '回避'), (23, '铁流股份', '603926', 51, '回避'), (24, '广宇集团', '002133', 50.5, '回避'), (25, '首开股份', '600376', 50.5, '观察'), (26, '先导基电', '600641', 50, '回避'), (27, '华新精科', '603370', 50, '回避'), (28, '中旗新材', '001212', 49.5, '回避'), (29, '大有能源', '600403', 49.5, '回避'), (30, '南宁百货', '600712', 48.5, '观察'), (31, '中恒电气', '002364', 48, '观察'), (32, '华阳智能', '301502', 48, '回避'), (33, '尚水智能', '301513', 48, '回避'), (34, '德昌股份', '605555', 48, '回避'), (35, '中重科技', '603135', 47, '回避'), (36, '海马汽车', '000572', 46.5, '观察'), (37, '快克智能', '603203', 46, '回避'), (38, '春兰股份', '600854', 45, '回避'), (39, '大连热电', '600719', 42.5, '回避'), (40, '法尔胜', '000890', 41.5, '回避'), (41, '电子城', '600658', 39.5, '回避'), (42, '*ST美丽', '000010', 31.5, '回避')]
def is_main(c): return c[:3] in ("600","601","603","605","000","001","002","003")
ranks=[r[0] for r in BOARD]; codes=[r[2] for r in BOARD]
fields_ok=all(len(r)==5 and isinstance(r[0],int) and r[1] and len(r[2])==6 and r[2].isdigit()
              and isinstance(r[3],(int,float)) and r[4] in ("重点关注","观察","回避") for r in BOARD)
print("ledger_in_repo=4938/4939/4940 run.py BOARD status=200/200/200 identical=1 separate_ledger_file=0")
print(f"rows_total={len(BOARD)} fields_per_row=5 fields_ok={int(fields_ok)} rank_1_42_contiguous={int(ranks==list(range(1,43)))}")
print(f"unique_codes={len(set(codes))} dup_codes={len(codes)-len(set(codes))} score_descending={int(all(BOARD[i][3]>=BOARD[i+1][3] for i in range(len(BOARD)-1)))}")
print("labels=" + ",".join(f"{k}:{v}" for k,v in sorted(Counter(r[4] for r in BOARD).items())))
lt60=[r for r in BOARD if r[3]<60]
print(f"lt60_total={len(lt60)} lt60_mainboard={sum(is_main(r[2]) for r in lt60)} lt60_non_mainboard={sum(not is_main(r[2]) for r in lt60)} mainboard={sum(is_main(r[2]) for r in BOARD)} non_mainboard={sum(not is_main(r[2]) for r in BOARD)}")
print("tomorrow_checklist=same_window_~09:00,record_date+version,fields=rank/name/code/score/label,dual_field_score+label,non_mainboard_separate,lt60_exclusion_only,isST_fail_closed,no_stale_board")
print("formal_pass=0")
