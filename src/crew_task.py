''' Part of the Middle Layer
        - Crew Task Agent : ranks the ready crew by wheel cost 
              (speed factor + expected delay from memory)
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
# ----- end of copied AIPython code -----
from uncertainty import wheel_costs, member_probs, expected_delay 

''' Ranks the ready crew by wheel cost '''
class CrewTaskAgent(Environment):

  name = "Crew Task Agent"
 
  # @author John Wagner
  # @task Ranks the ready crew by wheel cost (speed + expected delay from memory)
  # @param action - command {request, params, memory, mode}
  # @output percept {ready, enough_crew, ranked_by_cost, wheel_cost, expected_delay}
  def do(self, action):
    
    params, memory = action["params"], action["memory"]

    # how long each member is likely to take on one wheel 
    costs = wheel_costs(params, memory, action["mode"])

    # rank : cheapest first (sorting (cost, member) pairs) , any ties fo to the lower id member
    # sort members from quickest to slowest by putting the cost first in each pair 
    pairs = []
    for m in params.ready:
      pairs.append((costs[m],m))
    pairs.sort()
    ranked = []
    ranked_costs = {}
    for cost, m in pairs:
      ranked.append(m)
      ranked_costs[m] = cost 
    delays = {}
    for m in params.ready:
      delays[m] = round(expected_delay(member_probs(memory.counts(m))),3)

    return {"ready" : list(params.ready), "enough_crew" : len(params.ready) >= 4,
            "ranked_by_cost" : ranked, "wheel_cost" : ranked_costs,
            "expected_delay" : delays}
    

    
    

    
    
