''' Part of the Middle Layer: 
      - Car Approach & Stopping Agent: checks the car is able to stop safely 
'''

from agents import Environment 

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
            brake_ok = True
            for temp in params.brake_temps:
                  if temp < self.BRAKE_LOW or temp > self.BRAKE_HIGH:
                        brakes_ok = False

            # the car must be at or under the pit-lane speed limit 
            # hard rule number 1 (h1 in design)
            speed_ok = params.speed <= params.speed_limit
            
            return {"ok": speed_ok and brakes_ok, "speed_kmh" : params.speed, 
                    "limit_kmh" : params.speed_limit, "brakes_ok" : brakes_ok,
                    "estimated_arrival" : 1.0}
            
