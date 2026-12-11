''' Implementation of our Search Algorithms:
      - Search A : Uniform-Cost Search (UCS) = the same searcher with heuristic h = 0
      - Search B: A* with our heuristic h(s) = r x (cheapest unused wheel cost) + 0.3
'''

import math 
import time

from display import Displayable 
from searchProblem import Search_problem, Arc
from searchMPP import SearcherMPP

from pit_state import (WHEELS, BASE_WHEEL_TIME, APPROACH_TIME, DEBRIS_TIME, RAISE_TIME, RELEASE_TIME, initial_state,
                       copy_state, members_used, wheels_left)

# We are going to override the max display level from Display
# The pit organizer will have its own decision trace, so we are going to switch it to -1 so nothing prints
Displayable.max_display_level = -1 

# Soft constraint 2 is prefering the fastest crew member. When the car must hold for 
# traffic, a slow and fast crew finish at the same time, so they both cost the came.
# an extra search cost on wheel changes makes the search pick the faster crew. It is to fmall to change the report time
TIE_BREAK = 0.000001

'''search problem for one pit stop'''
class PitStopProblem(Search_problem):

      # @author Jessamine Magalona
      # @task sets up the pit stop as an AIPython search problem
      # @params params - PitParams for the stop, start - PitState to wheel_cost -- {member: seconds} per wheel change
      #         use_heuristic -- True = A* , False = UCS (h=0)
      # @output None
      def __init__(self, params, start=None, wheel_cost=None, use_heuristic=True):
            self.params = params

            if start is None:
                  start = initial_state(params)

            self.start = start

            if wheel_cost is None:
                  wheel_cost = {}
                  for m in params.speed_factors:
                        wheel_cost[m] = round(BASE_WHEEL_TIME * params.speed_factors[m],3)

            self.wheel_cost = wheel_cost
            self.use_heuristic = use_heuristic


      #@author Jessamine Magalona 
      #@task Returns the state the search starts from (search_problem method)
      #@param none
      #@output the start PitState
      def start_node(self):
            return self.start

      #@author Jessamine Magalona 
      #@task Goal test from the design - the car has been released
      #@param state - a PitState
      #@output True if released 
      def is_goal(self, state):
            # goal test - the car has been released
            return state.released

    # @author Jessamine Magalona
    # @task Lists every legal action from state s as an AIPython Arc, in the design's
    #       fixed order: approach, clear debris, raise, change wheel (wheel outer loop,
    #       member inner loop), release, or hold until the lane is clear.
    # @param s - the current PitState
    # @output list of Arc(from_state, to_state, cost, action name)
    def neighbors(self, s):
        arcs = []
        used = members_used(s)     # members who already did a wheel can't do another

        # Each "if" below is one action. It's only added when its rules are met,
        # so the search can never build an illegal pit stop.

        # Car hasn't stopped yet -> the only thing to do is drive in and stop.
        if not s.car_stopped:
            s2 = self.next_state(s, APPROACH_TIME)
            s2.car_stopped = True
            arcs.append(Arc(s, s2, APPROACH_TIME, "approach_and_stop"))

        # Debris in the box -> clear it before anything else (rule H7).
        if s.car_stopped and not s.debris_clear and not s.car_up:
            s2 = self.next_state(s, DEBRIS_TIME)
            s2.debris_clear = True
            arcs.append(Arc(s, s2, DEBRIS_TIME, "clear_debris"))

        # Stopped and box clear -> we can lift the car onto the jacks.
        if s.car_stopped and s.debris_clear and not s.car_up and not s.released:
            s2 = self.next_state(s, RAISE_TIME)
            s2.car_up = True
            arcs.append(Arc(s, s2, RAISE_TIME, "raise_car"))

        # Car is up -> any free crew member can change any wheel that isn't done yet.
        # This makes one option for every (wheel, member) pair, and the search
        # works out which combination is fastest.
        if s.car_up:
            for i in range(4):                                  # wheel = outer loop
                if s.wheels_done[i] is None:
                    for m in sorted(self.params.ready):         # member = inner loop
                        if m not in used:                       # Hard constraint 5
                            cost = self.wheel_cost[m]
                            s2 = self.next_state(s, cost)
                            done = list(s.wheels_done)
                            done[i] = m
                            s2.wheels_done = tuple(done)
                            action = f"change_wheel({WHEELS[i]},m{m})"
                            arcs.append(Arc(s, s2, cost * (1 + TIE_BREAK), action))

        # All four wheels done -> release the car, but only if the lane is clear (H4).
        # If traffic is still coming, the only move is to wait until it clears.
        all_done = None not in s.wheels_done
        if all_done and s.car_up and not s.released:
            if s.lane_clear:                                    # Hard constraint 4
                s2 = self.next_state(s, RELEASE_TIME)
                s2.car_up = False
                s2.released = True
                arcs.append(Arc(s, s2, RELEASE_TIME, "lower_car_and_release"))
            else:
                wait = round(self.params.lane_free_at - s.elapsed, 3)
                s2 = self.next_state(s, wait)
                arcs.append(Arc(s, s2, wait, "hold"))
        return arcs

    # @author Jessamine Magalona
    # @task A* estimate of time left: wheels left x cheapest unused member + 0.3s release.
    #       Never overestimates (admissible), so A* finds the same cost as UCS.
    #       Returns 0 for UCS, and infinity if not enough crew are left.
    # @param s - a PitState
    # @output estimated seconds to the goal
    def heuristic(self, s):
        # UCS uses no guess at all (0). We also return 0 once we're finished.
        if not self.use_heuristic or s.released:
            return 0
        used = members_used(s)
        unused = []
        for m in self.params.ready:
            if m not in used:
                unused.append(m)
        r = wheels_left(s)
        # More wheels left than free crew? This path can never finish, so we tell
        # A* it's "infinitely" far away and it won't bother with it.
        if r > len(unused):
            return math.inf            # not enough crew left: no solution from here
        if r == 0:
            return RELEASE_TIME
        # Pretend the fastest free member could do every remaining wheel. The real
        # time can only be the same or longer, so this guess is never too high.
        cheapest = min(self.wheel_cost[m] for m in unused)
        return r * cheapest + RELEASE_TIME

    # ---- helper ----------------------------------------------------------------
    # @author Jessamine Magalona
    # @task Copies s and adds the action's time (and updates lane_clear).
    # @param s - the current PitState
    # @param cost - seconds the action takes
    # @output the new PitState
    def next_state(self, s, cost):
        s2 = copy_state(s)
        s2.elapsed = round(s.elapsed + cost, 3)
        s2.lane_clear = s2.elapsed >= self.params.lane_free_at
        return s2


# @author Jessamine Magalona
# @task Runs UCS or A* with AIPython's SearcherMPP (Lab 3C: MPP with h=0 is
#       lowest-cost search) and records the rubric's measurements.
# @param params - PitParams
# @param algo - "astar" or "ucs"
# @param start - PitState to start from (None = pit-lane entry)
# @param wheel_cost - {member: seconds}, or None for best case
# @output {algo, found, path, cost, expanded, runtime_ms}
def run_search(params, algo="astar", start=None, wheel_cost=None):
    # algo == "astar" is True for A* and False for UCS -- that one True/False is the
    # only difference between the two searches.
    problem = PitStopProblem(params, start, wheel_cost, algo == "astar")
    searcher = SearcherMPP(problem)          # AIPython A* + explored set
    # Time just the search itself, for the runtime column in the results table.
    t0 = time.perf_counter()
    path = searcher.search()                 # returns None when the frontier empties
    runtime_ms = (time.perf_counter() - t0) * 1000
    result = {"algo": algo, "found": path is not None, "path": path, "cost": None,
              "expanded": searcher.num_expanded, "runtime_ms": round(runtime_ms, 3)}
    if path is not None:
        result["cost"] = round(path.cost, 3)
    return result

            
            
            

      
      
            
            
            
            
