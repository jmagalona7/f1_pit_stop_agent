''' Connects the Java window to the agent.

    When you click "RUN PIT STOP" in the Java window, it starts this file with the
    choices from the dropdowns.

    This file runs the Pit Organizer, the same one that the main.py uses and prints the results. 
    
'''

import sys

from scenarios import SCENARIO_IDS, ALL_NORMAL, STUCK_FR, load_scenario
from pit_organizer import PitOrganizer, compare_algorithms
from reporter import explain, trace_text, metrics_table

# what each choice in the Event dropdown means for the four wheels
# "default" keeps the scenario's own events (like the stuck nut in S6)
EVENTS = {
    "default": None,
    "random": {},
    "stuck_FR": STUCK_FR,
    "slow_RL": {"FL": "normal", "FR": "normal", "RL": "slow", "RR": "normal"},
    "normal": ALL_NORMAL,
}


# @author Mackenzie Mann
# @task reads the 4 choices the Java window sent, and uses the default for anything missing or wrong
# @param none
# @output (scenario id, algorithm, mode, event)
def read_choices():
    # when the window runs this file, it types something like:
    #     python3 src/run_from_ui.py S6 astar E default
    # Notes for understanding: 
    # sys.argv is a list of those words after "python3":
    # sys.argv[0] = "src/run_from_ui.py"   (the file name)
    # sys.argv[1] = "S6"                   (scenario)
    # sys.argv[2] = "astar"                (algorithm)
    # sys.argv[3] = "E"                    (cost mode)
    # sys.argv[4] = "default"              (event)

    # start with the defaults, in case something is missing
    sid = "S1"
    algorithm = "astar"
    mode = "E"
    event = "default"

    # only use a choice if it's one we know, so a typo can't crash the agent
    if len(sys.argv) > 1 and sys.argv[1] in SCENARIO_IDS:
        sid = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] in ["astar", "ucs"]:
        algorithm = sys.argv[2]
    if len(sys.argv) > 3 and sys.argv[3] in ["E", "B"]:
        mode = sys.argv[3]
    if len(sys.argv) > 4 and sys.argv[4] in EVENTS:
        event = sys.argv[4]

    return sid, algorithm, mode, event


# @author Mackenzie Mann
# @task writes the CAR STATUS panel: weather, pit lane, debris, brakes and speed
# @lab Learned from Lab 5.1 sense() - turn the inputs into simple facts to show
# @param params - PitParams for the stop
# @output text for the panel
def car_status(params):
    lines = []
    if params.rain:
        lines.append("Weather: Rain")
    else:
        lines.append("Weather: Dry")
    # lane_free_at is 0 when there's no traffic
    if params.lane_free_at > 0:
        lines.append(f"Pit Lane: Traffic until {params.lane_free_at}s")
    else:
        lines.append("Pit Lane: Clear")
    if params.debris_present:
        lines.append("Debris: Right-front")
    else:
        lines.append("Debris: None")
    # same safe range as the Car Approach agent (200 to 1000 degrees C)
    brakes_ok = True
    for temp in params.brake_temps:
        if temp < 200 or temp > 1000:
            brakes_ok = False
    if brakes_ok:
        lines.append("Brakes: Normal")
    else:
        lines.append("Brakes: Out of range")
    # :.0f means show it with no decimals, like 78
    lines.append(f"Speed: {params.speed:.0f} / {params.speed_limit:.0f} km/h")
    # put the lines together with a new line between each one
    return "\n".join(lines)


