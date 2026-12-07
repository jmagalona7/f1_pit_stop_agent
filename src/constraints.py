''' Constraint Checker 

      - Hard Rules H1 to H7 and Soft Rules S1 to S3 

'''

from cspProblem import Constraint 
from pit_state import WHEELS

# turning the plan into facts that the constraints can look at 

# position of the first step with this action in the plan or None if it never happens 
def first_index(plan,action):
  for i in range(len(plan)):
    if plan[i].action == action:
      return i
  return None

def plan_factor(plan, params):
      wheels = {} # wheel -> member who changed it 
      members = [] # every member who changed a wheel 
      for step in plan:
            if step.action == "change_wheel":
                  wheels[step.wheel] = step.member
                  members.append(step.member)

      i_release = first_index(plan, "lower_car_and_release")
      wheels_at_release = None #which member did each wheel at release
      t_release = None  #time the release starts 
      if i_release is not None:
            wheels_at_release = []
            for w in WHEELS:
                  wheels_at_release.append(wheels.get(w))
            t_release = plan[i_release].start
      return { "speed" : params.speed, "limit" : params.speed_limit, "rain" : params.rain, "inter_sets": params.tires.get("intermediate",0),
              "i_stop" : first_index(plan, "approach_and_stop"), "i_raise" : first_index(plan, "raise_car"), "i_clear": first_index(plan, "clear_debris"),
              "debris" : params.debris_present, "wheels_at_release" : wheels_at_release, "t_release" : t_release, "lane_free_at" : params.lane_free_at, 
              "members" : members}

# Hard Constraints 

def at_or_below(speed, limit):
      return speed <= limit 

# this is true when both steps exist and step a comes before step b 
def before(a,b):
      return a is not None and b is not None and a < b

def all_wheel_done(wheels):
      return wheels is not None and None not in wheels

def released_after_lane_clear(t_release, lane_free_at):
      return t_release is not None and t_release >= lane_free_at

def all_different(members):
      return len(members) == len(set(members))

def wet_tires_in_stock(rain,inter_sets):
      return (not rain) or inter_sets >= 1
      
def debris_cleared_first(debris, i_clear, i_raise):
      return (not debris) or before(i_clear, i_raise)

HARD = [ Constraint(("speed", "limit"), at_or_below, "H1 pit-lane speed at or below the limit"),
         Constraint(("i_stop","i_raise"), before, "H2 car stopped in the box before raise_car"),
         Constraint(("wheels_at_release",), all_wheels_done, "H3 all four wheels done before release"),
         Constraint(("t_release", "lane_free_at"), released_after_lane_clear, "H4 no release before the lane is clear"),
         Constraint(("members",), all_different, "H5 each crew member changes only one wheel"),
         Constraint(("rain", "inter_sets"), wet_tires_in_stock,"H6 wet track needs intermediates in stock"),
         Constraint(("debris", "i_clear", "i_raise"), debris_cleared_first, "H7 debris cleared before raise_car") ]

#checks the whole plan against every hard constraint 
def validate_plan(plan, params):
      facts = plan_facts(plan, params)
      broken = []
      for c in HARD:
            if not c.holds(facts):
      broken.append(c.string)
      return {"valid": len(broken) == 0, "broken": broken}

# checks the pit organizer run before any search 
def early_checks(request, params):
      facts = {"speed": params.speed, "limit": params.speed_limit, "rain": params.rain,
               "inter_sets": params.tires.get("intermediate", 0)}
      broken = []
      for c in [HARD[0], HARD[5]]: if not c.holds(facts):
            broken.append(c.string)
      
      # H1 speed and H6 wet tires
      compound = request.get("tire_compound")
      if params.rain and compound != "intermediate":
            broken.append("H6 wet track: the request must be for intermediates")
      if params.tires.get(compound, 0) < 1:
            broken.append(f"H6 no full set of {compound} tires in stock")
      if len(params.ready) < 4:
            broken.append(f"H5 needs 4 ready crew members, only {len(params.ready)} ready")
      return broken

#Soft Constraints - Scoring 

FAIRNESS_WEIGHT = 0.005 # seconds of penalty per the recent use 

# s1 = expected stationary time - seconds 
# s2 = sum of p_slow and p_stuck for the chosen members
# s3 = 0.005 second X how often each chosen member worked in the last 20 stops 
def soft_score(plan, expected_stationary, probs_by_member, recent_uses):
      s1 = expected_stationary
      s2 = 0.0
      s3 = 0.0
      for step in plan:
            if step.action == "change_wheel":
                  m = step.member
                  s2 += probs_by_member[m]["slow"] + probs_by_member[m]["stuck"]
                  s3 += FAIRNESS_WEIGHT * recent_uses.get(m, 0)
      return {"S1": round(s1, 3), "S2": round(s2, 3), "S3": round(s3, 3), "total": round(s1 + s3, 3)}

