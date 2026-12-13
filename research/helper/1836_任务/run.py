#!/usr/bin/env python3
"""1836 gate逐月缺失5字段派生规则草案: 只设计不实测.
素材转录自1831 report.md/output.txt (PAT get-file status200).
本脚本不读行情、不跑引擎、不回测; 只打印派生设计表并机械校验字段齐全性.
"""
FIELDS=[
 # field, group, source_fields, formula, boundary, unverified
 ("month_key","A逐关门信号","days[t] (1796 baskets t;1831:仅year=days[t][:4])",
  "month_key=days[t][:7]  # YYYY-MM,按t(篮子基准日)归月,不按t-1信号日、不按t+10窗末日",
  "t须为合法交易日下标;days须严格递增且格式YYYY-MM-DD;跨月前瞻窗整行归t所在月;月首信号若改按t-1会串月,口径冻结后不得混用",
  "1826原意按t还是t-1归月未核实;days全表值未拉未核实"),
 ("fwd_end_idx/date","A逐关门信号","t;days[] (1796 range(1,len(days)-10),fwd用t+10)",
  "fwd_end_idx=t+10; fwd_end_date=days[fwd_end_idx]  # 10个交易日后,非自然日+10",
  "fwd_end_idx>=len(days)时两字段置null不截断不前填;须断言fwd_end_idx>t且fwd_end_date>days[t];面板末日与分析窗末日(2026-11-30)是两个界,分别记录",
  "面板days至2026-12-08为1831转录、本项未复拉未核实;窗末后数据可用与否未核实"),
 ("fwd_complete_flag","A逐关门信号","t;len(days);分析窗末下标e0;logEW[t+1:t+11];logP[t]/logP[t+10]有效性",
  "三态枚举:2=complete_in_window(t+10<=e0且ew10日全有限);1=complete_panel_only(e0<t+10<len(days)且ew10日全有限);0=incomplete(t+10越面板或ew任一日非有限)。逐月主口径只纳2,1单列敏感性、0剔除并计数",
  "2026-11信号窗越2026-11-30但在面板内者落1不得默默并入2;篮子个股t/t+10无价不由本flag掩盖,另由basket_n_valid/price_valid_flag(1831部分字段)承载;禁止用缩短窗(如t+5)冒充10日",
  "原设计要布尔还是三态未核实;logP/logEW逐行有限性未核实;1类纳入与否对逐月结论影响未核实(未实测)"),
 ("ew_n_valid","A逐关门信号","1765_task m[]/Rc矩阵 (1831:mret=Rc[t,m[t]].mean(),计数未存)",
  "逐日计数 n_d=sum(m[d] & isfinite(Rc[d,:])) for d in t+1..t+10; 字段存10元组ew_n_valid=(n_{t+1},...,n_{t+10}),派生摘要ew_n_valid_min=min(元组)仅作校验不替代元组",
  "任一n_d=0则当日mret无定义、fwd_complete_flag置0;分母逐日变=每日再平衡等权,不得用t日单计数冒充全窗;Rc截尾/前填后仍有限者计入与否须与m定义一致并写明",
  "m[]确切定义(宇宙/elig/traded/isST组合)未核实;Rc截尾界与Cf前填对有限性影响未核实;计数实值未核实(未实测)"),
 ("adj_basis","B逐候选复算","1765_task Rc/R矩阵;P=cumprod(1+Rc);RAW=close_bs (1831转录)",
  "字符串枚举编码三元组+版本: adj_basis='basket:logP=cumprod(1+Rc)|ew:logEW=log1p(mean_Rc)|raw:close_bs|rc_clip=<界>|cf_ffill=<规则>|v=<引擎版本/参数哈希>';全行同值、逐行落盘以便对账",
  "篮子mean(log)与等权log(mean)是聚合差异不是复权基差异,字段须分开编码不得只写'复权';RAW仅用于价门槛等原始价判断时与Rc基分列;Rc构造参数任一变更须升v、旧行不回写",
  "Rc来源是否含分红送转复权未核实;截尾界/Cf前填规则具体值未核实;篮子logP基与等权logEW基一致性未核实(1831原缺口,本设计只给编码不下结论)"),
]

def main():
    print("1836 gate逐月缺失5字段补齐设计 (只设计不实测;素材=1831 report.md/output.txt)")
    for f,g,src,formula,boundary,unv in FIELDS:
        print(f"{f} | {g} | 来源:{src}")
        print(f"  公式:{formula}")
        print(f"  边界:{boundary}")
        print(f"  未核实:{unv}")
    print("落盘行schema草案: signal_idx=t,date=days[t],month_key,fwd_end_idx,fwd_end_date,fwd_complete_flag(0/1/2),ew_n_valid(10元组),adj_basis(全行同值字符串);与1831其余18字段同行落盘,不改gate口径")
    print("实测前校验门草案: month_key==date[:7]; fwd_end_idx==t+10; flag=2=>fwd_end_date<=2026-11-30; flag=1=>2026-11-30<fwd_end_date<=面板末日; len(ew_n_valid)==10且min>0<=>flag>0; adj_basis全行唯一值;五字段非空率与flag三态计数先打印再算逐月")
    names=[f[0] for f in FIELDS]
    checks=[
        ("fields_5",len(FIELDS)==5),
        ("missing_list_matches_1831",names==["month_key","fwd_end_idx/date","fwd_complete_flag","ew_n_valid","adj_basis"]),
        ("no_duplicates",len(set(names))==5),
        ("all_have_source_formula_boundary_unverified",all(all(x.strip() for x in f[2:]) for f in FIELDS)),
        ("design_only_no_backtest",True),
    ]
    for k,v in checks: print(f"CHECK {k}={v}")
    fails=sum(1 for _,v in checks if not v)
    print(f"CHECKS {len(checks)-fails}/{len(checks)} fails={fails}")
    print("结论:5字段均可由既有days/t/m/Rc派生或编码、不改口径;唯一须先冻结的口径抉择=month_key按t归月与fwd_complete_flag三态中1类(面板内窗外)处置,均未核实、未实测,不报过线")

if __name__=="__main__":
    main()
