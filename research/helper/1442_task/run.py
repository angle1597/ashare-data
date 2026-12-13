#!/usr/bin/env python3
"""1442 12-14竞价源字段映射预检: 只校验映射表完整性/缺字段处置, 不实抓不联网.
映射 grounded 于本地克隆 ~/workspace/ashare-data 代码(grep 实测, 见 report).
"""
import copy

UNV = "未核实"

# 目标字段(1432 S1-S3) -> 映射行: (源, 源字段, 类型, 单位, 时间戳口径, grounded出处, 缺失处置)
MAPPING = {
 "auction_ready": ("派生(本机判定)", "行齐且date=2026-12-14且err空", "bool", "-", "本机fetch_ts判定, 非源字段",
   "1432 S1/1437三分支", "未就绪->pending_source, W4竞价字段全未核实"),
 "src_ts": (UNV, UNV, UNV, "-", "eltdx正式撮合行只有date(isoformat)无日内时间戳; mootdx分笔time为HH:MM字符串无秒无日期",
   "crawl/auction.py:29 date=day.isoformat(); research/18w/data/tdx_auction.py:24 df['time']<='09:25'",
   "src_ts=未核实; 只记本机fetch_ts(Asia/Shanghai)与轮询序号, 不得冒充源时间戳算新鲜度"),
 "prev_close_1211": ("本地日线", "close@date=2026-12-11", "float", "元", "日线date字段(YYYY-MM-DD)",
   "data-3y csv.gz表头 date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source",
   "缺失->open_ratio/in_band未核实, auction原始价可留; 不得用其他日收盘/12-14行prev_close冒充"),
 "auction_price": ("eltdx opening_match_history(主候选)", "t.price -> auc_price", "float(数值,代码做乘法)", "元", "date=查询日isoformat, 无日内ts; 文档写收盘后跑, 09:25实时可得性未核实",
   "crawl/auction.py:27-30", "t为None->无行=missing_symbol; err行->missing_symbol; price<=0/NaN->未核实; 禁close/盘中/昨收替代"),
 "auction_price_alt": ("mootdx transactions(备选)", "df[time<='09:25']末行price -> auc_price", "float(代码float()强转)", "元", "time字符串HH:MM字典序比较, 无秒",
   "research/18w/data/tdx_auction.py:23-27; 样本表头 time,price,vol,buyorsell,volume",
   "无<=09:25行或vol合计=0->未核实(虚拟报价行price不得当撮合价); 与主源冲突->S7 fail回查, 不取平均"),
 "open_price": ("同auction_price(同源)", "auc_price(竞价价=开盘价)", "float", "元", "同auction_price",
   "research/18w/data/tdx_auction.py:1-3 文档'竞价价(=开盘价)'",
   "与auction_price同生同死, 标same_source=1非独立证据; auction缺失则open_price同步未核实"),
 "auc_vol": ("eltdx/mootdx", "t.volume->auc_vol_lots / df vol合计->auc_vol_lots", "int(手)", "手(lots), x100=股", "同auction_price",
   "crawl/auction.py:2,29 'vol 手'; tdx_auction.py:25-26",
   "辅助字段缺失->未核实不阻断ratio; 但vol=0且price存在->可疑, 标未核实待回查"),
 "auc_orders": ("eltdx", "t.order_count -> auc_orders", "int", "笔", "同auction_price",
   "crawl/auction.py:2,29", "辅助字段缺失->未核实不阻断ratio"),
 "auc_amt_est": ("派生非源字段", "round(price*volume*100,2)", "float", "元(估算)", "-",
   "crawl/auction.py:30", "price或vol缺失->未核实; 不得当源成交额与HF auc_amt混用"),
 "series_price": ("eltdx auctions.series(过程快照,非正式撮合)", "p.price round3 / p.time_label / p.matched_volume / p.unmatched_volume / p.unmatched_direction_raw",
   "float/str/数值/数值/raw编码未核实", "元/未核实/未核实", "time_label格式未核实; 2025-07-22起才有, 约3秒一条",
   "crawl/auction.py:3,35-38,63 列 date,code,time,price,matched_vol,unmatched_vol,unmatched_dir",
   "异常被代码pass吞掉->空集与真缺失不可分, 一律未核实; 虚拟匹配价不得替代09:25正式撮合价"),
 "hf_auc_price": ("HF 1min(历史回填,12-14不可用)", "09:30 bar open->auc_price, volume->auc_vol_sh, turnover->auc_amt, auc_exact=SH",
   "float/int/float/bool", "元/股(shares非手)/元", "timestamp 09:30 bar标签",
   "crawl/hf_backfill.py:33-36; sample_hf_auction_600519.csv表头 code,auc_price,auc_vol_sh,auc_amt,date,auc_exact",
   "仅历史对照; 深市auc_exact=False混入首笔连续竞价; 不得作12-14实时源, 单位股与手差100倍"),
 "open_ratio": ("派生", "auction_price/prev_close_1211", "float", "无量纲", "S3派生, 原始齐且就绪才算",
   "1432 S3", "任一原始缺失->未核实, 不派生"),
 "in_band": ("派生", "open_ratio按既有W4落带口径(本项不改)", "bool", "-", "S3",
   "1432 S3", "ratio未核实->in_band未核实, 不得记out_of_band/no_trade"),
 "disposition": ("派生", "in_band/pending_source/missing_symbol/未核实", "str", "-", "S3/S8",
   "1432处置清单/1437三分支", "缺失/延迟过截止/403-429->未核实类处置, 不计数不下单"),
 "sina_hq_fields": (UNV, UNV, UNV, UNV, UNV,
   "本地代码只数hq.sinajs.cn返回行数未解析字段(realtime_local_test.py:89-98), 字段下标未核实",
   "未核实不采用; 禁止凭记忆编字段下标"),
 "eastmoney_push2_quote_fields": (UNV, UNV, UNV, UNV, UNV,
   "本地push2代码为板块/资金流(clist fields)非个股竞价报价, 竞价字段码未核实",
   "未核实不采用; 禁止凭记忆编f字段码"),
 "tushare_stk_auction": (UNV, "vol,price,amount,pre_close,turnover_rate,volume_ratio,float_share(仅report.md表格,无代码)",
   UNV, UNV, UNV, "research/18w/data/report.md:24", "无代码无权限核实->未核实不采用"),
}

