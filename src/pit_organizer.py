''' Pit Organizer (top layer)

    The "boss" of the agent. It doesn't change any wheels itself - it asks the other
    parts for information, makes the decisions, and hands the plan down to the Safety
    Monitor to carry out. Same idea as the top layer in Lab 2: it treats the layer
    below it as its environment, sends it a command, and reads back what happened.
'''

# Decision 1 : Did early checks pass? -> continue or reject
# Decision 2 : Did search find a path? Can it meet the time limit? -> continue or reject
# Decision 3 : is the plan valid/legal? -> never run an invalid plan
# Decision 4 : Which plan should we use?  -> pick the plan, warn if needed
# Decision 5 : something went wrong during the stop, what is next? -> replan from the current state


from pit_state import WHEELS, APPROACH_TIME, PitState
from pit_search import run_search
from pit_planner import path_to_plan, simulate, plan_to_text, retime
from constraints import early_checks, validate_plan, soft_score
from uncertainty import wheel_costs, member_probs, expected_plan_delay, choose, DELAY
from middle_agents import TireSupplyAgent, CarApproachAgent, HazardAgent, CrewTaskAgent
from pit_executor import SafetyMonitor

# Most times we'll replan in one stop before giving up (stops an endless loop).
MAX_REPLANS = 4

# ----- copied from AIPython: display.py (Poole & Mackworth, aipython.org) -----
# Prints a message only when its level is at or below max_display_level.
# AIPython's version can take many arguments; we only ever pass one message.
class Displayable(object):
    max_display_level = 1

    # @author AIPython (display.py)
    # @task Prints the message if the level is allowed
    # @lab Got from AIPython display.py - the Displayable class every AIPython searcher and agent uses
    # @param level - how detailed the message is, message - the text to print
    # @output None
    def display(self, level, message):
        if level <= self.max_display_level:
            print(message)
# ----- end of copied AIPython code -----

'''decision log - one row per call/decision'''
class Trace(Displayable):
    # this will turn off the extra status messages when running
    # (the reporter prints the whole trace nicely at the end instead)
    max_display_level = 0

    # @author John Wagner
    # @task Creates an empty decision log
    # @lab Not from a lab - our own decision log, built on AIPython's Displayable
    # @param none
    # @output None
    def __init__(self):
        self.rows = []

    # @author John Wagner
    # @task Adds one decision with its reason, prints it if display level allows
    # @lab Learned from Lab 5.1 explain() - keep the reason for every conclusion so the agent can explain itself
    # @param module - who decided, decision - "D1: continue", reason - why
    # @output None
    def add(self, module, decision, reason):
        # Each row is numbered so the trace reads in order: [1], [2], [3]...
        self.rows.append({"n": len(self.rows) + 1, "module": module, "decision": decision, "reason": reason})
        self.display(1, f"[{len(self.rows)}] {module}: {decision} -- {reason}")

# @author John Wagner
# @task Lists the members who change a wheel in a plan
# @lab Not from a lab - a helper for the trace text
# @param plan - list of steps
# @output text like "0,1,2,3"
def crew_of(plan):
    members = []
    for step in plan:
        if step.action == "change_wheel":
            members.append(str(step.member))
    # Glue the ids together with commas, e.g. ["0", "1"] -> "0,1".
    return ",".join(members)

# @author John Wagner
# @task Picks a short fix to show with a rejection
# @lab Learned from Lab 4.2 run_scenario() - when no schedule works, tell the user what to do next
# @param reason - the rejection reason
# @output text
def suggest_fix(reason):
    # Look for a key word in the reason and give the matching advice.
    if "crew" in reason:
        return "Wait for a fourth crew member to be ready."
    if "intermediate" in reason or "wet" in reason:
        return "Fit intermediates (and make sure a full set is in stock)."
    if "stock" in reason:
        return "Choose tires with a full set in stock."
    if "speed" in reason:
        return "Driver must slow to the pit-lane limit before the speed line."
    return "Check the inputs and try again."

# @author John Wagner
# @task Builds the result returned when a request is rejected.
# @lab Not from a lab - one place to build every rejection so they all look the same
# @param trace - the Trace, reason - why, min_stationary - best possible time (s) or None, fix - suggested fix or None, status - "rejected" or "error"
# @output {status, reason, min_stationary, fix, trace}
def reject(trace, reason, min_stationary=None, fix=None, status="rejected"):
    if fix is None:
        fix = suggest_fix(reason)
    return {"status": status, "reason": reason, "min_stationary": min_stationary, "fix": fix, "trace": trace.rows}

