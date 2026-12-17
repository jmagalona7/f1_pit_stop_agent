''' Tests for the F1 Pit Stop Agent
    - Each test sets up a case we worked out, runs the code on it, and uses assert to check the answer. 
    - If an assert is wrong the program stops with an error, so if every test prints Passed then everything works.
'''

import random
import sys

# our code is in the src folder not in tests so were pointing to that
sys.path.insert(0, "src")

from pit_state import PitParams
from pit_search import run_search, PitStopProblem
from pit_planner import Step, path_to_plan, retime, simulate
from constraints import validate_plan, early_checks
from uncertainty import member_probs, expected_delay, choose, option_for_member
from uncertainty import sample_outcome, should_replan, PRIOR, Memory
from scenarios import FACTORS, load_scenario, random_stops
from pit_organizer import PitOrganizer



# Helper functions - used by the tests below


# @author John Wagner
# @task checks two times are basically the same (less than 0.005 apart) since decimals are never exact
# @param a - a time, b - a time
# @output True or False
def close(a, b):
    return abs(a - b) < 0.005


# @author John Wagner
# @task makes a list of the crew members who change a wheel in a plan, smallest number first
# @param plan - list of Steps
# @output sorted list of member numbers, like [0, 1, 2, 3]
def members_in(plan):
    members = []
    for step in plan:
        if step.action == "change_wheel":
            members.append(step.member)
    # sorted, so the order the wheels were changed in doesn't matter
    members.sort()
    return members


# @author Mackenzie Mann
# @task runs one scenario through the whole agent (the Pit Organizer)
# @param sid - scenario id like "S1", algorithm - "astar" or "ucs", mode - "E" or "B"
# @output the result dictionary from the Pit Organizer
def run(sid, algorithm="astar", mode="E"):
    request, params, events, memory, name, expected = load_scenario(sid)
    organizer = PitOrganizer(memory, algorithm, mode)
    return organizer.run(request, params, events)



# Search tests (Jessamine)


# @author Jessamine Magalona
# @task T1: a normal dry stop takes 3.28s in total and uses the 4 fastest crew (0, 1, 2, 3)
# @param none
# @output prints Passed
def test_T1_baseline():
    # run the search twice, once with UCS and once with A*, and check both answers
    for algorithm in ["ucs", "astar"]:
        result = run_search(PitParams(dict(FACTORS)), algorithm)
        assert result["found"]
        assert close(result["cost"], 3.28)
        plan = path_to_plan(result["path"])
        assert members_in(plan) == [0, 1, 2, 3]
    print("Passed T1 baseline")


# @author Jessamine Magalona
# @task With debris the plan has 8 steps, takes 4.08s, and clears the debris before raising the car
# @param none
# @output prints Passed
def test_worked_trace_with_debris():
    params = PitParams(dict(FACTORS))
    params.debris_present = True
    result = run_search(params, "astar")
    plan = path_to_plan(result["path"])

    # make a list of just the action names, in order
    names = []
    for step in plan:
        names.append(step.action)

    assert len(plan) == 8
    #plan[-1] is the last step
    assert close(plan[-1].end, 4.08)          
    # .index() gives the position in the list, so a smaller number means it happened first
    assert names.index("clear_debris") < names.index("raise_car")
    print("Passed worked trace with debris")


# @author Jessamine Magalona
# @task T2: if member 2 is made slow, the search uses members 0, 1, 3 and 4 instead (2.36s stationary)
# @param none
# @output prints Passed
def test_T2_alternative_plan():
    factors = dict(FACTORS)
     
    # member 2 is now the slowest person
    factors[2] = 1.4                          
    result = run_search(PitParams(factors), "astar")
    plan = path_to_plan(result["path"])
    assert members_in(plan) == [0, 1, 3, 4]
     
    # the cost includes the 1.0s drive in, so take it off to get the stationary time
    stationary = result["cost"] - 1.0
    assert close(stationary, 2.36)
    print("Passed T2 alternative plan")


