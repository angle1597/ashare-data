#!/usr/bin/env python3
"""2140 记录器实抓验收清单干跑：模拟三种失败处置。纯标准库，不联网不抓取不下单。
口径源: 2115(20字段/缺失优先级/滑点公式) 2122(HF end+09:30竞价bar) 2127(HF start硬拒/非HF start须verified/未知源end警告留痕) 2134(实抓未核实)
"""
import math

FIELDS20 = "trade_id,leg_id,strategy_id,signal_date,leg_date,side,code,signal_price,auction_price,auction_source,first_min_price,first_min_source,close_price,price_source,dev_auction_signal_pct,dev_close_first_pct,slippage_pct,valid_flag,missing_reason,notes".split(",")
HF_ALIASES = {"hf","hf_1min","vessel888","china-a-share-1min-ohlcv"}

# 验收字段清单（开盘前定版）：(字段, 时点, 必填, 验收规则)
ACCEPTANCE = [
 ("leg_id/trade_id/strategy_id/signal_date/leg_date/side/code","事前","是","code 6位、side buy/sell、leg_id防重；不合格抛错不记录(2115)"),
 ("signal_price","事前(前收)","否","缺失只dev_auction_signal_pct留空+notes，不使滑点腿失效(2115)"),
 ("auction_price","09:25竞价","是(有效腿)","有限且>0；缺失->missing_auction, valid_flag=0, slippage留空，不用日线open冒充"),
 ("auction_source","09:25竞价","是","须标源标识；源可达性/403/429处置见失败一；未标源不验收(未核实)"),
 ("capture_ts_auction","09:25后","是(清单新增留痕)","记录实际抓取时刻；迟抓/补抓须在notes标明，不得冒充09:25实时快照(实抓未核实,2134)"),
 ("first_min_price","09:31首分钟","是(有效腿)","bar_close=09:31 bar收盘(end)或last_trade=09:30:00<=t<09:31:00末笔，二选一逐腿标注不混用(2115)"),
 ("first_min_source","09:31首分钟","是","须含定义(bar_close/last_trade)+源+bar_label；HF须end，start硬拒(2122/2127)"),
 ("bar_label/bar_label_verified","事前声明","是","默认end；HF start即使verified=true仍拒；非HF start须verified=true；未知源end警告+留痕source_label_unverified(2127)"),
 ("close_price/price_source","收盘后","否","缺失只dev_close_first_pct留空+notes，不使滑点腿失效(2115)"),
 ("status(sealed_limit/suspended/not_executed)","当日","条件","显式传入优先于missing_*；valid_flag=0不插补(2115)"),
 ("slippage_pct/dev_*","事后计算","有效腿是","买(first-auction)/auction*100 卖反向，带符号不截断；缺失腿slippage留空(2115)"),
 ("valid_flag/missing_reason/notes","事后","是","优先级 sealed/suspended/not_executed > missing_auction > missing_first_min > anomaly_price(2115)"),
]

def classify(leg):
    """返回 (valid_flag, missing_reason, slippage_pct or None, action) 按2115/2127口径。"""
    src = str(leg.get("source","")).lower()
    label = leg.get("bar_label","end")
    # 硬闸优先于缺失分类：配置错误不伪装数据缺失(2127)
    if label not in ("end","start"):
        raise ValueError(f"bad bar_label {label}")
    if label=="start" and src in HF_ALIASES:
        raise ValueError("HF start refused (2122/2127)")
    if label=="start" and not leg.get("bar_label_verified"):
        raise ValueError("non-HF start requires bar_label_verified=true (2127)")
    if leg.get("http_status") in (403,429):
        return 0,"missing_auction",None,"STOP_NO_RETRY: 403/429立停记录,不绕过不重试风暴,本腿记missing_auction,当日该源停采待人工核实"
    if leg.get("status") in ("sealed_limit","suspended","not_executed"):
        return 0,leg["status"],None,"record_only: valid_flag=0,slippage留空,不插补"
    auc, first = leg.get("auction_price"), leg.get("first_min_price")
    if auc is None:
        return 0,"missing_auction",None,"record_only: 不用日线open/close冒充竞价价,回退=只记缺失腿"
    if first is None:
        return 0,"missing_first_min",None,"record_only: 不拿09:30竞价bar/相邻分钟冒充首分钟,回退=只记缺失腿"
    if not (math.isfinite(auc) and math.isfinite(first) and auc>0 and first>0):
        return 0,"anomaly_price",None,"record_only: 异常价不修正不插补,留原始值供审计"
    slip = (first-auc)/auc*100 if leg.get("side","buy")=="buy" else (auc-first)/auc*100
    warn = " WARN source_label_unverified留痕" if src not in HF_ALIASES and label=="end" and not leg.get("bar_label_verified") else ""
    return 1,"",slip,"accept: 有效腿入汇总(只记录不判定,W4判死线未核实)"+warn

