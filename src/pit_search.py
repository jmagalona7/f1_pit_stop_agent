''' Our two searches
      - UCS: the AIPython searcher with no heuristic (h = 0)
      - A*: the same searcher with our heuristic, wheels left x the fastest free person's wheel time + 0.3

    the search looks for the fastest list of actions that gets the car from coming into the pit lane to being released
'''

import heapq
import math
import time

from pit_state import (WHEELS, BASE_WHEEL_TIME, APPROACH_TIME, DEBRIS_TIME, RAISE_TIME, RELEASE_TIME, initial_state,
                       copy_state, members_used, wheels_left)


# these classes are copied from the AIPython book
# Search_problem, Arc and Path are from searchProblem.py
# FrontierPQ and SearcherMPP are from searchGeneric.py and searchMPP.py
class Search_problem(object):

    # @author AIPython (searchProblem.py)
    # @task gives back the start node
    # @param none
    # @output start node
    def start_node(self):
        raise NotImplementedError("start_node")

    # @author AIPython (searchProblem.py)
    # @task True if the node is a goal
    # @param node - a node
    # @output True or False
    def is_goal(self, node):
        raise NotImplementedError("is_goal")

    # @author AIPython (searchProblem.py)
    # @task gives back the arcs going out of the node
    # @param node - a node
    # @output list of Arc
    def neighbors(self, node):
        raise NotImplementedError("neighbors")

    # @author AIPython (searchProblem.py)
    # @task the heuristic for a node, 0 unless the problem gives its own
    # @param n - a node
    # @output number
    def heuristic(self, n):
        return 0


# one arc goes from one node to another, with a cost and the action's name
class Arc(object):

    # @author AIPython (searchProblem.py)
    # @task saves one arc
    # @param from_node - where the arc starts, to_node - where it ends, cost - how long it takes (can't be negative), action - the action's name
    # @output None
    def __init__(self, from_node, to_node, cost=1, action=None):
        self.from_node = from_node
        self.to_node = to_node
        self.cost = cost
        # the search only works if no cost is negative
        assert cost >= 0, f"Cost cannot be negative: cost={cost}"
        self.action = action


# a path is the path before it plus one more arc, so it keeps track of its total cost
class Path(object):

    # @author AIPython (searchProblem.py)
    # @task makes a path, either just the start node or an older path plus one arc
    # @param initial - a node or a Path, arc - the arc being added (None for the start node)
    # @output None
    def __init__(self, initial, arc=None):
        self.initial = initial
        self.arc = arc
        # the cost is the old path's cost plus this arc's cost
        if arc is None:
            self.cost = 0
        else:
            self.cost = initial.cost + arc.cost

    # @author AIPython (searchProblem.py)
    # @task gives back the node at the end of the path
    # @param none
    # @output node
    def end(self):
        if self.arc is None:
            return self.initial
        else:
            return self.arc.to_node


# the frontier - a priority queue that always gives back the cheapest path first
class FrontierPQ(object):

    # @author AIPython (searchGeneric.py)
    # @task makes an empty priority queue
    # @param none
    # @output None
    def __init__(self):
        # how many paths have been added so far
        self.frontier_index = 0
        # the heap holds (value, index, path)
        self.frontierpq = []

    # @author AIPython (searchGeneric.py)
    # @task True if there's nothing left in the queue
    # @param none
    # @output True or False
    def empty(self):
        return self.frontierpq == []

    # @author AIPython (searchGeneric.py)
    # @task adds a path with its value (cost + heuristic)
    # @param path - a Path, value - cost + heuristic
    # @output None
    def add(self, path, value):
        # the index is for ties - if two paths have the same value, the newest one comes out first
        # (that's why the index is negative)
        self.frontier_index += 1
        heapq.heappush(self.frontierpq, (value, -self.frontier_index, path))

    # @author AIPython (searchGeneric.py)
    # @task takes out the path with the smallest value
    # @param none
    # @output Path
    def pop(self):
        # heappop gives back (value, index, path) and we only want the path
        smallest = heapq.heappop(self.frontierpq)
        path = smallest[2]
        return path


