#!/usr/bin/env python3
"""2129 half-stop shadow ledger generator dry-run (per 2124 preregistration).
Self-contained: embeds 2116 LEDGER2116 monthly-check rows (174=58x3, cost 0.5%)
and 2124/2119 episode + combo anchors verbatim; regenerates the three-shadow
(full-stop w=0 / half-stop w=0.5 / no-stop w=1) ledger, validates fields and
2124 stop-gates. Dry-run only: no rule change, no orders, no network.
2027-01 rows are PENDING templates (indicators unknown, not invented);
2026-12 landing rows counted=0 per 2124 anti-retroactive rule.
"""
import math
from collections import Counter

LEGS=["62","W4","PANIC"]
STOP_W={"full":0.0,"half":0.5,"nostop":1.0}          # only differing variable (2124)
BASE_W={"CONTINUE":1.0,"HALVE":0.5,"RECOVER":0.5}    # STOP handled per shadow
FIELDS=["check_month","check_date","ind_through","leg","sel126","sel252","f_act126",
 "prev_state","state","w_full","w_half","w_nostop","counted",
 "shadow_month_factor","nav_leg_full","nav_leg_half","nav_leg_nostop",
 "nav_combo_full","nav_combo_half","nav_combo_nostop",
 "episode_id","episode_shadow_factor","verdict","forgone_full","forgone_half",
 "exec_executable","exec_filled","exec_slippage","half_lot_feasible","data_status","notes"]
EXEC_FIELDS=["exec_executable","exec_filled","exec_slippage","half_lot_feasible","data_status"]

def next_state(prev,sel126,sel252,f126):
    """2124/2116 discriminant, unchanged. STOP prev: recover iff sel126>=0.98."""
    if prev=="STOP":
        return "RECOVER" if sel126>=0.98 else "STOP"
    if sel126<0.94 or sel252<0.96: return "STOP"
    if sel126<0.98 or sel252<1.00 or f126<0.85: return "HALVE"
    return "CONTINUE"

def weights(state):
    if state=="STOP": return dict(STOP_W)
    w=BASE_W[state]; return {"full":w,"half":w,"nostop":w}

def make_row(check_month,check_date,ind_through,leg,sel126,sel252,f126,prev,counted,notes=""):
    """One ledger row at monthly-check time; month-end fields stay None until filled."""
    if sel126 is None:  # pending template (future check, indicators not yet known)
        st,w="PENDING",{"full":None,"half":None,"nostop":None}
    else:
        st=next_state(prev,sel126,sel252,f126); w=weights(st)
    row=dict.fromkeys(FIELDS)
    row.update(check_month=check_month,check_date=check_date,ind_through=ind_through,leg=leg,
        sel126=sel126,sel252=sel252,f_act126=f126,prev_state=prev,state=st,
        w_full=w["full"],w_half=w["half"],w_nostop=w["nostop"],counted=counted,notes=notes)
    return row

def validate_row(row):
    """2124 integrity gate at row level. Returns list of violations (empty=ok)."""
    v=[]
    if list(row.keys())!=FIELDS: return ["field_set_mismatch"]
    if row["leg"] not in LEGS: v.append("bad_leg")
    if row["state"]=="PENDING":
        if row["sel126"] is not None or row["w_full"] is not None: v.append("pending_with_values")
        return v
    if row["state"]!=next_state(row["prev_state"],row["sel126"],row["sel252"],row["f_act126"]):
        v.append("state_path_mismatch")
    w=weights(row["state"])
    if (row["w_full"],row["w_half"],row["w_nostop"])!=(w["full"],w["half"],w["nostop"]):
        v.append("weight_mismatch")
    if row["state"]!="STOP" and not (row["w_full"]==row["w_half"]==row["w_nostop"]):
        v.append("weights_differ_outside_STOP")
    if row["check_month"]=="2026-12" and row["counted"]!=0: v.append("dec2026_retroactive_counted")
    if row["check_month"]>="2027-01" and row["counted"]!=1: v.append("future_not_counted")
    return v

def combo_daily_ret(leg_rets,leg_weights):
    """Daily EW combo return per shadow: mean over legs of w_leg*r_leg (2116/2119)."""
    return {s:sum(leg_weights[leg][s]*leg_rets[leg] for leg in LEGS)/3.0 for s in STOP_W}

def episode_accounting(shadow_med,applied_half):
    """Stop-episode close-out: full applied=1, nostop applied=shadow (2119 defs)."""
    applied={"full":1.0,"half":applied_half,"nostop":shadow_med}
    return dict(applied=applied,
        forgone={s:shadow_med/applied[s] for s in STOP_W},
        logdiff_half_minus_full=math.log(applied_half)-math.log(1.0),
        verdict="MISSED_GAIN" if shadow_med>1 else "AVOIDED_LOSS")

