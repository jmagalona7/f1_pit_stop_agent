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

      # @author Jessamie Magalona 
      # @task Lists every legal action from state s as an AIPython Arc, in the design's 

      # lower_car_and_release, hold
      def neighbors(self, s):
            arcs = []
            used = members_used(s)

            if not s.car_stopped:
                  s2 = self.next_state(s, APPROACH_TIME)
                  s2.car_stopped = True
                  arcs.append(Arc(s,s2, APPROACH_TIME, "approach_and_stop"))

            if s.car_stopped and not s.debris_clear and not s.car_up:
                  s2 = self.next_state(s, DEBRIS_TIME)
                  s2.debris_clear = True
                  arcs.append(Arc(s, s2, DEBRIS_TIME, "clear_debris"))

            if s.car_stopped and s.debris_clear and not s.car_up and not s.released:
                  s2 = self.next_state(s, RAISE_TIME)
                  s2.car_up = True
                  arcs.append(Arc(s, s2, RAISE_TIME, "raise_car"))

            if s.car_up:
                  for i in range(4):
                        if s.wheels_done[i] is None:
                              for m in sorted(self.params.ready):
                                    if m not in used: #hard constraint number 5 
                                          cost = self.wheel_cost[m]
                                          s2 = self.next_state(s, cost)
                                          done = list(s.wheels_done)
                                          done[i] = m 
                                          s2.wheels_done = tuple(done)
                                          action = f"change_wheel ({WHEELS[i], m{m})"
                                          arcs.append(Arc(s,s2,cost * (1 + TIE_BREAK), action))

            all_done = None not in s.wheels_done
            if all_done and s.car_up and not s.released:
                  if s.lane_clear: #hard constraint 4
                        s2 = self.next_state(s, RELEASE_TIME)
                        s2.car_up = False
                        s2.released = True
                        arcs.append(Arc(s,s2, RELEASE_TIME, "lower_car_and_release"))
                  else:
                        wait = round(self.params.lane_free_at - s.elapsed, 3)
                        s2 = self.next_state(s, wait)
                        arcs.append(Arc(s,s2, wait, "hold"))

            return arcs

      # h(s) = r x (smallest wheel cost among unused ready members) + 0.3 released.
      # a relaxed problem ignores debris, raising and waiting, and every remaining wheel the fastest unused member 
      # never overestimates, pruning is safe
      def heuristic(self, s):
            if not self.use_heuristic or s.released:
                  return 0
            used = members_used(s)
            unused = []
            for m in self.params.ready:
                  if m not in used:
                        unused.append(m)
            r = wheels_left(s)
            if r > len(unused):
                  return math.inf
            if r == 0:
                  return RELEASE_TIME
            cheapest = min(self.wheel_cost[m] for m in unused)
            return r * cheapest + RELEASE_TIME

      
      # run UCS or A* and return the measurements
      # path, total cost, states explored, runtime in ms, and whether a path was found
      def run_search(params, algorithm = "astar", start=None, wheel_cost = None):
            problem = PitStopProblem(params, start, wheel_cost, algorithm = "astar")
            searcher = SearcherMPP(problem)
            t0 = time.perf_counter()
            path = searcher.search() #returns none when frontier is empty 
            runtime_ms = (time.perf_counter() - t0) * 1000
            result = {"algorithm" : algorithm, "found" : path is not None, "path" : path, "cost" : None, "expanded" : searcher.num_expanded, 
                      "runtime_ms" : round(runtime_ms,3)}

            if path is not None:
                  result["cost"] = round(path.cost, 3)
            return result

            
            
            

      
      
            
            
            
            
