# F1 Pit Stop Agent

## Project Summary
The F1 Pit Stop Agent is a hierarchical planning agent that manages the pit window (the interval from the moment the car enters the pit lane until it is released back onto the track). The agent will be goal-based, and the belief state will cover the following:

- car (speed, position in the lane, and brake temperature)
- the crew (position, readiness, tire availability)
- the pit box (debris)
- the weather (track temperature, wind)

Using UCS and A* algorithms, the agent searches for the lowest-cost (time-efficient) and safest sequence of pit actions and outputs a target stationary time for the car. The weather, along with debris, has an impact on the car’s tires and the length of the pit stop. The output will also include an estimated cost and an explanation for the stop. A working memory stores crew members and drivers past performance and uses it to adjust target times and assign tasks. The goal is to have successful pit stops, giving the driver a better position in the race. 

## Agent Input:
1. Request:
   - tire_compound
   - tires_to_change
   - max_time
2. Current State of Car:
   - speed
   - position
   - brake_temp
3. Crew
   - tires_avail
   - pitbox
   - weather_temp
   - weather_cond
   - lane_pos
   - memory
4. Crew Member Status
   - speed_factor
   - wheel_outcomes - record of each member's normal, slow, and stuck-wheel outcomes
6. Driver Habits
   - method_pitbox how the driver tends to stop in the box
   - speed_enter - the speed they come in to bring the car to a stop

## Agent Output:
- An ordered, time-stamped action plan with crew assignments
- Target stationary time and total pit-lane time
- Short explanation of activated tires or choices made
- Future plan for each pit stop for the race
- Record of a successful pit stop for future reference
