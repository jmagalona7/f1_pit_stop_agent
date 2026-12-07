''' Pit Organizer (top layer)'''

# Decision 1 : Did early checks pass? -> continue or reject
# Decision 2 : Did search find a path? Can it meet the time limit? -> continue or reject
# Decision 3 : is the plan valid/legal? -> never run an invalid plan
# Decision 4 : Which plan should we use?  -> pick the plan, warn if needed 
# Decision 5 : something went wrong during the stop, what is next? -> replan from the current state

from display import Displayable

from pit_state import WHEELS, APPROACH_TIME, PitState
from pit_search import run_search
from pit_planner import path_to_plan, simulate, plan_to_text, retime
from constraints import early_checks, validate_plan, soft_score
from uncertainty import wheel_costs, member_probs, expected_plan_delay, choose, DELAY
from car_approach import CarApproachAgent
from hazard import HazardAgent
from crew_task import CrewTaskAgent
from tire_supply import TireSupplyAgent
from monitor import SafetyMonitor

MAX_REPLANS = 4

#decision log - one row per call/decision
class Trace(Displayable):
  max_display_level = 0
  
  def __init__(self):
    self.rows = []
  
  def add(self, module, decision, reason):
    self.rows.append({"n": len(self.rows) + 1, "module": module, "decision": decision, "reason": reason})
    self.display(1, f"[{len(self.rows)}] {module}: {decision} -- {reason}")

# members who change a wheel in this plan 
def crew_of(plan):
  members = []
  for step in plan:
    if step.action == "change_wheel":
      members.append(str(step.member))
  return ",".join(members)

#short fix to show with a rejection
def suggest_fix(reason):
  if "crew" in reason:
    return "Wait for a fourth crew member to be ready."
  if "intermediate" in reason or "wet" in reason:
    return "Fit intermediates (and make sure a full set is in stock)."
  if "stock" in reason:
    return "Choose a compound with a full set in stock."
  if "speed" in reason:
    return "Driver must slow to the pit-lane limit before the speed line."
return "Check the inputs and try again."

# the result returned when the request cannot be carried out 
def reject(trace, reason, min_stationary=None, fix=None, status="rejected"):
  if fix is None:
    fix = suggest_fix(reason)
return {"status": status, "reason": reason, "min_stationary": min_stationary, "fix": fix, "trace": trace.rows}

# the backup plan for the costliest outcome - a stuck nut 
def backup_text(plan, ranked):
  used = []
  for step in plan:
    if step.action == "change_wheel":
      used.append(step.member)
  spares = []
  for m in ranked:
    if m not in used:
      spares.append(m)
  return (f"If a wheel nut sticks (+{DELAY['stuck']}s), the monitor alerts the Pit Organizer, which replans the remaining wheels from that moment using the "
          f"fastest unused members (spares: {spares}).")

