""" Turns the Pit Organizer's result into what the crew chief reads: the plan, the target
time, a backup plan, warnings, or a rejection with the reason, plus the decision trace.
"""


# @author John Wagner
# @task Writes the plain-English GO / NO-GO report for one stop.
# @param result - the Pit Organizer's result
# @output text
def explain(result):
    lines = []
    # Rejected? Say why, the best time that's possible, and how to fix it.
    if result["status"] != "completed":
        lines.append("=== NO-GO: request rejected ===")
        lines.append(f"Reason: {result['reason']}")
        if result["min_stationary"] is not None:
            lines.append(f"Best possible stationary time: {result['min_stationary']:.2f}s")
        lines.append(f"Suggested fix: {result['fix']}")
        return "\n".join(lines)

    lines.append("=== GO: recommended pit stop plan ===")
    lines.append(result["plan_text"])
    lines.append("")
    lines.append(f"Target stationary time (expected): {result['expected_stationary']:.2f}s")
    lines.append(f"Best case (no delays): {result['best_stationary']:.2f}s")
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
# @param result - the Pit Organizer's result
# @output text
def trace_text(result):
    lines = ["=== Decision trace ==="]
    for r in result["trace"]:
        lines.append(f"[{r['n']}] {r['module']}: {r['decision']} -- {r['reason']}")
    return "\n".join(lines)


# @author John Wagner
# @task Writes the UCS vs A* table in the rubric's format.
# @param rows - output of compare_algorithms
# @output text table
def metrics_table(rows):
    lines = ["Algorithm | Found? | Total cost | States explored | Runtime (ms) | Valid?"]
    for r in rows:
        lines.append(f"{r['algo'].upper()} | {r['found']} | {r['cost']} | "
                     f"{r['expanded']} | {r['runtime_ms']} | {r['valid']}")
    return "\n".join(lines)
