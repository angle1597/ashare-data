"""1364 两只ST嫌疑W4候选处置预登记:计数影响情景核算,不提前剔除。"""
CAND=20; SUSPECTS=["sh600818","sh603825"]
def scenario(confirmed):
    left=CAND-confirmed
    return left, confirmed/CAND
def main():
    for c in (0,1,2):
        left,share=scenario(c)
        print(f"confirmed_ST={c} candidates_left={left} removed_share={share:.4f}")
    # 事件层计数影响:若嫌疑票落带成事件后被证实ST,主层50笔中剔除并补记correction
    for ev in (0,1,2):
        print(f"events_from_suspects={ev} main_layer_count_adjust=-{ev} need_extra_events={ev}")
    print("flow=补数证实ST->台账追加correction行(不改原行)->候选池当日计数修正->已成事件从主层剔除并顺延补满50->判别线不变")
    print("flow=补数证实非ST->嫌疑标记清除,计数不变")
    print("flow=长期无补数->保持嫌疑标记,isST占位日记账不计数(1348)")
    print("PASS verdict=不提前剔除;最坏20->18(-10.00%),事件层最多顺延补2笔;无过线")
if __name__=="__main__": main()
