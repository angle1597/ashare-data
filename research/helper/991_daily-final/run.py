#!/usr/bin/env python3
r"""991 DAILY_20261212终版更新: 计数口径=HELPER_TODO编号行(^\d+\.)打勾/当日打勾;
977-990结论并入DAILY终版节, 正式过线0, 卡点与12-13的124触发. trials=1只汇总.
可复跑: python3 ~/workspace/helper991/run.py (读本地todo快照路径由环境变量TODO_MD指定,
缺省 /tmp/todo5.json 的content; 快照为2026-12-12 20:34拉取, 987-991打勾后计数+5)."""
import json, re, os
p=os.environ.get('TODO_MD','/tmp/todo5.json')
raw=open(p).read()
try: todo=json.loads(raw)['content']
except Exception: todo=raw
lines=todo.splitlines()
num=[l for l in lines if re.match(r'\d+\.',l)]
checked=[l for l in num if '✅' in l]
today=[l for l in num if '✅ 2026-12-12' in l]
unchecked=[int(l.split('.')[0]) for l in num if '✅' not in l]
print(f"COUNT991 snapshot numbered={len(num)} checked={len(checked)} today={len(today)} unchecked={unchecked}")
# 987-990已交付待打勾, 991本项; 打勾后:
print(f"COUNT991 after_mark_987_991 numbered={len(num)} checked={len(checked)+5} today={len(today)+5} unchecked={ [x for x in unchecked if x not in (987,988,989,990,991)] }")
assert len(num)==991 and len(checked)==973 and len(today)==830
assert [x for x in unchecked if x not in (987,988,989,990,991)]==[3,5,17,39,41,51,92,94,96,99,100,124,549]
print("PASS991 formal_pass=0 blocked=[3,5,17,39,41,51,92,94,96,99,100,124,549] next_trigger=124@2026-12-13")
print("trials=1 summary only, no new backtest; P2 anchors cited from 977-990 reports")
