''' Test functions - sets up a known case, uses assert to check the answer, and prints
    passed if it holds

    Every test works the same way as the asserts at the bottom of Labs 4.2, 4.3 and
    5.1: set up a case we already know the answer to, run our code, and assert that
    the answer matches. If an assert is wrong, Python stops and shows which line.
'''
import random
import sys

# Our code is in the src/ folder, not in tests/, so tell Python to look there too.
# ("src" is relative to the repository root, the folder you run from.)
sys.path.insert(0, "src")

from pit_state import PitParams
from pit_search import run_search, PitStopProblem
from pit_planner import Step, path_to_plan, retime, simulate
from constraints import validate_plan, early_checks
from uncertainty import (member_probs, expected_delay, choose, option_for_member,
                         sample_outcome, should_replan, PRIOR)
from uncertainty import Memory
from scenarios import FACTORS, load_scenario, random_stops
from pit_organizer import PitOrganizer


# @author John Wagner
# @task Checks two times are equal to 2 decimal places.
# @lab Not from a lab - decimals aren't always exact in Python (0.1 + 0.2 isn't exactly 0.3), so we compare "close enough"
# @param a - a time, b - a time
# @output True or False
def close(a, b):
    return abs(a - b) < 0.005


# @author John Wagner
# @task Lists the members who change a wheel in a plan (sorted).
# @lab Not from a lab - a helper for the tests
# @param plan - list of Steps
# @output sorted list of ids
def members_in(plan):
    members = []
    for step in plan:
        if step.action == "change_wheel":
            members.append(step.member)
    # Sorted, so we can compare with a list like [0, 1, 2, 3] no matter the wheel order.
    return sorted(members)


# @author John Wagner
# @task Runs one scenario through the Pit Organizer.
# @lab Learned from Lab 4.2 run_scenario() - one helper to run a whole case
# @param sid - scenario id, algo - "astar" or "ucs", mode - "E" or "B"
# @output the result
def run(sid, algo="astar", mode="E"):
    request, params, events, memory, name, expected = load_scenario(sid)
    return PitOrganizer(memory, algo, mode).run(request, params, events)


# ============================== SEARCH (Jessamine) ==============================
# @author Jessamine Magalona
# @task T1: dry, no debris: total 3.28s (2.28s stationary) with members 0-3.
# @lab Learned from Lab 3B - lowest-cost search must find the cheapest path, checked with assert
# @param none
# @output prints Passed
def test_T1_baseline():
    # Both searches should find the same best stop using the 4 fastest people.
    for algo in ["ucs", "astar"]:
        r = run_search(PitParams(dict(FACTORS)), algo)
        assert r["found"]
        assert close(r["cost"], 3.28), r["cost"]
        assert members_in(path_to_plan(r["path"])) == [0, 1, 2, 3]
    print("Passed T1 baseline")


# @author Jessamine Magalona
# @task Design worked trace: debris gives 8 actions, 4.08s, clear_debris before raise_car.
# @lab Learned from Lab 4.1 - an ordering rule (one thing must happen before another)
# @param none
# @output prints Passed
def test_worked_trace_with_debris():
    params = PitParams(dict(FACTORS))
    params.debris_present = True
    plan = path_to_plan(run_search(params, "astar")["path"])
    names = []
    for step in plan:
        names.append(step.action)
    assert len(plan) == 8
    assert close(plan[-1].end, 4.08)
    # .index() gives the position, so a smaller number means it came first.
    assert names.index("clear_debris") < names.index("raise_car")
    print("Passed worked trace with debris")


# @author Jessamine Magalona
# @task T2: member 2 slowed to 1.4, so members 0,1,3,4 are used, 2.36s stationary.
# @lab Learned from Lab 3B - change one edge cost and the cheapest path changes
# @param none
# @output prints Passed
def test_T2_alternative_plan():
    # Make member 2 slow - the search should swap them out for member 4.
    factors = dict(FACTORS)
    factors[2] = 1.4
    r = run_search(PitParams(factors), "astar")
    assert members_in(path_to_plan(r["path"])) == [0, 1, 3, 4]
    assert close(r["cost"] - 1.0, 2.36)
    print("Passed T2 alternative plan")


