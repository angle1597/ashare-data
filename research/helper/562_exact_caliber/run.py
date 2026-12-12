#!/usr/bin/env python3
"""562 EXACT口径三版对照: 基于已落盘数字的集合算术(不重跑面板).
来源(仓内实拉 2026-12-12):
 552_exact_limit_source/output.txt: FUNNEL adj220/169 raw229/174, OVERLAP both220 adj_only0 raw_only9
 557_preclose_check/output.txt: FUNNEL preclose234/178, OVERLAP raw229/preclose234 both229 pre_only5;
   adj/preclose both220 pre_only14; 格级 adj94137 raw100706 preclose101206 (report.md);
   preclose独有vs raw 566=首行375+除权189+浮点2; raw独有vs preclose 66(浮点半分边界)
 559_exact_ledger_fill/output.txt: FILL220 validate220/220 derived220 official_blank220, 判别自测一致
原始面板不在本项重算范围; 下列为落盘数字的一致性校验+差异算术, 非新回测.
"""
# 落盘数字
adj, raw, pre, pre_ex = 220, 229, 234, 229   # pre_ex=preclose剔5上市首日误报(557)
days = {"adj":169, "raw":174, "pre":178}
funnel = {  # lu_prev,no_lu_prev2,main_valid,rp60,signals (557表)
 "adj":(90574,67927,54278,11971,220),
 "raw":(96867,71429,56718,12597,229),
 "pre":(97329,71652,56949,12727,234)}
cells = {"adj":94137, "raw":100706, "pre":101206}
overlap = {("adj","raw"):(220,0,9), ("adj","pre"):(220,0,14), ("raw","pre"):(229,0,5)}  # both,a_only,b_only

# 一致性断言
assert adj+9==raw and raw+5==pre and pre-5==pre_ex==raw
for (a,b),(both,ao,bo) in overlap.items():
    na={"adj":adj,"raw":raw,"pre":pre}[a]; nb={"adj":adj,"raw":raw,"pre":pre}[b]
    assert both+ao==na and both+bo==nb, (a,b)
assert 375+189+2==566
print("CONSISTENCY all asserts PASS (220+9=229, 229+5=234, overlaps闭合, 566=375+189+2)")
print(f"SET adj220 ⊂ raw229 = preclose剔首行229 ⊂ preclose原234; adj独有0 raw独有(vs pre)0")
print(f"DIFF raw-adj = +{raw-adj}信号 ({(raw-adj)/adj:+.2%}), 信号日 {days['adj']}->{days['raw']} (+{days['raw']-days['adj']})")
print(f"DIFF pre_ex-raw = {pre_ex-raw}信号 (逐个相同,557); pre原-raw = +{pre-raw} 全为上市首日误报")
for i,name in enumerate(["lu_prev","no_lu_prev2","main_valid","rp60","signals"]):
    print(f"FUNNEL {name}: adj={funnel['adj'][i]} raw={funnel['raw'][i]} pre={funnel['pre'][i]} "
          f"raw-adj={funnel['raw'][i]-funnel['adj'][i]:+d} pre-raw={funnel['pre'][i]-funnel['raw'][i]:+d}")
print(f"CELLS 涨停触发格 adj={cells['adj']} raw={cells['raw']} pre={cells['pre']} "
      f"raw-adj={cells['raw']-cells['adj']:+d} pre-raw={cells['pre']-cells['raw']:+d} (净; 独有格 pre566/raw66 见557)")
# 442满50判别的影响算术(示意, 非预测): 换口径多9/220
print(f"JUDGE50 示意: 历史信号率 raw/adj={raw/adj:.4f}; 满50笔期望多收约 {50*(raw-adj)/adj:.2f} 笔"
      f" (按历史比例折算, 前瞻实际数未核实)")
print("JUDGE50 均值敏感度公式: 全样本 mean229-mean220 = (9/229)*(mean9-mean220); "
      "9笔收益未核实(557无新回测), 方向/量级不可断言")
for d in (0.01,0.02,0.05):
    print(f"  若 mean9-mean220={d:+.0%} (假设值) 则全样本均值移 {9/229*d:+.4%}; 442维持线净均值>=+0.40%(559)")
print("FREQ 历史信号/年(1430交易日≈5.9年折算, 描述性): "
      f"adj={adj/ (1430/242):.1f} raw={raw/(1430/242):.1f} (242日/年为折算假设, 未核实)")
print("LEDGER 559: 220/220校验 derived220 official恒空 判别自测带/不带derived一致 -> adj口径台账可直接续用")
print("VERDICT 定版建议: 442判别期维持adj220冻结口径(不需新预注册); raw229/preclose229任一替换均属新口径须另立预注册并行影子记账、独立满50、不得混计; 若另立选preclose剔首行229(与raw历史同集但除权参考价正确), 不选raw定版; 官方涨停价到手同理另立")