# A* with multiple-path pruning - if we already explored a node we skip it
# if the heuristic is 0 this is just UCS
class SearcherMPP(object):

    # @author AIPython (searchGeneric.py, searchMPP.py)
    # @task sets up the searcher with the start path on the frontier
    # @param problem - a Search_problem
    # @output None
    def __init__(self, problem):
        self.problem = problem
        self.frontier = FrontierPQ()
        # this is the "states explored" number in our results
        self.num_expanded = 0
        # every state we already expanded
        self.explored = set()
        self.add_to_frontier(Path(problem.start_node()))

    # @author AIPython (searchGeneric.py)
    # @task adds a path to the frontier with value = cost so far + heuristic
    # @param path - a Path
    # @output None
    def add_to_frontier(self, path):
        value = path.cost + self.problem.heuristic(path.end())
        self.frontier.add(path, value)

    # @author AIPython (searchMPP.py)
    # @task gives back the cheapest path to the goal, or None if there isn't one
    # @param none
    # @output Path or None
    def search(self):
        # keep going until there's nothing left to look at
        while not self.frontier.empty():
            # take out the path with the smallest cost + heuristic
            self.path = self.frontier.pop()
            # if we already expanded this state we skip it, because we got there cheaper before
            if self.path.end() not in self.explored:
                self.explored.add(self.path.end())
                self.num_expanded += 1
                # we reached the goal, so this is the cheapest way there
                if self.problem.is_goal(self.path.end()):
                    self.solution = self.path
                    return self.path
                else:
                    # not the goal yet, so add a new path for every action we can do next
                    neighs = self.problem.neighbors(self.path.end())
                    for arc in neighs:
                        self.add_to_frontier(Path(self.path, arc))
        # the frontier ran out and we never reached the goal, so there's no answer
        return None


# when the car has to wait for traffic, a slow crew and a fast crew finish at the same time,
# so their plans cost the same. we add a really tiny extra cost to every wheel change so the
# search picks the faster crew. it's too small to change the times we report.
TIE_BREAK = 0.000001


