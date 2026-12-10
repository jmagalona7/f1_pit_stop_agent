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


    
