''' Constraint Checker 

      - Hard Rules H1 to H7 and Soft Rules S1 to S3 

'''

from cspProblem import Constraint 
from pit_state import WHEELS

# turning the plan into facts that the constraints can look at 

# position of the first step with this action in the plan or None if it never happens 
def first_index(plan,action):
  for i in range(len(plan)):
    if plan[i].action == action:
      return i
  return None


  
