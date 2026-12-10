''' Lower Layer :
      - Carries out the plan step by step, decides each wheel's outcome,
re-checks the lane before release, and alerts the Pit Organizer when it
must replan
    - With the plan - it runs each step in order and keeps the real clock,
      it draws each wheel's outcome (normal, slow, stuck) from the uncertainity model,
      records each outcome in memory, rechecks hard constraint H3 before release (lane clear),
      and stops and sends an alert up when should_replan says to do so
'''
from agents import Environment 
from pit_state import APPROACH_TIME, BASE_WHEEL_TIME
from uncertainity import member_probs, sample_outcome, should_replan, DELAY

import random

''' Lower Layer : carries out a plan and reports back''' 
class SafetyMonitor(Environment):

  #@author Mackenzie Mann
  #@task Creates the lower layer that carries out plans.
  #@param params - PitParams, memory - Memory, seed - random seed for wheel outcomes,
  #       events - scripted outcomes ( {"FR","stuck"}) (shows the demo a stuck nut
  #       instead of hoping for one
  #@output None
  def __init__(self, params, memory, seed=42, events=None):
    self.params = params
    self.memory = memory

    #fixed seed - the reandom wheel results come out the same every run
    self.rng = random.Random()

    #scripted results for the scenario. they let the demo show a stuck nut every time 
    #instead of hoping for one
    self.events = {}
    if events is not None:
      for wheel in events:
        self.events[wheel] = events[wheel]

    self.over_limit_reported = False 
        
#@author Mackenzie Mann
#@task First Percept
#@param None
#@output {status, elapsed}
def initial_percept(self):
      return {"status" : "ready", "elapsed" : 0.0}

#@author Mackenzie Mann
#@task Best-case time of one wheel change : 0.4 x speed factor
#@param member - crew id
#@output seconds
def wheel_time(self, member):
      return round(BASE_WHEEL_TIME * self.params.speed_factors[member],3)


#@author Mackenzie Mann
#@task Carries out a plan step by step : draws each wheel's outcome, records it in memory, holds
#      if the lane is not clear and stops with an event alert when should_replan says so
#@param command - {plan, elapsed (start time), wheels_done}
#@output percept {status : done or event, elapsed, wheel_done, log, reason, steps_done}
def do(self, command):

      #run the plan one step at a time, keping the real clock as we go 
      plan = command["plan"]
      t = command["elapsed"]
      done = {} # wheel -> member, wheels finished so far

      for wheel in command["wheels_done"]:
            done[wheel] = command["wheels_done"][wheel]
            
      log = []

      for i in range(len(plan)):
            step = plan[i]

            if step.action == "change_wheel":
                  #This is the uncertainity - how did the wheel change go?
                  if step.wheel in self.events:
                        outcome = self.events[step.wheel]
                        del self.events[step.wheel]
                        source = "scripted event"

            else:
                  probs = member_probs(self.memory.counts(step.member))
                  outcome = sample_outcome(probs, self.rng)
                  source = "random draw"

            # real time = best-case time + any delay (0.6s slow, 2.5s stuck)
            took = round(self.wheel_time(step.member + DELAY[outcome], 3)

      
            
      
    

    
