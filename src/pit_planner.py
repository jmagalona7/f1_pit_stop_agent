''' Planning - turns the search's answer into a real plan and double checks it

    this file does three things:
      1. path to plan: turns the search's path into a list of steps with start and end times
      2. STRIPS rules: writes every action as what has to be true first and what it changes
      3. simulator: goes through the plan step by step using those rules, to check every step
         is allowed and that the car actually gets released
'''

from pit_state import (WHEELS, BASE_WHEEL_TIME, APPROACH_TIME, DEBRIS_TIME, RAISE_TIME, RELEASE_TIME)


# copied from the AIPython book
# one STRIPS action: what has to be true first (preconds), what it changes (effects), and how long it takes
class Strips(object):

    # @author AIPython (stripsProblem.py)
    # @task saves one STRIPS action
    # @param name - the action's name, preconds - {feature: value} that has to be true first, effects - {feature: value} the action makes true, cost - how long it takes
    # @output None
    def __init__(self, name, preconds, effects, cost=1):
        self.name = name
        self.preconds = preconds
        self.effects = effects
        self.cost = cost

    # @author AIPython (stripsProblem.py)
    # @task the action's name, for printing
    # @param none
    # @output string
    def __repr__(self):
        return self.name


''' one step of a plan - an action with its start and end time '''
class Step(object):

    # @author Jessamine Magalona
    # @task saves one step of a plan (wheel and member are None for anything that isn't a wheel change)
    # @param action - the action's name, wheel - FL/FR/RL/RR or None, member - crew number or None, start - start time (s), end - end time (s)
    # @output None
    def __init__(self, action, wheel, member, start, end):
        self.action = action
        self.wheel = wheel
        self.member = member
        self.start = start
        self.end = end

    # @author Jessamine Magalona
    # @task checks if two steps are exactly the same (so the tests can compare plans with ==)
    # @param other - another Step
    # @output True if all five parts match
    def __eq__(self, other):
        if not isinstance(other, Step):
            return False
        return (self.action == other.action and self.wheel == other.wheel and
                self.member == other.member and self.start == other.start and
                self.end == other.end)

    # @author Jessamine Magalona
    # @task a short version of a step for printing
    # @param none
    # @output string
    def __repr__(self):
        return f"{self.action} {self.wheel} {self.member} {self.start}-{self.end}s"


# 1. path to plan

# @author Jessamine Magalona
# @task turns the search's path into a list of Steps in order, with times and who does each wheel
# @lab Lab 3A - print_path()
# @param path - the Path the searcher gave back (or None)
# @output list of Steps
def path_to_plan(path):
    # no path means the search didn't find anything, so there's no plan
    if path is None:
        return []

    # AIPython saves a path backwards (each path points to the one before it),
    # so we go back to the start saving each arc, then flip the list around
    arcs = []
    p = path
    while p.arc is not None:
        arcs.append(p.arc)
        p = p.initial
    arcs.reverse()

    plan = []
    for arc in arcs:
        wheel = None
        member = None
        name = arc.action

        # wheel changes are named like "change_wheel(FR,m1)"
        # so we take the part inside the brackets ("FR,m1"), split it at the comma,
        # and take the "m" off the member to get 1
        if name.startswith("change_wheel("):
            inside = name[13:-1]
            parts = inside.split(",")
            wheel = parts[0]
            member = int(parts[1][1:])
            name = "change_wheel"

        # the arc's two states tell us when the step started and ended
        plan.append(Step(name, wheel, member, arc.from_node.elapsed, arc.to_node.elapsed))
    return plan


# @author Jessamine Magalona
# @task works out the step times again using the best-case times (takes out the expected-cost extra time),
#       and only adds a hold if the lane is still busy when the car is ready to go (H4)
# @param plan - list of Steps, params - PitParams, state - the PitState to start from (None = coming into the pit lane)
# @output the plan with new times
def retime(plan, params, state=None):
    # start the clock at 0, or at the time right now if we're replanning in the middle of a stop
    t = 0.0
    if state is not None:
        t = state.elapsed

    # how long each action takes (wheel changes are worked out below)
    fixed = {"approach_and_stop": APPROACH_TIME, "clear_debris": DEBRIS_TIME,
             "raise_car": RAISE_TIME, "lower_car_and_release": RELEASE_TIME}

    out = []
    for s in plan:
        # skip the old holds - we work out new ones below with the new times
        if s.action == "hold":
            continue

        # if the car is ready before the lane is clear, wait until it clears (H4)
        if s.action == "lower_car_and_release" and t < params.lane_free_at:
            out.append(Step("hold", None, None, t, params.lane_free_at))
            t = params.lane_free_at

        # a wheel takes 0.4s x that person's speed factor, everything else has a set time
        if s.action == "change_wheel":
            d = round(BASE_WHEEL_TIME * params.speed_factors[s.member], 3)
        else:
            d = fixed[s.action]

        out.append(Step(s.action, s.wheel, s.member, t, round(t + d, 3)))
        t = round(t + d, 3)
    return out


# @author Jessamine Magalona
# @task turns a plan into numbered lines for the report and the window
# @param plan - list of Steps
# @output text, one line for each step
def plan_to_text(plan):
    lines = []
    number = 1
    for s in plan:
        # only wheel changes say which wheel and who did it
        who = ""
        if s.wheel is not None:
            who = f" {s.wheel} by crew member {s.member}"
        # :.2f shows 2 decimal places, like 1.30s
        lines.append(f"{number}. {s.start:.2f}s -> {s.end:.2f}s  {s.action}{who}")
        number += 1
    # put all the lines together with a new line between each one
    return "\n".join(lines)


