# F1 Pit Stop Agent

## Project Summary
The F1 Pit Stop Agent is a hierarchical planning agent that manages the pit window (the interval from the moment the car enters the pit lane until it is released back onto the track). The agent will be goal-based, and the belief state will cover the following:

- car (speed, position in the lane, and brake temperature)
- the crew (position, readiness, tire availability)
- the pit box (debris)
- the weather (track temperature, wind)

Using UCS and A* algorithms, the agent searches for the lowest-cost (time-efficient) and safest sequence of pit actions and outputs a target stationary time for the car. The weather, along with debris, has an impact on the car’s tires and the length of the pit stop. The output will also include an estimated cost and an explanation for the stop. A working memory stores crew members and drivers past performance and uses it to adjust target times and assign tasks. The goal is to have successful pit stops, giving the driver a better position in the race. 
