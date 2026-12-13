''' The Middle Layer - the four agents that sit between the Pit Organizer (top) and
    the Safety Monitor (bottom):
        - Tire Supply Agent            : are the right tires in stock for the weather?
        - Car Approach & Stopping Agent: can the car stop safely (speed, brakes)?
        - Environment & Hazard Agent   : is there debris in the box or traffic in the lane?
        - Crew Task Agent              : which ready crew members are fastest on a wheel?

    Each one is an AIPython Environment. The Pit Organizer "asks" an agent by calling
    its do() with a command dictionary, and the agent answers with a percept dictionary.
    That is the same top-layer / lower-layer idea as Lab 2, where the top layer treats
    the layer below it as its environment and just reads back a dictionary.
'''

from uncertainty import wheel_costs, member_probs, expected_delay


# ----- copied from AIPython: agents.py (Poole & Mackworth, aipython.org) -----
# Environment is the class every agent in our project is built on. AIPython's
# version also inherits Displayable, but our agents never print, so we left that off.
class Environment(object):

    # @author AIPython (agents.py)
    # @task The first percept, before anything has been done. Each agent writes its own.
    # @lab Got from AIPython agents.py - the same Environment base class the Lab 2 robot layers use
    # @param none
    # @output percept
    def initial_percept(self):
        raise NotImplementedError("initial_percept")

    # @author AIPython (agents.py)
    # @task Does an action and returns what happened. Each agent writes its own.
    # @lab Got from AIPython agents.py - Lab 2's layers talk to each other through do()
    # @param action - the action to do
    # @output percept
    def do(self, action):
        raise NotImplementedError("Environment.do")
# ----- end of copied AIPython code -----


# =====================================================================================
# 1. Tire Supply Agent
# =====================================================================================
class TireSupplyAgent(Environment):
    """Confirms the requested tires are in stock; enforces wet tires for rain."""
    name = "Tire Supply Agent"

    # @author John Wagner
    # @task Checks the requested tires are in stock and intermediates are used in rain.
    # @lab Learned from Lab 2 (a lower layer answers do() with a dictionary) and Lab 5.1 (sense() turns the world into facts the top layer reads)
    # @param action - command {request, params, memory, mode}
    # @output percept {ok, requested, required, sets_in_stock, wet_track}
    def do(self, action):
        # Pull out the two things this agent cares about: what was asked for
        # (the request) and what the pit actually has (the params).
        request, params = action["request"], action["params"]

        # In the rain the car must get intermediates; otherwise whatever was asked for.
        if params.rain:
            needed = "intermediate"
        else:
            needed = request["tire_compound"]

        # How many full sets of the requested compound are in the garage.
        # .get(..., 0) means "0 if we don't stock that compound at all".
        stock = params.tires.get(request["tire_compound"], 0)

        # OK only if we have a full set AND it's the right compound for the weather.
        ok = stock >= 1 and request["tire_compound"] == needed

        # This dictionary is the "percept" - the report the Pit Organizer reads.
        return {"ok": ok, "requested": request["tire_compound"], "required": needed,
                "sets_in_stock": stock, "wet_track": params.rain}


# =====================================================================================
# 2. Car Approach & Stopping Agent
# =====================================================================================
class CarApproachAgent(Environment):
    """Checks the car can stop safely based on the pit-lane speed and the brake temperature."""

    name = "Car Approach & Stopping Agent"
    # Assumed range based on research - these numbers are the safe window (in range)
    BRAKE_LOW, BRAKE_HIGH = 200, 1000

    # @author John Wagner
    # @task Checks the car can stop safely : pit-lane speed and brake temperatures
    # @lab Learned from Lab 2 (lower layer reports back in a dictionary) and Lab 4.1 (each safety rule is its own simple check)
    # @param action - command {request, params, memory, mode}
    # @output percept {ok, speed_kmh, limit_kmh, brakes_ok, estimated_arrival}
    def do(self, action):
        params = action["params"]

        # Checks that every wheel's brake temperature is in the safe window.
        # We start by assuming the brakes are fine, then look at each of the four
        # temperatures - if even one is too cold or too hot, the brakes are not ok.
        brakes_ok = True
        for temp in params.brake_temps:
            if temp < self.BRAKE_LOW or temp > self.BRAKE_HIGH:
                brakes_ok = False

        # The car must be at or under the pit-lane speed limit
        # (hard rule number 1, H1 in the design).
        speed_ok = params.speed <= params.speed_limit

        # The car is only safe to stop if BOTH the speed and the brakes are fine.
        # estimated_arrival is the 1.0s approach time used in the plan.
        return {"ok": speed_ok and brakes_ok, "speed_kmh": params.speed,
                "limit_kmh": params.speed_limit, "brakes_ok": brakes_ok,
                "estimated_arrival": 1.0}