# 2. STRIPS rules
# the facts we keep track of: car_stopped, car_up, debris_clear, released,
# FL/FR/RL/RR (None or the number of the person who changed it),
# and used_0 to used_5 (has that person already done a wheel?)

# @author Jessamine Magalona
# @task writes every action as an AIPython STRIPS rule (what has to be true first, what it changes, how long it takes)
# @param params - PitParams (who's ready and their speed factors)
# @output {action name: Strips}
def build_rules(params):
    # each rule is Strips(name, what has to be true first, what it changes, time)
    # for example raise_car needs the car stopped, the box clear and the car down,
    # and after it the car is up
    rules = {
        "approach_and_stop": Strips("approach_and_stop",
                                    {"car_stopped": False},
                                    {"car_stopped": True}, APPROACH_TIME),
        "clear_debris": Strips("clear_debris",
                               {"car_stopped": True, "debris_clear": False, "car_up": False},
                               {"debris_clear": True}, DEBRIS_TIME),
        "raise_car": Strips("raise_car",
                            {"car_stopped": True, "debris_clear": True, "car_up": False},
                            {"car_up": True}, RAISE_TIME),
        "lower_car_and_release": Strips("lower_car_and_release",
                                        {"car_up": True, "released": False},
                                        {"car_up": False, "released": True}, RELEASE_TIME),
    }

    # one change_wheel rule for every wheel and every ready person
    # it needs: the car up, the wheel not done yet (None), and the person not used yet
    # after it: the wheel has their number on it and they're marked as used
    for w in WHEELS:
        for m in params.ready:
            name = "change_wheel(" + w + ",m" + str(m) + ")"
            preconds = {"car_up": True, w: None, "used_" + str(m): False}
            effects = {w: m, "used_" + str(m): True}
            time = round(BASE_WHEEL_TIME * params.speed_factors[m], 3)
            rules[name] = Strips(name, preconds, effects, time)
    return rules


# @author Jessamine Magalona
# @task makes the dictionary of facts the simulator starts with
# @param params - PitParams, state - the PitState to start from (None = coming into the pit lane)
# @output {fact: value}
def start_features(params, state=None):
    # the simulator keeps its own facts, separate from the search's PitState,
    # so it's a separate check and not the search checking itself
    f = {"car_stopped": False, "car_up": False,
         "debris_clear": not params.debris_present, "released": False}

    # no wheels done yet and nobody has done a wheel yet
    for w in WHEELS:
        f[w] = None
    for m in params.speed_factors:
        f["used_" + str(m)] = False

    # if we're replanning, start from where the car is right now
    if state is not None:
        f["car_stopped"] = state.car_stopped
        f["car_up"] = state.car_up
        f["debris_clear"] = state.debris_clear
        f["released"] = state.released
        for i in range(4):
            m = state.wheels_done[i]
            f[WHEELS[i]] = m
            if m is not None:
                f["used_" + str(m)] = True
    return f


# 3. the simulator

# @author Jessamine Magalona
# @task goes through the plan step by step, checks each step's rule, makes its changes,
#       and at the end checks the car was actually released
# @lab Lab 4.1
# @param plan - list of Steps, params - PitParams, state - the PitState to start from (None = coming into the pit lane)
# @output {ok, errors, final, total_time, stationary}
def simulate(plan, params, state=None):
    rules = build_rules(params)
    feats = start_features(params, state)
    t = 0.0
    if state is not None:
        t = state.elapsed
    errors = []

    i = 0
    for step in plan:
        i += 1

        # a hold isn't a STRIPS action, it just waits until the lane is clear
        if step.action == "hold":
            # waiting when the lane is already clear doesn't make sense, so that's an error
            if t >= params.lane_free_at:
                errors.append(f"step {i} hold: lane was already clear")
                break
            t = params.lane_free_at
            continue

        # find the rule for this step (wheel changes have the wheel and person in the name)
        if step.action == "change_wheel":
            name = "change_wheel(" + step.wheel + ",m" + str(step.member) + ")"
        else:
            name = step.action

        # no rule means the action doesn't exist or that person isn't ready
        if name not in rules:
            errors.append(f"step {i} {name}: no such action (or member not ready)")
            break
        rule = rules[name]

        # check everything this action needs is true right now
        unmet = []
        for fact in rule.preconds:
            if feats[fact] != rule.preconds[fact]:
                unmet.append(f"{fact}={rule.preconds[fact]}")

        # two things STRIPS can't say as fact = value, so we check them here
        if step.action == "lower_car_and_release":
            all_wheels_done = True
            for w in WHEELS:
                if feats[w] is None:
                    all_wheels_done = False
            if not all_wheels_done:
                unmet.append("all four wheels done")
            if t < params.lane_free_at:
                unmet.append("lane clear")

        # something was missing, so save what broke and stop checking
        if len(unmet) > 0:
            errors.append(f"step {i} {name}: precondition failed ({', '.join(unmet)})")
            break

        # everything is fine, so make the action's changes and move the clock forward
        for fact in rule.effects:
            feats[fact] = rule.effects[fact]
        t = round(t + rule.cost, 3)

    # every step was allowed, but did the car actually get released? (the goal test)
    if len(errors) == 0 and not feats["released"]:
        errors.append("goal not reached: the car was never released")

    # stationary time is the total time minus the 1.0s it takes to drive in and stop
    return {"ok": len(errors) == 0, "errors": errors, "final": feats,
            "total_time": round(t, 3), "stationary": round(t - APPROACH_TIME, 3)}