# @author Jessamine Magalona
# @task T11: when the lane is busy until 3.5s, the car holds once (2.98s to 3.50s) and leaves at 3.80s
# @param none
# @output prints Passed
def test_T11_lane_traffic():
    params = PitParams(dict(FACTORS))
    params.lane_free_at = 3.5
    result = run_search(params, "astar")
    plan = retime(path_to_plan(result["path"]), params)

    # find the hold steps - there should be exactly one
    holds = []
    for step in plan:
        if step.action == "hold":
            holds.append(step)

    assert len(holds) == 1
    assert close(holds[0].start, 2.98)
    assert close(holds[0].end, 3.50)
    assert close(result["cost"], 3.80)
    print("Passed T11 lane traffic")


# @author Jessamine Magalona
# @task On 20 random stops, UCS and A* find the same cost, and A* never explores more states
# @lab Learned from Lab 3C - with an admissible heuristic A* finds the same cost as UCS but expands fewer paths
# @param none
# @output prints Passed
def test_ucs_and_astar_agree():
    for request, params in random_stops(20, 1):
        ucs = run_search(params, "ucs")
        astar = run_search(params, "astar")
        assert close(ucs["cost"], astar["cost"])
        assert astar["expanded"] <= ucs["expanded"]
    print("Passed UCS and A* agree")


# @author Jessamine Magalona
# @task With only 3 crew ready, four wheels can never be changed, so the search finds no path
# @lab Learned from Lab 3A/3B (handle no path) and Lab 4.3 (one volunteer per task)
# @param none
# @output prints Passed
def test_no_path_with_three_crew():
    #only members 0,1,2 are ready
    params = PitParams(dict(FACTORS), (0, 1, 2))      
    result = run_search(params, "ucs")
    assert result["found"] == False
    assert result["path"] is None
    print("Passed no path with three crew")


# @author Jessamine Magalona
# @task At the start the heuristic guesses 1.74s (4 wheels x 0.36 + 0.3), which is below the real 4.08s
# @param none
# @output prints Passed
def test_heuristic_at_start():
    params = PitParams(dict(FACTORS))
    params.debris_present = True
    problem = PitStopProblem(params)
    guess = problem.heuristic(problem.start_node())
    assert close(guess, 1.74)
    print("Passed heuristic at start")


# @author Jessamine Magalona
# @task The STRIPS simulator accepts a real plan, but rejects one with steps in the wrong order or a missing step
# @lab Learned from AIPython's STRIPS chapter - an action can only happen when its preconditions hold
# @param none
# @output prints Passed
def test_simulator():
    params = PitParams(dict(FACTORS))
    params.debris_present = True
    plan = path_to_plan(run_search(params, "astar")["path"])

    # 1. the real plan should pass
    assert simulate(plan, params)["ok"]

    # 2. swap steps 2 and 3, so the car is raised before the debris is cleared - should fail
    swapped = list(plan)
    swapped[1] = plan[2]                      # raise_car
    swapped[2] = plan[1]                      # clear_debris
    result = simulate(swapped, params)
    assert result["ok"] == False
    assert "debris_clear=True" in result["errors"][0]

    # 3. remove the last step, so the car is never released - should fail
    no_release = plan[:-1]                    # plan[:-1] means every step except the last
    assert simulate(no_release, params)["ok"] == False
    print("Passed simulator")



# Constraint tests (Mackenzie)

# @author Mackenzie Mann
# @task A plan I wrote by hand that follows every rule (a stop with debris, from our design)
# @param none
# @output list of Steps
def good_plan():
    #action,wheel,member,start,end
    return [Step("approach_and_stop",None, None, 0.0, 1.0),
            Step("clear_debris",None, None, 1.0, 1.8),
            Step("raise_car",None, None, 1.8, 2.1),
            Step("change_wheel","FL", 0, 2.1,  2.46),
            Step("change_wheel", "FR", 1, 2.46, 2.86),
            Step("change_wheel","RL", 2,2.86, 3.3),
            Step("change_wheel","RR", 3,3.3,  3.78),
            Step("lower_car_and_release", None, None, 3.78, 4.08)]