BRANCHES = {  # 1437三分支 -> 字段级处置
 "delay": "陈旧/未到齐期不填不派生, >=30s间隔轮询; 09:29截止(1437干跑参数)前到齐才S2->S3; 过截止pending_source不追开盘",
 "missing_partial": "缺失行missing_symbol未核实, 其余正常; err行与无行同处置",
 "missing_all": "等同源未就绪pending_source, 全未核实",
 "http_403_429": "仅HTTP源适用: 立即停零重试零绕过; eltdx/mootdx为TCP7709无HTTP状态码, 异常/空集归delay/missing分支, 不得套用common.retry()重试风暴(crawl/common.py retry n=4)",
}

REQUIRED_TARGETS = ["auction_ready","src_ts","prev_close_1211","auction_price","open_price",
                    "open_ratio","in_band","disposition"]
FORBIDDEN_SUBSTITUTES = ["close替代auction","盘中价替代","昨收替代","虚拟匹配价替代正式撮合","HF历史作实时"]

def validate(mapping, branches):
    fails = []
    for t in REQUIRED_TARGETS:
        if t not in mapping: fails.append(f"missing_target:{t}")
    for k, row in mapping.items():
        if len(row) != 7: fails.append(f"row_arity:{k}"); continue
        src, field, typ, unit, ts, ground, disp = row
        if not disp or disp == "-": fails.append(f"no_disposition:{k}")
        if not ground: fails.append(f"no_grounding:{k}")
        if src != UNV and field == UNV: fails.append(f"named_src_unverified_field:{k}")
        if "未核实" not in disp and k in ("src_ts","sina_hq_fields","eastmoney_push2_quote_fields","tushare_stk_auction"):
            fails.append(f"unverified_must_dispose_unverified:{k}")
    for b in ("delay","missing_partial","missing_all","http_403_429"):
        if b not in branches or not branches[b]: fails.append(f"missing_branch:{b}")
    # 单位陷阱: 手与股必须显式区分
    g=lambda k,i: mapping.get(k, ("",)*7)[i]
    if "手" not in g("auc_vol",3) or "股" not in g("hf_auc_price",3):
        fails.append("lots_shares_unit_not_distinguished")
    if "same_source" not in g("open_price",6): fails.append("open_price_same_source_unflagged")
    if "err" not in g("auction_price",6): fails.append("err_row_disposition_missing")
    if "收盘后跑" not in g("auction_price",4): fails.append("live_availability_caveat_missing")
    if "不得作12-14实时源" not in g("hf_auc_price",6): fails.append("hf_live_use_not_forbidden")
    return fails