checks=[]
def ck(name, cond, detail=""):
    checks.append((name,bool(cond))); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

print("== 验收字段清单 ==")
for f,t,req,rule in ACCEPTANCE: print(f"FIELD {f} | {t} | 必填={req} | {rule}")
ck("fields20_exact", len(FIELDS20)==20 and FIELDS20[8]=="auction_price" and FIELDS20[10]=="first_min_price")
ck("acceptance_covers_0925_and_0931", any("09:25" in a[1] for a in ACCEPTANCE) and any("09:31" in a[1] for a in ACCEPTANCE))

print("\n== 基线(构造,非真实行情): 正常腿 ==")
v,r,s,a = classify({"side":"buy","source":"hf","bar_label":"end","auction_price":10.00,"first_min_price":10.05})
print(f"BASE valid={v} reason={r!r} slippage={s:.4f}% action={a}")
ck("base_valid_slippage_0.5", v==1 and abs(s-0.5)<1e-9)

print("\n== 失败一: 09:25竞价源403/429 (或竞价价缺失) ==")
v,r,s,a = classify({"side":"buy","source":"unknown_src","http_status":429,"auction_price":None,"first_min_price":10.05})
print(f"F1 valid={v} reason={r} slippage={s} action={a}")
ck("f1_429_stop_missing_auction", v==0 and r=="missing_auction" and s is None and "STOP_NO_RETRY" in a)
v,r,s,a = classify({"side":"buy","source":"hf","auction_price":None,"first_min_price":10.05})
print(f"F1b valid={v} reason={r} action={a}")
ck("f1b_missing_auction_no_daily_open_substitute", v==0 and r=="missing_auction" and "不用日线" in a)

print("\n== 失败二: 09:31首分钟缺失 / HF误标start ==")
v,r,s,a = classify({"side":"buy","source":"hf","bar_label":"end","auction_price":10.00,"first_min_price":None})
print(f"F2 valid={v} reason={r} slippage={s} action={a}")
ck("f2_missing_first_min_no_adjacent_bar", v==0 and r=="missing_first_min" and s is None and "相邻" in a)
try:
    classify({"side":"buy","source":"hf","bar_label":"start","bar_label_verified":True,"auction_price":10.0,"first_min_price":10.0}); raised=False
except ValueError as e:
    raised=True; print(f"F2b HF start -> ValueError: {e} (CLI应exit2零落盘,2127)")
ck("f2b_hf_start_hard_refused_even_verified", raised)
try:
    classify({"side":"buy","source":"sina_unverified","bar_label":"start","auction_price":10.0,"first_min_price":10.0}); raised=False
except ValueError as e:
    raised=True; print(f"F2c 非HF start未verified -> ValueError: {e}")
ck("f2c_nonhf_start_unverified_refused", raised)
v,r,s,a = classify({"side":"buy","source":"unknown_src","bar_label":"end","auction_price":10.0,"first_min_price":10.02})
print(f"F2d 未知源end valid={v} action={a}")
ck("f2d_unknown_end_warns_traces", v==1 and "source_label_unverified" in a)

print("\n== 失败三: 封板/停牌/异常价 (优先级) ==")
for st in ("sealed_limit","suspended","not_executed"):
    v,r,s,a = classify({"side":"buy","source":"hf","status":st,"auction_price":None,"first_min_price":None})
    print(f"F3 {st} valid={v} reason={r} action={a}")
    ck(f"f3_{st}_priority_over_missing", v==0 and r==st and s is None)
v,r,s,a = classify({"side":"buy","source":"hf","auction_price":10.0,"first_min_price":0})
print(f"F3 anomaly valid={v} reason={r} action={a}")
ck("f3_anomaly_price", v==0 and r=="anomaly_price" and s is None)
# 优先级: missing_auction > missing_first_min
v,r,s,a = classify({"side":"buy","source":"hf","auction_price":None,"first_min_price":None})
ck("priority_auction_over_first_min", r=="missing_auction")

print("\n== 回退口径汇总 ==")
print("FALLBACK 1)任一失败: valid_flag=0+missing_reason+slippage留空,只记录不判定,不插补不冒充")
print("FALLBACK 2)403/429: 立停该源当日采集并记录,不绕过/不换源冒充同源;换源须新源先按2122核bar_label")
print("FALLBACK 3)HF历史回补: 2026-08-07后覆盖未核实(2122),不得默认HF已更新;深市09:30bar量混首笔不可当纯竞价")
print("FALLBACK 4)实抓未验收前: 纸面腿只记构造/缺失状态,不宣称数据源就绪(2134),不报过线")
ck("fallback_lines_printed", True)

passed=sum(1 for _,ok in checks if ok)
print(f"\nSUMMARY checks={len(checks)} pass={passed} fail={len(checks)-passed}")
print("VERDICT checklist_finalized dry_run_3_failures_simulated no_fetch live_reachability_unverified record_only")
assert passed==len(checks)
