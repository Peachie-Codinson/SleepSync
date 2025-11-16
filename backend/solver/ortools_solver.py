# --------------------------------------------------------------
# 2. SOLVER (only the parts that changed are highlighted)
# --------------------------------------------------------------
from ortools.sat.python import cp_model

def solve(problem):
    slots     = problem["timeslots"]
    blocks    = problem["study_blocks"]
    forbidden = problem["forbidden"]
    user      = problem["user"]

    if not blocks or not slots:
        return None

    model = cp_model.CpModel()
    assignment = {}
    start_vars = {}
    end_vars   = {}
    day_vars   = {}
    day_load   = [model.NewIntVar(0, len(blocks), f"load_day_{d}") for d in range(7)]

    # --------------------------------------------------------------
    # Soft-constraint weights
    # --------------------------------------------------------------
    WEEKEND_PENALTY        = 30
    MAX_LOAD_PENALTY       = 15
    SAME_TASK_CLOSE_PENALTY = 20
    LATE_START_PENALTY     = 5
    SAME_TASK_MIN_GAP      = 90          # minutes
    LATE_START_THRESHOLD   = 13 * 60     # 13:00

    # --------------------------------------------------------------
    # 1. Create candidate variables for every block
    # --------------------------------------------------------------
    for b in blocks:
        b_id = b["id"]
        dur  = b["duration"]
        if dur > user["max_block"]:
            return None                     # hard constraint

        candidates = []
        for j, gap in enumerate(slots):
            if gap["end"] - gap["start"] >= dur:
                x        = model.NewBoolVar(f"assign_{b_id}_{j}")
                s_local  = model.NewIntVar(gap["start"], gap["end"] - dur,
                                          f"s_local_{b_id}_{j}")
                g_start  = gap["day"] * 1440 + s_local
                g_end    = g_start + dur
                candidates.append((x, s_local, g_start, g_end, gap["day"]))

                # count blocks per day (soft load balancing)
                model.Add(day_load[gap["day"]] >= x)

        if not candidates:
            return None

        xs, s_locals, gstarts, gends, days = zip(*candidates)
        model.AddExactlyOne(xs)

        # global start / end / day variables for the block
        start_var = model.NewIntVar(0, 7*1440, f"start_{b_id}")
        end_var   = model.NewIntVar(0, 7*1440, f"end_{b_id}")
        day_var   = model.NewIntVar(0, 6, f"day_{b_id}")

        start_vars[b_id] = start_var
        end_vars[b_id]   = end_var
        day_vars[b_id]   = day_var

        for k in range(len(xs)):
            model.Add(start_var == gstarts[k]).OnlyEnforceIf(xs[k])
            model.Add(end_var   == gends[k]).OnlyEnforceIf(xs[k])
            model.Add(day_var   == days[k]).OnlyEnforceIf(xs[k])

        # fallback (never reached)
        model.Add(start_var == 0).OnlyEnforceIf([x.Not() for x in xs])
        model.Add(end_var   == 0).OnlyEnforceIf([x.Not() for x in xs])
        model.Add(day_var   == 0).OnlyEnforceIf([x.Not() for x in xs])

    # --------------------------------------------------------------
    # HARD: No overlap between any two study blocks
    # --------------------------------------------------------------
    for i, b1 in enumerate(blocks):
        for j, b2 in enumerate(blocks):
            if i >= j: continue
            s1, e1 = start_vars[b1["id"]], end_vars[b1["id"]]
            s2, e2 = start_vars[b2["id"]], end_vars[b2["id"]]
            after12 = model.NewBoolVar('')
            after21 = model.NewBoolVar('')
            model.Add(e1 <= s2).OnlyEnforceIf(after12)
            model.Add(e2 <= s1).OnlyEnforceIf(after21)
            model.AddBoolOr([after12, after21])

    # --------------------------------------------------------------
    # HARD: No overlap with *any* forbidden window
    # (including the single wrapping sleep block)
    # --------------------------------------------------------------
    for b in blocks:
        s, e, d = start_vars[b["id"]], end_vars[b["id"]], day_vars[b["id"]]

        for f in forbidden:
            # ---- same day? -------------------------------------------------
            same_day = model.NewBoolVar('')
            model.Add(d == f["day"]).OnlyEnforceIf(same_day)
            model.Add(d != f["day"]).OnlyEnforceIf(same_day.Not())

            # ---- absolute forbidden interval --------------------------------
            f_start = f["day"] * 1440 + f["start"]
            f_end   = f["day"] * 1440 + f["end"]      # may be > 2*1440 when wraps

            # ---- non-overlap booleans ---------------------------------------
            no_overlap1 = model.NewBoolVar('')   # block ends before f_start
            no_overlap2 = model.NewBoolVar('')   # block starts after f_end

            model.Add(e <= f_start).OnlyEnforceIf([same_day, no_overlap1])
            model.Add(s >= f_end).OnlyEnforceIf([same_day, no_overlap2])

            # If the forbidden window *wraps* we also have to check the
            # *previous* day (the part that lives before midnight).
            if f.get("wraps"):
                # previous-day part: from (f["day"]-1)*1440 + f["start"]  to  (f["day"])*1440
                prev_day = (f["day"] - 1) % 7
                prev_f_start = prev_day * 1440 + f["start"]
                prev_f_end   = f["day"] * 1440

                same_prev = model.NewBoolVar('')
                model.Add(d == prev_day).OnlyEnforceIf(same_prev)
                model.Add(d != prev_day).OnlyEnforceIf(same_prev.Not())

                no_overlap_prev1 = model.NewBoolVar('')
                no_overlap_prev2 = model.NewBoolVar('')
                model.Add(e <= prev_f_start).OnlyEnforceIf([same_prev, no_overlap_prev1])
                model.Add(s >= prev_f_end).OnlyEnforceIf([same_prev, no_overlap_prev2])

                # combine both possibilities
                model.AddBoolOr([no_overlap_prev1, no_overlap_prev2]).OnlyEnforceIf(same_prev)

            # ---- final rule -------------------------------------------------
            # either we are on a different day, or we are on the same day and do not overlap
            model.AddBoolOr([same_day.Not(),
                             no_overlap1, no_overlap2]).OnlyEnforceIf(same_day)

    # --------------------------------------------------------------
    # SOFT CONSTRAINTS (unchanged – only copied for completeness)
    # --------------------------------------------------------------
    penalties = []

    # 1. Prefer weekdays
    for b in blocks:
        d = day_vars[b["id"]]
        is_weekend = model.NewBoolVar(f"weekend_{b['id']}")
        model.Add(d >= 5).OnlyEnforceIf(is_weekend)
        model.Add(d < 5).OnlyEnforceIf(is_weekend.Not())
        penalties.append(WEEKEND_PENALTY * is_weekend)

    # 2. Balance load per day
    max_load = model.NewIntVar(0, len(blocks), "max_load")
    for d in range(7):
        model.Add(max_load >= day_load[d])
    for d in range(7):
        excess = model.NewIntVar(0, len(blocks), f"excess_{d}")
        model.Add(excess == day_load[d] - 1)
        model.Add(excess >= 0)
        penalties.append(MAX_LOAD_PENALTY * excess)

    # 3. Same-task blocks at least 90 min apart (same day)
    for i, b1 in enumerate(blocks):
        for j, b2 in enumerate(blocks):
            if j <= i or b1["task"] != b2["task"]:
                continue
            same_day = model.NewBoolVar(f"same_day_{b1['id']}_{b2['id']}")
            model.Add(day_vars[b1["id"]] == day_vars[b2["id"]]).OnlyEnforceIf(same_day)
            model.Add(day_vars[b1["id"]] != day_vars[b2["id"]]).OnlyEnforceIf(same_day.Not())

            local_start1 = model.NewIntVar(0, 1439, f"local_start1_{b1['id']}_{b2['id']}")
            local_start2 = model.NewIntVar(0, 1439, f"local_start2_{b1['id']}_{b2['id']}")
            model.AddModuloEquality(local_start1, start_vars[b1["id"]], 1440)
            model.AddModuloEquality(local_start2, start_vars[b2["id"]], 1440)

            diff = model.NewIntVar(0, 1440, f"diff_{b1['id']}_{b2['id']}")
            model.AddAbsEquality(diff, local_start1 - local_start2)

            too_close = model.NewBoolVar(f"close_{b1['id']}_{b2['id']}")
            model.Add(diff < SAME_TASK_MIN_GAP).OnlyEnforceIf([same_day, too_close])
            model.Add(diff >= SAME_TASK_MIN_GAP).OnlyEnforceIf([same_day, too_close.Not()])
            penalties.append(SAME_TASK_CLOSE_PENALTY * too_close)

    # 4. Prefer morning / early-afternoon
    for b in blocks:
        local_start = model.NewIntVar(0, 1439, f"local_start_{b['id']}")
        model.AddModuloEquality(local_start, start_vars[b["id"]], 1440)

        is_late = model.NewBoolVar(f"is_late_{b['id']}")
        model.Add(local_start >= LATE_START_THRESHOLD).OnlyEnforceIf(is_late)
        model.Add(local_start < LATE_START_THRESHOLD).OnlyEnforceIf(is_late.Not())

        late_min = model.NewIntVar(0, 1440, f"late_min_{b['id']}")
        model.Add(late_min == local_start - LATE_START_THRESHOLD).OnlyEnforceIf(is_late)
        model.Add(late_min == 0).OnlyEnforceIf(is_late.Not())

        late_blocks = model.NewIntVar(0, 20, f"late_blocks_{b['id']}")
        model.Add(late_blocks * 30 <= late_min)
        model.Add(late_blocks * 30 + 29 >= late_min)
        penalties.append(LATE_START_PENALTY * late_blocks)

    # --------------------------------------------------------------
    # OBJECTIVE
    # --------------------------------------------------------------
    if penalties:
        model.Minimize(sum(penalties))

    # --------------------------------------------------------------
    # SOLVE
    # --------------------------------------------------------------
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 15.0
    solver.parameters.num_search_workers = 8
    status = solver.Solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    # --------------------------------------------------------------
    # EXTRACT SOLUTION
    # --------------------------------------------------------------
    result = []
    for b in blocks:
        st_global = solver.Value(start_vars[b["id"]])
        day   = st_global // 1440
        start = st_global % 1440
        result.append({
            "task": b["task"],
            "start": start,
            "end":   start + b["duration"],
            "day":   day
        })
    return sorted(result, key=lambda x: (x["day"], x["start"]))