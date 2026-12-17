''' Main File - Runs the F1 Pit Stop Agent from the command line.
      - It will load one scenario at a time and runs it through the Pit Organizer, and prints: 
            - UCS vs A* comparison for that stop 
            - the go or no go report (plan and what actually happened)
            - decision trace (every decision and why)

      It runs the three demo cases
            - baseline (S1)
            - constraint failure (S3)
            - uncertainty (S6)
'''

from scenarios import SCENARIO_IDS, load_scenario
from pit_organizer import PitOrganizer, compare_algorithms
from reporter import explain, trace_text, metrics_table

# @author John Wagner
# @task runs one scenario and prints the UCS and A* table, the report, and the trace
# @lab learned from Lab 4.2 (run_scenario() and Lab 3C (run_search(label)), loading a case, running it, and then printing the results with a label
# @param sid - scenario id, algorithim - "astar" or "ucs", mode - "E" (expected cost) or "B" (best case) , show_trace - True to print the trace
# the mode "E" - expected cost - adds each members chance of a slow or stuck wheel from memory, so it avoids unrealiable crew members
# the mode "B" - best case - plans as if each wheel change goes perfectly (just each crew members speed)
# @output the Pit Organizer's result
def run_scenario(sid, algorithim="astar", mode="E", show_trace=True):
      
    # loading the scenario's inputs and say what we expect to happen.
    request, params, events, memory, name, expected = load_scenario(sid)
    print(f"Scenario {sid} : {name}")
    print(f"Expected : {expected}")
    print()
      
    # both of the searches side by side on this stop
    print("UCS vs A* on this stop:")
    print(metrics_table(compare_algorithms(params, memory)))
    print()
      
    # the full agent - the organizer makes the decisions and runs the stop.
    organizer = PitOrganizer(memory, algorithim, mode)
    result = organizer.run(request, params, events)
    print(explain(result))
      
    # The trace is the why so every decision D1 to D5 and its reason.
    if show_trace:
        print()
        print(trace_text(result))
    return result



if __name__ == "__main__":
    # The three cases the rubric asks for in the demo.
    run_scenario("S1")   # the baseline
    run_scenario("S3")   # constraint failure (impossible 1.5s limit)
    run_scenario("S6")   # uncertainty: stuck nut -> replan

    #@Mackenzie - extra cases 
    # other cases that can be ran 
    #run_scenario("S2")
    #run_scenario("S4")
    #run_scenario("S5")
    #run_scenario("S7")
    #run_scenario("S8", "astar", "B") # the best-case mode picks member 0 
    #run_scenario("S8", "astar", "E") # the expected mode avoids member 0
    #run_scenario("S9")
    #run_scenario("S6", "ucs") # using ucs instead of A* in the stuck nut case

