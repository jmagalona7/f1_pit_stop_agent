''' Part of the Middle Layer
      - Environment Hazard Agent : reports debris in the box and traffic in the pit lane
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
            
