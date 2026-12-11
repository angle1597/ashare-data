#!/usr/bin/env python3
"""98 基准与门槛重标定:只抄已核实 report/output 数字做算术标记,不跑新回测。
锚 K2 v2 等权 毛1.5202 / 0.5%月度换手成本版1.4140 (HELPER_TODO K2行/WEEKLY_1)。
平衡成本口径各原报告不一(中位终值=1扫描 / 事件毛均值),原样标注,不强行统一。
最高3月占比口径:对数收益占比 / 正收益月之和占比 / 最高3事件(非月,标未核实),原样标注。
"""
from statistics import NormalDist

ANCHOR_GROSS, ANCHOR_COST = 1.5202, 1.4140
# 条目, 终值(0.5%主格), 平衡成本%(全样本主口径), 平衡口径/子段, 最高3月占比%, 占比口径, 来源
ROWS = [
 ("62 冷门D+门lag1",2.535,1.63,"中位终值=1;早段0.89/2018-20样本外0.59",38.81,"对数收益","62-deep/WEEKLY_1/89/90"),
 ("W4 116-deep中心格",3.7996,1.462,"全期;晚段0.912/2026年0.352",60.14,"对数收益","116-deep/118"),
 ("88 三合一COMBO",3.1165,1.82,"中位终值=1(=等权1.47旧口径)",35.55,"对数收益","88_combo3"),
 ("12 恐慌A全主板持5",1.5616,1.25,"事件口径",None,"最高3月未核实;最高3事件44.87%对数","12_panic"),
 ("12 恐慌B冷门持10",2.3411,3.83,"事件口径/顺序扫描3.3",None,"最高3月未核实;最高3事件49.42%对数","12_panic"),
 ("47 首阳线冷门持5",1.986,3.21,"事件口径/顺序扫描3.1",None,"最高3月未核实;最高3事件49.97%对数","47_panic_detail"),
 ("81 剔质押>30% EXCL30",2.9348,1.82,"中位终值=1",41.28,"对数收益","81_pledge"),
 ("16 户数降+低位 H20",1.5701,7.9127,"事件毛均值(H60 10.1953)",56.29,"正收益月之和(H60 65.32)","16 report"),
 ("42 定增解禁>=5%持20",2.5031,2.51,"事件毛均值",16.86,"正收益月之和(超额)","42_unlock"),
 ("41 激励草案持20(卡点)",4.6153,1.8511,"事件毛均值;篮子中位",22.72,"正收益月之和(超额)","41_incentive"),
 ("13 竞价缺口过滤[-2,0]",2.807,1.87,"中位终值=1;早段1.1",52.92,"对数收益(0.5%)","13b report/output"),
 ("38 超预期Q5持10",1.3572,1.37,"事件毛均值;持5约0/持20 3.89",40.99,"正收益月之和","38_earn_surprise"),
 ("44 户数集中交叉优先",2.627,1.67,"中位终值=1",41.18,"对数收益","44 report/output"),
 ("50 非两融冷门",2.7229,1.06,"事件毛均值;组合口径未核实",38.45,"对数收益(组合)","50_margin_cold"),
 ("72 现金流剔最差1/5",2.893,1.91,"中位终值=1",40.46,"对数收益","72_fundamental_filter"),
 ("72 商誉剔最差1/5",2.839,1.80,"中位终值=1",44.08,"对数收益","72_fundamental_filter"),
 ("74 股息>=3%优先PRI3",2.7953,1.73,"中位终值=1",39.21,"对数收益","74_dividend_cold"),
 ("77 上市1-3年优先PRI13",2.7167,1.72,"中位终值=1",37.83,"对数收益","77_subnew_cold"),
 ("57 三袖等权(附,WEEKLY观察)",4.1775,1.99,"终值中位对成本对数外推近似",29.94,"对数收益种子中位","57_combo"),
]
def flag(bec, top3):
    d = "降级(<1%)" if bec is not None and bec < 1 else "不降级"
    fragile = []
    if bec is not None and bec < 1.5: fragile.append("平衡<1.5%脆弱")
    if top3 is not None and top3 > 50: fragile.append("最高3月>50%不得报过线")
    return d, ";".join(fragile) or "-"
def main():
    print(f"ANCHOR K2 v2 gross={ANCHOR_GROSS} cost0.5pct_monthly={ANCHOR_COST} old_1.44_threshold=VOID(old universe 1.4387, v2 same-calibre 1.3631)")
    print("| 条目 | 终值(0.5%) | 终值/成本版锚1.4140 | 平衡成本% | 最高3月占比% | 降级与否 | 脆弱标记 | 口径/来源 |")
    print("|---|---:|---:|---:|---:|---|---|---|")
    downgrade=[]
    for name,term,bec,bnote,top3,tnote,src in ROWS:
        d,f = flag(bec,top3)
        if d.startswith("降级"): downgrade.append(name)
        ratio = f"{term/ANCHOR_COST:.4f}" if term else "未核实"
        t = f"{term}" if term else "未核实"
        top = f"{top3}" if top3 is not None else "未核实"
        print(f"| {name} | {t} | {ratio} | {bec} | {top} | {d} | {f} | {bnote};{tnote};{src} |")
    print(f"\nDOWNGRADE full-sample main-calibre breakeven<1%: {downgrade or 'NONE'}")
    print("SUBPERIOD/SUBCELL breakeven<1% (downgrade that segment/cell, not whole item): "
          "62早段0.89/2018-20样本外0.59; W4晚段0.912/2026年0.352; 38持5约0; "
          "77 ONLY13独立篮子0.61(已证伪); 50两融组-0.07(已证伪); 47 consec2主板持5 0.36/0")
    for N in (15000,15012):
        z=NormalDist().inv_cdf(1-0.05/(2*N))
        print(f"MULTIPLE_TESTING N={N} Bonferroni |z|>={z:.4f} (alpha=0.05 two-sided)")
    print("TRIAL_COUNT_NOTE base N~15000 (115/WEEKLY_1, approximate); 92-100 predeclared main cells=12 "
          "(8 items x1 + 97 four lines; 98 itself 0 new backtest) -> N~15012, threshold unchanged at 4.65. "
          "Post-115 config counts of other items not uniformly ledgered: exact N 未核实, 15012 is a floor not a census.")
    print("NO_NEW_BACKTEST this item; ratios are arithmetic on transcribed verified terminals only.")
if __name__=="__main__":
    main()
