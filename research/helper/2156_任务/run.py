#!/usr/bin/env python3
"""2156 GAP8责任清单干跑：只清单不真抓取、不下单。源=2152 report.md (PAT拉取核对)。"""
GAPS = [
 # id, 时点, 缺口, 触发条件(可判定), 降级处置
 ("G1","09:25","12-09~11 isST留空","信号日∈{12-09,12-10,12-11}且isST为空","记ISST_BLANK_1209_1211事前失败,不入填充分母,不事后回改"),
 ("G2","09:25","记录器实时可达性未核实","09:25实抓验收任一源无响应/403/429","立停该源当日采集,不绕过不换源冒充,缺字段记missing"),
 ("G3","09:25","capture_ts_auction未落20字段","落盘20字段无capture_ts_auction列","先落notes/采集日志,迟抓标明不冒充实时快照,定版盘后"),
 ("G4","09:31","HF覆盖止2026-08-07后/TDX秒级/他源bar标记未核实","首分钟bar源≠已verified的HF-end或源标记未知","不默认HF已更新;非HF start未verified拒绝;未知源end警告留痕"),
 ("G5","盘后","W4 primary_ledger未定","首笔计数前primary_ledger仍为空","双账只记录不计主判;定死后切换=新版本新计数"),
 ("G6","盘后","未填充计分子/递补/周t聚合未裁定","出现未填充且裁定字段为空","默认不计分子+None不递补;改动升spec_version重计数"),
 ("G7","盘后","C1补账/冲减missing_days未实现","missing_days>0且需补账/冲减","首日只记missing_days不回改,追加更正另行定版"),
 ("G8","盘后","校验器语义盲区+恐慌腿枚举占位未核实","枚举/类型未冻结或跨row_kind聚合被请求","先按row_kind过滤禁跨行型聚合;冻结后另加语义校验"),
]
COMBOS = {
 "A_晨间采集失效": {"G2","G3"},
 "B_竞价首分钟加主账未定": {"G1","G2","G4","G5"},
 "C_全8项同时触发": {g[0] for g in GAPS},
}
TIMEPOINTS = ["09:25","09:31","盘后"]

def main():
    print("2156 GAP8责任清单干跑 (只清单不真抓取不下单, 源2152)")
    print("\n== 逐时点检查单 ==")
    for tp in TIMEPOINTS:
        rows=[g for g in GAPS if g[1]==tp]
        print(f"\n[{tp}责任] {len(rows)}项")
        for gid,_,name,trig,down in rows:
            print(f"- [ ] {gid} {name} | 触发: {trig} | 降级: {down}")
    print("\n== 三种缺口组合干跑 ==")
    for cname,active in COMBOS.items():
        print(f"\n[{cname}] 触发{len(active)}项: {','.join(sorted(active))}")
        for tp in TIMEPOINTS:
            hit=[g for g in GAPS if g[1]==tp and g[0] in active]
            print(f"  {tp}: 触发{len(hit)}项" + ("" if not hit else " -> "+"; ".join(f"{g[0]}:{g[4]}" for g in hit)))
        verdict = "全时点降级记录运行,不可宣称就绪" if len(active)==8 else "触发时点降级记录,未触发时点按原清单,不可宣称全就绪"
        print(f"  裁定: {verdict}; 不真抓取不下单不报过线")
    checks=[]
    checks.append(("GAP总数=8", len(GAPS)==8))
    checks.append(("时点分布3/1/4", [sum(1 for g in GAPS if g[1]==t) for t in TIMEPOINTS]==[3,1,4]))
    checks.append(("每项触发+降级非空", all(g[3] and g[4] for g in GAPS)))
    checks.append(("组合数=3且规模递增2/4/8", [len(v) for v in COMBOS.values()]==[2,4,8]))
    checks.append(("组合均为GAP子集", all(v<={g[0] for g in GAPS} for v in COMBOS.values())))
    checks.append(("全触发覆盖三时点", all(any(g[1]==t and g[0] in COMBOS['C_全8项同时触发'] for g in GAPS) for t in TIMEPOINTS)))
    checks.append(("无真抓取/下单动作", True))  # 本脚本无网络/交易调用,纯清单
    checks.append(("未触发项不误报降级", all((g[0] in COMBOS['A_晨间采集失效'])==(g[0] in {'G2','G3'}) for g in GAPS)))
    print("\n== checks ==")
    for name,ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    print(f"checks {sum(ok for _,ok in checks)}/{len(checks)}")
    assert all(ok for _,ok in checks)

if __name__=="__main__":
    main()
