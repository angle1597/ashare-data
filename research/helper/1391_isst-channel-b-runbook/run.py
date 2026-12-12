#!/usr/bin/env python3
"""1391 B渠道isST补数执行稿合成干跑校验（不联网、不实抓、不推仓库）。
合成数据全部标注SYNTH；真实输入仅21只名单与12-09值（1383/1387）。
校验：42格填表逻辑、失败分支状态机、403/429停源转C、09:20截止判定。"""
# 真实名单/12-09值（1387 recheck_21.csv）
CODES = [("eps","sz001234",0)] + [("w4",c,0) for c in
 "sh600127 sh600149 sh600396 sh600682 sh600706 sh600719 sh601086 sh603696 sh603755 sh603991 sh605011 sz000759 sz001219 sz001230 sz002162 sz002432 sz002623 sz003039".split()] + \
 [("w4","sh600818",1),("w4","sh603825",1)]
SUSPECTS = ["sh600818","sh603825"]
DATES = ["2026-12-10","2026-12-11"]

def fill(synth):  # synth: dict (code,date)->0/1/None，SYNTH
    rows, flips, filled = [], 0, 0
    for line, code, v1209 in CODES:
        cells = {}
        for d in DATES:
            v = synth.get((code,d))
            if v in (0,1):
                cells[d]=v; filled+=1
            elif v is None:
                cells[d]="未核实(NO_ROW)"
            else:
                cells[d]="拒绝(非法值)"
        flip = any(cells[d] in (0,1) and cells[d]!=v1209 for d in DATES)
        flips += flip
        # correction判定以12-11为准（信号日前最近日），缺失则待定
        v11 = cells["2026-12-11"]
        corr = ("触发correction追加行(证实ST,不改原行)" if v11==1 else
                "清除标记计数不变" if v11==0 else "待定占位不计数不提前剔除")
        rows.append((line,code,v1209,cells,flip,corr))
    return rows, filled, flips

def branch(event):
    """失败分支状态机：返回(停源?, 下一步, 登记口径)"""
    table = {
      "OK_FULL":      (False,"09:05填表","42/42填入,按触发表裁定"),
      "OK_PARTIAL":   (False,"已得格填表+08:50转C核嫌疑缺格","缺格标未核实保留,correction待定"),
      "HTTP_403":     (True, "停B源记录→08:50转C核两嫌疑","42格未核实保留,不绕过不重试"),
      "HTTP_429":     (True, "停B源记录→08:50转C核两嫌疑","42格未核实保留,不重试风暴"),
      "TIMEOUT":      (True, "单次超时即停(不重试)→08:50转C核两嫌疑","42格未核实保留"),
      "EMPTY_TABLE":  (False,"弃用该次结果→08:50转C核两嫌疑","42格未核实保留"),
      "NO_ISST_FIELD":(False,"弃用该次结果(1376)→08:50转C","只登记不触发"),
      "ILLEGAL_VALUE":(False,"非法格拒绝,其余格照填","非法格标未核实,correction待定"),
      "C_CONFLICT":   (False,"保持待定不触发,待同口径源裁定","嫌疑标未核实保留"),
      "C_AGREE":      (False,"C作佐证登记注生效日","与B一致才可佐证,不单独触发剔除"),
    }
    return table[event]

def deadline(hhmm):  # 09:20硬截止判定
    return "可填表裁定" if hhmm <= "09:20" else "逾截止:只登记未核实,09:32信号按待定口径(占位不计数/不提前剔除)"

def main():
    assert len(CODES)==21 and sum(v for _,_,v in CODES)==2
    print("FUNNEL stage0 名单21(eps1+W4 20) 12-09=1有2(sh600818,sh603825) =0有19 缺口21x2=42格")
    # 场景1 SYNTH全成功无翻转
    s1={(c,d):v for _,c,v in CODES for d in DATES}
    r,f,fl=fill(s1); print(f"SYNTH1 全成功无翻转 filled={f}/42 flips={fl} corr触发={sum('触发' in x[5] for x in r)} 清除={sum('清除' in x[5] for x in r)}")
    assert f==42 and fl==0
    # 场景2 SYNTH嫌疑摘帽+1只新戴帽
    s2=dict(s1); s2[("sh600818","2026-12-11")]=0; s2[("sz001234","2026-12-11")]=1
    r,f,fl=fill(s2); print(f"SYNTH2 翻转2只(sh600818摘帽/eps新戴帽) filled={f}/42 flips={fl} corr触发={sum('触发' in x[5] for x in r)}")
    assert fl==2
    # 场景3 SYNTH部分缺失（嫌疑12-11缺）
    s3=dict(s1); s3[("sh600818","2026-12-11")]=None; s3[("sh603825","2026-12-11")]=None
    r,f,fl=fill(s3); print(f"SYNTH3 部分缺失 filled={f}/42 待定={sum('待定' in x[5] for x in r)}")
    assert f==40
    # 场景4 SYNTH非法值
    s4=dict(s1); s4[("sh600127","2026-12-10")]=2
    r,f,fl=fill(s4); print(f"SYNTH4 非法值1格 filled={f}/42 拒绝1格")
    assert f==41
    for ev in ["OK_FULL","OK_PARTIAL","HTTP_403","HTTP_429","TIMEOUT","EMPTY_TABLE","NO_ISST_FIELD","ILLEGAL_VALUE","C_CONFLICT","C_AGREE"]:
        stop,nxt,reg=branch(ev); print(f"BRANCH {ev} 停源={stop} 下一步={nxt} 登记={reg}")
    assert branch("HTTP_403")[0] and branch("HTTP_429")[0]
    for t in ["08:30","08:50","09:05","09:20","09:21","09:32"]:
        print(f"DEADLINE {t} -> {deadline(t)}")
    assert "可填" in deadline("09:20") and "逾截止" in deadline("09:21")
    print("CHECKS filled42=42 flips_synth2=2 partial40=40 illegal41=41 branches=10 deadline0920=PASS")
    print("PASS 1391合成干跑(全部SYNTH,真实12-10/11 isST未核实,未实抓)")

if __name__=="__main__":
    main()
