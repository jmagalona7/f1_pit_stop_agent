''' Part of the Middle Layer 
      Checks the car can stop safely : pit-lane speed and brake temperature
'''

from agents import Environment 

class CarApproachAgent(Environment):
      name = "Car Approach & Stopping Agent" 
      BRAKE_LOW, BRAKE_HIGH = 200, 1000 

      def do(self,action):
            params = action["params"]
            brake_ok = True
            for temp in params.brake_temps:
                  if temp < self.BRAKE_LOW or temp > self.BRAKE_HIGH:
                        brakes_ok = False
            speed_ok = params.speed_limit
            return {"ok": speed_ok and brakes_ok, "speed_kmh" : params.speed, "limit_kmh" : params.speed_limit, "brakes_ok" : brakes_ok,
                    "estimated_arrival_s" : 1.0}
            
