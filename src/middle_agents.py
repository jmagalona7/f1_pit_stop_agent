''' The Middle Layer - four agents: 
        - Tire Supply Agent (are the right tires in stock for the weather or the request?)
        - Car Approach & Stopping Agent (can the car stop safely based on speed/brakes)
        - Environment & Hazard Agent (is there debris in the box or traffic in the lane?)
        - Crew Task Agent (which ready crew members are fastest on a wheel?)

   The Pit Organizer asks an agent by calling its do() with a command dictionary, and the agent answers with a percept dictionary.
   We utilize Lab 2 concepts, where the top layer treats the layer below it as its environment and just reads back a dictionary.
'''

from uncertainty import wheel_costs, member_probs, expected_delay


# Pulled from AIPython 
# The environment is the class every agent in our project is built on.
class Environment(object):

    # @author AIPython (agents.py)
    # @task The first percept, before anything has been done.
    # @lab Lab 2 robot layers utilize a similar concept 
    # @param none
    # @output percept
    def initial_percept(self):
        raise NotImplementedError("initial_percept")

    # @author AIPython (agents.py)
    # @task Does an action and returns what happened.
    # @lab Lab 2's layers talk to each other through do()
    # @param action - the action to do
    # @output percept
    def do(self, action):
        raise NotImplementedError("Environment.do")
        

#### Tire Supply Agent ####

''' Confirms the requested tires are in stock and enforces wet tires for rain '''
class TireSupplyAgent(Environment):
    
    name = "Tire Supply Agent"

    # @author John Wagner
    # @task Checks the requested tires are in stock and intermediates are used in rain.
    # @lab Learned from Lab 2 and Lab 5.1 
    # @param action - command {request, params, memory, mode}
    # @output percept {ok, requested, required, sets_in_stock, wet_track}
    def do(self, action):
        # pull out the request and the params which this agent cares about
        request, params = action["request"], action["params"]

        # if there is rain then the car must get intermediates - otherwise whatever was asked for  
        if params.rain:
            needed = "intermediate"
        else:
            needed = request["tire_compound"]

        # how many full sets of the requested compound/tires are in the garage
        # 0 would be returned if that compound is not even stocked 
        stock = params.tires.get(request["tire_compound"], 0)

        # it is ok only if we have a full set and it's the right compound for the weather
        ok = stock >= 1 and request["tire_compound"] == needed

        # the report the Pit Organizer reads
        return {"ok": ok, "requested": request["tire_compound"], "required": needed,
                "sets_in_stock": stock, "wet_track": params.rain}


#### Car Approach & Stopping Agent ####

''' Checks the car can stop safely based on the pit-lane speed and the brake temperature. ''' 
class CarApproachAgent(Environment):

    name = "Car Approach & Stopping Agent"
    
    # assumed range based on research - these numbers are the safe window (in range)
    BRAKE_LOW, BRAKE_HIGH = 200, 1000

    # @author John Wagner
    # @task Checks the car can stop safely based on the pit-lane speed and brake temperatures
    # @lab Learned from Lab 2 and Lab 4.1 
    # @param action - command {request, params, memory, mode}
    # @output percept {ok, speed_kmh, limit_kmh, brakes_ok, estimated_arrival}
    def do(self, action):
        params = action["params"]

        # checks that every wheel's brake temperature is in the safe window.
        # if one is too hot or cold, then it is not ok
        brakes_ok = True
        for temp in params.brake_temps:
            if temp < self.BRAKE_LOW or temp > self.BRAKE_HIGH:
                brakes_ok = False

        # The car must be at or under the pit-lane speed limit
        # hard rule number 1 
        speed_ok = params.speed <= params.speed_limit

        # the car is only safe to stop if both the speed and the brakes are fine
        # estimated_arrival is the 1.0s approach time used in the plan.
        return {"ok": speed_ok and brakes_ok, "speed_kmh": params.speed,
                "limit_kmh": params.speed_limit, "brakes_ok": brakes_ok,
                "estimated_arrival": 1.0}



#### Environment & Hazard Agent ####

''' Environment and Hazard Agent - debris in the box and traffic in the pit lane. '''
class HazardAgent(Environment):

    name = "Environment & Hazard Agent"

    # @author John Wagner
    # @task Reports debris in the box and traffic in the pit lane
    # @lab Learned from Lab 4.3 and Lab 2 
    # @param action - command {request, params, memory, mode}
    # @output percept {debris, debris_delay, lane_clear_at, lane_traffic}
    def do(self, action):
        params = action["params"]

        # debris costs 0.8s to clear, no debris costs nothing.
        # the 0.8 matches DEBRIS_TIME in pit_state.py 
        if params.debris_present:
            debris_delay = 0.8
        else:
            debris_delay = 0.0

        # lane_free_at is the second the pit lane is clear of other cars.
        # anything above 0 means there is traffic, so the car may have to hold before it is released (hard rule number 4)
        return {"debris": params.debris_present, "debris_delay": debris_delay,
                "lane_clear_at": params.lane_free_at,
                "lane_traffic": params.lane_free_at > 0}


#### Crew Task Agent ####

''' ranks the ready crew by wheel cost. '''
class CrewTaskAgent(Environment):
    
    name = "Crew Task Agent"

    # @author John Wagner, Mackenzie Mann 
    # @task ranks the ready crew by wheel cost, speed and expected delay from memory
    # @lab Learned from Lab 4.2 and Lab 2 
    # @param action - command {request, params, memory, mode}
    # @output percept {ready, enough_crew, ranked_by_cost, wheel_cost, expected_delay}
    def do(self, action):

        params, memory = action["params"], action["memory"]

        # how long each member is likely to take on one wheel
        # for mode "E" this will add each person's expected delay from memory
        # for mode "B" it is just their best-case speed
        costs = wheel_costs(params, memory, action["mode"])

        # rank - cheapest first
        # we sort the (cost, member) pairs - because the cost comes first in each pair 
        # any ties go to the lower member id - the second value in the pair
        pairs = []
        for m in params.ready:
            pairs.append((costs[m], m))
        pairs.sort()

        # unpacking the sorted pairs into a ranked list of members and a member:cost dictionary the organizer can look at 
        ranked = []
        ranked_costs = {}
        for cost, m in pairs:
            ranked.append(m)
            ranked_costs[m] = cost

        # each members expected extra delay (slow/stuck chances from memory)
        # the report shows why someone ranked where they did 
        delays = {}
        for m in params.ready:
            delays[m] = round(expected_delay(member_probs(memory.counts(m))), 3)

        # enough_crew is to show that four wheels need four different people (hard rule 5), if there isnt enough crue its false
        return {"ready": list(params.ready), "enough_crew": len(params.ready) >= 4,
                "ranked_by_cost": ranked, "wheel_cost": ranked_costs,
                "expected_delay": delays}

