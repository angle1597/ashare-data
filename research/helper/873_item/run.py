#!/usr/bin/env python3
"""873: 867未核实21项二次提取——只读各该项仓库report.md正文(inputs/ PAT拉取存档),
不读output、不重跑。整格判定同867写死标准:成本须0.25/0.5/1三档各有结果值
(冻结清单cost_sensitivity/模板列名/不适用/待纸面期不算结果);逐年须2021-2026逐年值;
终值须终值中位+p10+p90(审计类中位/p10/p90、单路径终值不算);入离场须时点行。
提取不到标未核实。试次=0,无参数搜索。"""
import json, re
from pathlib import Path
from collections import Counter

ITEMS=[
 ("116","成本0.25%/0.5%/1%三列","116_w4_exec"),
 ("339","成本0.25%/0.5%/1%三列","339_consistency"),
 ("587","成本0.25%/0.5%/1%三列","587_cold_top1_features"),
 ("797","成本0.25%/0.5%/1%三列","797_cold_shadow_ready"),
 ("802","成本0.25%/0.5%/1%三列","802_cold_nav1pct_gap"),
 ("807","成本0.25%/0.5%/1%三列","807_cold_col_landed"),
 ("812","成本0.25%/0.5%/1%三列","812_cold_template21"),
 ("817","成本0.25%/0.5%/1%三列","817_cold_template21_adopt"),
 ("822","成本0.25%/0.5%/1%三列","822_cold_first_readback"),
 ("828","成本0.25%/0.5%/1%三列","828_t2_misread_tol"),
 ("833","成本0.25%/0.5%/1%三列","833_t2_misread_asym"),
 ("838","成本0.25%/0.5%/1%三列","838_t2_slope_decay"),
 ("K1","成本0.25%/0.5%/1%三列","K1_10d50_hit_rate"),
 ("K2","成本0.25%/0.5%/1%三列","K2_benchmark"),
 ("363","逐年","363_paper_candidates"),
 ("438","逐年","438_alt_threshold"),
 ("250","终值中位p10p90","250_adjustment"),
 ("307","终值中位p10p90","307_delist_align"),
 ("308","终值中位p10p90","308_st_align"),
 ("337","终值中位p10p90","337_delist_coverage"),
 ("314","入场与离场时点","314_corr_combo"),
]
BASE=Path(__file__).resolve().parent
def clip(s,n=240):
    s=s.strip(); return s if len(s)<=n else s[:n]+"..."
def extract(missing,lines):
    if missing.startswith("成本"):
        tiers=[("0.25%",r"0\.25%\s*[:：）档]"),("0.5%",r"0\.5%\s*[:：）档月]"),("1%",r"(?<!\d)1(?:\.0)?%\s*[:：）档]")]
        ev,miss=[],[]
        for name,pat in tiers:
            hit=[l for l in lines if re.search(pat,l)
                 and re.search(r"终值|命中|hit|med|median|中位",l,re.I)
                 and re.search(r"\d+\.\d+",l)
                 and not re.search(r"不适用|待纸面|未在本项|无新终值|无新数值|同上|模板列|NAV列|缺列|冻结|cost_sensitivity|通过线|判别格",l)]
            if hit: ev.append(f"[{name}] "+clip(hit[0]))
            else: miss.append(name)
        if miss: return False,ev,f"report正文无{'/'.join(miss)}档成本结果值(冻结清单/模板列/不适用/待纸面不算),整格未核实"
        return True,ev,""
    if missing=="逐年":
        ev,miss=[],[]
        for y in range(2021,2027):
            hit=[l for l in lines if re.search(rf"\b{y}\b\s*[:：=]",l) and "逐年" in "".join(lines[max(0,lines.index(l)-2):lines.index(l)+1])]
            # simpler: line itself in a 逐年 row or year:value with decimal
            hit=[l for l in lines if re.search(rf"\b{y}\b\s*[:：]\s*-?\d",l)]
            if hit: ev.append(clip(hit[0],200))
            else: miss.append(str(y))
        if miss: return False,ev,f"report正文无{'/'.join(miss)}逐年值(两段/区间行不算逐年),整格未核实"
        seen,out=set(),[]
        for e in ev:
            if e not in seen: seen.add(e); out.append(e)
        return True,out[:6],""
    if missing.startswith("终值"):
        hit=[l for l in lines if "终值" in l and re.search(r"中位|median",l,re.I)
             and "p10" in l and "p90" in l and not re.search(r"不适用|无新终值|同上|无终值",l)]
        if hit: return True,[clip(hit[0])],""
        return False,[],"report正文无终值中位/p10/p90行(审计类中位/p10/p90或单路径终值非终值分布),未核实"
    if missing.startswith("入场"):
        hit=[l for l in lines if re.search(r"买|入场",l) and re.search(r"卖|离场",l)
             and re.search(r"T\+1|开盘|收盘|次日",l) and not re.search(r"不适用",l)]
        if hit: return True,[clip(l) for l in hit[:2]],""
        return False,[],"report正文无入场/离场时点行,未核实"
    return False,[],"未知缺格,未核实"

def main():
    print("873 867未核实21项二次提取(report正文,非output,不重跑) inputs="+str(BASE/"inputs"))
    print("FUNNEL items=21 成本14/逐年2/终值4/入离场1")
    stat,by=Counter(),Counter()
    for iid,missing,repo in ITEMS:
        p=BASE/"inputs"/f"{iid}_report.md"
        if not p.exists():
            ok,ev,why=False,[],"inputs缺该项report存档,未核实"
        else:
            try: content=json.loads(p.read_text())["content"]
            except Exception: content=p.read_text(errors="ignore")
            ok,ev,why=extract(missing,content.splitlines())
        st="提取成功" if ok else "未核实"
        stat[st]+=1; by[(missing,st)]+=1
        print(f"ITEM {iid} 缺格={missing} 状态={st} 来源=research/helper/{repo}/report.md")
        for e in ev: print("  证据: "+e)
        if why: print("  原因: "+why)
    for missing in ["成本0.25%/0.5%/1%三列","逐年","终值中位p10p90","入场与离场时点"]:
        print(f"BY_CELL {missing} 成功={by[(missing,'提取成功')]} 未核实={by[(missing,'未核实')]}")
    print(f"TOTAL items=21 二次提取成功={stat['提取成功']} 未核实={stat['未核实']}")
    print("873 DONE")
if __name__=="__main__": main()
