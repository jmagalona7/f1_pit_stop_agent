'''The Search State and Inputs of one stop.

    State-Space Model

    - PitState : What changes during a stop (this is what the search moves between)
    - PitParams : What does not change during search, static inputs of one stop

    Think of PitState as one "snapshot" of the pit stop, and PitParams as the
    facts about this particular stop that stay the same the whole time
    (crew speeds, weather, debris, tires in stock, the time limit...).
'''

import random

# ---- Fixed numbers from the design (all times in seconds) --------------------
# These are the costs of the actions. Keeping them up here means if we want to
# change a time, we only change it in one place.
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
    # @lab Learned from Lab 3A/3B - a search node is a state, and the search moves from state to state along arcs
    # @param car_stopped - True once the car is stopped in the box, car_up - True while the car is on the jacks, wheels_done - (FL, FR, RL, RR): None or the id of the member who changed that wheel, debris_clear - True once debris is removed, released - True once the car is released, lane_clear - True once elapsed >= lane_free_at, elapsed - seconds since pit-lane entry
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
        # elapsed is the clock - how many seconds since the car entered the pit lane.
        self.elapsed = elapsed

    # @author Jessamine Magalona
    # @task Gives the explored-set key: every field EXCEPT elapsed, so two states that
    #       differ only in time count as the same (multiple-path pruning, Lab 3C).
    # @lab Learned from Lab 3C - multiple-path pruning skips a state we have already reached
    # @param none
    # @output tuple of the state's fields
    def key(self):
        # We leave elapsed out on purpose: reaching the same situation later can
        # never be better, so the search treats it as "already seen" and skips it.
        return (self.car_stopped, self.car_up, self.wheels_done, self.debris_clear,
                self.released, self.lane_clear)

    # @author Jessamine Magalona
    # @task Lets SearcherMPP tell whether two states are the same (compares key()).
    # @lab Learned from Lab 3C - the explored set has to know when two states are "the same"
    # @param other - another PitState
    # @output True if the keys match
    def __eq__(self, other):
        # Two states are equal if the other one is also a PitState AND their keys match.
        return isinstance(other, PitState) and self.key() == other.key()

    # @author Jessamine Magalona
    # @task Lets a state be stored in SearcherMPP's explored set.
    # @lab Learned from Lab 3C - a Python set (the explored set) can only hold things that have a hash
    # @param none
    # @output hash of key()
    def __hash__(self):
        # Equal states must give the same hash, so we hash the same key() we compare.
        return hash(self.key())

    # @author Jessamine Magalona
    # @task Short text form of a state, used when AIPython prints a path.
    # @lab Learned from AIPython - classes give a __repr__ so printing them is readable
    # @param none
    # @output string
    def __repr__(self):
        return (f"<stopped={self.car_stopped} up={self.car_up} wheels={self.wheels_done} "
                f"released={self.released} t={self.elapsed}>")


# @author Jessamine Magalona
# @task Makes a copy of a state so an action can change the copy and leave the
#       original alone (like stripsForwardPlanner's effect()).
# @lab Learned from AIPython stripsForwardPlanner - an action makes a NEW state instead of changing the old one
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
    # @lab Not from a lab - our own pit-stop inputs from the design, stored like the dictionaries of facts in Lab 4.2/4.3
    # @param speed_factors - {member: factor 0.8..1.4}, lower = faster, ready - ids of the ready crew members, debris_present - True if there is debris in the box, lane_free_at - time (s) the pit lane clears, rain - True if the track is wet, tires - {compound: sets in stock}, speed - km/h at the speed line, speed_limit - pit-lane limit in km/h, brake_temps - deg C for each wheel, max_time - requested stationary-time limit (s), or None
    # @output None
    def __init__(self, speed_factors, ready=(0, 1, 2, 3, 4, 5), debris_present=False,
                 lane_free_at=0.0, rain=False, tires=None, speed=78.0, speed_limit=80.0,
                 brake_temps=(500, 500, 500, 500), max_time=None):
        self.speed_factors = speed_factors    # {member_id: factor 0.8..1.4}, lower = faster
        self.ready = tuple(ready)             # ids of crew members who are ready
        self.debris_present = debris_present
        self.lane_free_at = lane_free_at      # time (s) at which the pit lane is clear
        self.rain = rain
        # We don't put a dictionary as the default in the def line (Python would
        # share that one dictionary between every stop), so we make it here instead.
        if tires is None:
            tires = {"medium": 2, "intermediate": 1}
        self.tires = tires                    # sets of each compound in stock
        self.speed = speed                    # km/h at the speed line
        self.speed_limit = speed_limit
        self.brake_temps = tuple(brake_temps) # deg C per wheel
        self.max_time = max_time              # requested stationary-time limit (s) or None


# @author Jessamine Magalona
# @task Copies a PitParams so the UI can change inputs without changing the scenario.
# @lab Not from a lab - same copy idea as copy_state above
# @param p - the PitParams to copy
# @output a new PitParams with the same values
def copy_params(p):
    # Without this, changing an input in the UI would also change the saved scenario.
    return PitParams(p.speed_factors, p.ready, p.debris_present, p.lane_free_at, p.rain,
                     p.tires, p.speed, p.speed_limit, p.brake_temps, p.max_time)


# @author Jessamine Magalona
# @task Builds the start state: car entering the pit lane, nothing done yet.
# @lab Learned from Lab 3A/3B - every search problem needs a start node
# @param params - PitParams for this stop
# @output the initial PitState
def initial_state(params):
    # Car is just coming in: not stopped, not up, no wheels done, not released.
    # If there's no debris, the box already counts as clear.
    # The lane is clear at time 0 only if the traffic is already gone (lane_free_at is 0).
    return PitState(debris_clear=not params.debris_present,
                    lane_clear=(0.0 >= params.lane_free_at))


# @author Jessamine Magalona
# @task Lists the crew members who have already changed a wheel.
# @lab Learned from Lab 4.3 - one volunteer per task, so we need to know who is already used
# @param state - a PitState
# @output list of member ids
def members_used(state):
    # Go through the four wheels; anything that isn't None is the id of the
    # person who changed that wheel, so they're used.
    used = []
    for m in state.wheels_done:
        if m is not None:
            used.append(m)
    return used


# @author Jessamine Magalona
# @task Counts the wheels still to be changed.
# @lab Not from a lab - a small helper for the A* heuristic
# @param state - a PitState
# @output number of wheels left (0 to 4)
def wheels_left(state):
    # Every wheel that is still None hasn't been changed yet.
    return state.wheels_done.count(None)


# @author Jessamine Magalona
# @task Draws random crew speed factors (0.8 to 1.4) with a FIXED seed so runs repeat.
# @lab Learned from the Phase 3 rubric (fixed seeds for reproducibility) - same random.Random(seed) idea AIPython uses
# @param seed - random seed, n - number of crew members
# @output {member: speed factor}
def make_crew(seed=42, n=6):
    # Same seed -> same "random" crew every time, so results can be repeated.
    rng = random.Random(seed)
    crew = {}
    for m in range(n):
        # A number between 0.8 (fast) and 1.4 (slow), rounded to 2 decimals.
        crew[m] = round(rng.uniform(0.8, 1.4), 2)
    return crew

                     
                     

    
    