# @author Jessamine Magalona
# @task T11: lane clear at 3.5s gives one 0.52s hold and 3.80s total.
# @lab Not from a lab - our own hard rule H4 (no release into traffic)
# @param none
# @output prints Passed
def test_T11_lane_traffic():
    params = PitParams(dict(FACTORS))
    params.lane_free_at = 3.5
    r = run_search(params, "astar")
    plan = retime(path_to_plan(r["path"]), params)
    # Pull out just the hold steps - there should be exactly one.
    holds = []
    for step in plan:
        if step.action == "hold":
            holds.append(step)
    assert len(holds) == 1
    assert close(holds[0].start, 2.98) and close(holds[0].end, 3.50)
    assert close(r["cost"], 3.80)
    print("Passed T11 lane traffic")


# @author Jessamine Magalona
# @task UCS and A* find the same cost on 20 random stops; A* explores no more states.
# @lab Learned from Lab 3C - with an admissible heuristic A* finds the same cost as UCS but expands fewer paths
# @param none
# @output prints Passed
def test_ucs_and_astar_agree():
    for request, params in random_stops(20, 1):
        u = run_search(params, "ucs")
        a = run_search(params, "astar")
        assert close(u["cost"], a["cost"])
        assert a["expanded"] <= u["expanded"]
    print("Passed UCS and A* agree")


# @author Jessamine Magalona
# @task H5: three ready members can never finish four wheels (no path).
# @lab Learned from Lab 3A/3B ("handle no-path") and Lab 4.3 (one volunteer per task)
# @param none
# @output prints Passed
def test_no_path_with_three_crew():
    params = PitParams(dict(FACTORS), (0, 1, 2))
    r = run_search(params, "ucs")
    assert not r["found"] and r["path"] is None
    print("Passed no path with three crew")


# @author Jessamine Magalona
# @task h(start) = 4 x 0.36 + 0.3 = 1.74, below the true cost 4.08 (admissible).
# @lab Learned from Lab 3C - an admissible heuristic is never more than the real cost
# @param none
# @output prints Passed
def test_heuristic_at_start():
    params = PitParams(dict(FACTORS))
    params.debris_present = True
    problem = PitStopProblem(params)
    assert close(problem.heuristic(problem.start_node()), 1.74)
    print("Passed heuristic at start")


# ============================== PLANNER (Jessamine) =============================
# @author Jessamine Magalona
# @task A found plan passes the STRIPS simulator; swapped or unfinished plans fail.
# @lab Learned from AIPython's STRIPS chapter - an action can only happen when its preconditions hold
# @param none
# @output prints Passed
def test_simulator():
    params = PitParams(dict(FACTORS))
    params.debris_present = True
    plan = path_to_plan(run_search(params, "astar")["path"])
    # The real plan should pass.
    assert simulate(plan, params)["ok"]
    # Swap two steps so the car is raised before the debris is cleared - should fail.
    swapped = [plan[0], plan[2], plan[1]] + plan[3:]       # raise_car before clear_debris
    result = simulate(swapped, params)
    assert not result["ok"]
    assert "debris_clear=True" in result["errors"][0]
    # Cut off the last step so the car is never released - should fail the goal test.
    assert not simulate(plan[:-1], params)["ok"]             # never released
    print("Passed simulator")


