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

'''decision log - one row per call/decision'''
class Trace(Displayable):
  # this will turn off the extram status messages when running
  max_display_level = 0

  #@author John Wagner 
  #@task Creates an empty decision log
  #@param none
  #@output None
  def __init__(self):
    self.rows = []

  #@author John Wagner
  #@task Adds one decision with it reason, prints it if display levels allows 
  #@param module - who decided, decision - "D1: continue", reason-why
  #@output None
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
    return "Choose tires with a full set in stock."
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





