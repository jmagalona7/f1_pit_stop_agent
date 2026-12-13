"""
reporter.py -- Owner: John Wagner

Turns the Pit Organizer's result into what the crew chief reads: the plan, the target
time, a backup plan, warnings, or a rejection with the reason, plus the decision trace.

Learned from: the labs' print-out style (Labs 3A-3C print the path, its cost and paths
expanded; Lab 4.2 prints "ESCORT ... route=... walk=..." lines). This file just puts
those print-outs together in one place.
"""


# @author John Wagner
# @task Writes the plain-English GO / NO-GO report for one stop.
# @lab Learned from Lab 4.2 run_scenario() (print a clear result line, or tell staff when no schedule exists) and Lab 5.1 (explain why)
# @param result - the Pit Organizer's result
# @output text
def explain(result):
    # We build the report one line at a time in a list, then join them at the end.
    lines = []
    # Rejected? Say why, the best time that's possible, and how to fix it.
    if result["status"] != "completed":
        lines.append("=== NO-GO: request rejected ===")
        lines.append(f"Reason: {result['reason']}")
        # Only some rejections (like S3's time limit) have a best possible time to show.
        if result["min_stationary"] is not None:
            lines.append(f"Best possible stationary time: {result['min_stationary']:.2f}s")
        lines.append(f"Suggested fix: {result['fix']}")
        return "\n".join(lines)

    # Accepted: show the plan and the times.
    lines.append("=== GO: recommended pit stop plan ===")
    lines.append(result["plan_text"])
    lines.append("")
    lines.append(f"Target stationary time (expected): {result['expected_stationary']:.2f}s")
    lines.append(f"Best case (no delays): {result['best_stationary']:.2f}s")
    # Total pit-lane time = stationary time + the 1.0s it takes to drive in and stop.
    lines.append(f"Total pit-lane time (best case): {result['best_stationary'] + 1.0:.2f}s")
    if result["chosen_mode"] == "E":
        lines.append("Plan chosen by expected cost (mode E).")
    else:
        lines.append("Plan chosen by best-case cost (mode B).")
    lines.append(f"Soft-constraint score: {result['soft_score']}")
    lines.append(f"Backup plan: {result['backup']}")
    lines.append("")
    # The plan above is what we hoped for; this part is what really happened,
    # including any slow or stuck wheels and replans.
    lines.append("--- What actually happened ---")
    for row in result["exec_log"]:
        text = f"  {row['t_end']:.2f}s  {row['action']}"
        # Only add the extra bits when there's something to say.
        if row["member"] is not None:
            text += f" (member {row['member']})"
        if row["outcome"] != "ok":
            text += f" -> {row['outcome'].upper()}"
        if row["note"] != "":
            text += f"  [{row['note']}]"
        lines.append(text)
    lines.append(f"Car released at {result['final_total']:.2f}s "
                 f"(stationary {result['final_stationary']:.2f}s), "
                 f"{result['replans']} replan(s).")
    for warning in result["warnings"]:
        lines.append(f"WARNING: {warning}")
    return "\n".join(lines)


# @author John Wagner
# @task Prints the decision trace, one line per decision.
# @lab Learned from Lab 5.1 explain() - show the reasoning step by step, not just the answer
# @param result - the Pit Organizer's result
# @output text
def trace_text(result):
    lines = ["=== Decision trace ==="]
    # Each row was saved by Trace.add() in pit_organizer.py, in order.
    for r in result["trace"]:
        lines.append(f"[{r['n']}] {r['module']}: {r['decision']} -- {r['reason']}")
    return "\n".join(lines)


# @author John Wagner
# @task Writes the UCS vs A* table in the rubric's format.
# @lab Learned from Lab 3A comparison_table() and the Phase 3 rubric's results table template
# @param rows - output of compare_algorithms
# @output text table
def metrics_table(rows):
    # Header row first, then one row per algorithm, with | between the columns.
    lines = ["Algorithm | Found? | Total cost | States explored | Runtime (ms) | Valid?"]
    for r in rows:
        lines.append(f"{r['algo'].upper()} | {r['found']} | {r['cost']} | "
                     f"{r['expanded']} | {r['runtime_ms']} | {r['valid']}")
    return "\n".join(lines)