''' the search problem for one pit stop '''
class PitStopProblem(Search_problem):

    # @author Jessamine Magalona
    # @task sets up the pit stop as an AIPython search problem
    # @lab Lab 3A and Lab 3C
    # @param params - PitParams for the stop, start - the PitState to start from (None = coming into the pit lane), wheel_cost - {member: seconds} for one wheel change, use_heuristic - True for A*, False for UCS
    # @output None
    def __init__(self, params, start=None, wheel_cost=None, use_heuristic=True):
        self.params = params

        # normally we start with the car coming into the pit lane
        # but when the organizer replans after a stuck nut, it gives us where the car is right now
        if start is None:
            start = initial_state(params)
        self.start = start

        # if we weren't given wheel costs, use the best case: 0.4s x each person's speed factor
        # (so a factor of 0.9 is 0.36s and 1.4 is 0.56s)
        if wheel_cost is None:
            wheel_cost = {}
            for m in params.speed_factors:
                wheel_cost[m] = round(BASE_WHEEL_TIME * params.speed_factors[m], 3)
        self.wheel_cost = wheel_cost

        # True = A*, False = UCS - this is the only difference between our two searches
        self.use_heuristic = use_heuristic

    # @author Jessamine Magalona
    # @task gives back the state the search starts from
    # @lab Lab 3A and Lab 3C
    # @param none
    # @output the start PitState
    def start_node(self):
        return self.start

    # @author Jessamine Magalona
    # @task the goal test - the car has been released
    # @lab Lab 3A and Lab 3C
    # @param state - a PitState
    # @output True if the car is released
    def is_goal(self, state):
        return state.released

    # @author Jessamine Magalona
    # @task lists every action we're allowed to do from state s, as AIPython Arcs
    #       (approach, clear debris, raise, change a wheel, release, or hold until the lane is clear)
    # @lab Lab 3B and Lab 4.3
    # @param s - the PitState we're in now
    # @output list of Arc(from state, to state, cost, action name)
    def neighbors(self, s):
        arcs = []
        # people who already did a wheel can't do another one
        used = members_used(s)

        # each if statement is one action, and it only gets added when it's allowed,
        # so the search can never build a pit stop that breaks a rule

        # the car hasn't stopped yet, so all we can do is drive in and stop
        if not s.car_stopped:
            s2 = self.next_state(s, APPROACH_TIME)
            s2.car_stopped = True
            arcs.append(Arc(s, s2, APPROACH_TIME, "approach_and_stop"))

        # there's debris in the box, so it has to be cleared first (H7)
        if s.car_stopped and not s.debris_clear and not s.car_up:
            s2 = self.next_state(s, DEBRIS_TIME)
            s2.debris_clear = True
            arcs.append(Arc(s, s2, DEBRIS_TIME, "clear_debris"))

        # the car is stopped and the box is clear, so we can raise it
        if s.car_stopped and s.debris_clear and not s.car_up and not s.released:
            s2 = self.next_state(s, RAISE_TIME)
            s2.car_up = True
            arcs.append(Arc(s, s2, RAISE_TIME, "raise_car"))

        # the car is up, so any free crew member can change any wheel that isn't done yet
        # we make one arc for every (wheel, member) pair and the search figures out the fastest combo
        if s.car_up:
            # go through the wheels first...
            for i in range(4):
                if s.wheels_done[i] is None:
                    # ...then the crew members
                    for m in sorted(self.params.ready):
                        # H5 - each person only does one wheel
                        if m not in used:
                            cost = self.wheel_cost[m]
                            s2 = self.next_state(s, cost)
                            # tuples can't be changed, so we turn it into a list, put this
                            # person's number on wheel i, and turn it back into a tuple
                            done = list(s.wheels_done)
                            done[i] = m
                            s2.wheels_done = tuple(done)
                            action = "change_wheel(" + WHEELS[i] + ",m" + str(m) + ")"
                            # the tiny TIE_BREAK makes faster people win ties (see above)
                            arcs.append(Arc(s, s2, cost * (1 + TIE_BREAK), action))

        # all four wheels are done, so we can release the car, but only if the lane is clear (H4)
        # if there's still traffic, all we can do is wait for it
        all_done = None not in s.wheels_done
        if all_done and s.car_up and not s.released:
            # H4 - only release when the lane is clear
            if s.lane_clear:
                s2 = self.next_state(s, RELEASE_TIME)
                s2.car_up = False
                s2.released = True
                arcs.append(Arc(s, s2, RELEASE_TIME, "lower_car_and_release"))
            else:
                # wait exactly until the lane clears
                wait = round(self.params.lane_free_at - s.elapsed, 3)
                s2 = self.next_state(s, wait)
                arcs.append(Arc(s, s2, wait, "hold"))
        return arcs

    # @author Jessamine Magalona
    # @task A* guess of the time left: wheels left x the fastest free person's wheel time + 0.3s to release
    #       it never guesses too high, so A* gets the same answer as UCS
    # @lab Lab 3C
    # @param s - a PitState
    # @output how many seconds we guess are left
    def heuristic(self, s):
        # UCS doesn't guess at all, and once the car is released there's nothing left
        if not self.use_heuristic or s.released:
            return 0

        # find who's still free to change a wheel
        used = members_used(s)
        unused = []
        for m in self.params.ready:
            if m not in used:
                unused.append(m)

        r = wheels_left(s)
        # more wheels left than free people means this path can never finish,
        # so we give back infinity and A* skips it
        if r > len(unused):
            return math.inf
        # all the wheels are done, so only the release is left
        if r == 0:
            return RELEASE_TIME

        # find the fastest free person
        cheapest = self.wheel_cost[unused[0]]
        for m in unused:
            if self.wheel_cost[m] < cheapest:
                cheapest = self.wheel_cost[m]

        # we pretend the fastest free person could do every wheel that's left
        # the real time can only be the same or longer, so this guess is never too high
        return r * cheapest + RELEASE_TIME

    # @author Jessamine Magalona
    # @task copies the state and moves the clock forward by the action's time
    # @param s - the PitState we're in now, cost - how many seconds the action takes
    # @output the new PitState
    def next_state(self, s, cost):
        s2 = copy_state(s)
        # move the clock forward
        s2.elapsed = round(s.elapsed + cost, 3)
        # once the clock gets to the time the traffic clears, the lane is clear
        s2.lane_clear = s2.elapsed >= self.params.lane_free_at
        return s2


# @author Jessamine Magalona
# @task runs UCS or A* with the AIPython searcher and saves the numbers for our results table
# @lab Lab 3C - run_search()
# @param params - PitParams, algo - "astar" or "ucs", start - the PitState to start from (None = coming into the pit lane), wheel_cost - {member: seconds}, or None for the best case
# @output {algo, found, path, cost, expanded, runtime_ms}
def run_search(params, algo="astar", start=None, wheel_cost=None):
    # A* uses the heuristic and UCS doesn't
    if algo == "astar":
        use_heuristic = True
    else:
        use_heuristic = False

    problem = PitStopProblem(params, start, wheel_cost, use_heuristic)
    searcher = SearcherMPP(problem)

    # time just the search, for the runtime in our results table
    t0 = time.perf_counter()
    # this gives back None if there's no answer
    path = searcher.search()
    runtime_ms = (time.perf_counter() - t0) * 1000

    # everything our results table needs, all in one dictionary
    result = {"algo": algo, "found": path is not None, "path": path, "cost": None,
              "expanded": searcher.num_expanded, "runtime_ms": round(runtime_ms, 3)}
    # only fill in the cost if we found a path
    if path is not None:
        result["cost"] = round(path.cost, 3)
    return result
