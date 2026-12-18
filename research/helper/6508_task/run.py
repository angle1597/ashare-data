
import datetime as dt
today=dt.date(2026,12,18)
print("today",today)
print("548: trigger=季报epsTTM负转正披露x低位冷票; fin_bs latest pubDate 2026-11-02, no fresher source (6496); 58.48% disclosures in April; next judge window 2027-04-01, days_away",(dt.date(2027,4,1)-today).days,"paper 0/30 HOLD until fresh disclosures")
print("632: trigger=中标后31-365日内增持计划x低位冷票; blocked by isST gap 22336 rows fail-closed (6498), no verifiable PIT backfill; earliest judge = first trading day after isST gap resolved, date unverified; paper 0/30")
print("62: trigger=burst-day cold-stock; same isST gap HOLD 0/30, slippage kill median one-sided >0.15%")
print("verdict: 548下一窗2027-04-01距104天,632/62待isST缺口解封日期未核实,三候选纸面HOLD 0/30未到窗只报日历")
print("formal_pass=0")