# ---- embedded historical monthly-check ledger (2116 output LEDGER2116, 0.5%) ----
# (leg, check_date, ind_through, sel126, sel252, f_act126, prev_state, state)
HIST=[
('62', '2022-02-07', '2022-01-28', 0.9713, 0.7848, 1.0513, 'CONTINUE', 'STOP'),
('62', '2022-03-01', '2022-02-28', 0.9703, 0.7794, 1.051, 'STOP', 'STOP'),
('62', '2022-04-01', '2022-03-31', 0.967, 0.7566, 0.94, 'STOP', 'STOP'),
('62', '2022-05-05', '2022-04-29', 0.9793, 0.7812, 0.9413, 'STOP', 'STOP'),
('62', '2022-06-01', '2022-05-31', 0.9984, 0.7939, 0.987, 'STOP', 'RECOVER'),
('62', '2022-07-01', '2022-06-30', 0.9506, 0.8109, 0.9805, 'RECOVER', 'STOP'),
('62', '2022-08-01', '2022-07-29', 0.9558, 0.963, 0.9676, 'STOP', 'STOP'),
('62', '2022-09-01', '2022-08-31', 1.0562, 0.9991, 1.1071, 'STOP', 'RECOVER'),
('62', '2022-10-10', '2022-09-30', 1.1189, 1.0635, 1.1919, 'RECOVER', 'CONTINUE'),
('62', '2022-11-01', '2022-10-31', 1.088, 1.0756, 1.1497, 'CONTINUE', 'CONTINUE'),
('62', '2022-12-01', '2022-11-30', 1.0421, 1.1215, 1.1501, 'CONTINUE', 'CONTINUE'),
('62', '2023-01-03', '2022-12-30', 1.103, 1.0782, 1.0815, 'CONTINUE', 'CONTINUE'),
('62', '2023-02-01', '2023-01-31', 1.2327, 1.1531, 1.2345, 'CONTINUE', 'CONTINUE'),
('62', '2023-03-01', '2023-02-28', 1.1968, 1.1885, 1.1818, 'CONTINUE', 'CONTINUE'),
('62', '2023-04-03', '2023-03-31', 1.1135, 1.1941, 1.1648, 'CONTINUE', 'CONTINUE'),
('62', '2023-05-04', '2023-04-28', 1.0607, 1.1265, 1.1506, 'CONTINUE', 'CONTINUE'),
('62', '2023-06-01', '2023-05-31', 1.0175, 1.135, 1.0401, 'CONTINUE', 'CONTINUE'),
('62', '2023-07-03', '2023-06-30', 1.0409, 1.165, 1.1161, 'CONTINUE', 'CONTINUE'),
('62', '2023-08-01', '2023-07-31', 0.9914, 1.2301, 1.0748, 'CONTINUE', 'CONTINUE'),
('62', '2023-09-01', '2023-08-31', 1.1495, 1.3906, 1.1035, 'CONTINUE', 'CONTINUE'),
('62', '2023-10-09', '2023-09-28', 1.1612, 1.2362, 1.1106, 'CONTINUE', 'CONTINUE'),
('62', '2023-11-01', '2023-10-31', 1.2157, 1.2416, 1.1544, 'CONTINUE', 'CONTINUE'),
('62', '2023-12-01', '2023-11-30', 1.2113, 1.2606, 1.1918, 'CONTINUE', 'CONTINUE'),
('62', '2024-01-02', '2023-12-29', 1.1634, 1.2099, 1.1182, 'CONTINUE', 'CONTINUE'),
('62', '2024-02-01', '2024-01-31', 1.1704, 1.1627, 1.0687, 'CONTINUE', 'CONTINUE'),
('62', '2024-03-01', '2024-02-29', 0.9846, 1.1307, 0.9309, 'CONTINUE', 'CONTINUE'),
('62', '2024-04-01', '2024-03-29', 0.9091, 1.0649, 0.9284, 'CONTINUE', 'STOP'),
('62', '2024-05-06', '2024-04-30', 0.8638, 1.098, 0.8525, 'STOP', 'STOP'),
('62', '2024-06-03', '2024-05-31', 0.8598, 1.0833, 0.7953, 'STOP', 'STOP'),
('62', '2024-07-01', '2024-06-28', 0.8666, 1.065, 0.8165, 'STOP', 'STOP'),
('62', '2024-08-01', '2024-07-31', 0.862, 0.9916, 0.8386, 'STOP', 'STOP'),
('62', '2024-09-02', '2024-08-30', 0.8828, 0.9239, 0.8378, 'STOP', 'STOP'),
('62', '2024-10-08', '2024-09-30', 1.0203, 0.9011, 1.106, 'STOP', 'RECOVER'),
('62', '2024-11-01', '2024-10-31', 1.0268, 0.8897, 1.2323, 'RECOVER', 'STOP'),
('62', '2024-12-02', '2024-11-29', 1.1111, 1.0001, 1.4082, 'STOP', 'RECOVER'),
('62', '2025-01-02', '2024-12-31', 1.108, 0.9956, 1.4323, 'RECOVER', 'HALVE'),
('62', '2025-02-05', '2025-01-27', 1.1013, 0.9876, 1.3582, 'HALVE', 'HALVE'),
('62', '2025-03-03', '2025-02-28', 1.0295, 0.9288, 1.3672, 'HALVE', 'STOP'),
('62', '2025-04-01', '2025-03-31', 0.9971, 1.0588, 1.3801, 'STOP', 'RECOVER'),
('62', '2025-05-06', '2025-04-30', 1.0427, 1.1081, 1.1146, 'RECOVER', 'CONTINUE'),
('62', '2025-06-03', '2025-05-30', 1.1596, 1.1638, 1.1906, 'CONTINUE', 'CONTINUE'),
('62', '2025-07-01', '2025-06-30', 1.1409, 1.2437, 1.176, 'CONTINUE', 'CONTINUE'),
('62', '2025-08-01', '2025-07-31', 1.2445, 1.3081, 1.4073, 'CONTINUE', 'CONTINUE'),
('62', '2025-09-01', '2025-08-29', 1.2686, 1.2385, 1.4377, 'CONTINUE', 'CONTINUE'),
('62', '2025-10-09', '2025-09-30', 1.1766, 1.1437, 1.3619, 'CONTINUE', 'CONTINUE'),
('62', '2025-11-03', '2025-10-31', 1.1276, 1.1929, 1.4093, 'CONTINUE', 'CONTINUE'),
('62', '2025-12-01', '2025-11-28', 1.0467, 1.2409, 1.2511, 'CONTINUE', 'CONTINUE'),
('62', '2026-01-05', '2025-12-31', 0.9584, 1.0921, 1.124, 'CONTINUE', 'HALVE'),
('62', '2026-02-02', '2026-01-30', 0.8543, 1.1017, 1.0097, 'HALVE', 'STOP'),
('62', '2026-03-02', '2026-02-27', 0.8433, 1.0903, 1.0044, 'STOP', 'STOP'),
('62', '2026-04-01', '2026-03-31', 0.8936, 1.0784, 0.9425, 'STOP', 'STOP'),
('62', '2026-05-06', '2026-04-30', 0.9038, 1.005, 0.9819, 'STOP', 'STOP'),
('62', '2026-06-01', '2026-05-29', 0.9235, 0.9837, 0.9542, 'STOP', 'STOP'),
('62', '2026-07-01', '2026-06-30', 0.9267, 0.9646, 0.9955, 'STOP', 'STOP'),
('62', '2026-08-03', '2026-07-31', 0.9689, 0.8912, 0.9424, 'STOP', 'STOP'),
('62', '2026-09-01', '2026-08-31', 1.0506, 0.9305, 1.0365, 'STOP', 'RECOVER'),
('62', '2026-10-08', '2026-09-30', 1.0148, 0.9158, 1.0154, 'RECOVER', 'STOP'),
('62', '2026-11-02', '2026-10-30', 1.032, 0.9283, 0.986, 'STOP', 'RECOVER'),
('W4', '2022-02-07', '2022-01-28', 1.127, 1.2649, 1.2105, 'CONTINUE', 'CONTINUE'),
('W4', '2022-03-01', '2022-02-28', 1.1206, 1.272, 1.2175, 'CONTINUE', 'CONTINUE'),
('W4', '2022-04-01', '2022-03-31', 1.6236, 1.7798, 1.6848, 'CONTINUE', 'CONTINUE'),
('W4', '2022-05-05', '2022-04-29', 1.5341, 1.9258, 1.3898, 'CONTINUE', 'CONTINUE'),
('W4', '2022-06-01', '2022-05-31', 1.5223, 1.8886, 1.4253, 'CONTINUE', 'CONTINUE'),
('W4', '2022-07-01', '2022-06-30', 1.4808, 1.8371, 1.3952, 'CONTINUE', 'CONTINUE'),
('W4', '2022-08-01', '2022-07-29', 1.4808, 1.7343, 1.3952, 'CONTINUE', 'CONTINUE'),
('W4', '2022-09-01', '2022-08-31', 1.5155, 1.6679, 1.3871, 'CONTINUE', 'CONTINUE'),
('W4', '2022-10-10', '2022-09-30', 1.0565, 1.705, 0.9294, 'CONTINUE', 'CONTINUE'),
('W4', '2022-11-01', '2022-10-31', 1.1722, 1.6816, 1.0822, 'CONTINUE', 'CONTINUE'),
('W4', '2022-12-01', '2022-11-30', 0.9464, 1.4386, 0.9128, 'CONTINUE', 'HALVE'),
('W4', '2023-01-03', '2022-12-30', 0.9714, 1.4363, 0.9298, 'HALVE', 'HALVE'),
('W4', '2023-02-01', '2023-01-31', 0.9714, 1.4363, 0.9298, 'HALVE', 'HALVE'),
('W4', '2023-03-01', '2023-02-28', 0.9659, 1.5138, 0.9225, 'HALVE', 'HALVE'),
('W4', '2023-04-03', '2023-03-31', 0.9589, 1.0944, 0.9198, 'HALVE', 'HALVE'),
('W4', '2023-05-04', '2023-04-28', 0.9749, 1.126, 0.9698, 'HALVE', 'HALVE'),
('W4', '2023-06-01', '2023-05-31', 1.0921, 0.9705, 1.0912, 'HALVE', 'HALVE'),
('W4', '2023-07-03', '2023-06-30', 1.1722, 1.1386, 1.1472, 'HALVE', 'CONTINUE'),
('W4', '2023-08-01', '2023-07-31', 1.2356, 1.2002, 1.2221, 'CONTINUE', 'CONTINUE'),
('W4', '2023-09-01', '2023-08-31', 1.1861, 1.194, 1.17, 'CONTINUE', 'CONTINUE'),
('W4', '2023-10-09', '2023-09-28', 1.1895, 1.215, 1.1867, 'CONTINUE', 'CONTINUE'),
('W4', '2023-11-01', '2023-10-31', 1.3171, 1.3091, 1.3054, 'CONTINUE', 'CONTINUE'),
('W4', '2023-12-01', '2023-11-30', 1.2603, 1.3231, 1.2446, 'CONTINUE', 'CONTINUE'),
('W4', '2024-01-02', '2023-12-29', 1.1582, 1.3577, 1.1706, 'CONTINUE', 'CONTINUE'),
('W4', '2024-02-01', '2024-01-31', 1.0699, 1.3219, 1.1269, 'CONTINUE', 'CONTINUE'),
('W4', '2024-03-01', '2024-02-29', 1.1022, 1.3618, 1.189, 'CONTINUE', 'CONTINUE'),
('W4', '2024-04-01', '2024-03-29', 1.13, 1.3409, 1.2235, 'CONTINUE', 'CONTINUE'),
('W4', '2024-05-06', '2024-04-30', 1.0882, 1.469, 1.1808, 'CONTINUE', 'CONTINUE'),
('W4', '2024-06-03', '2024-05-31', 1.1513, 1.5359, 1.2382, 'CONTINUE', 'CONTINUE'),
('W4', '2024-07-01', '2024-06-28', 1.3456, 1.5367, 1.3572, 'CONTINUE', 'CONTINUE'),
('W4', '2024-08-01', '2024-07-31', 1.3111, 1.4593, 1.3317, 'CONTINUE', 'CONTINUE'),
('W4', '2024-09-02', '2024-08-30', 1.3351, 1.4295, 1.2814, 'CONTINUE', 'CONTINUE'),
('W4', '2024-10-08', '2024-09-30', 1.3178, 1.4054, 1.1971, 'CONTINUE', 'CONTINUE'),
('W4', '2024-11-01', '2024-10-31', 1.3453, 1.2508, 1.2392, 'CONTINUE', 'CONTINUE'),
('W4', '2024-12-02', '2024-11-29', 1.2102, 1.2657, 1.0898, 'CONTINUE', 'CONTINUE'),
('W4', '2025-01-02', '2024-12-31', 0.9437, 1.2416, 0.892, 'CONTINUE', 'HALVE'),
('W4', '2025-02-05', '2025-01-27', 0.9695, 1.2787, 0.9495, 'HALVE', 'HALVE'),
('W4', '2025-03-03', '2025-02-28', 0.9582, 1.2313, 0.975, 'HALVE', 'HALVE'),
('W4', '2025-04-01', '2025-03-31', 0.9128, 1.1679, 0.9601, 'HALVE', 'STOP'),
('W4', '2025-05-06', '2025-04-30', 1.0958, 1.3859, 1.0892, 'STOP', 'RECOVER'),
('W4', '2025-06-03', '2025-05-30', 1.098, 1.2621, 1.1066, 'RECOVER', 'CONTINUE'),
('W4', '2025-07-01', '2025-06-30', 1.0838, 1.1403, 1.1184, 'CONTINUE', 'CONTINUE'),
('W4', '2025-08-01', '2025-07-31', 1.039, 1.0089, 1.0486, 'CONTINUE', 'CONTINUE'),
('W4', '2025-09-01', '2025-08-29', 1.0634, 1.0205, 1.0603, 'CONTINUE', 'CONTINUE'),
('W4', '2025-10-09', '2025-09-30', 1.3406, 1.2379, 1.3171, 'CONTINUE', 'CONTINUE'),
('W4', '2025-11-03', '2025-10-31', 1.2313, 1.2379, 1.2838, 'CONTINUE', 'CONTINUE'),
('W4', '2025-12-01', '2025-11-28', 1.1639, 1.2779, 1.165, 'CONTINUE', 'CONTINUE'),
('W4', '2026-01-05', '2025-12-31', 1.1791, 1.2779, 1.1527, 'CONTINUE', 'CONTINUE'),
('W4', '2026-02-02', '2026-01-30', 1.1362, 1.1398, 1.1111, 'CONTINUE', 'CONTINUE'),
('W4', '2026-03-02', '2026-02-27', 1.1174, 1.1882, 1.1155, 'CONTINUE', 'CONTINUE'),
('W4', '2026-04-01', '2026-03-31', 1.4807, 1.598, 1.4694, 'CONTINUE', 'CONTINUE'),
('W4', '2026-05-06', '2026-04-30', 1.2013, 1.6774, 1.2271, 'CONTINUE', 'CONTINUE'),
('W4', '2026-06-01', '2026-05-29', 1.2145, 1.372, 1.2396, 'CONTINUE', 'CONTINUE'),
('W4', '2026-07-01', '2026-06-30', 0.9824, 1.1434, 1.0122, 'CONTINUE', 'CONTINUE'),
('W4', '2026-08-03', '2026-07-31', 0.9616, 1.0925, 1.0152, 'CONTINUE', 'HALVE'),
('W4', '2026-09-01', '2026-08-31', 1.0763, 1.2027, 1.1418, 'HALVE', 'CONTINUE'),
('W4', '2026-10-08', '2026-09-30', 0.7862, 1.1162, 0.8436, 'CONTINUE', 'STOP'),
('W4', '2026-11-02', '2026-10-30', 0.7838, 0.9503, 0.7928, 'STOP', 'STOP'),
('PANIC', '2022-02-07', '2022-01-28', 1.1151, 1.0959, 1.256, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-03-01', '2022-02-28', 0.9846, 1.1064, 1.0784, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-04-01', '2022-03-31', 1.0415, 1.1574, 1.1427, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-05-05', '2022-04-29', 1.0031, 1.1159, 0.97, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-06-01', '2022-05-31', 1.056, 1.1802, 1.0315, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-07-01', '2022-06-30', 1.056, 1.1802, 1.0315, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-08-01', '2022-07-29', 1.0376, 1.1597, 1.0054, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-09-01', '2022-08-31', 1.0265, 1.0107, 0.9695, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-10-10', '2022-09-30', 1.0619, 1.085, 0.9543, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-11-01', '2022-10-31', 1.0404, 1.1048, 1.0018, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-12-01', '2022-11-30', 1.0761, 1.1364, 1.1201, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-01-03', '2022-12-30', 1.0761, 1.1364, 1.1201, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-02-01', '2023-01-31', 1.0952, 1.1364, 1.1492, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-03-01', '2023-02-28', 1.0952, 1.1344, 1.1492, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-04-03', '2023-03-31', 1.0334, 1.1262, 1.113, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-05-04', '2023-04-28', 1.0234, 1.1141, 1.1238, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-06-01', '2023-05-31', 0.9766, 1.051, 0.9948, 'CONTINUE', 'HALVE'),
('PANIC', '2023-07-03', '2023-06-30', 0.9766, 1.051, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-08-01', '2023-07-31', 0.9766, 1.0695, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-09-01', '2023-08-31', 0.9766, 1.0695, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-10-09', '2023-09-28', 0.9766, 1.0092, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-11-01', '2023-10-31', 0.9766, 1.0092, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-12-01', '2023-11-30', 1.0, 0.9766, 1.0, 'HALVE', 'HALVE'),
('PANIC', '2024-01-02', '2023-12-29', 1.0079, 0.9843, 1.0333, 'HALVE', 'HALVE'),
('PANIC', '2024-02-01', '2024-01-31', 0.9421, 0.92, 0.8997, 'HALVE', 'STOP'),
('PANIC', '2024-03-01', '2024-02-29', 0.9268, 0.9051, 0.9196, 'STOP', 'STOP'),
('PANIC', '2024-04-01', '2024-03-29', 0.9226, 0.901, 0.9467, 'STOP', 'STOP'),
('PANIC', '2024-05-06', '2024-04-30', 0.9952, 0.9719, 1.1105, 'STOP', 'RECOVER'),
('PANIC', '2024-06-03', '2024-05-31', 0.9952, 0.9952, 1.1105, 'RECOVER', 'HALVE'),
('PANIC', '2024-07-01', '2024-06-28', 1.0205, 1.0205, 1.0772, 'HALVE', 'CONTINUE'),
('PANIC', '2024-08-01', '2024-07-31', 1.0395, 1.0205, 1.097, 'CONTINUE', 'CONTINUE'),
('PANIC', '2024-09-02', '2024-08-30', 1.0973, 1.0205, 1.1916, 'CONTINUE', 'CONTINUE'),
('PANIC', '2024-10-08', '2024-09-30', 1.106, 1.0205, 1.1378, 'CONTINUE', 'CONTINUE'),
('PANIC', '2024-11-01', '2024-10-31', 0.9972, 0.9455, 1.0246, 'CONTINUE', 'STOP'),
('PANIC', '2024-12-02', '2024-11-29', 1.0969, 1.0916, 1.1081, 'STOP', 'RECOVER'),
('PANIC', '2025-01-02', '2024-12-31', 1.0465, 1.0679, 1.0959, 'RECOVER', 'CONTINUE'),
('PANIC', '2025-02-05', '2025-01-27', 1.0621, 1.104, 1.1472, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-03-03', '2025-02-28', 1.0621, 1.2687, 1.1472, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-04-01', '2025-03-31', 1.093, 1.2089, 1.2417, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-05-06', '2025-04-30', 1.184, 1.2134, 1.411, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-06-03', '2025-05-30', 0.9855, 1.1249, 1.1392, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-07-01', '2025-06-30', 1.0563, 1.0638, 1.1773, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-08-01', '2025-07-31', 1.0329, 1.097, 1.1766, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-09-01', '2025-08-29', 1.0329, 1.097, 1.1766, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-10-09', '2025-09-30', 1.0037, 1.097, 1.0871, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-11-03', '2025-10-31', 1.0, 1.125, 1.0, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-12-01', '2025-11-28', 1.0194, 1.0298, 1.0431, 'CONTINUE', 'CONTINUE'),
('PANIC', '2026-01-05', '2025-12-31', 1.036, 1.0944, 1.07, 'CONTINUE', 'CONTINUE'),
('PANIC', '2026-02-02', '2026-01-30', 0.985, 0.9891, 1.0375, 'CONTINUE', 'HALVE'),
('PANIC', '2026-03-02', '2026-02-27', 0.9691, 1.001, 1.0631, 'HALVE', 'HALVE'),
('PANIC', '2026-04-01', '2026-03-31', 0.9805, 0.9841, 1.1021, 'HALVE', 'HALVE'),
('PANIC', '2026-05-06', '2026-04-30', 0.9957, 1.0, 1.1424, 'HALVE', 'CONTINUE'),
('PANIC', '2026-06-01', '2026-05-29', 0.9957, 0.9957, 1.1424, 'CONTINUE', 'HALVE'),
('PANIC', '2026-07-01', '2026-06-30', 0.9303, 0.9638, 0.9619, 'HALVE', 'STOP'),
('PANIC', '2026-08-03', '2026-07-31', 0.9215, 0.9237, 0.9006, 'STOP', 'STOP'),
('PANIC', '2026-09-01', '2026-08-31', 1.0044, 0.9734, 1.0308, 'STOP', 'RECOVER'),
('PANIC', '2026-10-08', '2026-09-30', 0.979, 0.9591, 0.9658, 'RECOVER', 'STOP'),
('PANIC', '2026-11-02', '2026-10-30', 0.8756, 0.8718, 0.776, 'STOP', 'STOP')
]
# 2124 EPISODES (2119, 0.5%): (leg, shadow_med, applied_w05, verdict, censored)
EPISODES=[("62",0.9615,0.9852,"AVOIDED",0),("62",1.0212,1.0132,"MISSED",0),
 ("62",1.0244,1.0219,"MISSED",0),("62",1.1351,1.0680,"MISSED",0),
 ("62",0.9870,0.9955,"AVOIDED",0),("62",1.0479,1.0286,"MISSED",0),
 ("62",0.9585,0.9792,"AVOIDED",0),("W4",1.1217,1.0634,"MISSED",0),
 ("W4",0.9170,0.9612,"AVOIDED",1),("PANIC",1.2343,1.1214,"MISSED",0),
 ("PANIC",1.1942,1.0946,"MISSED",0),("PANIC",1.0648,1.0352,"MISSED",0),
 ("PANIC",0.8536,0.9282,"AVOIDED",1)]
# 2026-12 landing (2124): indicators through 2026-11-30, all STOP, counted=0.
# prev_state = state at 2026-11-02 check per 2116 SUMMARY final_state (62 RECOVER, W4/PANIC STOP)
LANDING=[("62",0.9678,0.8752,0.9371,"RECOVER"),("W4",0.7738,0.9483,0.7494,"STOP"),
 ("PANIC",0.8818,0.8780,0.8050,"STOP")]
# historical combo anchors (2124 run.py COMBO, 0.5%): term, mdd_med
COMBO={0.0:(2.2409,-0.1352),0.5:(2.6265,-0.1528),1.0:(2.9536,-0.1859)}

print("GEN2129 three_shadow_ledger full_stop_w=0 half_stop_w=0.5 nostop_w=1 discriminant_unchanged_2124 dry_run_only current_rule_unchanged formal_pass=0")
print(f"FIELDS2129 n={len(FIELDS)} {','.join(FIELDS)}")
print("FILL2129 at_check: indicators/state/weights/counted; month_end: shadow_month_factor/nav_*/episode_*/verdict/forgone_*/exec_* (None until filled, never back-filled with invented values)")

# ---- dry run A: regenerate 174 historical rows ----
rows=[make_row(c[:7],c,ind,leg,s126,s252,f,prev,counted=0,notes="hist_dryrun_not_shadow_sample")
      for leg,c,ind,s126,s252,f,prev,_st in HIST]
viol=[(r["leg"],r["check_date"],validate_row(r)) for r in rows if validate_row(r)]
state_match=all(r["state"]==h[7] for r,h in zip(rows,HIST))
# prev-chain per leg in ledger order (HIST grouped by leg, 58 each)
chain_ok=True
for k,leg in enumerate(LEGS):
    sub=rows[k*58:(k+1)*58]
    chain_ok &= sub[0]["prev_state"]=="CONTINUE"
    chain_ok &= all(sub[i]["prev_state"]==sub[i-1]["state"] for i in range(1,58))
months={leg:Counter(r["state"] for r in rows if r["leg"]==leg) for leg in LEGS}
for leg in LEGS:
    m=months[leg]
    print(f"DRYRUN2129 {leg} rows=58 CONT/HALVE/STOP/RECOVER={m['CONTINUE']}/{m['HALVE']}/{m['STOP']}/{m['RECOVER']} "
          f"stop_leg_months={m['STOP']} weights_stop_months full/half/nostop=0/0.5/1")
stop_months=sum(months[l]["STOP"] for l in LEGS)
print(f"DRYRUN2129 total_rows={len(rows)} stop_leg_months={stop_months}/174 state_regen_match={state_match} violations={len(viol)}")
for r in rows[:2]+[r for r in rows if r["state"]=="STOP"][:1]:
    print(f"ROW2129 {r['check_month']} {r['leg']} check={r['check_date']} ind_through={r['ind_through']} sel126={r['sel126']:.4f} sel252={r['sel252']:.4f} f={r['f_act126']:.4f} {r['prev_state']}->{r['state']} w={r['w_full']}/{r['w_half']}/{r['w_nostop']} counted={r['counted']}")

# ---- dry run B: episode close-out accounting (13 episodes) ----
ep_ok=True; missed=0
for leg,sh,ah,verd,cens in EPISODES:
    a=episode_accounting(sh,ah); missed+= sh>1
    ep_ok &= (a["verdict"].startswith(verd)) and abs(a["forgone"]["nostop"]-1.0)<1e-12 \
        and a["forgone"]["half"]<a["forgone"]["full"] if sh>1 else a["forgone"]["half"]>a["forgone"]["full"]
    ep_ok &= min(1.0,sh)<=ah<=max(1.0,sh)  # half applied between full(1) and shadow
    print(f"EP2129 {leg} shadow={sh:.4f} applied full/half/nostop=1.0000/{ah:.4f}/{sh:.4f} "
          f"forgone_full={a['forgone']['full']:.4f} forgone_half={a['forgone']['half']:.4f} "
          f"logdiff_half-full={a['logdiff_half_minus_full']:+.4f} verdict={a['verdict']} censored={cens}")
print(f"EP2129 episodes=13 missed={missed} avoided={13-missed} accounting_ok={ep_ok}")

# ---- dry run C: 2026-12 landing (counted=0) + 2027-01 pending template (counted=1) ----
land=[make_row("2026-12","UNVERIFIED","2026-11-30",leg,s126,s252,f,prev,0,"landing_recorded_not_counted_2124")
      for leg,s126,s252,f,prev in LANDING]
for r in land:
    print(f"LAND2129 {r['leg']} sel126={r['sel126']:.4f} sel252={r['sel252']:.4f} f={r['f_act126']:.4f} "
          f"{r['prev_state']}->{r['state']} w={r['w_full']}/{r['w_half']}/{r['w_nostop']} counted={r['counted']} check_date=UNVERIFIED")
jan=[make_row("2027-01","UNVERIFIED","UNVERIFIED",leg,None,None,None,"STOP",1,
      "first_counted_shadow_month_indicators_pending") for leg in LEGS]
for r in jan:
    print(f"TEMPLATE2129 2027-01 {r['leg']} prev_state={r['prev_state']} state=PENDING sel126/sel252/f=None "
          f"w=None/None/None counted={r['counted']} exec_fields=None month_end_fields=None")
print("NOTE2129 jan2027 prev_state=STOP all legs follows Dec landing all-STOP; Jan state decided only by Jan indicators (sel126>=0.98 -> RECOVER else STOP), not pre-filled")

# ---- combo NAV unit fixture (algebra only, NOT market data) ----
fx_w={"62":weights("STOP"),"W4":weights("CONTINUE"),"PANIC":weights("HALVE")}
fx=combo_daily_ret({"62":0.03,"W4":0.03,"PANIC":0.03},fx_w)
print(f"UNIT2129 combo_daily_ret fixture r=0.03 all legs states STOP/CONT/HALVE full={fx['full']:.4f} half={fx['half']:.4f} nostop={fx['nostop']:.4f} (algebra fixture, not data)")

# ---- 2124 stop-gate dry evaluation ----
mdd_diff_pp=(COMBO[0.5][1]-COMBO[0.0][1])*100
print(f"GATE2129 integrity hist_violations={len(viol)} state_path_single_source=True weights_differ_only_STOP=checked_per_row missing_month_check=none_in_174 -> not_triggered")
print(f"GATE2129 execution_2117 fields_present={EXEC_FIELDS} values=None_in_dryrun status=NOT_EVALUABLE (no fill/slippage data; not a pass)")
print(f"GATE2129 risk_gross hist_anchor half_mdd={COMBO[0.5][1]:.4f} full_mdd={COMBO[0.0][1]:.4f} diff_pp={mdd_diff_pp:.2f} lines diff<-5pp_or_half<-25% triggered={mdd_diff_pp<-5 or COMBO[0.5][1]<-0.25} (future month-end values pending)")
print("GATE2129 milestones pooled_stop_leg_months 12/24/36 descriptive_only; shadow_sample_counted=0 until 2027-01 check")

# ---- negative tests: validator must catch tampering ----
tamper=dict(rows[0]); tamper["w_half"]=0.5 if tamper["state"]!="STOP" else 0.0
dec_bad=dict(land[0]); dec_bad["counted"]=1
missing=dict(rows[0]); del missing["sel126"]
checks=[]
def chk(name,cond): checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")
chk("hist_rows_174",len(rows)==174)
chk("state_regen_matches_2116_all",state_match)
chk("prev_chain_per_leg",chain_ok)
chk("months_match_2124",[(months[l]['CONTINUE'],months[l]['HALVE'],months[l]['STOP'],months[l]['RECOVER']) for l in LEGS]==[(26,3,22,7),(43,11,3,1),(34,13,8,3)])
chk("stop_leg_months_33",stop_months==33)
chk("no_row_violations_hist",len(viol)==0)
chk("weights_differ_only_stop",all((r["w_full"],r["w_half"],r["w_nostop"])==(0.0,0.5,1.0) if r["state"]=="STOP" else r["w_full"]==r["w_half"]==r["w_nostop"] for r in rows))
chk("episode_accounting_13_missed8",ep_ok and missed==8)
chk("landing_all_stop_counted0",all(r["state"]=="STOP" and r["counted"]==0 and not validate_row(r) for r in land))
chk("jan2027_template_pending_counted1",all(r["state"]=="PENDING" and r["counted"]==1 and r["prev_state"]=="STOP" and not validate_row(r) for r in jan))
chk("combo_fixture_algebra",abs(fx["full"]-0.015)<1e-12 and abs(fx["half"]-0.02)<1e-12 and abs(fx["nostop"]-0.025)<1e-12)
chk("risk_gate_not_triggered_hist_anchor",not (mdd_diff_pp<-5 or COMBO[0.5][1]<-0.25))
chk("validator_catches_weight_tamper",len(validate_row(tamper))>0)
chk("validator_catches_dec_retroactive", "dec2026_retroactive_counted" in validate_row(dec_bad))
chk("validator_catches_missing_field",len(validate_row(missing))>0)
chk("exec_fields_present_not_evaluable",all(f in FIELDS for f in EXEC_FIELDS) and all(r[f] is None for r in jan for f in EXEC_FIELDS))
print(f"CHECKS {sum(c for _,c in checks)}/{len(checks)} all_pass={all(c for _,c in checks)} thresholds_scanned=0 formal_pass=0 shadow_sample_counted=0")
print("SUM2129 generator_dryrun_ok three_shadows_same_table jan2027_pending_template_ready no_rule_change no_pass")