# =====================================================================================
# 3. Environment & Hazard Agent
# =====================================================================================
class HazardAgent(Environment):
    """Environment and Hazard Agent - debris in the box and traffic in the pit lane."""

    name = "Environment & Hazard Agent"

    # @author John Wagner
    # @task Reports debris in the box and traffic in the pit lane
    # @lab Learned from Lab 4.3 (the agent perceives what is blocked, like closed roads, so the plan can work around it) and Lab 2 (report back in a dictionary)
    # @param action - command {request, params, memory, mode}
    # @output percept {debris, debris_delay, lane_clear_at, lane_traffic}
    def do(self, action):
        params = action["params"]

        # Debris costs 0.8s to clear, no debris costs nothing.
        # (0.8 matches DEBRIS_TIME in pit_state.py.)
        if params.debris_present:
            debris_delay = 0.8
        else:
            debris_delay = 0.0

        # lane_free_at is the second the pit lane is clear of other cars.
        # Anything above 0 means there is traffic, so the car may have to hold
        # before it is released (hard rule H4).
        return {"debris": params.debris_present, "debris_delay": debris_delay,
                "lane_clear_at": params.lane_free_at,
                "lane_traffic": params.lane_free_at > 0}


# =====================================================================================
# 4. Crew Task Agent
# =====================================================================================
class CrewTaskAgent(Environment):
    """Ranks the ready crew by wheel cost."""

    name = "Crew Task Agent"

    # @author John Wagner
    # @task Ranks the ready crew by wheel cost (speed + expected delay from memory)
    # @lab Learned from Lab 4.2 (pick the best option, break ties by a second value) and Lab 2 (top layer remembers past results)
    # @param action - command {request, params, memory, mode}
    # @output percept {ready, enough_crew, ranked_by_cost, wheel_cost, expected_delay}
    def do(self, action):

        params, memory = action["params"], action["memory"]

        # How long each member is likely to take on one wheel. In mode "E" this
        # adds each person's expected delay from memory; in mode "B" it is just
        # their best-case speed.
        costs = wheel_costs(params, memory, action["mode"])

        # Rank: cheapest first. We sort (cost, member) pairs - because the cost
        # comes first in each pair, sort() orders by cost, and any ties go to the
        # lower member id (the second value in the pair).
        pairs = []
        for m in params.ready:
            pairs.append((costs[m], m))
        pairs.sort()

        # Unpack the sorted pairs into a ranked list of members and a
        # {member: cost} dictionary the organizer can look costs up in.
        ranked = []
        ranked_costs = {}
        for cost, m in pairs:
            ranked.append(m)
            ranked_costs[m] = cost

        # Each member's expected extra delay (slow/stuck chances from memory),
        # so the report shows WHY someone ranked where they did.
        delays = {}
        for m in params.ready:
            delays[m] = round(expected_delay(member_probs(memory.counts(m))), 3)

        # enough_crew: four wheels need four different people (hard rule H5).
        return {"ready": list(params.ready), "enough_crew": len(params.ready) >= 4,
                "ranked_by_cost": ranked, "wheel_cost": ranked_costs,
                "expected_delay": delays}

