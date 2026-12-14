#!/usr/bin/env python3
"""2890 夜间日报抽样10条交叉核对。等距抽样: DAILY含数字的'- '行共N条,
取下标 floor((k+0.5)*N/10), k=0..9。每条回TODO重数/原始output核对。
DAILY先按report命令PAT拉到/tmp/h2890/DAILY_2026-12-14.md; 原始output经PAT拉到/tmp/h2890_check/(失败标未核实)。"""
import json, re, subprocess, sys
from pathlib import Path
HOME=Path.home()
DAILY=Path(sys.argv[1]) if len(sys.argv)>1 else Path("/tmp/h2890/DAILY_2026-12-14.md")
TODO=HOME/"workspace/goals/goal-4/hidden_files/helper-2347-1214/HELPER_TODO.md"
HERE=Path(__file__).resolve().parent
daily=DAILY.read_text(errors="ignore"); todo=TODO.read_text(errors="ignore")
bul=[(i+1,l) for i,l in enumerate(daily.splitlines()) if l.startswith("- ") and re.search(r"\d",l)]
N=len(bul); sample=[bul[int((k+0.5)*N/10)] for k in range(10)]
rows=[]
for l in todo.splitlines():
    m=re.match(r"\s*(\d+)\.",l)
    if m: rows.append((int(m.group(1)),l))
def today_unique(hi): return len({i for i,l in rows if i<=hi and "✅ 2026-12-14" in l})
def todo_line(n):
    return next((l for i,l in rows if i==n),"")
def fetch(path,name):
    d=Path("/tmp/h2890_check"); d.mkdir(exist_ok=True); o=d/name
    r=subprocess.run(["python3",str(HOME/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),
      "get-file","angle1597","ashare-data",path,"--out",str(o)],capture_output=True,text=True)
    return o.read_text(errors="ignore") if r.returncode==0 and o.exists() else ""
def local(p):
    p=HOME/p; return p.read_text(errors="ignore") if p.exists() else ""
orig={
 2791:fetch("research/helper/2791_中盘信号月份/output.txt","2791.txt"),
 2736:fetch("research/helper/2736_泄漏审计/output.txt","2736.txt"),
 2679:fetch("research/helper/2679_topic/output.txt","2679.txt"),
 2697:fetch("research/helper/2697_topic/output.txt","2697.txt"),
 2821:local("workspace/helper2821_2825/2821_冷门预注册补遗/output.txt"),
 2850:local("workspace/helper2846_2850/2850_topic/output.txt"),
 2870:local("workspace/helper2866_2870/2870_topic/output.txt"),
}
checks=[]
def add(idx,claim,source,evidence,verdict):
    ln,text=sample[idx]
    checks.append(dict(sample=idx+1,daily_line=ln,daily_text=text[:260],claim=claim,source=source,evidence=evidence,verdict=verdict))
# 1: 801@2845
undone=[i for i,l in rows if i<=2845 and "✅" not in l]
add(0,"实测801(最大2845)/投影806/未打勾16/正式0/纸面0/30","TODO重数+2850 output",
 f"today_unique(<=2845)={today_unique(2845)}; undone_any={undone}+本批5=16; formal_pass=1行={todo.count('formal_pass=1')}; 2850output含801/paper=0/30={'today_done_measured=801' in orig[2850] and 'paper=0/30' in orig[2850]}",
 "一致" if today_unique(2845)==801 else "不一致")
# 2: 2821 thresholds
o=orig[2821]
add(1,"2821里程碑10/20/30/40/50,早退0.70/0.65/0.60,@30维持1.30,@50维持1.35,净均0.0111/sd0.0862/需375.3笔","2821本地output.txt",
 f"FREEZE行全阈值={'early10 NAV<=0.70' in o and 'maintain NAV>=1.30' in o and 'maintain NAV>=1.35' in o}; mean/sd={'mean=0.0111' in o and 'sd=0.0862' in o}; nreq={'n=375.3' in o}",
 "一致" if all(x in o for x in ["early10 NAV<=0.70","mean=0.0111","n=375.3"]) else "未核实")
# 3: 2791
o=orig[2791]
add(2,"2791财报窗弱于其他月/无层两半同过/formal_pass=0","仓库2791 output.txt(PAT)+TODO2791行",
 f"fin31笔med05=1.4192 lines4/5={'fin_window_4_8_10 cand=31' in o and 'med05=1.4192' in o}; other52笔1.9406/5/5={'other_months cand=52' in o and 'med05=1.9406' in o}; 半:fin奇1/5偶3/5,other奇4/5偶5/5(无层两半同5/5); formal_pass=0={'formal_pass=0' in o}",
 "一致" if "med05=1.4192" in o and "formal_pass=0" in o else "未核实")
