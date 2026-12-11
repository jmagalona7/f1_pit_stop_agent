''' Makes the results for the report. Everything uses fixed seeds, so running it 
    again gives the same answers.
    - UCS vs A* on every scenario
    - UCS vs A* on 50 random stops
    - Scenario S2 run 100 times with random wheel results (uncertainity)
'''

from coordinator import PitOrganizer, compare_algorithms
from scenarios import SCENARIO_IDS, load_scenario, random_stops
from uncertainty import Memory

# Where the results are saved. This path works when you run the file from the
# project's root folder (the one that holds src/ and results/), as the README says.
RESULTS_FILE = "results/results.txt"


# @author John Wagner
# @task Runs UCS and A* on one stop 5 times and averages the runtime, since
#       runtimes jump around a little. Cost and states explored never change.
# @param params - PitParams for the stop
# @param memory - Memory
# @output [UCS row, A* row] from compare_algorithms
def measure(params, memory):
    rows = compare_algorithms(params, memory)
    for k in range(4):
        again = compare_algorithms(params, memory)
        rows[0]["runtime_ms"] += again[0]["runtime_ms"]
        rows[1]["runtime_ms"] += again[1]["runtime_ms"]
    rows[0]["runtime_ms"] = round(rows[0]["runtime_ms"] / 5, 3)
    rows[1]["runtime_ms"] = round(rows[1]["runtime_ms"] / 5, 3)
    return rows


# @author John Wagner
# @task Experiment 1: UCS vs A* on every scenario, plus what the agent decided.
# @param none
# @output list of text lines for the results file
def scenario_table():
    lines = ["1. UCS vs A* on every scenario",
             "Case | Algorithm | Found? | Total cost (s) | States explored | Runtime (ms) | Valid? | Agent decision"]
    for sid in SCENARIO_IDS:
        request, params, events, memory, name, expected = load_scenario(sid)
        result = PitOrganizer(memory).run(request, params, events)
        if result["status"] == "completed":
            decision = f"GO, {result['final_stationary']}s stationary, {result['replans']} replans"
        else:
            decision = "NO-GO: " + result["reason"]

        request, params, events, memory, name, expected = load_scenario(sid)   # fresh memory
        for row in measure(params, memory):
            lines.append(f"{sid} | {row['algo'].upper()} | {row['found']} | {row['cost']} | "
                         f"{row['expanded']} | {row['runtime_ms']} | {row['valid']} | {decision}")
    return lines


# @author John Wagner
# @task Experiment 2: UCS vs A* on 50 random stops (seed 42).
# @param none
# @output list of text lines for the results file
def random_table():
    same_cost = 0
    ucs_states = 0
    astar_states = 0
    all_valid = True
    for request, params in random_stops(50, 42):
        ucs, astar = measure(params, Memory())
        if ucs["cost"] == astar["cost"]:
            same_cost += 1
        ucs_states += ucs["expanded"]
        astar_states += astar["expanded"]
        if not ucs["valid"] or not astar["valid"]:
            all_valid = False
    return ["2. UCS vs A* on 50 random stops (seed 42)",
            f"Same total cost found: {same_cost} of 50 stops",
            f"Average states explored: UCS {ucs_states / 50:.1f}, A* {astar_states / 50:.1f}",
            f"Every plan valid: {all_valid}"]


# @author John Wagner
# @task Experiment 3: runs scenario S2 100 times with random wheel results
#       and compares the expected time with what really happened.
# @param none
# @output list of text lines for the results file
def uncertainty_table():
    total_time = 0.0
    worst = 0.0
    slow = 0
    stuck = 0
    replans = 0
    for seed in range(100):
        request, params, events, memory, name, expected = load_scenario("S2")
        result = PitOrganizer(memory, "astar", "E", seed).run(request, params, {})
        total_time += result["final_stationary"]
        worst = max(worst, result["final_stationary"])
        replans += result["replans"]
        for row in result["exec_log"]:
            if row["outcome"] == "slow":
                slow += 1
            if row["outcome"] == "stuck":
                stuck += 1
    return ["3. Uncertainty: scenario S2 run 100 times",
            f"Planned (expected) stationary time: {result['expected_stationary']}s",
            f"Real average stationary time: {total_time / 100:.3f}s (worst {worst}s)",
            f"Slow wheels: {slow} of 400, stuck wheels: {stuck} of 400, replans: {replans}"]


if __name__ == "__main__":
    print("Running experiments ...")
    lines = (scenario_table() + [""] + random_table() + [""] + uncertainty_table())
    with open(RESULTS_FILE, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("\nSaved to results/results.txt")
