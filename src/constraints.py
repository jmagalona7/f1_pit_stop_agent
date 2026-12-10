''' Constraint Checker 
      - Hard Rules H1 to H7 : plan is invalid if it does not pass these rules
      - Soft Rules S1 to S3 : these are scored, lower score = better (treating them as penalties)
'''


from pit_state import WHEELS

# @author Mackenzie Mann
# @task Finds where an action first appears in a plan
# @param plan - list of Steps, action - action name
# @output position in the plane or None
def first_index(plan,action):
  for i in range(len(plan)):
        if plan[i].action == action:
              return i
  return None


# @author Mackenzie Mann
# @task Reusable hard-constrain validator that checks the plan against every hard
#       rule from the design H1 to H7 
# @param plan - list of steps, params - PitParams
# @output {valid : true/false, broke : list of broken rules}
def validate_factor(plan, params):
      
      broken = []

      # where each key action happens in the plan 
      i_stop = first_index(plan, "approach_and_stop")
      i_clear = first_index(plan, "clear_debris")
      i_raise = first_index(plan, "raise_car")
      i_release = first_index(plan, "lower_car_and_release")

      #which member changed each wheel, and every member who changed one 
      wheels = {}
      members = []
      for step in plan:
            if step.action == "change_wheel":
                  wheels[step.wheel] = step.member
                  member.append(step.member)


      # Hard Constraint 1 - pit-lane speed at or below the limit 
      if params.speed > params.speed_limit:
            broken.append("H1 pit-lane speed at or below the limit")

      # Hard Constraint 2 - car is stopped in the box before raise_car 
      if i_stop is None or i_raise is None or i_stop > i_raise:
            broken.append("H2 car stopped in the box before raise_car")

      # Hard Constraint 3 - all four wheels done before release
      if i_release is None:
            broken.append("H3 all four wheels done before release")
      else:
            for w in WHEELS:
                  if w not in wheels:
                        broken.append("H3 all four wheels done before release")
                        break
      
      # Hard Constraint 4 - no release before the lane is clear
      if i_release is None or plan[i_release].start < params.lane_free_at:
            broken.append("H4 no release before the lane is clear")

      # Hard Constraint 5 - each crew member changes only one wheel
      if len(set(members)) != len(members):
            broken.append("H5 each crew member changes only one wheel")

      # Hard Constraint 6 - wet track needs intermediates in stock 
      if params.rain and params.tires.get("intermediate", 0) < 1:
            broken.append("H6 wet track needs intermediate in stock")

      # Hard Constraint 7 - debris cleared before raise_car 
      if params.debris_present:
            if i_clear is None or i_raise or i_clear > i_raise:
                  broken.append("H7 debris cleared before raise_car")

      return {"valid" : len(broken) == 0, "broken" : broken}


# @author Mackenzie Mann
# @task Checks run before any search (speed, tires, crew count),
#       checking percepts before scheduling 
# @param request - the pit request, params - PitParams 
# @output list of the broken rules (empty = continue)
def early_checks(request, params):
      
      broken = []
      compound = request["tire_compound"]

      if params.speed > params.speed_limit:
            broken.append("H1 pit-lane speed at or below the limit")
            
      if params.rain and params.tires.get("intermediate",0) < 1:
            broken.append("H6 wet track needs intermediates in stock")
            
      if params.rain and compound != "intermediate":
            broken.append("H6 wet track: the request must be for intermediates")
            
      if params.tires.get(compound, 0) < 1:
            broken.append(f"H6 no full set of {compound} tires in stock")
            
      if len(params.ready) < 4:
            broken.append(f"H5 needs 4 ready crew members, only {len(params.ready)} ready")
      
      return broken

#Soft Constraints - Scoring 

FAIRNESS_WEIGHT = 0.005 # seconds of penalty per the recent use 

# @author Mackenzie Mann
# @task Scores a valid plan on time (s1), reliability (s2), fairness (s3)
# @param plan - list of steps, expected_stationary - expected stationary time (seconds)
#        probs_by_member - {member: outcome probabilities}, recent_uses - {member : stops worked recently}
# @output {s1, s2, s3, total}
def soft_score(plan, expected_stationary, probs_by_member, recent_uses):
      # s1 = expected stationary time - seconds 
      # s2 = sum of p_slow and p_stuck for the chosen members
      # s3 = 0.005 second X how often each chosen member worked in the last 20 stops 
      s1 = expected_stationary
      s2 = 0.0
      s3 = 0.0
      for step in plan:
            if step.action == "change_wheel":
                  m = step.member
                  s2 += probs_by_member[m]["slow"] + probs_by_member[m]["stuck"]
                  s3 += FAIRNESS_WEIGHT * recent_uses.get(m, 0)
     
      return {"S1": round(s1, 3), "S2": round(s2, 3), "S3": round(s3, 3), "total": round(s1 + s3, 3)}

