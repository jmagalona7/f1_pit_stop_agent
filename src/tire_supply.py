''' Part of the Middle Layer - Tire Supply Agent 
        - confirms the requested tires are in stock and that intermediates are used on a wet track
'''

# ----- copied from AIPython: agents.py (Poole & Mackworth, aipython.org) -----
# Environment is the class every agent in our project is built on. AIPython's
# version also inherits Displayable, but our agents never print, so we left that off.
class Environment(object):

    # @author AIPython (agents.py)
    # @task The first percept, before anything has been done. Each agent writes its own.
    # @param none
    # @output percept
    def initial_percept(self):
        raise NotImplementedError("initial_percept")

    # @author AIPython (agents.py)
    # @task Does an action and returns what happened. Each agent writes its own.
    # @param action - the action to do
    # @output percept
    def do(self, action):
        raise NotImplementedError("Environment.do")
# ----- end of copied AIPython code -----


class TireSupplyAgent(Environment):
    """Confirms the requested tires are in stock; enforces wet tires for rain."""
    name = "Tire Supply Agent"

    # @author John Wagner
    # @task Checks the requested tires are in stock and intermediates are used in rain.
    # @param action - command {request, params, memory, mode}
    # @output percept {ok, requested, required, sets_in_stock, wet_track}
    def do(self, action):
        request, params = action["request"], action["params"]
        # In the rain the car must get intermediates; otherwise whatever was asked for.
        if params.rain:
            needed = "intermediate"
        else:
            needed = request["tire_compound"]
        stock = params.tires.get(request["tire_compound"], 0)
        # OK only if we have a full set AND it's the right compound for the weather.
        ok = stock >= 1 and request["tire_compound"] == needed
        return {"ok": ok, "requested": request["tire_compound"], "required": needed,
                "sets_in_stock": stock, "wet_track": params.rain}