# @author Mackenzie Mann
# @task writes the CREW STATUS panel: ready crew, tires, stock, time limit and memory
# @lab Learned from Lab 5.1 sense() - turn the inputs into simple facts to show
# @param request - the pit request, params - PitParams, memory - Memory
# @output text for the panel
def crew_status(request, params, memory):
    lines = []
    lines.append(f"Ready Members: {len(params.ready)} / {len(params.speed_factors)}")
    compound = request["tire_compound"]
    lines.append(f"Tire Compound: {compound.capitalize()}")
    # how many sets of that tire we have (0 if we don't stock it at all)
    stock = 0
    if compound in params.tires:
        stock = params.tires[compound]
    if stock >= 1:
        lines.append(f"Tires in Stock: Yes ({stock} sets)")
    else:
        lines.append("Tires in Stock: No")
    if params.max_time is None:
        lines.append("Time Limit: None")
    else:
        lines.append(f"Time Limit: {params.max_time}s")
    # show anyone memory says has been slow or stuck before (like member 0 in S8)
    history = []
    for m in params.speed_factors:
        counts = memory.counts(m)
        slow = counts["slow"]
        if slow + counts["stuck"] > 0:
            history.append(f"member {m} slow {slow}x")
    if len(history) > 0:
        # put them together with commas, like "member 0 slow 10x, member 3 slow 2x"
        lines.append("Memory: " + ", ".join(history))
    else:
        lines.append("Memory: No bad history")
    return "\n".join(lines)


# @author Mackenzie Mann
# @task writes the AGENT STATUS panel using the result and the decision trace
# @lab Learned from Lab 2 - each layer reports back what it did
# @param result - the Pit Organizer's result, algorithm - "astar" or "ucs"
# @output text for the panel
def agent_status(result, algorithm):
    # look through the trace to see what the checker and the search decided
    checker = "Not run"
    search = "Not run (rejected early)"
    for row in result["trace"]:
        if row["decision"] == "D1: continue":
            checker = "Passed (D1)"
        if row["decision"] == "D1: REJECT":
            checker = "Rejected (D1)"
        if row["module"] == "Search":
            if algorithm == "astar":
                name = "A*"
            else:
                name = "UCS"
            # the decision looks like "D2: path found", so take off the "D2: " part
            search = name + " " + row["decision"].replace("D2: ", "")
        if row["decision"] == "D3: valid":
            checker = "Plan valid (D3)"

    if result["status"] == "completed":
        total = result["final_total"]
        replans = result["replans"]
        coordinator = f"GO - released at {total}s"
        planner = f"Done, {replans} replan(s)"
        chosen = result["chosen_mode"]
        expected = result["expected_stationary"]
        uncertainty = f"Mode {chosen}, expected {expected}s"
    else:
        coordinator = "NO-GO (request rejected)"
        planner = "Not run"
        uncertainty = "Not run"

    lines = []
    lines.append(f"Coordinator: {coordinator}")
    lines.append(f"Search: {search}")
    lines.append(f"Planner: {planner}")
    lines.append(f"Constraint Checker: {checker}")
    lines.append(f"Uncertainty Handler: {uncertainty}")
    return "\n".join(lines)


# @author Mackenzie Mann
# @task runs one stop with the window's choices and prints every section the window needs
# @lab Learned from Lab 4.2 run_scenario() - load a case, run it, print the results
# @param none
# @output prints the sections
def main():
    sid, algorithm, mode, event = read_choices()
    request, params, events, memory, name, expected = load_scenario(sid)

    # "default" keeps the scenario's own events, anything else replaces them
    if EVENTS[event] is not None:
        # dict() makes a copy, so we don't change the saved EVENTS
        events = dict(EVENTS[event])

    # the two status panels show the inputs from before the stop runs
    print("#CAR")
    print(car_status(params))
    print("#CREW")
    print(crew_status(request, params, memory))

    # both searches side by side on this stop (same table as main.py)
    print("#COMPARE")
    print(f"Scenario {sid}: {name}")
    print(f"Expected: {expected}")
    print("")
    print(metrics_table(compare_algorithms(params, memory)))

    # now run the whole agent
    organizer = PitOrganizer(memory, algorithm, mode)
    result = organizer.run(request, params, events)
    print("#AGENT")
    print(agent_status(result, algorithm))
    print("#REPORT")
    print(explain(result))
    print("#TRACE")
    print(trace_text(result))



if __name__ == "__main__":
    main()

