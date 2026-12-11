''' Part of the Middle Layer - Tire Supply Agent 
        - confirms the requested tires are in stock and that intermediates are used on a wet track
'''

from agents import Environment 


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

