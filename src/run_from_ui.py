''' Connects the Java window (Main.java) to the agent.

    When you click "RUN PIT STOP" in the Java window, it starts this file with the
    choices from the dropdowns, for example:

        python3 src/run_from_ui.py S6 astar E default

    This file runs the Pit Organizer (the same one main.py uses) and prints the
    results. Each part starts with a marker line (#CAR, #CREW, #AGENT, #COMPARE,
    #REPORT, #TRACE) so the Java window knows which box to put each part in.

    You can also press Run on this file by itself - it runs S1 with A* in mode E.
'''

import sys

from scenarios import SCENARIO_IDS, ALL_NORMAL, STUCK_FR, load_scenario
from pit_organizer import PitOrganizer, compare_algorithms
from reporter import explain, trace_text, metrics_table

# What each "Event" dropdown choice means for the four wheels.
# "default" keeps the scenario's own events (like the stuck nut in S6).
EVENTS = {
    "default": None,
    "random": {},
    "stuck_FR": STUCK_FR,
    "slow_RL": {"FL": "normal", "FR": "normal", "RL": "slow", "RR": "normal"},
    "normal": ALL_NORMAL,
}


# @author Mackenzie Mann
# @task Reads the choices the Java window sent (scenario, algorithm, mode, event),
#       using the defaults for anything missing or not recognised.
# @lab Not from a lab - sys.argv is the list of words typed after the file name
# @param args - the list of words after the file name (sys.argv[1:])
# @output (scenario id, algorithm, mode, event)
def read_choices(args):
    # Defaults: the baseline stop, A*, expected cost, the scenario's own events.
    sid, algorithim, mode, event = "S1", "astar", "E", "default"
    # Only use a choice if it is one we know, so a typo can't crash the agent.
    if len(args) > 0 and args[0] in SCENARIO_IDS:
        sid = args[0]
    if len(args) > 1 and args[1] in ["astar", "ucs"]:
        algorithim = args[1]
    if len(args) > 2 and args[2] in ["E", "B"]:
        mode = args[2]
    if len(args) > 3 and args[3] in EVENTS:
        event = args[3]
    return sid, algorithim, mode, event


# @author Mackenzie Mann
# @task Writes the CAR STATUS panel: weather, pit lane, debris, brakes and speed.
# @lab Learned from Lab 5.1 sense() - turn the inputs into simple facts to show
# @param params - PitParams for the stop
# @output text for the panel
def car_status(params):
    lines = []
    if params.rain:
        lines.append("Weather: Rain")
    else:
        lines.append("Weather: Dry")
    # lane_free_at is 0 when there is no traffic.
    if params.lane_free_at > 0:
        lines.append(f"Pit Lane: Traffic until {params.lane_free_at}s")
    else:
        lines.append("Pit Lane: Clear")
    if params.debris_present:
        lines.append("Debris: Right-front")
    else:
        lines.append("Debris: None")
    # Same safe window as the Car Approach agent (200 to 1000 deg C).
    brakes_ok = True
    for temp in params.brake_temps:
        if temp < 200 or temp > 1000:
            brakes_ok = False
    if brakes_ok:
        lines.append("Brakes: Normal")
    else:
        lines.append("Brakes: Out of range")
    lines.append(f"Speed: {params.speed:.0f} / {params.speed_limit:.0f} km/h")
    return "\n".join(lines)


# @author Mackenzie Mann
# @task Writes the CREW STATUS panel: ready crew, tires, stock, time limit, memory.
# @lab Learned from Lab 5.1 sense() - turn the inputs into simple facts to show
# @param request - the pit request, params - PitParams, memory - Memory
# @output text for the panel
def crew_status(request, params, memory):
    lines = []
    lines.append(f"Ready Members: {len(params.ready)} / {len(params.speed_factors)}")
    compound = request["tire_compound"]
    lines.append(f"Tire Compound: {compound.capitalize()}")
    stock = params.tires.get(compound, 0)
    if stock >= 1:
        lines.append(f"Tires in Stock: Yes ({stock} sets)")
    else:
        lines.append("Tires in Stock: No")
    if params.max_time is None:
        lines.append("Time Limit: None")
    else:
        lines.append(f"Time Limit: {params.max_time}s")
    # Show anyone memory says has been slow or stuck before (like member 0 in S8).
    history = []
    for m in params.speed_factors:
        c = memory.counts(m)
        if c["slow"] + c["stuck"] > 0:
            history.append(f"member {m} slow {c['slow']}x")
    if len(history) > 0:
        lines.append("Memory: " + ", ".join(history))
    else:
        lines.append("Memory: No bad history")
    return "\n".join(lines)


# @author Mackenzie Mann
# @task Writes the AGENT STATUS panel from the result and the decision trace.
# @lab Learned from Lab 2 - each layer reports back what it did
# @param result - the Pit Organizer's result, algorithim - "astar" or "ucs"
# @output text for the panel
def agent_status(result, algorithim):
    # Look through the trace for what the checker and the search decided.
    checker = "Not run"
    search = "Not run (rejected early)"
    for row in result["trace"]:
        if row["decision"] == "D1: continue":
            checker = "Passed (D1)"
        if row["decision"] == "D1: REJECT":
            checker = "Rejected (D1)"
        if row["module"] == "Search":
            if algorithim == "astar":
                name = "A*"
            else:
                name = "UCS"
            search = name + " " + row["decision"].replace("D2: ", "")
        if row["decision"] == "D3: valid":
            checker = "Plan valid (D3)"

    if result["status"] == "completed":
        coordinator = f"GO - released at {result['final_total']}s"
        planner = f"Done, {result['replans']} replan(s)"
        uncertainty = (f"Mode {result['chosen_mode']}, "
                       f"expected {result['expected_stationary']}s")
    else:
        coordinator = "NO-GO (request rejected)"
        planner = "Not run"
        uncertainty = "Not run"

    return "\n".join([f"Coordinator: {coordinator}",
                      f"Search: {search}",
                      f"Planner: {planner}",
                      f"Constraint Checker: {checker}",
                      f"Uncertainty Handler: {uncertainty}"])


# @author Mackenzie Mann
# @task Runs one stop with the window's choices and prints every section for the window.
# @lab Learned from Lab 4.2 run_scenario() - load a case, run it, print the results
# @param none (reads sys.argv)
# @output prints the sections
def main():
    sid, algorithim, mode, event = read_choices(sys.argv[1:])
    request, params, events, memory, name, expected = load_scenario(sid)

    # "default" keeps the scenario's own events; anything else replaces them.
    if EVENTS[event] is not None:
        events = dict(EVENTS[event])

    # The two status panels show the inputs BEFORE the stop runs.
    print("#CAR")
    print(car_status(params))
    print("#CREW")
    print(crew_status(request, params, memory))

    # Both searches side by side on this stop (same table as main.py).
    print("#COMPARE")
    print(f"Scenario {sid}: {name}")
    print(f"Expected: {expected}")
    print("")
    print(metrics_table(compare_algorithms(params, memory)))

    # Now run the whole agent.
    result = PitOrganizer(memory, algorithim, mode).run(request, params, events)
    print("#AGENT")
    print(agent_status(result, algorithim))
    print("#REPORT")
    print(explain(result))
    print("#TRACE")
    print(trace_text(result))


# Like the labs' main(): this part only runs when this file is run directly.
if __name__ == "__main__":
    main()
