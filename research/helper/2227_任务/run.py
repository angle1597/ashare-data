# 2227 2219价格分母无守卫输入构造（只测试不改代码）
import math
# 2219/原文核实(research/scripts/backtest.py sha a8c021c1):无守卫价格分母处
sites=[
 ("L59 pct","c[-2]",lambda d:(10.0/d-1)*100),
 ("L64 ret20","c[-21]",lambda d:(10.0/d-1)*100),
 ("L65 upper","x.c",lambda d:(10.5-d)/d*100),
 ("L68 night","k[j-1].c",lambda d:10.0/d-1),
 ("L69 intra","k[j].o",lambda d:10.0/d-1),
 ("L80 mom5","c[-6]",lambda d:(10.0/d-1)*100),
 ("L82 atrp","c[-1]",lambda d:0.2/d*100),
 ("L83 vol10","c[j-1]",lambda d:10.0/d-1),
 ("L93-99 outcome","b=T+1 open",lambda d:10.0/d-1),
 ("L120 rotation","peak",lambda d:1.0/d-1),
]
inputs=[("zero",0.0),("negative",-10.0),("nan",float("nan")),("inf",float("inf")),("tiny",1e-9),("missing_None",None),("normal",10.0)]
checks=[]
def ck(n,c): checks.append(bool(c)); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")
silent=0; loud=0
for site,den,fn in sites:
    for name,val in inputs:
        try:
            r=fn(val)
            kind="SILENT" if name!="normal" else "OK"
            if name!="normal": silent+=1
            print(f"CASE {site} denom={den} input={name} result={r} {kind}")
        except Exception as e:
            loud+=1; print(f"CASE {site} denom={den} input={name} RAISE {type(e).__name__} LOUD")
print(f"TOTAL cases={len(sites)*len(inputs)} silent_wrong={silent} loud_raise={loud}")
# 每处:zero/None响亮抛错;negative/nan/inf/tiny静默错值
ck("sites_10", len(sites)==10)
ck("silent_40", silent==40)   # 10处 x (negative,nan,inf,tiny)
ck("loud_20", loud==20)       # 10处 x (zero,None)
ck("nan_propagates_silent", math.isnan(sites[0][2](float("nan"))))
ck("negative_flips_sign_silent", sites[0][2](-10.0)==-200.0)
ck("tiny_explodes_silent", sites[0][2](1e-9)>1e9)
p=sum(checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p==len(checks)
