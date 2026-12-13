''' Runs the F1 Pit Stop Agent from the command line.
      - It loads one scenario, runs it through the Pit Organizer, and prints
            - UCS vs A* comparison for that stop (cost, states explored, runtime, valid or invalid)
            - the go or no go report (plan and what actually happened)
            - decision trace (every decision and why)

      This is going to give the README and report one-line commands to reproduce each case, and
      it runs the three demo cases
            - baseline (S1)
            - constraint failure (S3)
            - uncertainty (S6)
'''

from scenarios import SCENARIO_IDS, load_scenario
from pit_organizer import PitOrganizer, compare_algorithms
from reporter import explain, trace_text, metrics_table

# @author John Wagner
# @task runs one scenario and prints the UCS and A* table, the report, and the trace
# @lab Learned from Lab 4.2 run_scenario() and Lab 3C run_search(label) - load a case, run it, print the results with a label
# @param sid - scenario id, algorithim - "astar" or "ucs", mode - "E" or "B", show_trace - True to print the trace
# @output the Pit Organizer's result
def run_scenario(sid, algorithim="astar", mode="E", show_trace=True):
    # Load the scenario's inputs and say what we expect to happen.
    request, params, events, memory, name, expected = load_scenario(sid)
    print(f"Scenario {sid} : {name}")
    print(f"Expected : {expected}")
    print(" ")
    # First, both searches side by side on this stop.
    print("UCS vs A* on this stop:")
    print(metrics_table(compare_algorithms(params, memory)))
    print(" ")
    # Then the full agent: the organizer makes the decisions and runs the stop.
    organizer = PitOrganizer(memory, algorithim, mode)
    result = organizer.run(request, params, events)
    print(explain(result))
    # The trace is the "why" - every decision D1 to D5 and its reason.
    if show_trace:
        print(" ")
        print(trace_text(result))
    return result


# Like the labs' main(): this part only runs when you press Run on this file.
if __name__ == "__main__":
    # The three cases the rubric asks for in the demo.
    run_scenario("S1")      # baseline
    run_scenario("S3")      # constraint failure (impossible 1.5s limit)
    run_scenario("S6")      # uncertainty: stuck nut -> replan

    # other cases - take the # off a line to run it
    #run_scenario("S2")
    #run_scenario("S4")
    #run_scenario("S5")
    #run_scenario("S7")
    #run_scenario("S8", "astar", "B") # best-case mode picks member 0
    #run_scenario("S8", "astar", "E") # expected mode avoids member 0
    #run_scenario("S9")
    #run_scenario("S6", "ucs") # using ucs instead of A* in the stuck nut case

