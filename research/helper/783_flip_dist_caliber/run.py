#!/usr/bin/env python3
"""783 配对翻号距离三口径构成（只描述）
前置: 758_paired_flip_dist/report.md (PAT get-file, sha fe94652c)
输入全部抄758报值: 两票 -7.925/-1.888pp, 差6.037pp, 全样本w=50%,
平均超额-0.069pp, 翻号w*=51.13-51.14%, DiD -4.036pp,
单笔翻号w: sz002452 44.41% / sh603429 20.51% / sh603801 88.47%
"""
# 758 inputs
deep, shallow = -7.925, -1.888          # sh603086 / sh603599 pp
diff = abs(deep - shallow)              # 6.037 pp 两票差 = 斜率 dE/dw (pp/单位w)
w0 = 0.50
E0 = -0.069                             # 全样本平均超额 pp (753/758报值)
did = 4.036                             # |DiD| pp
swing = diff / 2                        # 留一摆动 3.0185 pp (758报3.018)
dw_753 = 0.069 / diff                   # 753口径 Δw (单位)
dw_758 = 0.5113 - w0                    # 758三位小数复算 Δw
singles = [("sz002452", 0.4441), ("sh603429", 0.2051), ("sh603801", 0.8847)]

print("INPUT783 deep=%.3f shallow=%.3f diff=%.3f w0=%.2f E0=%.3f |DiD|=%.3f swing=%.4f"
      % (deep, shallow, diff, w0, E0, did, swing))
print("FLIP783 dw_753=%.4fpp_w dw_758recalc=%.4fpp_w w*_753=%.2f%% w*_758=51.13%%"
      % (dw_753*100, dw_758*100, (w0+dw_753)*100))

# 三口径: 同一距离的三种分母
print("\nCALIBER783 三口径 (均值翻号距)")
rows = [
    ("A 权重距 Δw", dw_753*100, "pp权重", dw_753*100/100, "全权重域[0,1]=100pp"),
    ("A' 权重距/端点距", dw_753*100, "pp权重", dw_753*100/50, "到留一端点50pp"),
    ("B 超额距 ΔE", abs(E0), "pp", abs(E0)/diff, "两票差6.037pp"),
    ("B' 超额距/摆动", abs(E0), "pp", abs(E0)/swing, "留一摆动3.0185pp"),
    ("B'' 超额距/|DiD|", abs(E0), "pp", abs(E0)/did, "|DiD|4.036pp"),
    ("C 相对摆动 Δw/w0", dw_753*100, "pp权重", dw_753/w0, "相对自身权重50%"),
]
for name, val, unit, ratio, denom in rows:
    print("  %-18s %7.4f %-6s / %-18s = %.4f%%" % (name, val, unit, denom, ratio*100))

# 代数恒等: B = A, B' = C = 2A (因 swing=diff/2, w0=1/2, ΔE=diff*Δw)
print("IDENT783 dE=diff*dw: %.4f vs |E0|=%.3f ; B-A=%.6fpp ; C-2A=%.6fpp ; B'-C=%.6fpp"
      % (diff*dw_753, abs(E0), abs(E0)/diff*100-dw_753*100,
         dw_753/w0*100-2*dw_753*100, abs(E0)/swing*100-dw_753/w0*100))
print("SPAN783 三口径相对量级 min=%.2f%% (A/B) max=%.2f%% (C/B') 倍数=%.2fx DiD口径=%.2f%%居中"
      % (dw_753*100, dw_753/w0*100, (dw_753/w0)/dw_753, abs(E0)/did*100))

# 单笔翻号距三口径对照: E_i(w0)=diff*(w0-w*_i), Δw_i=w*_i-w0
print("\nSINGLE783 单笔翻号距 (w*抄758 TRADE758)")
print("  %-9s %7s %9s %9s %9s %9s %8s" % ("票","w*%","Δw_pp","ΔE_pp","A/B%","C/B'%","距均值倍"))
mean_dw = dw_753*100
for code, ws in singles:
    dw = (ws - w0) * 100
    dE = diff * (w0 - ws)               # 全样本点单笔超额, 翻号需移动 -dE
    print("  %-9s %6.2f%% %+8.2f %+8.3f %8.2f%% %8.2f%% %7.2fx"
          % (code, ws*100, dw, dE, abs(dw), abs(dw)/50*100, abs(dw)/mean_dw))
    # 注 A/B%: |Δw|pp/100pp = |ΔE|/diff, 数值等于|Δw|的pp数; C/B': |Δw|/50
nearest = min(abs(ws-w0)*100 for _, ws in singles)
print("NEAREST783 最近单笔|Δw|=%.2fpp 均值|Δw|=%.4fpp 比=%.2fx ; 三口径下比值不变(线性缩放)"
      % (nearest, mean_dw, nearest/mean_dw))
# 均值超额=单笔超额均值核对
Es = [diff*(w0-ws) for _, ws in singles]
print("CHECK783 单笔超额 %s 均值=%.4fpp vs E0=%.3fpp (差源于w*两位小数舍入)"
      % (["%+.3f" % e for e in Es], sum(Es)/3, E0))
print("COST783 沿758: 成本0.25/0.5/1%均匀平移, Δw/ΔE三档不变, 三口径同不变")
print("NOTE783 三口径非独立证据: ΔE=6.037*Δw恒等, 换分母只乘常数; 排序/倍数稳健, 绝对%随分母差2倍")
