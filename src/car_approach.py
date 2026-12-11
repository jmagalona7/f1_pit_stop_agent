''' Part of the Middle Layer: 
      - Car Approach & Stopping Agent: checks the car is able to stop safely 
'''

# Copied from AI Python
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

''' Checks the car can stop safely based on the pit-lane speed and the brake temperature'''
class CarApproachAgent(Environment):
      
      name = "Car Approach & Stopping Agent" 
      # Assumed range based on research - these numbers are the safe window (in range)
      BRAKE_LOW, BRAKE_HIGH = 200, 1000 

      # @author John Wagner 
      # @task Checks the car can stop safely : pit-lane speed and brake temperatures 
      # @param action - command {request, params, memory, mode}
      # @output percept {ok, speed_kmh, limit_kmh, brakes_ok, estimated_arrival}
      def do(self,action):
            params = action["params"]

            #checks that every wheel's brake temperature is in the safe window 
            brakes_ok = True
            for temp in params.brake_temps:
                  if temp < self.BRAKE_LOW or temp > self.BRAKE_HIGH:
                        brakes_ok = False

            # the car must be at or under the pit-lane speed limit 
            # hard rule number 1 (h1 in design)
            speed_ok = params.speed <= params.speed_limit
            
            return {"ok": speed_ok and brakes_ok, "speed_kmh" : params.speed, 
                    "limit_kmh" : params.speed_limit, "brakes_ok" : brakes_ok,
                    "estimated_arrival" : 1.0}
            
