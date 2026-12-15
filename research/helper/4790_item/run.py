# 4790 公告盘中披露signal_date处置预注册(续4785):09:30-15:00盘中披露合成例并集日历入场判定冻结
# 为何可能10日涨50%:公告催化若带来真实买方/强制流,披露后首个可交易时点入场才可能吃到重估;盘中披露当日已部分定价且T+1下当日买入次日才可卖,故冻结为次一交易日入场,不测收益。
# 并集日历沿4775/4780:1505日;此处合成小日历演练判定逻辑,真实并集日历文件未改。
cal=["2026-12-14","2026-12-15","2026-12-16","2026-12-17"]  # 合成演练日历(周一至周四示意)
def signal_date(day,hhmm):
    # 盘前(<09:30):当日; 盘中/盘后(>=09:30):次一交易日; 日历外/末日后:None HOLD
    if day not in cal: return None
    i=cal.index(day)
    if hhmm<"09:30": return day
    return cal[i+1] if i+1<len(cal) else None
cases=[("preopen","2026-12-15","08:00"),("intraday_0930","2026-12-15","09:30"),("intraday_1100","2026-12-15","11:00"),
       ("intraday_1459","2026-12-15","14:59"),("close_1500","2026-12-15","15:00"),("afterclose","2026-12-15","16:00"),
       ("last_day_intraday","2026-12-17","10:00"),("non_calendar","2026-12-13","10:00")]
expect=["2026-12-15","2026-12-16","2026-12-16","2026-12-16","2026-12-16","2026-12-16",None,None]
ok=0
for (name,d,t),e in zip(cases,expect):
    got=signal_date(d,t); ok+=got==e
    print(f"[case_{name}] disclose={d} {t} signal_date={got} expect={e} match={got==e} entry={'HOLD' if got is None else 'next_trading_day_open' if t>='09:30' else 'same_day_open'}")
print(f"[4790] cases={len(cases)} match={ok}/{len(cases)} intraday_rule=next_trading_day same_day_entry=0 files_changed=0 return_tested=0")
print("[verdict] preregistration drill only, no file change, no return test, not a passing candidate, no split-half. formal_pass=0 trial=0")