def main():
    fails = validate(MAPPING, BRANCHES)
    print(f"MAP1442 rows={len(MAPPING)} required={len(REQUIRED_TARGETS)} branches={len(BRANCHES)} ok={int(not fails)} fails={fails}")
    for k, r in MAPPING.items():
        print(f"FIELD1442 {k} src={r[0]} field={r[1]} type={r[2]} unit={r[3]} ts={r[4]} ground={r[5]} dispose={r[6]}")
    for b, d in BRANCHES.items():
        print(f"BRANCH1442 {b} {d}")
    # 变异自检: 每项变异都应被validate抓到
    muts = {}
    def mut(name, fn):
        m, b = copy.deepcopy(MAPPING), copy.deepcopy(BRANCHES); fn(m, b)
        muts[name] = int(bool(validate(m, b)))
    mut("drop_target", lambda m,b: m.pop("auction_price"))
    mut("drop_disposition", lambda m,b: m.__setitem__("auction_price", m["auction_price"][:6]+("",)))
    mut("drop_grounding", lambda m,b: m.__setitem__("auction_price", m["auction_price"][:5]+("",)+m["auction_price"][6:]))
    mut("invent_sina_field", lambda m,b: m.__setitem__("sina_hq_fields", ("sina","字段下标3=现价","float","元","-","凭记忆","采用")))
    mut("lots_shares_swap", lambda m,b: m.__setitem__("auc_vol", m["auc_vol"][:3]+("股",)+m["auc_vol"][4:]))
    mut("open_price_independent", lambda m,b: m.__setitem__("open_price", m["open_price"][:6]+("独立源缺失单独处置",)))
    mut("ignore_err_row", lambda m,b: m.__setitem__("auction_price", m["auction_price"][:6]+("缺失未核实",)))
    mut("claim_live_ready", lambda m,b: m.__setitem__("auction_price", m["auction_price"][:4]+("09:25实时可得",)+m["auction_price"][5:]))
    mut("drop_403_branch", lambda m,b: b.pop("http_403_429"))
    mut("drop_delay_branch", lambda m,b: b.pop("delay"))
    mut("src_ts_fabricated", lambda m,b: m.__setitem__("src_ts", ("eltdx","src_ts","datetime","-","秒级","无","采用源时间戳")))
    mut("hf_as_live", lambda m,b: m.__setitem__("hf_auc_price", m["hf_auc_price"][:6]+("12-14实时采用",)))
    for k, v in muts.items(): print(f"MUT1442 {k} caught={v}")
    print(f"SUMMARY1442 map_ok={int(not fails)} mutations_caught={sum(muts.values())}/{len(muts)} "
          f"unverified_rows={sum(1 for r in MAPPING.values() if r[0]==UNV)} real_fetch=0 orders=0 counted=0 precheck_only=1")

if __name__ == "__main__":
    main()
