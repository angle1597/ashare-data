"""6541 W4计数推进触发清单冻结: 清单自检, 只列清单不看收益.
当前状态取自6531/6536已核实计数; 不读任何收益字段, 不改账本."""
# --- 已核实当前状态 (6531/6536) ---
ISST_COMPLETE, TOTAL_DAYS = 724, 731
GAP_START, GAP_END, GAP_DAYS, GAP_ROWS = "2026-12-09", "2026-12-17", 7, 22336
JUDGEABLE_IN_PERIOD = 0          # 判别期2026-12-14~17可判天数
N_COUNTED, TARGET_N = 0, 50
FUNNEL = (55, 1, 0)              # cand_priceonly / band_priceonly / band_counted
LAST_LEDGER_DATE = "2026-12-18"  # 6536补记行

# --- 冻结清单: 首个可判日计数流程 (补齐后照此执行, 不临场改) ---
CHECKLIST = [
    ("T1触发", "信号日isST齐全判定: 当日全部行isST非空(=100%,行数>0)才可判; 任一行空=fail-closed整日不可判,不用99%档", "frozen"),
    ("T2触发", "首个可判日定义: 缺口补齐后首个满足T1的信号日; 判别期已落账0天不回填,计数只向前推进", "pending"),
    ("T3触发", "落账时点: checkpoint_date>账本末行日期且>=16:40决策时点后才append", "pending"),
    ("F1漏斗", "第一段cand_priceonly: 按冻结W4价格条件计候选(参数不调),只计数", "frozen"),
    ("F2漏斗", "第二段band_priceonly: 候选中落入冻结低开带内者,只计数", "frozen"),
    ("F3漏斗", "第三段band_counted: 带内且信号日isST齐全且非ST者才计入n; isST缺失者停在第二段", "frozen"),
    ("N1推进", "n_new=n_old+本期band_counted; n只增不减,封顶判定50,不跨期重复计同一笔", "frozen"),
    ("N2推进", "检查点: 每满10笔或自然月末先到者append一行,只报n/日期范围/isST齐全天数/漏斗三段", "pending"),
    ("G1守卫", "append-only: 旧字节须为新文件精确前缀,首行与补记行原文不改", "frozen"),
    ("G2守卫", "五拒绝: 重放/同日改/空白HOLD回填/未来日/决策时点前,任一命中拒绝落账", "frozen"),
    ("S1封存", "收益封存至50笔: 检查点行无收益字段,不看不报收益/胜率/t/均值,不调参", "frozen"),
    ("S2封存", "满50笔一次性判定(6521/92门槛不变),中途计数不触发判定", "pending"),
]
LEDGER_FIELDS = ["checkpoint_date","n_counted","target_n","date_range_start",
                 "date_range_end","isST_complete_days","funnel_cand_priceonly",
                 "funnel_band_priceonly","funnel_band_counted","note"]
BANNED = {"return","pnl","win_rate","weekly_t","mean_return","profit"}

def main():
    print(f"state isST_complete={ISST_COMPLETE}/{TOTAL_DAYS} gap={GAP_START}..{GAP_END} days={GAP_DAYS} rows={GAP_ROWS}")
    print(f"state judgeable_days_in_period={JUDGEABLE_IN_PERIOD} n={N_COUNTED}/{TARGET_N} funnel={FUNNEL[0]}/{FUNNEL[1]}/{FUNNEL[2]} last_ledger={LAST_LEDGER_DATE}")
    # 自检断言 (计数内部一致性)
    assert ISST_COMPLETE + GAP_DAYS == TOTAL_DAYS
    assert FUNNEL[0] >= FUNNEL[1] >= FUNNEL[2] >= 0
    assert JUDGEABLE_IN_PERIOD == 0 and FUNNEL[2] == 0 and N_COUNTED == 0
    assert 0 <= N_COUNTED <= TARGET_N
    assert not (set(LEDGER_FIELDS) & BANNED), "ledger must have no return fields"
    print("check funnel_monotonic PASS 55>=1>=0")
    print("check judgeable0_implies_counted0 PASS")
    print("check ledger_fields_no_return PASS fields=" + ",".join(LEDGER_FIELDS))
    for code, text, status in CHECKLIST:
        verdict = "PASS(已冻结)" if status == "frozen" else "未触发(待缺口补齐/待满额)"
        print(f"{code} {verdict} {text}")
    triggered = JUDGEABLE_IN_PERIOD > 0
    print(f"first_judgeable_day_triggered={triggered} (缺口未补齐,计数不推进,n保持0/50)")
    print("return_fields=none (sealed until 50 per 6521); script reads no return data")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
