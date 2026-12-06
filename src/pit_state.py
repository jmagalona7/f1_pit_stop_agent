'''The Search State and Inputs of one stop.
    
    State-Space Model 
    
    - PitState : What changes during a stop
    - PitParams : What does not change during search, static inputs of one stop
'''

import random 

# fixed numbers based on our design 

WHEELS = ("FL","FR","RL","RR") 
BASE_WHEEL_TIME = 0.4 # base wheel change time for a member 
APPROACH_TIME = 1.0 #approach_and_stop
DEBRIS_TIME = 0.8 #clear_debris
RAISE_TIME = 0.3 #raise_car
RELEASE_TIME = 0.3 #lower_car_and_release

# One Search Node
class PitState(object):

    def __init__(self, car_stopped=False, car_up=False, wheel_done=(None,None,None,None), debris_clear=True,
                 released=False,lane_clear=True, elapsed=0.0):
                     self.car_stopped = car_stopped
                     self.car_up = car_up
                     self.wheels_done = tuple(wheels_done)
                     self.debris_clear = debris_clear
                     self.released = released
                     self.lane_clear = lane_clear
                     self.elapsed = elapsed
                     
    # every field except elapsed , explored-set key             
    def key(self):
        return (self.car_stopped, self.car_up, self.wheels_done, self.debris_clear, self.released, self.lane_clear)

    def __eq__(self,other):
        return isinstance(other,PitState) and self.key() = other.key()

    def __hash__(self):
        return hash(self.key())

    def __repr__(self):
        return (f"stopped={self.car_stopped} up={self.car_up} wheels={self.wheels_done} released={self.released} t={self.elapsed}")

    # copy_state is created so we can changed the copy of the same values as s 
    def copy_state(s):
        return PitState(s.car_stopped, s.car_up, s.wheels_done, s.debris_clear, d.released, s.lane_clear, s.elapsed)


# Static Inputs for One Stop, not part of the search state 
class PitParams(object):

    def __init__(self, speed_factors, ready = (0,1,2,3,4,5), debris_present=False, lane_free_at = 0.0, 
                 rain=False, tires=None, speed=78.0, speed_limit=80.0, brake_temps = (500,500,500,500), max_time=None):
                     self.speed_factors = speed_factors # lower = faster
                     self.ready = tuple(ready) #ids of crew members that are ready
                     self.debris_present = debris_present 
                     self.lane_free_at = lane_free_at
                     self.rain = rain
                     if tires is None:
                         tires = {"medium" : 2, "intermediate" : 1}
                     self.tires = tires
                     self.speed = speed
                     self.speed_limit = speed_limit
                     self.brake_temps = tuple(brake_temps)
                     self.max_time = max_time 

    #used by the UI before changing inputs - new PitParams with the same values as p 
    def copy_params(p):
        return PitParams(p.speed_factors, p.ready, p.debris_present, p.lane_free_at, p.rain, p.tires, p.speed, p.speed_limit,
                         p.brake_temps, p.max_time)

    # initial state - car in the pit lane, nothing done yet 
    def initital_state(params):
        return PitState(debris_clear = not params.debris_present, lane_clear = (0.0 >= params.lane_free_at))

    # list of the crew ids that have already changed a wheel in this stop
    def members_used(state):
        used = []
        for m in state.wheels_done:
            if m is not None:
                used.append(m)
        return used 

    # how many wheels still need to be changed 
    def wheels_left(state):
        return state.wheels_done.count(None)

    #random speed factors between 0.8 and 1.4 drawne with a Fixed Speed
    def make_crew(speed=42,n=6):
        random_speed = random.Random()
        crew = {}
        for m in range(n):
            crew[m] = round(random_speed.uniform(0.8,1.4),2)
        return crew
                     
                     

    
    