# @author Mackenzie Mann
# @task Gets just the rule names (like "H7") that a plan breaks
# @param plan - list of Steps, params - PitParams
# @output list like ["H7"]
def broken_rules(plan, params):
    result = validate_plan(plan, params)
    names = []
    for message in result["broken"]:
        # each message starts with the rule name, like "H7 debris cleared before raise_car",
        # so the first 2 letters are the rule name
        names.append(message[:2])
    return names


# @author Mackenzie Mann
# @task T3-T6: break one rule at a time and check the checker names the right rule (H7, H3, H5, H4)
# @lab Learned from Lab 4.1/4.2 - break one rule at a time and check consistent() catches it
# @param none
# @output prints Passed
def test_T3_to_T6_violations():
    params = PitParams(dict(FACTORS))
    params.debris_present = True
    plan = good_plan()

    # the good plan breaks nothing
    assert broken_rules(plan, params) == []

    # T3: raise the car before clearing the debris -> H7
    debris_late = list(plan)
    debris_late[1] = plan[2]                  # raise_car
    debris_late[2] = plan[1]                  # clear_debris
    assert "H7" in broken_rules(debris_late, params)

    # T4: remove the RR wheel (step 7), so only 3 wheels are changed -> H3
    three_wheels = list(plan)
    three_wheels.pop(6)
    assert "H3" in broken_rules(three_wheels, params)

    # T5: member 0 changes FL and also FR -> H5
    twice = list(plan)
    twice[4] = Step("change_wheel", "FR", 0, 2.46, 2.82)
    assert "H5" in broken_rules(twice, params)

    # T6: the lane is busy until 4.5s but the plan releases at 3.78s -> H4
    params.lane_free_at = 4.5
    assert "H4" in broken_rules(plan, params)
    print("Passed T3-T6 violations")


# @author Mackenzie Mann
# @task The early checks catch too fast (H1), too few crew (H5) and rain with no intermediates (H6) before any search
# @param none
# @output prints Passed
def test_early_checks():
    request = {"tire_compound": "medium"}

    # a normal stop passes every early check (no problems in the list)
    assert early_checks(request, PitParams(dict(FACTORS))) == []

    # too fast -> H1
    fast = PitParams(dict(FACTORS))
    fast.speed = 85
    problems = early_checks(request, fast)
    assert problems[0][:2] == "H1"

    # only three crew -> H5
    short = PitParams(dict(FACTORS), (0, 1, 2))
    problems = early_checks(request, short)
    assert problems[0][:2] == "H5"

    # rain with no intermediates -> H6
    wet = PitParams(dict(FACTORS))
    wet.rain = True
    wet.tires = {"medium": 2, "intermediate": 0}
    problems = early_checks({"tire_compound": "intermediate"}, wet)
    assert problems[0][:2] == "H6"
    print("Passed early checks")


# ---------------------------------------------------------------
# Uncertainty and memory tests (Mackenzie)
# ---------------------------------------------------------------

# @author Mackenzie Mann
# @task Someone with no history has an expected delay of 0.11s; after 5 slow wheels out of 5 it is 0.273s
# @param none
# @output prints Passed
def test_probabilities():
    # no history -> the starting chances -> 0.6 x 0.10 + 2.5 x 0.02 = 0.11s
    assert close(expected_delay(member_probs({})), 0.11)

    # 5 slow out of 5 -> chance of slow is (5 + 10 x 0.10) / (5 + 10) = 0.40
    p = member_probs({"normal": 0, "slow": 5, "stuck": 0})
    assert close(p["slow"], 0.40)
    assert abs(expected_delay(p) - 0.273) < 0.001

    # the three chances must always add up to 1
    total = p["normal"] + p["slow"] + p["stuck"]
    assert abs(total - 1.0) < 0.000001
    print("Passed probabilities")


