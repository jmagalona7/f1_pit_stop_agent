''' Part of the Middle Layer
      - Environment Hazard Agent : reports debris in the box and traffic in the pit lane
'''

from agents import Environment 

''' Environment and Hazard Agent - debris in the box and traffic in the pit lane '''
class HazardAgent(Environment):

      name = "Environment & Hazard Agent"

      # @author John Wagner 
      # @task reports debris in the box
      # @param action - command {request, params, memory, mode
      # @output percept {debris, debris_delay, lane_clear_at, lane_traffic}
      def do(self,action):
            params = action["params"]
           
            # debris costs 0.8s to clear , no debris costs nothing
            if params.debris_present:
                  debris_delay = 0.8
            else:
                  debris_delay = 0.0

            return {"debris" : params.debris_present, "debris_delay" : debris_delay,
                    "lane_clear_at" : params.lane_free_at,
                    "lane_traffic" : params.lane_free_at >0}
            
