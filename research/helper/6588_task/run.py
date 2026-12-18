
from datetime import datetime
NOW=datetime(2026,12,18,11,48)
# line: (trigger, latest_review, action_if_untriggered)
TABLE={
 "62":("isST源过验收且单写者授权落定","2026-12-25 16:40","只记触发未现，顺延7日再复核，不手工落行不回填"),
 "548":("2027-04-01四月窗开启且新鲜披露源接通","2027-03-01 09:00","进入备账复核；窗前不查源不跑收益"),
 "632":("isST解封且日更增持公告源接通","2026-12-25 16:40","只记触发未现，顺延7日再复核，不逐轮查源"),
 "W4":("isST解封后首个可判日","2026-12-25 16:40","只记触发未现，顺延7日再复核，判别维持0/50"),
 "96项":("dispatch接通且fetch修复、dates变厚","2026-12-18 16:45","16:45后首查一次；未变厚记积累1/20，次交易日16:45再查"),
 "评分榜":("2026-12-21版次采集","2026-12-21 15:00","15:00判定点查在册/缺版，旧版不沿用"),
}
ok=0
for line,(trig,latest,act) in TABLE.items():
    dt=datetime.strptime(latest,"%Y-%m-%d %H:%M")
    p=bool(trig and act) and dt>NOW; ok+=p
    print(f"[{'PASS' if p else 'FAIL'}] {line} 触发={trig} 最迟复核={latest} 未触发={act}")
assert set(TABLE)=={"62","548","632","W4","96项","评分榜"}
print("规则: 到期只查触发事件有无并留痕一行；未触发按表顺延，禁逐轮实查/手工落行/沿用旧版")
print(f"6588 六线静默到期复核表合成校验 {ok}/6，只列时点不实查")
print("formal_pass=0"); assert ok==6
