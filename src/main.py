''' Runs the F1 Pit Stop Agent from the command line.
      - It loads one scenario, runs it through the Pit Organizer, and prints 
            - UCS vs A* comparison for that stop (cost, states explored, runtime, valid or invalid)
            - the go or no go report (plan and what actually happened)
            - decision trace (every decision and why)
            
      This is going to give the README and report one-line commands to reproduce each case, and 
      it runs the three demo cases 
            - baseline (s1)
            - constraint failure (s3)
            - uncertainity (s6)
'''

from scenarios import SCENARIO_IDS, load_scenario 
from pit_organizer import PitOrganizer, compare_algorithms
from reporter import explain, trace_text, metrics_table

# @author John Wagner 
# @task runs one scenario and prints the UCS and A* table, the report, and the trace
# @param sid - scenario id, algorithim - "astar" or "ucs", mode - "E" or "B", 
#              show_trace - True to print the trace
# @output the Pit Organizer's result 
def run_scenario(sid, algorithim = "astar", mode = "E", show_trace = True):
      request, params, events, memory, name, expected = load_scenario(sid)
      print(f"Scenario {sid} : {name}")
      print(f"Expected : {expected}")
      print(" ")
      print("UCS vs A* on this stop:")
      print(metrics_table(compare_algorithims(params, memory)))
      print(" ")
      organizer = PitOrganizer(memory, algorithim, mode)
      result = organizer.run(request, params, events)
      print(explain(result))
      if show_trace:
            print(" ")
            print(trace_text(result))
      return result


if __name__ = "__main__":
      run_scenario("s2")
      run_scenario("s3")
      run_scenario("s6")

      #other cases 
      #run_scenario("s2")
      #run_scenario("s4")
      #run_scenario("s5")
      #run_scenario("s7")
      #run_scenario("s8, "astar", "B") # best-case mode picks member 0
      #run_scenario("s8", "astar", "E") # expected mode avoids member 0
      #run_scenario("s9")
      #run_scenario("s6", "ucs") # using ucs instead of A* in the stuck nut case