# Top Layer 
class PitOrganizer(Displayable):
  #algorithim is astar or ucs and mode is expected cost or best case
  def __init__(self, memory, algorithim ="astar", mode="E", seed=42):
    self.memory = memory
    self.algorithim = algorithim
    self.mode = mode
    self.seed = seed
  def run(self, request, params, events=None):
    tr = Trace()
    tr.add("Pit Organizer", "start", f"request={request}, algorithm={self.algorithim}, cost mode={self.mode}")
    
        # Step 1 - Validating the input 
        if "tire_compound" not in request:
            tr.add("Pit Organizer", "REJECT", "required field 'tire_compound' is missing")
            return reject(tr, "Missing required field: tire_compound")

        # Steps 2 and 3 : Decision 1 - Early Constraint Checks 
        broken = early_checks(request, params)
        if len(broken) > 0:
            tr.add("Constraint Checker", "D1: REJECT", "; ".join(broken))
            return reject(tr, "; ".join(broken))
        tr.add("Constraint Checker", "D1: continue",
               "speed limit, tire stock, wet-track rule and crew count all pass")

        # Step 4 : delegate to the middle layer 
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
               f"crew ranked by wheel cost: {crew['wheel_cost_s']}")
        if not car["ok"]:
            tr.add("Pit Organizer", "D1: REJECT", "car cannot stop safely (brakes)")
            return reject(tr, "Car approach unsafe: brake temperature out of range")

        # Step 5 : search in both cost modes 
        found = {}
        for mode in ["B", "E"]:
            res = run_search(params, self.algorithim, None, wheel_costs(params, self.memory, mode))
            found[mode] = res
            if res["found"]:
                result_word = "path found"
            else:
                result_word = "NO PATH"
            tr.add("Search", f"D2: {result_word}",
                   f"{self.algo.upper()} in mode {mode}: cost {res['cost']}s, "
                   f"{res['expanded']} states expanded, {res['runtime_ms']} ms")
        if not found["B"]["found"]:
            return reject(tr, "No plan exists for this stop (search found no path)")

        # Step 6 - can the time limit be met at all 
        # Smallest stationary time any plan can reach (best case, no delays).
        min_stationary = round(found["B"]["cost"] - APPROACH_TIME, 3)
        if params.max_time is not None and min_stationary > params.max_time:
            tr.add("Pit Organizer", "D2: REJECT",
                   f"best possible stationary time {min_stationary}s is above the "
                   f"requested {params.max_time}s")
            return reject(tr, f"The {params.max_time}s limit cannot be met",
                          min_stationary, f"Raise the limit to at least {min_stationary}s")

        # Step 7 : validate both candiate plans 
        candidates = {}
        for mode in ["B", "E"]:
            # retime: show the real (best-case) schedule, not expected-cost padding
            plan = retime(path_to_plan(found[mode]["path"]), params)
            check = validate_plan(plan, params)
            sim = simulate(plan, params)
            if check["valid"] and sim["ok"]:
                tr.add("Constraint Checker", "D3: valid",
                       f"mode {mode} plan: all hard constraints hold, simulator reached the goal")
                best = sim["stationary"]
                expected = round(best + expected_plan_delay(plan, self.memory), 3)
                candidates[mode] = {"plan": plan, "best": best, "expected": expected}
            else:
                tr.add("Constraint Checker", "D3: INVALID",
                       f"mode {mode} plan: {check['broken'] + sim['errors']}")
        if len(candidates) == 0:
            return reject(tr, "Internal error: every candidate plan was invalid",
                          None, None, "error")

        # Step 8 - uncertainity choices 
        # Mode E listed first, so on a tie both rules name the expected-cost plan.
        options = []
        for mode in ["E", "B"]:
            if mode in candidates:
                c = candidates[mode]
                options.append({"name": f"mode {mode} plan (crew {crew_of(c['plan'])})",
                                "best": c["best"], "expected": c["expected"], "mode": mode})
        decision = choose(options)
        if self.mode == "B" and "B" in candidates:
            chosen_mode = "B"                         # user asked for the best-case rule
        else:
            chosen_mode = decision["expected_pick_mode"]   # risk-neutral: lowest EXPECTED
        chosen = candidates[chosen_mode]
        plan = chosen["plan"]
        option_text = []
        for o in options:
            option_text.append(f"{o['name']}: best {o['best']}s, expected {o['expected']}s")
        tr.add("Uncertainty Handler", "D4: choose plan",
               "; ".join(option_text) +
               f" -> best-case rule picks '{decision['best_case_pick']}', expected-cost "
               f"rule picks '{decision['expected_pick']}'. Using mode {chosen_mode}.")
        warnings = []
        if params.max_time is not None and chosen["expected"] > params.max_time:
            warnings.append(f"Expected stationary time {chosen['expected']}s is above the "
                            f"{params.max_time}s limit (best case {chosen['best']}s fits).")
            tr.add("Uncertainty Handler", "D4: WARN", warnings[-1])

        probs = {}
        for m in params.speed_factors:
            probs[m] = member_probs(self.memory.counts(m))
        score = soft_score(plan, chosen["expected"], probs, self.memory.recent_uses())
        tr.add("Constraint Checker", "soft score", str(score))
        backup = backup_text(plan, crew["ranked_by_cost"])

        # Step 9 : execute through the safety monitor 
        monitor = SafetyMonitor(params, self.memory, self.seed, events)
        running = plan                # the plan the monitor is currently executing
        executed = []                 # steps already carried out (across replans)
        current = plan                # executed + still-to-do = the full stop
        percept = monitor.do({"plan": running, "elapsed": 0.0, "wheels_done": {}})
        exec_log = percept["log"]
        replans = 0
        while percept["status"] == "event" and replans < MAX_REPLANS:
            replans += 1
            tr.add("Safety Monitor", "EVENT ALERT",
                   f"{percept['reason']} at t={percept['elapsed']}s")
            executed = executed + running[:percept["steps_done"]]

            # The state of the car right now: up on the jacks, some wheels done.
            wheels = []
            for w in WHEELS:
                wheels.append(percept["wheels_done"].get(w))
            now = PitState(True, True, tuple(wheels), True, False,
                           percept["elapsed"] >= params.lane_free_at, percept["elapsed"])

            # Memory just changed, so recompute costs, then search again from now.
            res = run_search(params, self.algo, now, wheel_costs(params, self.memory, self.mode))
            if not res["found"]:
                tr.add("Planner", "D5: REPLAN FAILED", "no path from the current state")
                break
            tail = retime(path_to_plan(res["path"]), params, now)
            sim = simulate(tail, params, now)
            current = executed + tail
            running = tail
            check = validate_plan(current, params)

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
                    warnings.append(f"After the event the stop takes {sim['stationary']}s "
                                    f"stationary, over the {params.max_time}s limit.")
            tr.add("Planner", "D5: replan",
                   f"from t={now.elapsed}s with wheels {now.wheels_done}: "
                   f"{', '.join(new_work)}; projected total {sim['total_time']}s, "
                   f"stationary {sim['stationary']}s{limit_text}")
            if check["valid"] and sim["ok"]:
                tr.add("Constraint Checker", "D5: valid",
                       "re-validated the new plan from the current state")
            else:
                tr.add("Constraint Checker", "D5: INVALID",
                       "re-validated the new plan from the current state")
                return reject(tr, "Internal error: replanned plan invalid", None, None, "error")

            percept = monitor.do({"plan": tail, "elapsed": now.elapsed,
                                  "wheels_done": percept["wheels_done"]})
            exec_log = exec_log + percept["log"]

        # Step 10 - Finishing and updating the memory 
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

        return {"status": "completed", "plan": plan, "final_plan": current, "plan_text": plan_to_text(plan),
                "chosen_mode": chosen_mode, "min_stationary": min_stationary, "best_stationary": chosen["best"],
                "expected_stationary": chosen["expected"], "final_total": final_total, "final_stationary": final_stationary,
                "replans": replans, "warnings": warnings, "soft_score": score, "backup": backup, "exec_log": exec_log,
                "trace": tr.rows}

#running UCS and A* on the same stop 
def compare_algorithms(params, memory, mode="B"):
    """Run UCS and A* on the same stop (used by the UI, main.py and the experiments)."""
    rows = []
    for algo in ["ucs", "astar"]:
        res = run_search(params, algo, None, wheel_costs(params, memory, mode))
        valid = False
        if res["found"]:
            plan = retime(path_to_plan(res["path"]), params)
            valid = validate_plan(plan, params)["valid"] and simulate(plan, params)["ok"]
        rows.append({"algo": algo, "found": res["found"], "cost": res["cost"],
                     "expanded": res["expanded"], "runtime_ms": res["runtime_ms"],
                     "valid": valid})
    return rows




