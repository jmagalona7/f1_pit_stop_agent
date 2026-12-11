''' Deterministic Planning that checks preconditions, updates, and achieves a goal'''

from pit_state import (WHEELS, BASE_WHEEL_TIME, APPROACH_TIME, DEBRIS_TIME, RAISE_TIME, RELEASE_TIME)

# Copied from AI Python
# One STRIPS action: what must be true first (preconds), what it changes (effects)
# and what it costs.
class Strips(object):

    # @author AIPython (stripsProblem.py)
    # @task Stores one STRIPS action
    # @param name - action name, preconds - {feature: value} that must hold first, effects - {feature: value} the action makes true, cost - cost of the action
    # @output None
    def __init__(self, name, preconds, effects, cost=1):
        self.name = name
        self.preconds = preconds
        self.effects = effects
        self.cost = cost

    # @author AIPython (stripsProblem.py)
    # @task Text form of the action, its name
    # @param none
    # @output string
    def __repr__(self):
        return self.name
# ----- end of copied AIPython code -----

''' One step of a plan - an action with its start and end time'''
class Step(object):
    # wheel and member are None for actions that are not wheel changes.

    # @author Jessamine Magalona
    # @task Stores one step of a plan.
    # @param action - action name, wheel - FL/FR/RL/RR or None, member - crew id or None, start - start time (s), end - end time (s)
    # @output None
    def __init__(self, action, wheel, member, start, end):
        self.action = action
        self.wheel = wheel
        self.member = member
        self.start = start
        self.end = end

    # @author Jessamine Magalona
    # @task Checks whether two steps are identical. 
    # @param other - another Step
    # @output True if every field matches
    def __eq__(self, other):
        return (isinstance(other, Step) and
                (self.action, self.wheel, self.member, self.start, self.end) ==
                (other.action, other.wheel, other.member, other.start, other.end))

    # @author Jessamine Magalona
    # @task Short text form of a step.
    # @param none
    # @output string
    def __repr__(self):
        return f"{self.action} {self.wheel} {self.member} {self.start}-{self.end}s"


# 1. Path -> plan

# @author Jessamine Magalona
# @task Walks an AIPython Path backward, then reverses it into an ordered, time-stamped list of Steps with crew assignments.
# @param path - Path returned by the searcher (or None)
# @output list of Steps
def path_to_plan(path):
    if path is None:
        return []
    # AIPython stores a path backwards - each path points to the shorter one before it
    # so we walk back to the start collecting the actions, then flip the list.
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
        # Wheel actions are named like "change_wheel(FR,m1)" 
        if name.startswith("change_wheel("):
            wheel, m = name[len("change_wheel("):-1].split(",")
            member = int(m[1:])
            name = "change_wheel"
        plan.append(Step(name, wheel, member, arc.from_node.elapsed, arc.to_node.elapsed))
    return plan


# @author Jessamine Magalona
# @task Recalculates step times with best-case durations (removes the expected-cost padding)
#       and puts a hold only where the lane is still blocked at release (H4).
# @param plan - list of Steps, params - PitParams, state - PitState to start from (None = pit-lane entry)
# @ouput re-timed list of Steps
def retime(plan, params, state=None):
    t = 0.0
    if state is not None:
        t = state.elapsed
        
    # rebuilding the timeline using real/best-case times
    fixed = {"approach_and_stop": APPROACH_TIME, "clear_debris": DEBRIS_TIME,
             "raise_car": RAISE_TIME, "lower_car_and_release": RELEASE_TIME}
    out = []
    for s in plan:
        if s.action == "hold":
            continue                              
            
        # If the car is ready before the lane is clear, wait until it clears (H4).
        if s.action == "lower_car_and_release" and t < params.lane_free_at:
            out.append(Step("hold", None, None, t, params.lane_free_at))
            t = params.lane_free_at
        if s.action == "change_wheel":
            d = round(BASE_WHEEL_TIME * params.speed_factors[s.member], 3)
        else:
            d = fixed[s.action]
        out.append(Step(s.action, s.wheel, s.member, t, round(t + d, 3)))
        t = round(t + d, 3)
    return out


# @author Jessamine Magalona
# @task Turns a plan into numbered lines for the report and the window.
# @param plan - list of Steps
# @output text, one line per step
def plan_to_text(plan):
    lines = []
    number = 1
    for s in plan:
        who = ""
        if s.wheel is not None:
            who = f" {s.wheel} by crew member {s.member}"
        lines.append(f"{number}. {s.start:.2f}s -> {s.end:.2f}s  {s.action}{who}")
        number += 1
    return "\n".join(lines)


