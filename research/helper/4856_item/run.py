#!/usr/bin/env python3
"""4856: 62 ledger v2 (20 fields, 4851) vs 548/632 (28 cols, 4836) alignment check.
Check only, no booking. Headers copied verbatim from 4851/4836 reports."""
import hashlib

H62 = "date,code,direction,signal_price,p0927,p0932,fill_price,slippage_pct,sealed_deferred,downgrade_mark,candidate,point_in_time_isST,p0927_time,p0927_source,p0932_time,p0932_source,fill_time,fill_source,fill_is_proxy,ledger_header_version".split(",")
H28 = "date,code,direction,signal_price,p0927,p0932,fill_price,slippage_pct,sealed_deferred,downgrade_mark,candidate,signal_pub_date,stat_date,eps_prev,eps_ttm,buy_date,pos60_prev,ret20_prev,prev_close,open_paper,shares_paper,exit_date_paper,exit_close_paper,slippage_buy_bps,slippage_sell_bps,net_ret,status,note".split(",")

# Semantic notes: field -> (class, counterpart/gap note)
# class: EXACT (same name+position+semantics), CONFLICT (same name, enum/value conflict),
#        PARTIAL (free-text/derived partial equivalent only), NONE (no counterpart)
NOTES_62 = {
 "point_in_time_isST": ("NONE", "28列无点时isST位；548/632入账无法fail-closed留痕"),
 "p0927_time": ("NONE", "28列无时点标签；09:27口径仅靠列名约定"),
 "p0927_source": ("PARTIAL", "28列仅note自由文本可记来源，非结构化必填"),
 "p0932_time": ("NONE", "28列无时点标签"),
 "p0932_source": ("PARTIAL", "28列仅note自由文本"),
 "fill_time": ("NONE", "28列无fill时点；buy_date/exit_date_paper仅日期粒度"),
 "fill_source": ("PARTIAL", "4836要求note注明p0932代理，自由文本非枚举"),
 "fill_is_proxy": ("PARTIAL", "28列靠note注明代理，无显式0/1位，事后不可机检区分"),
 "ledger_header_version": ("NONE", "28列无表头版本位；4836的28列与4851的20列版本无法行内区分"),
}
NOTES_28 = {
 "signal_pub_date": ("NONE", "62无披露日列；62信号日语义未核实，不可借用548披露口径"),
 "stat_date": ("NONE", "62无报告期列（548季报专属）"),
 "eps_prev": ("NONE", "548专属信号审计，62不适用"),
 "eps_ttm": ("NONE", "548专属信号审计，62不适用"),
 "buy_date": ("NONE", "62无往返键列；62一行一腿无candidate+code+buy_date配对键"),
 "pos60_prev": ("NONE", "548门审计，62无对应门字段（62门字段未核实）"),
 "ret20_prev": ("NONE", "548门审计，62无对应"),
 "prev_close": ("PARTIAL", "62 signal_price仅审计；548买腿signal_price=prev_close映射在62未声明"),
 "open_paper": ("PARTIAL", "548买腿fill_price=open_paper；62 fill_price来源由fill_source声明，无open_paper列"),
 "shares_paper": ("NONE", "62无纸面股数列；62腿数/仓位口径未核实"),
 "exit_date_paper": ("NONE", "62无往返配对列（同buy_date缺口）"),
 "exit_close_paper": ("PARTIAL", "548卖腿fill/signal同值；62无此列，fill_source声明"),
 "slippage_buy_bps": ("NONE", "62无bps列，只存slippage_pct百分点；旧bps语义未核实不得/100直入"),
 "slippage_sell_bps": ("NONE", "同上，卖腿bps语义未核实"),
 "net_ret": ("NONE", "62无往返收益列；62收益口径未核实/HOLD"),
 "status": ("PARTIAL", "62 sealed_deferred覆盖deferred一态，open/closed无对应位"),
 "note": ("PARTIAL", "62以结构化source/proxy列替代自由文本，无note列"),
}

