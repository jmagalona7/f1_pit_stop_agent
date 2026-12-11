'''The Search State and Inputs of one stop.
    
    State-Space Model 
    
    - PitState : What changes during a stop
    - PitParams : What does not change during search, static inputs of one stop
'''

import random

# ---- Fixed numbers from the design (all times in seconds) --------------------
WHEELS = ("FL", "FR", "RL", "RR")   # front-left, front-right, rear-left, rear-right
BASE_WHEEL_TIME = 0.4               # wheel change time for a member with speed factor 1.0
APPROACH_TIME = 1.0                 # approach_and_stop
DEBRIS_TIME = 0.8                   # clear_debris
RAISE_TIME = 0.3                    # raise_car
RELEASE_TIME = 0.3                  # lower_car_and_release


class PitState(object):
    """One search node.

    wheels_done is a tuple of 4 entries (FL, FR, RL, RR): None, or the id of the
    member who changed that wheel. elapsed is the time since pit-lane entry.
    """

    # @author Jessamine Magalona
    # @task Creates one search node: one moment of the pit stop (design: State-Space Model).
    # @param car_stopped - True once the car is stopped in the box
    # @param car_up - True while the car is on the jacks
    # @param wheels_done - (FL, FR, RL, RR): None or the id of the member who changed that wheel
    # @param debris_clear - True once debris is removed
    # @param released - True once the car is released
    # @param lane_clear - True once elapsed >= lane_free_at
    # @param elapsed - seconds since pit-lane entry
    # @output None
    def __init__(self, car_stopped=False, car_up=False, wheels_done=(None, None, None, None),
                 debris_clear=True, released=False, lane_clear=True, elapsed=0.0):
        # These six things together describe exactly where we are in the pit stop.
        self.car_stopped = car_stopped
        self.car_up = car_up
        # A tuple (not a list) so it can't be changed by accident and can be hashed.
        self.wheels_done = tuple(wheels_done)
        self.debris_clear = debris_clear
        self.released = released
        self.lane_clear = lane_clear          # is elapsed >= lane_free_at?
        self.elapsed = elapsed

    # @author Jessamine Magalona
    # @task Gives the explored-set key: every field EXCEPT elapsed, so two states that
    #       differ only in time count as the same (multiple-path pruning, Lab 3C).
    # @param none
    # @output tuple of the state's fields
    def key(self):
        # We leave elapsed out on purpose: reaching the same situation later can
        # never be better, so the search treats it as "already seen" and skips it.
        return (self.car_stopped, self.car_up, self.wheels_done, self.debris_clear,
                self.released, self.lane_clear)

    # @author Jessamine Magalona
    # @task Lets SearcherMPP tell whether two states are the same (compares key()).
    # @param other - another PitState
    # @output True if the keys match
    def __eq__(self, other):
        return isinstance(other, PitState) and self.key() == other.key()

    # @author Jessamine Magalona
    # @task Lets a state be stored in SearcherMPP's explored set.
    # @param none
    # @output hash of key()
    def __hash__(self):
        return hash(self.key())

    # @author Jessamine Magalona
    # @task Short text form of a state, used when AIPython prints a path.
    # @param none
    # @output string
    def __repr__(self):
        return (f"<stopped={self.car_stopped} up={self.car_up} wheels={self.wheels_done} "
                f"released={self.released} t={self.elapsed}>")


# @author Jessamine Magalona
# @task Makes a copy of a state so an action can change the copy and leave the
#       original alone (like stripsForwardPlanner's effect()).
# @param s - the PitState to copy
# @output a new PitState with the same values
def copy_state(s):
    # Never change a state the search already stored -- always work on a copy.
    return PitState(s.car_stopped, s.car_up, s.wheels_done, s.debris_clear,
                    s.released, s.lane_clear, s.elapsed)


class PitParams(object):
    """Static inputs for one stop (they are not part of the search state)."""

    # @author Jessamine Magalona
    # @task Stores the static inputs of one stop (not part of the search state).
    # @param speed_factors - {member: factor 0.8..1.4}, lower = faster
    # @param ready - ids of the ready crew members
    # @param debris_present - True if there is debris in the box
    # @param lane_free_at - time (s) the pit lane clears
    # @param rain - True if the track is wet
    # @param tires - {compound: sets in stock}
    # @param speed - km/h at the speed line
    # @param speed_limit - pit-lane limit in km/h
    # @param brake_temps - deg C for each wheel
    # @param max_time - requested stationary-time limit (s), or None
    # @output None
    def __init__(self, speed_factors, ready=(0, 1, 2, 3, 4, 5), debris_present=False,
                 lane_free_at=0.0, rain=False, tires=None, speed=78.0, speed_limit=80.0,
                 brake_temps=(500, 500, 500, 500), max_time=None):
        self.speed_factors = speed_factors    # {member_id: factor 0.8..1.4}, lower = faster
        self.ready = tuple(ready)             # ids of crew members who are ready
        self.debris_present = debris_present
        self.lane_free_at = lane_free_at      # time (s) at which the pit lane is clear
        self.rain = rain
        if tires is None:
            tires = {"medium": 2, "intermediate": 1}
        self.tires = tires                    # sets of each compound in stock
        self.speed = speed                    # km/h at the speed line
        self.speed_limit = speed_limit
        self.brake_temps = tuple(brake_temps) # deg C per wheel
        self.max_time = max_time              # requested stationary-time limit (s) or None


# @author Jessamine Magalona
# @task Copies a PitParams so the UI can change inputs without changing the scenario.
# @param p - the PitParams to copy
# @output a new PitParams with the same values
def copy_params(p):
    return PitParams(p.speed_factors, p.ready, p.debris_present, p.lane_free_at, p.rain,
                     p.tires, p.speed, p.speed_limit, p.brake_temps, p.max_time)


# @author Jessamine Magalona
# @task Builds the start state: car entering the pit lane, nothing done yet.
# @param params - PitParams for this stop
# @output the initial PitState
def initial_state(params):
    # Car is just coming in: not stopped, not up, no wheels done, not released.
    # If there's no debris, the box already counts as clear.
    return PitState(debris_clear=not params.debris_present,
                    lane_clear=(0.0 >= params.lane_free_at))


# @author Jessamine Magalona
# @task Lists the crew members who have already changed a wheel.
# @param state - a PitState
# @output list of member ids
def members_used(state):
    used = []
    for m in state.wheels_done:
        if m is not None:
            used.append(m)
    return used


# @author Jessamine Magalona
# @task Counts the wheels still to be changed.
# @param state - a PitState
# @output number of wheels left (0 to 4)
def wheels_left(state):
    return state.wheels_done.count(None)


# @author Jessamine Magalona
# @task Draws random crew speed factors (0.8 to 1.4) with a FIXED seed so runs repeat.
# @param seed - random seed
# @param n - number of crew members
# @output {member: speed factor}
def make_crew(seed=42, n=6):
    # Same seed -> same "random" crew every time, so results can be repeated.
    rng = random.Random(seed)
    crew = {}
    for m in range(n):
        crew[m] = round(rng.uniform(0.8, 1.4), 2)
    return crew
                     
                     

    
    