# @author Mackenzie Mann
# @task T8: best case picks fast but unreliable X, expected cost picks slower but reliable Y
# @param none
# @output prints Passed
def test_T8_best_case_vs_expected():
    # X: 0.36s best case, but often slow or stuck -> expected 0.665s
    x = option_for_member("X", 0.9, {"normal": 0.65, "slow": 0.30, "stuck": 0.05})
    # Y: 0.44s best case, normal chances -> expected 0.55s
    y = option_for_member("Y", 1.1, PRIOR)
    assert abs(x["expected"] - 0.665) < 0.001
    assert close(y["expected"], 0.55)

    decision = choose([x, y])
    assert decision["best_case_pick"] == "X"
    assert decision["expected_pick"] == "Y"
    print("Passed T8 best case vs expected")


# @author Mackenzie Mann
# @task The same seed gives the same random wheel results; a stuck nut replans but a slow wheel does not
# @param none
# @output prints Passed
def test_seeded_and_replan_rules():
    # two generators with the same seed should give the exact same 10 results
    rng1 = random.Random(1)
    rng2 = random.Random(1)
    first = []
    second = []
    for i in range(10):
        first.append(sample_outcome(PRIOR, rng1))
        second.append(sample_outcome(PRIOR, rng2))
    assert first == second

    # should_replan gives back (True or False, reason), so [0] is the True or False part
    assert should_replan("stuck", 3.0, None)[0] == True       # stuck nut -> replan
    assert should_replan("slow", 3.0, None)[0] == False       # slow wheel alone -> no replan
    assert should_replan("normal", 5.5, 5.0)[0] == True       # over the 5.0s limit -> replan
    print("Passed seeded draws and replan rules")


# @author Mackenzie Mann
# @task Memory counts each member's results and who worked recent stops
# @param none
# @output prints Passed
def test_memory():
    m = Memory()
    m.record(2, "slow")
    m.record(2, "normal")
    m.end_stop([0, 1, 2, 3])                  # members 0-3 worked this stop
    assert m.counts(2)["slow"] == 1
    assert m.counts(2)["normal"] == 1
    assert m.recent_uses()[2] == 1            # member 2 worked 1 recent stop
    print("Passed memory")



# Whole-agent tests (John): run full scenarios through the Pit Organizer


# @author John Wagner
# @task T7: a 1.5s limit is impossible, so it is rejected and reports the best possible time of 2.28s
# @param none
# @output prints Passed
def test_T7_impossible_request():
    result = run("S3")
    assert result["status"] == "rejected"
    assert close(result["min_stationary"], 2.28)
    print("Passed T7 impossible request")


# @author John Wagner
# @task Three crew is rejected because of H5, and rain with no intermediates because of H6
# @lab Learned from Lab 4.2 / 4.3 - check the constraint failure case, not just the normal one
# @param none
# @output prints Passed
def test_rejections():
    s7 = run("S7")
    assert s7["status"] == "rejected"
    assert "H5" in s7["reason"]

    s9 = run("S9")
    assert s9["status"] == "rejected"
    assert "H6" in s9["reason"]
    print("Passed rejections")


# @author John Wagner
# @task T10: running the same scenario twice gives the exact same plan, time and wheel results
# @param none
# @output prints Passed
def test_T10_repeatability():
    first = run("S2")
    second = run("S2")
    assert first["final_plan"] == second["final_plan"]
    assert first["final_total"] == second["final_total"]
    assert first["exec_log"] == second["exec_log"]
    print("Passed T10 repeatability")


