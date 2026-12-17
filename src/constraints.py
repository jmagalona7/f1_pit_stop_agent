''' Constraint Checker
      - Hard Rules H1 to H7 : plan is invalid if it does not pass these rules
      - Soft Rules S1 to S3 : these are scored, lower score = better (treating them as penalties)

    We use concepts from Labs 4.1 and 4.2 for help to complete this. 
    We go through the rules one at a time with if statements and every rule that fails gets written into a list.
    An empty list means the plan passed all of our constraints.
'''


from pit_state import WHEELS

# @author Mackenzie Mann
# @task Finds where an action first appears in a plan (helper function for seeing where in the plan it is)
# @param plan - list of Steps, action - action name
# @output position in the plan or None
def first_index(plan, action):
    # Look at each step in order - the first time we see the action, return where it was.
    for i in range(len(plan)):
        if plan[i].action == action:
            return i
    #returning none means an action never shows up in the plan
    return None


# @author Mackenzie Mann
# @task Reusable hard-constraint validator that checks the plan against every hard rule from the design plan (H1 to H7)
# @lab Learned from Lab 4.1 and Lab 4.2 consistent() - there is one if statement per rule
# @param plan - list of steps, params - PitParams
# @output {valid : true/false, broken : list of broken rules}
def validate_plan(plan, params):
    # this will be the list of broken hard constraints 
    broken = []

    # where each of the key action happens in the plan
    # we call the helper function above to find the index of it 
    i_stop = first_index(plan, "approach_and_stop")
    i_clear = first_index(plan, "clear_debris")
    i_raise = first_index(plan, "raise_car")
    i_release = first_index(plan, "lower_car_and_release")

    # which member changed each wheel, and every member who changed one
    wheels = {}
    members = []
    for step in plan:
        # if the action is change wheel we will update the dictionary with the wheel the member changed
        # we will also append that member to the list of members who did change a tire 
        if step.action == "change_wheel":
            wheels[step.wheel] = step.member
            members.append(step.member)


    # Hard Constraint 1 - pit-lane speed at or below the limit
    if params.speed > params.speed_limit:
        broken.append("H1 pit-lane speed at or below the limit")

    # Hard Constraint 2 - car is stopped in the box before raise_car
    # it is an ordering rule, like the "medicine before meals" in Lab 4.1 
    if i_stop is None or i_raise is None or i_stop > i_raise:
        broken.append("H2 car stopped in the box before raise_car")

    # Hard Constraint 3 - all four wheels are done before the release
    if i_release is None:
        broken.append("H3 all four wheels done before release")
    else:
        h3_ok = True
        # if any of FL, FR, RL, RR is missing from the wheel changes - it fails the rule 
        for w in WHEELS:
              if w not in wheels:
                    h3_ok = False 
        #every change must come before the release - a bigger index means it occurs later 
        for i in range(len(plan)):
              if plan[i].action == "change_wheel" and i > i_release:
                    h3_ok = False
                    
        if not h3_ok:
              broken.append("H3 all four wheels done before release")

    # Hard Constraint 4 - no release before the lane is clear
    if i_release is None or plan[i_release].start < params.lane_free_at:
        broken.append("H4 no release before the lane is clear")

    # Hard Constraint 5 - each crew member changes only one wheel
    # all-different, like in Lab 4.1 and 4.3: a set drops repeats, so if the set is shorter than the list, somebody was used twice
    if len(set(members)) != len(members):
        broken.append("H5 each crew member changes only one wheel")

    # Hard Constraint 6 - wet track needs intermediates in stock
    if params.rain and params.tires.get("intermediate", 0) < 1:
        broken.append("H6 wet track needs intermediate in stock")

    # Hard Constraint 7 - debris cleared before raise_car
    # this only matters if there was debris present 
    if params.debris_present:
        if i_clear is None or i_raise is None or i_clear > i_raise:
            broken.append("H7 debris cleared before raise_car")

    # this is valid only if nothing was added to the broken list.
    # we will return if it is valid or not and the list of what was broken if there is something broken
    return {"valid": len(broken) == 0, "broken": broken}


# @author Mackenzie Mann
# @task Checks run before any search (speed, tires, crew count), checking percepts before scheduling
# @lab Learned from Lab 4.2 run_scenario() and Lab 5.1 - check the facts first, and if the job is impossible then we will say so instead of scheduling
# @param request - the pit request, params - PitParams
# @output list of the broken rules - empty means continue 
def early_checks(request, params):

    broken = []
    compound = request["tire_compound"]

    # Car coming in too fast (H1)
    if params.speed > params.speed_limit:
        broken.append("H1 pit-lane speed at or below the limit")

    # Raining but we have no intermediate tires at all (H6)
    if params.rain and params.tires.get("intermediate", 0) < 1:
        broken.append("H6 wet track needs intermediates in stock")

    # Raining but they asked for something other than intermediates (H6)
    if params.rain and compound != "intermediate":
        broken.append("H6 wet track: the request must be for intermediates")

    # We don't have a full set of the tires that was asked for 
    if params.tires.get(compound, 0) < 1:
        broken.append(f"H6 no full set of {compound} tires in stock")

    # Four wheels need four different people (H5)
    if len(params.ready) < 4:
        broken.append(f"H5 needs 4 ready crew members, only {len(params.ready)} ready")

    # an empty list means nothing is wrong, so the organizer can go ahead and search.
    return broken

#### Soft Constraints - Scoring ####

# For Soft Constraint 3 -- seconds of penalty per recent use of that member
# For each member in the plan, memory keeps how many of the last 20 stops they did and adds a 0.005 second penalty for each one
# this is to account for possible fatigue of the member
FAIRNESS_WEIGHT = 0.005

# @author Mackenzie Mann
# @task Scores a valid plan on time (s1), reliability (s2), fairness (s3) - penalties added up (lower means better) 
# @param plan - list of steps, expected_stationary - expected stationary time (seconds), probs_by_member - {member: outcome probabilities}, recent_uses - {member : stops worked recently}
# @output {s1, s2, s3, total}
def soft_score(plan, expected_stationary, probs_by_member, recent_uses):
    # s1 = expected stationary time - seconds
    # s2 = sum of p_slow and p_stuck for the chosen members
    # s3 = 0.005 second X how often each chosen member worked in the last 20 stops
    s1 = expected_stationary
    s2 = 0.0
    s3 = 0.0
    # Only wheel changes have a crew member, so only they add to S2 and S3.
    for step in plan:
        if step.action == "change_wheel":
            m = step.member
            s2 += probs_by_member[m]["slow"] + probs_by_member[m]["stuck"]
            s3 += FAIRNESS_WEIGHT * recent_uses.get(m, 0)

    # S2 is reported so we can see it , but it isn't added to the total, because the expected stationary time (S1) already includes the slow/stuck chances.
    return {"S1": round(s1, 3), "S2": round(s2, 3), "S3": round(s3, 3), "total": round(s1 + s3, 3)}