# @author John Wagner
# @task Writes the backup plan for a stuck nut, naming the spare crew.
# @lab Not from a lab - from our design's backup plan
# @param plan - list of Steps, ranked - crew ranked by cost
# @output text
def backup_text(plan, ranked):
    # Who is working this stop...
    used = []
    for step in plan:
        if step.action == "change_wheel":
            used.append(step.member)
    # ...and who is left over as a spare (fastest first, because ranked is sorted).
    spares = []
    for m in ranked:
        if m not in used:
            spares.append(m)
    return (f"If a wheel nut sticks (+{DELAY['stuck']}s), the monitor alerts the Pit Organizer, which replans the remaining wheels from that moment using the "
            f"fastest unused members (spares: {spares}).")

''' top layer - delegates to every other module and decides'''
class PitOrganizer(Displayable):

    # @author John Wagner
    # @task Creates the Pit Organizer (top layer)
    # @lab Learned from Lab 2 - the top layer keeps its own settings and memory (like AdaptiveTopLayer)
    # @param memory - Memory, algorithim - "astar" or "ucs", mode - "E" (expected cost) or "B" (best case), seed - random seed
    # @output None
    def __init__(self, memory, algorithim="astar", mode="E", seed=42):
        self.memory = memory
        self.algorithim = algorithim
        self.mode = mode
        self.seed = seed

    # @author John Wagner
    # @task Runs the 10-step Coordinator Policy : validate input, early checks (D1),
    #       middle agents, search (D2), validate plans (D3), choose under uncertainty (D4),
    #       execute through the monitor, replan on events (D5), then update memory. Every decision goes in the trace.
    # @lab Learned from Lab 2 (top layer sends commands down and retries on failure), Lab 4.3 (replan after a new percept) and Lab 4.2 (check first, reject if impossible, then carry out)
    # @param request - the pit request, params - PitParams, events - scripted wheel outcomes or None
    # @output result dictionary : status, plan, times, warning, soft score, backup, execution log, and trace
    def run(self, request, params, events=None):
        # every decision below gets written into this trace, so we can explain exactly why the agent did what it did
        tr = Trace()
        tr.add("Pit Organizer", "start", f"request={request}, algorithm={self.algorithim}, cost mode={self.mode}")

        # Step 1 - Validating the input
        # Can't plan a tire change if we don't know which tires they want.
        if "tire_compound" not in request:
            tr.add("Pit Organizer", "REJECT", "required field 'tire_compound' is missing")
            return reject(tr, "Missing required field: tire_compound")

        # Steps 2 and 3 : Decision 1 - Early Constraint Checks
        # before doing any real work, make sure the stop is allowed
        broken = early_checks(request, params)
        if len(broken) > 0:
            tr.add("Constraint Checker", "D1: REJECT", "; ".join(broken))
            return reject(tr, "; ".join(broken))
        tr.add("Constraint Checker", "D1: continue",
               "speed limit, tire stock, wet-track rule and crew count all pass")

        # Step 4 : delegate to the middle layer
        # each middle agent is an AIPython environment - we send a command to do()
        # and get a percept back. We ask each middle layer agent to check its own
        # area and report back, always in the same order.
        command = {"request": request, "params": params, "memory": self.memory,
                   "mode": self.mode}
        tires = TireSupplyAgent().do(command)
        tr.add(TireSupplyAgent.name, "report", str(tires))
        car = CarApproachAgent().do(command)
        tr.add(CarApproachAgent.name, "report", str(car))
        hazards = HazardAgent().do(command)
        tr.add(HazardAgent.name, "report", str(hazards))
        crew = CrewTaskAgent().do(command)
        tr.add(CrewTaskAgent.name, "report",
               f"crew ranked by wheel cost: {crew['wheel_cost']}")
        # The speed was already checked in D1, so if the car agent says "not ok"
        # here, it's the brakes.
        if not car["ok"]:
            tr.add("Pit Organizer", "D1: REJECT", "car cannot stop safely (brakes)")
            return reject(tr, "Car approach unsafe: brake temperature out of range")

        # Step 5 : search in both cost modes
        # search twice : once with best-case wheel times (B) and once with expected
        # times that include the chance of a slow or stuck wheel (E).
        found = {}
        for mode in ["B", "E"]:
            res = run_search(params, self.algorithim, None, wheel_costs(params, self.memory, mode))
            found[mode] = res
            if res["found"]:
                result_word = "path found"
            else:
                result_word = "NO PATH"
            tr.add("Search", f"D2: {result_word}",
                   f"{self.algorithim.upper()} in mode {mode}: cost {res['cost']}s, "
                   f"{res['expanded']} states expanded, {res['runtime_ms']} ms")
        # If even the best case can't find a path, nothing will.
        if not found["B"]["found"]:
            return reject(tr, "No plan exists for this stop (search found no path)")

        # Step 6 - can the time limit be met at all
        # Smallest stationary time any plan can reach (best case, no delays).
        # The best-case plan is the fastest stop possible. If even that is too slow
        # for the requested limit, there's no point going on -- say so right away.
        min_stationary = round(found["B"]["cost"] - APPROACH_TIME, 3)
        if params.max_time is not None and min_stationary > params.max_time:
            tr.add("Pit Organizer", "D2: REJECT",
                   f"best possible stationary time {min_stationary}s is above the "
                   f"requested {params.max_time}s")
            return reject(tr, f"The {params.max_time}s limit cannot be met",
                          min_stationary, f"Raise the limit to at least {min_stationary}s")

        # Step 7 - validate both candidate plans
        # double check both plans with the rule checker and the step by step simulator
        # a plan that fails either one is never used.
        candidates = {}
        for mode in ["B", "E"]:
            # retime shows the real/best-case schedule, not expected-cost padding
            plan = retime(path_to_plan(found[mode]["path"]), params)
            check = validate_plan(plan, params)
            sim = simulate(plan, params)
            if check["valid"] and sim["ok"]:
                tr.add("Constraint Checker", "D3: valid", f"mode {mode} plan: all hard constraints hold, simulator reached the goal")
                # Keep each good plan with its best-case time and its expected time.
                best = sim["stationary"]
                expected = round(best + expected_plan_delay(plan, self.memory), 3)
                candidates[mode] = {"plan": plan, "best": best, "expected": expected}
            else:
                tr.add("Constraint Checker", "D3: INVALID", f"mode {mode} plan: {check['broken'] + sim['errors']}")
        # Should never happen, because the search only builds legal plans.
        if len(candidates) == 0:
            return reject(tr, "Internal error: every candidate plan was invalid", None, None, "error")


        # Step 8 - uncertainty-aware choice
        # Mode E listed first, so on a tie both rules name the expected-cost plan.
        options = []
        for mode in ["E", "B"]:
            if mode in candidates:
                c = candidates[mode]
                options.append({"name": f"mode {mode} plan (crew {crew_of(c['plan'])})", "best": c["best"], "expected": c["expected"], "mode": mode})
        # Pick the plan with the lowest expected time - on average it finishes
        # fastest, even if it isn't the quickest when everything goes perfectly
        decision = choose(options)
        if self.mode == "B" and "B" in candidates:
            # user asked for the best-case rule
            chosen_mode = "B"
        else:
            # risk-neutral - lowest expected
            chosen_mode = decision["expected_pick_mode"]

        # a plan that cannot meet the time limit even with no delays is not acceptable
        # when another plan can: switch to the best-case plan it always fits (Step 6).
        if (params.max_time is not None and candidates[chosen_mode]["best"] > params.max_time
                and "B" in candidates and candidates["B"]["best"] <= params.max_time):
            tr.add("Uncertainty Handler", "D4: switch", f"mode {chosen_mode} plan cannot meet the {params.max_time}s limit even with no delays; using the mode B plan, which can")
            chosen_mode = "B"
        chosen = candidates[chosen_mode]
        plan = chosen["plan"]
        # Write out both options so the trace shows what was compared.
        option_text = []
        for o in options:
            option_text.append(f"{o['name']}: best {o['best']}s, expected {o['expected']}s")

        tr.add("Uncertainty Handler", "D4: choose plan", "; ".join(option_text) + f" -> best-case rule picks '{decision['best_case_pick']}', expected-cost "
               f"rule picks '{decision['expected_pick']}'. Using mode {chosen_mode}.")
        # Warn (but still go ahead) if the plan is likely to go over the limit.
        warnings = []
        if params.max_time is not None and chosen["expected"] > params.max_time:
            warnings.append(f"Expected stationary time {chosen['expected']}s is above the "
                            f"{params.max_time}s limit (best case {chosen['best']}s).")
            tr.add("Uncertainty Handler", "D4: WARN", warnings[-1])
        # Score the chosen plan on the soft constraints S1-S3.
        probs = {}
        for m in params.speed_factors:
            probs[m] = member_probs(self.memory.counts(m))
        score = soft_score(plan, chosen["expected"], probs, self.memory.recent_uses())
        tr.add("Constraint Checker", "soft score", str(score))
        backup = backup_text(plan, crew["ranked_by_cost"])


        # Step 9 - execute through the safety monitor
        # Hand the plan to the monitor to actually do the stop.
        monitor = SafetyMonitor(params, self.memory, self.seed, events)
        running = plan # the plan the monitor is currently executing
        executed = [] # steps already carried out (across replans)
        current = plan # executed + still-to-do = the full stop
        percept = monitor.do({"plan": running, "elapsed": 0.0, "wheels_done": {}})
        exec_log = percept["log"]
        replans = 0

        # If the monitor comes back with a problem (like a stuck nut), make a new
        # plan from where the car is right now and carry on. Loop until it's done.
        while percept["status"] == "event" and replans < MAX_REPLANS:
            replans += 1
            tr.add("Safety Monitor", "EVENT ALERT", f"{percept['reason']} at t={percept['elapsed']}s")
            # Keep the steps that already happened - they can't be undone.
            executed = executed + running[:percept["steps_done"]]
            # The state of the car right now: up on the jacks, some wheels done.
            wheels = []
            for w in WHEELS:
                wheels.append(percept["wheels_done"].get(w))
            now = PitState(True, True, tuple(wheels), True, False, percept["elapsed"] >= params.lane_free_at, percept["elapsed"])

            # Memory just learned something, so update the wheel times, then
            # search again starting from the car's current situation.
            res = run_search(params, self.algorithim, now, wheel_costs(params, self.memory, self.mode))
            if not res["found"]:
                tr.add("Planner", "D5: REPLAN FAILED", "no path from the current state")
                break
            tail = retime(path_to_plan(res["path"]), params, now)
            sim = simulate(tail, params, now)
            # The whole stop = what already happened + the new plan for the rest.
            current = executed + tail
            running = tail
            check = validate_plan(current, params)

            # Build the text for the trace: which wheels are left and who does them.
            new_work = []
            for step in tail:
                if step.action == "change_wheel":
                    new_work.append(f"{step.wheel} by member {step.member}")
            limit_text = ""
            if params.max_time is not None:
                if sim["stationary"] <= params.max_time:
                    limit_text = " -- limit met"
                else:
                    limit_text = f" -- the {params.max_time}s limit can no longer be met"
                    warnings.append(f"After the event the stop takes {sim['stationary']}s stationary, over the {params.max_time}s limit.")
            tr.add("Planner", "D5: replan", f"from t={now.elapsed}s with wheels {now.wheels_done}: "
                   f"{', '.join(new_work)}; projected total {sim['total_time']}s, "
                   f"stationary {sim['stationary']}s{limit_text}")
            # Never run a new plan without checking it first, same as D3.
            if check["valid"] and sim["ok"]:
                tr.add("Constraint Checker", "D5: valid", "re-validated the new plan from the current state")
            else:
                tr.add("Constraint Checker", "D5: INVALID", "re-validated the new plan from the current state")
                return reject(tr, "Internal error: replanned plan invalid", None, None, "error")
            # Hand the new plan to the monitor and keep going.
            percept = monitor.do({"plan": tail, "elapsed": now.elapsed, "wheels_done": percept["wheels_done"]})
            exec_log = exec_log + percept["log"]

        # Step 10 - finish and update memory
        # The stop is finished: remember who worked it.
        used = []
        for step in current:
            if step.action == "change_wheel":
                used.append(step.member)
        self.memory.end_stop(used)
        final_total = percept["elapsed"]
        final_stationary = round(final_total - APPROACH_TIME, 3)
        tr.add("Pit Organizer", "DONE",
               f"car released at {final_total}s (stationary {final_stationary}s), "
               f"{replans} replan(s)")
        # Everything the reporter and the UI need to explain the stop.
        return {"status": "completed", "plan": plan, "final_plan": current,
                "plan_text": plan_to_text(plan), "chosen_mode": chosen_mode,
                "min_stationary": min_stationary, "best_stationary": chosen["best"],
                "expected_stationary": chosen["expected"], "final_total": final_total,
                "final_stationary": final_stationary, "replans": replans,
                "warnings": warnings, "soft_score": score,
                "backup": backup, "exec_log": exec_log, "trace": tr.rows}


# @author John Wagner
# @task Runs UCS and A* on the same stop and checks each plan is valid.
# @lab Got from Labs 3A-3C comparison_table() / experiments - run each searcher on the same problem and record the results side by side
# @param params - PitParams, memory - Memory, mode - "B" or "E"
# @output list of {algo, found, cost, expanded, runtime_ms, valid}
def compare_algorithms(params, memory, mode="B"):
    rows = []
    # Same stop, same wheel times - the only thing that changes is the algorithm.
    for algorithim in ["ucs", "astar"]:
        res = run_search(params, algorithim, None, wheel_costs(params, memory, mode))
        valid = False
        if res["found"]:
            plan = retime(path_to_plan(res["path"]), params)
            # Valid means it passes the rule checker AND the step-by-step simulator.
            valid = validate_plan(plan, params)["valid"] and simulate(plan, params)["ok"]
        rows.append({"algo": algorithim, "found": res["found"], "cost": res["cost"], "expanded": res["expanded"], "runtime_ms": res["runtime_ms"], "valid": valid})
    return rows








