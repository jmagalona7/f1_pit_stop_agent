''' Makes the results for the report. Everything uses fixed seeds, so running it
    again gives the same answers.
    - UCS vs A* on every scenario
    - UCS vs A* on 50 random stops
    - Scenario S2 run 100 times with random wheel results (uncertainty)
'''

from pit_organizer import PitOrganizer, compare_algorithms
from scenarios import SCENARIO_IDS, load_scenario, random_stops
from uncertainty import Memory

# Where the results are saved. This path works when you run the file from the
# project's root folder (the one that holds src/ and results/), as the README says.
RESULTS_FILE = "results/results.txt"


# @author John Wagner
# @task Runs UCS and A* on one stop 5 times and averages the runtime, since
#       runtimes jump around a little. Cost and states explored never change.
# @lab Learned from Lab 3C's experiments - run the searchers under the same conditions and compare
# @param params - PitParams for the stop, memory - Memory
# @output [UCS row, A* row] from compare_algorithms
def measure(params, memory):
    # Run once, then 4 more times, adding up the runtimes...
    rows = compare_algorithms(params, memory)
    for k in range(4):
        again = compare_algorithms(params, memory)
        rows[0]["runtime_ms"] += again[0]["runtime_ms"]
        rows[1]["runtime_ms"] += again[1]["runtime_ms"]
    # ...then divide by 5 to get the average. rows[0] is UCS, rows[1] is A*.
    rows[0]["runtime_ms"] = round(rows[0]["runtime_ms"] / 5, 3)
    rows[1]["runtime_ms"] = round(rows[1]["runtime_ms"] / 5, 3)
    return rows


# @author John Wagner
# @task Experiment 1: UCS vs A* on every scenario, plus what the agent decided.
# @lab Learned from Lab 3A comparison_table() - one row per problem and algorithm, in the rubric's table format
# @param none
# @output list of text lines for the results file
def scenario_table():
    lines = ["1. UCS vs A* on every scenario",
             "Case | Algorithm | Found? | Total cost (s) | States explored | Runtime (ms) | Valid? | Agent decision"]
    for sid in SCENARIO_IDS:
        # Run the whole agent once to see what it decided (GO or NO-GO).
        request, params, events, memory, name, expected = load_scenario(sid)
        result = PitOrganizer(memory).run(request, params, events)
        if result["status"] == "completed":
            decision = f"GO, {result['final_stationary']}s stationary, {result['replans']} replans"
        else:
            decision = "NO-GO: " + result["reason"]

        # Load the scenario again so the searches get fresh memory (the run above
        # changed the memory), then time both searches.
        request, params, events, memory, name, expected = load_scenario(sid)   # fresh memory
        for row in measure(params, memory):
            lines.append(f"{sid} | {row['algo'].upper()} | {row['found']} | {row['cost']} | "
                         f"{row['expanded']} | {row['runtime_ms']} | {row['valid']} | {decision}")
    return lines


# @author John Wagner
# @task Experiment 2: UCS vs A* on 50 random stops (seed 42).
# @lab Learned from Lab 3C heuristic_strength_experiment() - compare searches over many problems and average the states expanded
# @param none
# @output list of text lines for the results file
def random_table():
    same_cost = 0
    ucs_states = 0
    astar_states = 0
    all_valid = True
    for request, params in random_stops(50, 42):
        ucs, astar = measure(params, Memory())
        # Count how often both searches find the same best cost.
        if ucs["cost"] == astar["cost"]:
            same_cost += 1
        # Add up states explored so we can average them at the end.
        ucs_states += ucs["expanded"]
        astar_states += astar["expanded"]
        # If even one plan is invalid, this turns False and stays False.
        if not ucs["valid"] or not astar["valid"]:
            all_valid = False
    return ["2. UCS vs A* on 50 random stops (seed 42)",
            f"Same total cost found: {same_cost} of 50 stops",
            f"Average states explored: UCS {ucs_states / 50:.1f}, A* {astar_states / 50:.1f}",
            f"Every plan valid: {all_valid}"]


# @author John Wagner
# @task Experiment 3: runs scenario S2 100 times with random wheel results
#       and compares the expected time with what really happened.
# @lab Not from a lab - our own uncertainty experiment from the design (uses fixed seeds 0 to 99)
# @param none
# @output list of text lines for the results file
def uncertainty_table():
    total_time = 0.0
    worst = 0.0
    slow = 0
    stuck = 0
    replans = 0
    # A different seed each run gives different wheel results, but the same 100
    # results every time you run this file.
    for seed in range(100):
        request, params, events, memory, name, expected = load_scenario("S2")
        result = PitOrganizer(memory, "astar", "E", seed).run(request, params, {})
        total_time += result["final_stationary"]
        worst = max(worst, result["final_stationary"])
        replans += result["replans"]
        # Count how many wheels came out slow or stuck.
        for row in result["exec_log"]:
            if row["outcome"] == "slow":
                slow += 1
            if row["outcome"] == "stuck":
                stuck += 1
    return ["3. Uncertainty: scenario S2 run 100 times",
            f"Planned (expected) stationary time: {result['expected_stationary']}s",
            f"Real average stationary time: {total_time / 100:.3f}s (worst {worst}s)",
            f"Slow wheels: {slow} of 400, stuck wheels: {stuck} of 400, replans: {replans}"]


# Like the labs' main(): this part only runs when you press Run on this file.
if __name__ == "__main__":
    print("Running experiments ...")
    # Put the three tables together with a blank line between them.
    lines = (scenario_table() + [""] + random_table() + [""] + uncertainty_table())
    # "w" means write a new file (replacing the old one).
    with open(RESULTS_FILE, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("\nSaved to results/results.txt")

