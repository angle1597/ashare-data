"""1363 12-14纸面首日执行单校验:三时点checklist+失败分支完整性。"""
CHECKLIST={
 "09:20_执行人确认":["执行人姓名填实(1358占位)","确认seed=0双流(1353)","确认基日2026-12-11=1.0(1353)","确认W4主判定层=事件层(1362)","确认eps判别线240日冻结(1348)"],
 "09:25_竞价抓取":["09:25:10首抓新浪hq批量(1358)","失败重试<=3次09:29:30截止","403/429立即停源不绕限","备源腾讯qt仅主源失败时","缺失记no_open_price不补造","W4落带[0.960,0.970]判定20只候选"],
 "收盘_台账":["eps候选sz001234 traded且非封死涨停核验","恐慌nDN计数与50门判定","daily45/trades37/signals30字段填齐(1345)","isST占位日记账不计数(1348)","两只ST嫌疑sh600818/sh603825状态登记(1359)"],
}
FAIL={
 "执行人未填实":"当日只记录不计数,顺延首个有效日",
 "竞价全缺失":"W4当日事件记no_open_price,eps收盘腿照常,有效日计数待data_status判定",
 "403/429":"停该源,切备源一次,仍失败记缺失,不重试风暴",
 "eps候选封死涨停":"记买不进不顺延追价,槽位空置",
 "isST仍占位":"记账不计数,补数后correction(1364流程)",
 "规则被改":"预注册失效清零重数(1348/1362)",
}
def main():
    n=sum(len(v) for v in CHECKLIST.values())
    assert set(CHECKLIST)=={"09:20_执行人确认","09:25_竞价抓取","收盘_台账"}
    assert all(len(v)>=5 for v in CHECKLIST.values())
    assert len(FAIL)>=6 and all(FAIL.values())
    for k,v in CHECKLIST.items():
        print(k, len(v), "项")
        for x in v: print("  -",x)
    print("失败分支",len(FAIL))
    for k,v in FAIL.items(): print("  ",k,"->",v)
    print(f"checklist_total={n} fail_branches={len(FAIL)} PASS")
    print("verdict=执行单就绪;执行人占位与竞价源实测未核实,09:20前填实否则当日不计数;无过线")
if __name__=="__main__": main()
