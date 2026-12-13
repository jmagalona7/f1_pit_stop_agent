''' Lower Layer :
      - Carries out the plan step by step, decides each wheel's outcome,
        re-checks the lane before release, and alerts the Pit Organizer when it
        must replan
    - With the plan - it runs each step in order and keeps the real clock,
      it draws each wheel's outcome (normal, slow, stuck) from the uncertainty model,
      records each outcome in memory, rechecks hard constraint H4 before release (lane clear),
      and stops and sends an alert up when should_replan says to do so

    This is the bottom layer from Lab 2: the layer above (the Pit Organizer) hands
    it a command with do(), and it answers with a percept dictionary saying what
    actually happened.
'''
from pit_state import APPROACH_TIME, BASE_WHEEL_TIME
from uncertainty import member_probs, sample_outcome, should_replan, DELAY

import random

# ----- copied from AIPython: agents.py (Poole & Mackworth, aipython.org) -----
# Environment is the class every agent in our project is built on. AIPython's
# version also inherits Displayable, but our agents never print, so we left that off.
class Environment(object):

    # @author AIPython (agents.py)
    # @task The first percept, before anything has been done. Each agent writes its own.
    # @lab Got from AIPython agents.py - the same Environment base class the Lab 2 robot layers use
    # @param none
    # @output percept
    def initial_percept(self):
        raise NotImplementedError("initial_percept")

    # @author AIPython (agents.py)
    # @task Does an action and returns what happened. Each agent writes its own.
    # @lab Got from AIPython agents.py - Lab 2's layers talk to each other through do()
    # @param action - the action to do
    # @output percept
    def do(self, action):
        raise NotImplementedError("Environment.do")
# ----- end of copied AIPython code -----

''' Lower Layer : carries out a plan and reports back'''
class SafetyMonitor(Environment):

    # @author Mackenzie Mann
    # @task Creates the lower layer that carries out plans.
    # @lab Learned from Lab 2 - the lowest layer is an Environment the layer above sends commands to
    # @param params - PitParams, memory - Memory, seed - random seed for wheel outcomes, events - scripted outcomes ({"FR": "stuck"}) so the demo shows a stuck nut instead of hoping for one
    # @output None
    def __init__(self, params, memory, seed=42, events=None):
        self.params = params
        self.memory = memory

        # fixed seed - the random wheel results come out the same every run
        self.rng = random.Random(seed)

        # scripted results for the scenario. they let the demo show a stuck nut every time
        # instead of hoping for one
        self.events = {}
        if events is not None:
            for wheel in events:
                self.events[wheel] = events[wheel]

        # So we only warn about going over the time limit once.
        self.over_limit_reported = False

    # @author Mackenzie Mann
    # @task First Percept
    # @lab Learned from Lab 2 / AIPython agents.py - an Environment gives a first percept before anything happens
    # @param None
    # @output {status, elapsed}
    def initial_percept(self):
        return {"status": "ready", "elapsed": 0.0}

    # @author Mackenzie Mann
    # @task Best-case time of one wheel change : 0.4 x speed factor
    # @lab Not from a lab - the wheel-time rule from our design
    # @param member - crew id
    # @output seconds
    def wheel_time(self, member):
        return round(BASE_WHEEL_TIME * self.params.speed_factors[member], 3)


    # @author Mackenzie Mann
    # @task Carries out a plan step by step : draws each wheel's outcome, records it in memory, holds
    #       if the lane is not clear and stops with an event alert when should_replan says so
    # @lab Learned from Lab 2 (lower layer does the command and reports back in a dictionary) and Lab 4.2 run_scenario() (go through the schedule one item at a time, printing a log line each time)
    # @param command - {plan, elapsed (start time), wheels_done}
    # @output percept {status : done or event, elapsed, wheels_done, log, reason, steps_done}
    def do(self, command):

        # run the plan one step at a time, keeping the real clock as we go
        plan = command["plan"]
        t = command["elapsed"]
        done = {} # wheel -> member, wheels finished so far

        # If we're picking up after a replan, start with the wheels already done.
        for wheel in command["wheels_done"]:
            done[wheel] = command["wheels_done"][wheel]

        log = []

        for i in range(len(plan)):
            step = plan[i]

            if step.action == "change_wheel":
                # This is the uncertainty - how did the wheel change go?
                # A scripted event (for the demo) wins; it's used once and then removed.
                if step.wheel in self.events:
                    outcome = self.events[step.wheel]
                    del self.events[step.wheel]
                    source = "scripted event"

                # Otherwise roll the dice using this member's chances from memory.
                else:
                    probs = member_probs(self.memory.counts(step.member))
                    outcome = sample_outcome(probs, self.rng)
                    source = "random draw"

                # real time = best-case time + any delay (0.6s slow, 2.5s stuck)
                took = round(self.wheel_time(step.member) + DELAY[outcome], 3)
                t = round(t + took, 3)
                done[step.wheel] = step.member

                # remember how this member did, so next time we know who is reliable
                self.memory.record(step.member, outcome)
                log.append({"t_end": t, "action": f"change_wheel {step.wheel}",
                            "member": step.member, "outcome": outcome,
                            "note": f"{source}, took {took:.2f}s"})

                # look ahead - if everything else goes perfectly, when do we finish?
                # then ask if this result means a new plan
                rest = 0.0
                for later in plan[i + 1:]:
                    rest += self.best_duration(later)

                # Stationary time doesn't count the 1.0s drive in, so take it off.
                projected = round(t + rest - APPROACH_TIME, 3)
                replan, why = should_replan(outcome, projected, self.params.max_time,
                                            self.over_limit_reported)

                if replan:
                    # the organizer reports a missed limit once, so we don't raise it again
                    # on every later wheel.
                    if self.params.max_time is not None and projected > self.params.max_time:
                        self.over_limit_reported = True

                    # stop here and tell the Pit Organizer what happened
                    return {"status": "event", "reason": why, "elapsed": t,
                            "wheels_done": done, "log": log, "steps_done": i + 1}
                continue

            # A planned hold: wait until the lane is clear (or don't wait if it already is).
            if step.action == "hold":
                t = max(t, self.params.lane_free_at)
                log.append({"t_end": t, "action": "hold", "member": None,
                            "outcome": "ok", "note": "waited for the pit lane to clear"})

                continue

            if step.action == "lower_car_and_release" and t < self.params.lane_free_at:
                # last safety check before letting the car go - is the lane clear?
                # if not, hold it -- never release it into traffic
                t = self.params.lane_free_at
                log.append({"t_end": t, "action": "hold", "member": None,
                            "outcome": "ok", "note": "SAFETY : lane not clear at release, held (H4)"})

            # Every other step (approach, debris, raise, release) takes exactly its planned time.
            t = round(t + (step.end - step.start), 3)
            log.append({"t_end": t, "action": step.action, "member": None,
                        "outcome": "ok", "note": ""})

        # Made it through the whole plan without needing to replan.
        return {"status": "done", "elapsed": t, "wheels_done": done, "log": log,
                "reason": "", "steps_done": len(plan)}


    # @author Mackenzie Mann
    # @task Planned time of one step with no delays - project the finish time
    # @lab Not from a lab - a helper for the look-ahead in do()
    # @param step - a Step
    # @output seconds
    def best_duration(self, step):
        if step.action == "change_wheel":
            return self.wheel_time(step.member)
        # A hold is worked out at release time, so it adds nothing here.
        if step.action == "hold":
            return 0.0
        return step.end - step.start

            
            

      
            
      
    

    