# 2. STRIPS rules (features: car_stopped, car_up, debris_clear, released,
#    FL/FR/RL/RR = None or the member id, used_0..used_5 = has member m worked?)


# @author Jessamine Magalona
# @task Writes every action as an AIPython STRIPS rule (preconditions, effects, cost).
# @param params - PitParams (ready crew and speed factors)
# @output {action name: Strips}
def build_rules(params):
    # Each rule reads: Strips(name, what must be true first, what changes, time).
    # For example raise_car needs the car stopped, the box clear and the car down;
    # afterwards the car is up.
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
    # One change_wheel rule per (wheel, ready member) pair.
    for w in WHEELS:
        for m in params.ready:
            rules[f"change_wheel({w},m{m})"] = Strips(
                f"change_wheel({w},m{m})",
                {"car_up": True, w: None, f"used_{m}": False},   # wheel free, member unused
                {w: m, f"used_{m}": True},
                round(BASE_WHEEL_TIME * params.speed_factors[m], 3))
    return rules


# @author Jessamine Magalona
# @task Builds the feature dictionary the simulator starts from.
# @param params - PitParams, state - PitState to start from (None = pit-lane entry)
# @output {feature: value}
def start_features(params, state=None):
    # The simulator keeps its own simple dictionary of facts, separate from the
    # search's PitState -- that's what makes it an independent check.
    f = {"car_stopped": False, "car_up": False,
         "debris_clear": not params.debris_present, "released": False}
    for w in WHEELS:
        f[w] = None
    for m in params.speed_factors:
        f[f"used_{m}"] = False
    if state is not None:                       # replanning: start mid-stop
        f["car_stopped"] = state.car_stopped
        f["car_up"] = state.car_up
        f["debris_clear"] = state.debris_clear
        f["released"] = state.released
        for i in range(4):
            m = state.wheels_done[i]
            f[WHEELS[i]] = m
            if m is not None:
                f[f"used_{m}"] = True
    return f


# 3. Independent simulator

# @author Jessamine Magalona
# @task Independent check (rubric step 6): replays the plan step by step, checks
#       every STRIPS precondition, applies the effects, and tests the goal.
# @param plan - list of Steps, params - PitParams, state - PitState to start from (None = pit-lane entry)
# @output {ok, errors, final, total_time, stationary}
def simulate(plan, params, state=None):
    # Replay the plan one step at a time, like a referee checking every move.
    rules = build_rules(params)
    feats = start_features(params, state)
    t = 0.0
    if state is not None:
        t = state.elapsed
    errors = []

    i = 0
    for step in plan:
        i += 1
        # HOLD is not a STRIPS action: it only lets time pass until the lane is clear.
        if step.action == "hold":
            if t >= params.lane_free_at:
                errors.append(f"step {i} hold: lane was already clear")
                break
            t = params.lane_free_at
            continue

        if step.action == "change_wheel":
            name = f"change_wheel({step.wheel},m{step.member})"
        else:
            name = step.action
        rule = rules.get(name)
        if rule is None:
            errors.append(f"step {i} {name}: no such action (or member not ready)")
            break

        # Is everything this action needs actually true right now?
        unmet = []
        for feature in rule.preconds:
            if feats[feature] != rule.preconds[feature]:
                unmet.append(f"{feature}={rule.preconds[feature]}")
        # Two conditions STRIPS cannot write as feature=value, checked in code:
        if step.action == "lower_car_and_release":
            if None in [feats[w] for w in WHEELS]:
                unmet.append("all four wheels done")
            if t < params.lane_free_at:
                unmet.append("lane clear")
        # Something was missing -> record which rule broke and stop checking.
        if unmet:
            errors.append(f"step {i} {name}: precondition failed ({', '.join(unmet)})")
            break

        # All good -> apply what the action changes, and move the clock forward.
        for feature in rule.effects:
            feats[feature] = rule.effects[feature]
        t = round(t + rule.cost, 3)

    # Every step was legal, but did we actually finish? (goal test)
    if not errors and not feats["released"]:
        errors.append("goal not reached: the car was never released")

    return {"ok": len(errors) == 0, "errors": errors, "final": feats,
            "total_time": round(t, 3), "stationary": round(t - APPROACH_TIME, 3)}