# ============================== CONSTRAINTS (Mackenzie) =========================
# @author Mackenzie Mann
# @task A hand-written valid plan for a stop with debris (design worked trace).
# @lab Learned from Lab 4.1/4.2 - test consistent() on a schedule we know is valid
# @param none
# @output list of Steps
def good_plan():
    return [Step("approach_and_stop", None, None, 0.0, 1.0),
            Step("clear_debris", None, None, 1.0, 1.8),
            Step("raise_car", None, None, 1.8, 2.1),
            Step("change_wheel", "FL", 0, 2.1, 2.46),
            Step("change_wheel", "FR", 1, 2.46, 2.86),
            Step("change_wheel", "RL", 2, 2.86, 3.3),
            Step("change_wheel", "RR", 3, 3.3, 3.78),
            Step("lower_car_and_release", None, None, 3.78, 4.08)]


# @author Mackenzie Mann
# @task Lists the IDs (H1..H7) of the rules a plan breaks.
# @lab Not from a lab - a helper so the tests can check which rule broke
# @param plan - list of Steps, params - PitParams
# @output list like ["H7"]
def broken_rules(plan, params):
    result = validate_plan(plan, params)
    names = []
    for b in result["broken"]:
        names.append(b[:2])                                  # "H7", "H3", ...
    return names


# @author Mackenzie Mann
# @task T3-T6: each broken plan is invalid and names H7, H3, H5 or H4.
# @lab Learned from Lab 4.1/4.2 - break one rule at a time and check consistent() catches it
# @param none
# @output prints Passed
def test_T3_to_T6_violations():
    params = PitParams(dict(FACTORS))
    params.debris_present = True
    p = good_plan()
    # The good plan breaks nothing.
    assert broken_rules(p, params) == []
    # Then break one rule at a time:
    assert "H7" in broken_rules([p[0], p[2], p[1]] + p[3:], params)     # T3 raise before debris
    assert "H3" in broken_rules(p[:6] + p[7:], params)                  # T4 release, 3 wheels
    twice = list(p)
    twice[4] = Step("change_wheel", "FR", 0, 2.46, 2.82)
    assert "H5" in broken_rules(twice, params)                          # T5 member used twice
    params.lane_free_at = 4.5
    assert "H4" in broken_rules(p, params)                              # T6 lane not clear
    print("Passed T3-T6 violations")


# @author Mackenzie Mann
# @task H1 speed, H5 crew and H6 wet tires are caught before any search.
# @lab Learned from Lab 4.2 - an impossible case should be caught and reported, not scheduled
# @param none
# @output prints Passed
def test_early_checks():
    request = {"tire_compound": "medium"}
    # A normal stop passes every early check.
    assert early_checks(request, PitParams(dict(FACTORS))) == []
    # Too fast -> H1.
    fast = PitParams(dict(FACTORS))
    fast.speed = 85
    assert early_checks(request, fast)[0][:2] == "H1"
    # Only three crew -> H5.
    short = PitParams(dict(FACTORS), (0, 1, 2))
    assert early_checks(request, short)[0][:2] == "H5"
    # Rain with no intermediates -> H6.
    wet = PitParams(dict(FACTORS))
    wet.rain = True
    wet.tires = {"medium": 2, "intermediate": 0}
    assert early_checks({"tire_compound": "intermediate"}, wet)[0][:2] == "H6"
    print("Passed early checks")


# ============================== UNCERTAINTY (Mackenzie) =========================
# @author Mackenzie Mann
# @task Prior gives E = 0.11s; 5 slow of 5 gives p_slow 0.40 and E 0.273s.
# @lab Not from a lab - checks our own probability math with numbers worked out by hand
# @param none
# @output prints Passed
def test_probabilities():
    assert close(expected_delay(member_probs({})), 0.11)
    p = member_probs({"normal": 0, "slow": 5, "stuck": 0})
    assert close(p["slow"], 0.40)
    assert abs(expected_delay(p) - 0.273) < 0.001
    # The three chances must always add up to 1.
    assert abs(p["normal"] + p["slow"] + p["stuck"] - 1.0) < 0.000001
    print("Passed probabilities")


