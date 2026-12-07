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

HARD = [
      Constraint(("speed", "limit"), at_or_below, "H1 pit-lane speed at or below the limit"),
      Constraint(("i_stop","i_raise"), before, "H2 car stopped in the box before raise_car"),
      

  