def main():
    assert len(H62) == 20 and len(set(H62)) == 20, H62
    assert len(H28) == 28 and len(set(H28)) == 28, H28
    shared = [f for f in H62 if f in H28]
    only62 = [f for f in H62 if f not in H28]
    only28 = [f for f in H28 if f not in H62]
    union = list(dict.fromkeys(H62 + H28))
    # position check for shared
    pos_same = [f for f in shared if H62.index(f) == H28.index(f)]
    pos_diff = [f for f in shared if H62.index(f) != H28.index(f)]
    print(f"h62_fields={len(H62)} h28_cols={len(H28)} union={len(union)}")
    print(f"shared_name={len(shared)} shared_same_position={len(pos_same)} shared_diff_position={len(pos_diff)}")
    print(f"coverage_62={len(shared)}/20={len(shared)/20:.4f} coverage_28={len(shared)}/28={len(shared)/28:.4f}")
    print(f"only62={len(only62)} only28={len(only28)}")
    print("shared=" + ",".join(shared))
    print("only62_list=" + ",".join(only62))
    print("only28_list=" + ",".join(only28))
    print(f"h62_sha256={hashlib.sha256(','.join(H62).encode()).hexdigest()}")
    print(f"h28_sha256={hashlib.sha256(','.join(H28).encode()).hexdigest()}")
    print()
    print("== 20字段逐项映射 (62v2 -> 28列) ==")
    for i, f in enumerate(H62, 1):
        if f in H28:
            cls = "CONFLICT" if f == "candidate" else "EXACT"
            note = ("同名同位(第11列)但枚举冲突：62只含62，548/632模板枚举548|632不含62，不得互套"
                    if f == "candidate" else f"同名同位第{H28.index(f)+1}列，语义一致（4825核心）")
            print(f"{i:02d} {f} -> 28列第{H28.index(f)+1}列 [{cls}] {note}")
        else:
            cls, note = NOTES_62[f]
            print(f"{i:02d} {f} -> 无对应列 [{cls}] {note}")
    print()
    print("== 28列逐项映射 (28列 -> 62v2) ==")
    for i, f in enumerate(H28, 1):
        if f in H62:
            cls = "CONFLICT" if f == "candidate" else "EXACT"
            print(f"{i:02d} {f} -> 62v2第{H62.index(f)+1}字段 [{cls}]")
        else:
            cls, note = NOTES_28[f]
            print(f"{i:02d} {f} -> 无对应字段 [{cls}] {note}")
    # gap accounting
    gaps62 = [f for f in only62]                      # 62 fields missing in 28
    gaps28 = [f for f in only28]                      # 28 cols missing in 62
    partial62 = [f for f in only62 if NOTES_62[f][0] == "PARTIAL"]
    none62 = [f for f in only62 if NOTES_62[f][0] == "NONE"]
    partial28 = [f for f in only28 if NOTES_28[f][0] == "PARTIAL"]
    none28 = [f for f in only28 if NOTES_28[f][0] == "NONE"]
    print()
    print(f"gap_62_not_in_28={len(gaps62)} (NONE={len(none62)} PARTIAL={len(partial62)})")
    print(f"gap_28_not_in_62={len(gaps28)} (NONE={len(none28)} PARTIAL={len(partial28)})")
    print(f"semantic_conflict=1 (candidate枚举) exact_shared={len(shared)-1}")
    print(f"total_gap_items={len(gaps62)+len(gaps28)+1} (含candidate枚举冲突1)")
    # assertions
    assert shared == H62[:11] == H28[:11]
    assert len(only62) == 9 and len(only28) == 17 and len(union) == 37
    assert set(NOTES_62) == set(only62) and set(NOTES_28) == set(only28)
    assert len(partial62) == 4 and len(none62) == 5
    assert len(partial28) == 5 and len(none28) == 12
    print("booked_real=0 paper_62=0/30 paper_548=0/30 paper_632=0/30 formal_pass=0 check_only=1")
    print("ALL_ASSERTIONS=PASS")

if __name__ == "__main__":
    main()