# @author John Wagner
# @task The trace shows each part of the agent in the same order as our Coordinator Policy
# @param none
# @output prints Passed
def test_delegation_order():
    # list who made each decision in the trace, in order
    modules = []
    for row in run("S1")["trace"]:
        modules.append(row["module"])

    order = ["Constraint Checker", "Tire Supply Agent", "Car Approach & Stopping Agent",
             "Environment & Hazard Agent", "Crew Task Agent", "Search", "Uncertainty Handler"]

    # find where each one first shows up; each one should come after the one before it
    for i in range(1, len(order)):
        assert modules.index(order[i - 1]) < modules.index(order[i])
    print("Passed delegation order")


# @author John Wagner
# @task S8: best case still uses member 0 (who has been slow 10 times), expected cost leaves them out
# @param none
# @output prints Passed
def test_memory_changes_assignment():
    best_case = run("S8", "astar", "B")
    expected = run("S8", "astar", "E")
    assert 0 in members_in(best_case["plan"])
    assert 0 not in members_in(expected["plan"])
    print("Passed memory changes assignment")


# @author John Wagner
# @task T9: a stuck nut causes an alert and a replan, ends at 6.58s with a warning, and the new plan is valid
# @lab Learned from Lab 4.3 - a new percept makes the agent replan
# @param none
# @output prints Passed
def test_T9_stuck_nut_replan():
    result = run("S6")
    assert result["status"] == "completed"
    assert result["replans"] == 1
    assert close(result["final_total"], 6.58)
    assert close(result["final_stationary"], 5.58)
    assert len(result["warnings"]) > 0                    # warns that the 5.0s limit is missed
    request, params, events, memory, name, expected = load_scenario("S6")
    assert validate_plan(result["final_plan"], params)["valid"]

    # the trace should show the alert and the replan
    decisions = []
    for row in result["trace"]:
        decisions.append(row["decision"])
    assert "EVENT ALERT" in decisions
    assert "D5: replan" in decisions
    print("Passed T9 stuck nut replan")


# @author John Wagner
# @task S1, S2 and S5 give the best-case times from our design, and S4 (rain) completes
# @param none
# @output prints Passed
def test_scenario_results():
    assert close(run("S1")["best_stationary"], 2.28)
    assert close(run("S2")["best_stationary"], 3.08)
    assert run("S4")["status"] == "completed"
    assert close(run("S5")["best_stationary"], 2.80)
    print("Passed scenario results")


# @author John Wagner
# @task On 100 random stops, every plan the agent returns follows all the hard rules
# @param none
# @output prints Passed
def test_100_random_stops_are_safe():
    seed = 0
    for request, params in random_stops(100, 7):
        # a different seed for each stop, so the wheel results are different each time
        result = PitOrganizer(Memory(), "astar", "E", seed).run(request, params, {})
        assert result["status"] == "completed"
        assert validate_plan(result["final_plan"], params)["valid"]
        seed += 1
    print("Passed 100 random stops are safe")


# @author Jessamine Magalona, Mackenzie Mann, John Wagner
# @task Runs all 22 tests
# @param none
# @output prints All 22 tests passed
def test_all():
    # search
    test_T1_baseline()
    test_worked_trace_with_debris()
    test_T2_alternative_plan()
    test_T11_lane_traffic()
    test_ucs_and_astar_agree()
    test_no_path_with_three_crew()
    test_heuristic_at_start()
    test_simulator()
     
    # constraints
    test_T3_to_T6_violations()
    test_early_checks()
     
    # uncertainty and memory
    test_probabilities()
    test_T8_best_case_vs_expected()
    test_seeded_and_replan_rules()
    test_memory()
     
    # whole agent
    test_T7_impossible_request()
    test_rejections()
    test_T10_repeatability()
    test_delegation_order()
    test_memory_changes_assignment()
    test_T9_stuck_nut_replan()
    test_scenario_results()
    test_100_random_stops_are_safe()
    print("All 22 tests passed")


if __name__ == "__main__":
    test_all()



