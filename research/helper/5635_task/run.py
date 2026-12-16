"""5635 滑点09:32实采字段可得性实证: 只读本地源表头/脚本字段清单, 逐字段判定. 不联网."""
import csv, gzip, os, re
W=os.path.expanduser("~/workspace")
def hdr(p):
    op=gzip.open if p.endswith(".gz") else open
    with op(p,"rt",errors="replace") as f: return next(csv.reader(f))
daily=hdr(f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
snap2697=hdr(f"{W}/2697_task/snapshot/snapshot_20261214.csv.gz")
name_snap=hdr(f"{W}/4033_task/snapshot_2026-12-15.csv")
tmpl=list(csv.DictReader(open(f"{W}/5630_task/slippage_template.csv")))
helper02=open(f"{W}/helper-02-auction/collect_auction_0930.py").read()
keep=re.search(r'keep = \[(.*?)\]',helper02,re.S).group(1)
auction_py=open(f"{W}/ashare-data/crawl/auction.py").read()
print("DAILY_HEADER",",".join(daily))
print("SNAP2697_HEADER",",".join(snap2697),"(2026-12-14 18:14抓取,ticktime~15:00-15:36收盘快照,非09:32)")
print("NAME_SNAP_HEADER",",".join(name_snap),"(仅名称/ST标记,无价量)")
print("HELPER02_KEEP_FIELDS", " ".join(keep.split()))
print("HELPER02_SOURCE_COLS 含买入/卖出(脚本注释列明)但keep清单未保留->bid1/ask1被丢弃; 无bid1_vol/ask1_vol列")
print("AUCTION_TDX_FIELDS auc_price,auc_vol_lots,auc_orders,auc_amt_est + series(time,price,matched_vol,unmatched_vol,unmatched_dir); 本地.crawl-tmp实跑ConnectionClosedError(7709 TCP reset),无本地auc parquet落盘")
targets=["bid1","ask1","snap_time","cum_vol","bid1_vol","ask1_vol","last_px","cum_amt","open_vol"]
for f in targets:
    blank=sum(1 for r in tmpl if r[f]=="")
    print(f"TEMPLATE_BLANK {f} {blank}/{len(tmpl)}")
verdict={
 "bid1":"条件可得:新浪spot买入列/2697 buy列即买一价,但现采集脚本丢弃且存量快照为收盘时点;09:32单票实采需改脚本保留+定时,未实测",
 "ask1":"条件可得:同bid1(卖出/sell列),未实测",
 "snap_time":"可得:新浪时间戳/ticktime+fetch_time_cst均有先例;但全市场spot耗时约77s(helper02实测)>09:32±5s窗口,须单票/候选集小批抓取",
 "cum_vol":"条件可得:新浪成交量=快照时累计量(volume_at_snapshot先例);09:32时点值须当时抓,事后日线只有全天volume不可回填",
 "bid1_vol":"不可得:本地所有源(日线/新浪spot/2697快照/TDX竞价)均无一档挂单量字段;替代=留空missing,深度判断改用cum_amt参与率代理,未核实其他源",
 "ask1_vol":"不可得:同bid1_vol",
 "last_px":"条件可得:新浪最新价/trade列;须09:32当时抓,事后不可回填",
 "cum_amt":"条件可得:新浪成交额/amount列(累计);须09:32当时抓",
 "open_vol":"不可得(本地):日线无竞价量;TDX auction.py设计可取auc_vol_lots(09:25撮合量)但本地实跑TCP reset无落盘,仓库快照未核实;替代=09:30 volume_at_snapshot近似(helper02注明含数秒连续竞价)或留空",
}
for f in targets: print(f"VERDICT {f} {verdict[f]}")
print("SUMMARY 9字段: 现存量直接可填0/9; 改采集脚本+09:32定时单票抓后条件可得6/9(bid1,ask1,snap_time,cum_vol,last_px,cum_amt); 本地不可得3/9(bid1_vol,ask1_vol,open_vol)")
print("formal_pass=0")