# @author Mackenzie Mann
# @task T8: best case picks X (0.36s), expected cost picks Y (0.55 vs 0.665s).
# @lab Learned from Lab 4.2 next_patient() - picking the smallest value can change depending on what you compare
# @param none
# @output prints Passed
def test_T8_best_case_vs_expected():
    # X is faster but unreliable; Y is slower but reliable.
    x = option_for_member("X", 0.9, {"normal": 0.65, "slow": 0.30, "stuck": 0.05})
    y = option_for_member("Y", 1.1, PRIOR)
    assert abs(x["expected"] - 0.665) < 0.001 and close(y["expected"], 0.55)
    decision = choose([x, y])
    assert decision["best_case_pick"] == "X"
    assert decision["expected_pick"] == "Y"
    print("Passed T8 best case vs expected")


# @author Mackenzie Mann
# @task Same seed gives same draws; stuck replans, slow alone does not.
# @lab Learned from Lab 2 (retry after a failure) and the rubric (fixed seeds give repeatable results)
# @param none
# @output prints Passed
def test_seeded_and_replan_rules():
    # Two generators with the same seed should give the exact same 10 results.
    first = []
    second = []
    rng1 = random.Random(1)
    rng2 = random.Random(1)
    for i in range(10):
        first.append(sample_outcome(PRIOR, rng1))
        second.append(sample_outcome(PRIOR, rng2))
    assert first == second
    assert should_replan("stuck", 3.0, None)[0]
    assert not should_replan("slow", 3.0, None)[0]
    assert should_replan("normal", 5.5, 5.0)[0]
    print("Passed seeded draws and replan rules")


# @author Mackenzie Mann
# @task Memory counts outcomes and recent uses.
# @lab Learned from Lab 2 - the top layer's memory counts what happened
# @param none
# @output prints Passed
def test_memory():
    m = Memory()
    m.record(2, "slow")
    m.record(2, "normal")
    m.end_stop([0, 1, 2, 3])
    assert m.counts(2)["slow"] == 1 and m.counts(2)["normal"] == 1
    assert m.recent_uses()[2] == 1
    print("Passed memory")


# ============================== COORDINATOR (John) ==============================
# @author John Wagner
# @task T7: a 1.5s limit is rejected with the minimum time 2.28s.
# @lab Learned from Lab 4.2 - when no schedule can work, the agent says so instead of running
# @param none
# @output prints Passed
def test_T7_impossible_request():
    r = run("S3")
    assert r["status"] == "rejected"
    assert close(r["min_stationary"], 2.28) and r["min_stationary"] >= 1.88
    print("Passed T7 impossible request")


# @author John Wagner
# @task Three crew is rejected with H5; rain with no intermediates with H6.
# @lab Learned from Lab 4.2 / 4.3 - check the constraint failure case, not just the normal one
# @param none
# @output prints Passed
def test_rejections():
    assert run("S7")["status"] == "rejected" and "H5" in run("S7")["reason"]
    assert run("S9")["status"] == "rejected" and "H6" in run("S9")["reason"]
    print("Passed rejections")


# @author John Wagner
# @task T10: same seed twice gives identical plan, time and wheel outcomes.
# @lab Learned from the Phase 3 rubric - fixed seeds for reproducibility
# @param none
# @output prints Passed
def test_T10_repeatability():
    a = run("S2")
    b = run("S2")
    assert a["final_plan"] == b["final_plan"]
    assert a["final_total"] == b["final_total"]
    assert a["exec_log"] == b["exec_log"]
    print("Passed T10 repeatability")


# @author John Wagner
# @task The trace shows every layer in the Coordinator Policy's order.
# @lab Learned from Lab 2 - the top layer calls the layers below it in a set order
# @param none
# @output prints Passed
def test_delegation_order():
    modules = []
    for row in run("S1")["trace"]:
        modules.append(row["module"])
    order = ["Constraint Checker", "Tire Supply Agent", "Car Approach & Stopping Agent",
             "Environment & Hazard Agent", "Crew Task Agent", "Search", "Uncertainty Handler"]
    # Find where each one first shows up; if they're in order, the positions are already sorted.
    positions = []
    for name in order:
        positions.append(modules.index(name))
    assert positions == sorted(positions)
    print("Passed delegation order")