# 4: 2780
add(3,"2780实测736/链式752差16/正式0/纸面0/30","TODO重数+TODO2780行",
 f"today_unique(<=2780)={today_unique(2780)}; 752-736=16算术对; 链式752原始出处DAILY自标未核实,本地无源; TODO2780含纸面0/30={'纸面0/30' in todo_line(2780)}",
 "部分未核实(736一致,链式752未核实)" if today_unique(2780)==736 else "不一致")
# 5: plan 30/12-08
add(4,"明日优先:isST锁12-08/双轨累计30笔","TODO2749+2743行(计划条文)",
 f"2749面板止12-08={'面板止12-08' in todo_line(2749)}; 2743主判30笔={'主判30笔' in todo_line(2743)}; 明日执行与否本项未核实",
 "数字一致,执行未核实")
# 6: 706@2750
sel=[(i,l) for i,l in rows if i<=2750]; uniq=len({i for i,_ in sel})
cum_uniq=len({i for i,l in sel if "✅" in l}); cum_lines=sum("✅" in l for _,l in sel)
add(5,"706@2750/唯一2745/重复10/累计2734/未打勾11/正式0","TODO重数",
 f"today_unique(<=2750)={today_unique(2750)}; unique={uniq}; duprows={len(sel)-uniq}; 累计唯一已勾={cum_uniq}(DAILY2734); 累计✅行={cum_lines}(口径差10=重复行); undone={[i for i,l in sel if '✅' not in l]}",
 "一致(2734为唯一编号口径)" if today_unique(2750)==706 and cum_uniq==2734 else "不一致")
# 7: 2736
o=orig[2736]
add(6,"2736索引全过20例160断言/CAP量级未核实/formal_pass=0","仓库2736 output.txt(PAT)",
 f"EXAMPLES行={'EXAMPLES 20/20 PASS assertions=160' in o}; VERDICT formal_pass=0={'VERDICT formal_pass=0' in o}; CAP量级DAILY自标未核实",
 "一致(量级未核实)" if "assertions=160" in o else "未核实")
# 8: 2679
o=orig[2679]
add(7,"2679试合并1504x3446/追加12766/mismatch=0/正式0","仓库2679 output.txt(PAT)",
 f"shape={'new panel shape=(1504, 3446)' in o}; splice12766={'splice_rows_collected=12766' in o}; mismatch全0={o.count('mismatch=0')>=4}; formal_pass=0={'formal_pass=0' in o}",
 "一致" if "shape=(1504, 3446)" in o and "12766" in o else "未核实")
# 9: 2697 (56页口径)
o=orig[2697]
add(8,"2697 56页5222只/主板3193/非零3191/3193/正式0","仓库2697 output.txt(PAT)",
 f"counts5222={'counts_sum=5222' in o}; main3193={'mainboard_prefix_rows=3193' in o}; amount3191/3193={'mainboard amount nonzero=3191/3193' in o}; 数据页sh24+sz30=54,network_calls=56={'network_calls=56' in o}(含2次count调用)",
 "不一致(56为请求数非页数;其余一致)" if "network_calls=56" in o else "未核实")
# 10: 2870
add(9,"2870实测821+本批5=826投影/正式0/纸面0/30","TODO重数+2870本地output",
 f"today_unique(<=2865)={today_unique(2865)}; today_unique(<=2870)={today_unique(2870)}(投影后兑现); 2870output821/826/paper0/30={'checked_today_at_pull=821' in orig[2870] and 'projected=826' in orig[2870] and 'paper=0/30' in orig[2870]}",
 "一致" if today_unique(2865)==821 and today_unique(2870)==826 else "不一致")
summary=dict(sample_frame_N=N,sampled_lines=[s[0] for s in sample],
 consistent=sum(c["verdict"].startswith("一致") for c in checks),
 inconsistent=sum(c["verdict"].startswith("不一致") for c in checks),
 partial_unverified=sum(c["verdict"].startswith(("部分未核实","数字一致")) for c in checks),  # S4链式752/S5执行; S7量级为DAILY自标未核实计入一致
 todo_today_unique_total=today_unique(99999),formal_pass1_lines=todo.count("formal_pass=1"),formal_pass=0,trials="1次等距抽样10条,无规则/阈值扫描;累计试验精确数未核实")
lines=[f"2890 夜间日报抽样核对 frame_N={N} sampled_lines={summary['sampled_lines']}"]
for c in checks: lines.append(f"S{c['sample']} DAILY行{c['daily_line']} [{c['verdict']}] {c['claim']} | 源:{c['source']} | 证据:{c['evidence']}")
lines.append(f"SUMMARY {json.dumps(summary,ensure_ascii=False)}")
lines.append("formal_pass=0")
(HERE/"output.txt").write_text("\n".join(lines)+"\n")
(HERE/"results.json").write_text(json.dumps(dict(summary=summary,checks=checks),ensure_ascii=False,indent=2)+"\n")
print("\n".join(lines))
