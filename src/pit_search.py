''' Implementation of our Search Algorithms:

      - Search A : Uniform-Cost Search (UCS) 
      - Search B: A* 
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

#Soft constraint 2 is prefering the fastest crew member. When the car must hold for 
# traffic, a slow and fast crew finish at the same time, so they both cost the came.
# an extra search cost on wheel changes makes the search pick the faster crew. It is to fmall to change the report time
TIE_BREAK = 0.000001

#search problem for one pit stop
class PitStopProblem(Search_problem):

      # params - PitParams for the stop
      # start - PitState to search from (None = car entering the pit lane) 
      # wheel_cost -- {member: seconds} per wheel change
      # use_heuristic -- True = A* , False = UCS (h=0)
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
      
      def start_node(self):
            return self.start

      # goal test : the car has been released. gurantee all wheels are done and the lane is clear
      def is_goal(self, state):
            return state.released

      #Return one arc per action
      # in the fixed order : approach_and_stop, clear_debris, raise_car, change_wheel (wheels and members),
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
            
      
            
            
            
            