# @author John Wagner
# @task S8: best case uses unreliable member 0; expected cost does not.
# @lab Learned from Lab 2 - memory of past failures changes what the top layer does next
# @param none
# @output prints Passed
def test_memory_changes_assignment():
    assert 0 in members_in(run("S8", "astar", "B")["plan"])
    assert 0 not in members_in(run("S8", "astar", "E")["plan"])
    print("Passed memory changes assignment")


# ============================== INTEGRATION (John + Mackenzie) ==================
# @author John Wagner
# @task T9: stuck nut -> alert -> replan -> 6.58s total, warning, valid plan.
# @lab Learned from Lab 4.3 main() - a new percept arrives, the agent replans, and assert checks the new plan
# @param none
# @output prints Passed
def test_T9_stuck_nut_replan():
    request, params, events, memory, name, expected = load_scenario("S6")
    r = PitOrganizer(memory).run(request, params, events)
    assert r["status"] == "completed" and r["replans"] == 1
    assert close(r["final_total"], 6.58) and close(r["final_stationary"], 5.58)
    assert len(r["warnings"]) > 0
    assert validate_plan(r["final_plan"], params)["valid"]
    # The trace should show the alert and the replan.
    decisions = []
    for row in r["trace"]:
        decisions.append(row["decision"])
    assert "EVENT ALERT" in decisions and "D5: replan" in decisions
    print("Passed T9 stuck nut replan")


# @author John Wagner
# @task S1, S2, S4 and S5 give the design's best-case times.
# @lab Not from a lab - checks our scenarios match the numbers in our design
# @param none
# @output prints Passed
def test_scenario_results():
    assert close(run("S1")["best_stationary"], 2.28)
    assert close(run("S2")["best_stationary"], 3.08)
    assert run("S4")["status"] == "completed"
    assert close(run("S5")["best_stationary"], 2.80)
    print("Passed scenario results")


# @author John Wagner
# @task No plan returned for 100 random stops breaks a hard constraint.
# @lab Learned from Lab 3C's experiments (try many problems) and Lab 4.3 (assert the plan never uses a closed road)
# @param none
# @output prints Passed
def test_100_random_stops_are_safe():
    seed = 0
    for request, params in random_stops(100, 7):
        r = PitOrganizer(Memory(), "astar", "E", seed).run(request, params, {})
        assert r["status"] == "completed"
        assert validate_plan(r["final_plan"], params)["valid"]
        seed += 1
    print("Passed 100 random stops are safe")


# @author Jessamine Magalona, Mackenzie Mann, John Wagner
# @task Runs all 22 tests.
# @lab Learned from the labs' main() - one function that runs everything in order
# @param none
# @output prints All 22 tests passed
def test_all():
    test_T1_baseline()
    test_worked_trace_with_debris()
    test_T2_alternative_plan()
    test_T11_lane_traffic()
    test_ucs_and_astar_agree()
    test_no_path_with_three_crew()
    test_heuristic_at_start()
    test_simulator()
    test_T3_to_T6_violations()
    test_early_checks()
    test_probabilities()
    test_T8_best_case_vs_expected()
    test_seeded_and_replan_rules()
    test_memory()
    test_T7_impossible_request()
    test_rejections()
    test_T10_repeatability()
    test_delegation_order()
    test_memory_changes_assignment()
    test_T9_stuck_nut_replan()
    test_scenario_results()
    test_100_random_stops_are_safe()
    print("All 22 tests passed")


# Like the labs' main(): this part only runs when you press Run on this file.
if __name__ == "__main__":
    test_all()


