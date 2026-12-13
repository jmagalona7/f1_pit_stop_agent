''' Implementation of our Search Algorithms:
      - Search A : Uniform-Cost Search (UCS) = the same searcher with heuristic h = 0
      - Search B: A* with our heuristic h(s) = r x (cheapest unused wheel cost) + 0.3

    The search looks for the cheapest (fastest) list of actions that takes the car
    from entering the pit lane to being released. Most of the work is deciding which
    crew member changes which wheel.
'''

import heapq
import math
import time

from pit_state import (WHEELS, BASE_WHEEL_TIME, APPROACH_TIME, DEBRIS_TIME, RAISE_TIME, RELEASE_TIME, initial_state,
                       copy_state, members_used, wheels_left)

# ----- copied from AIPython (Poole & Mackworth, aipython.org) -----
# Search_problem, Arc and Path come from searchProblem.py.
# FrontierPQ and SearcherMPP come from searchGeneric.py and searchMPP.py.
# AIPython spreads the searcher over three classes (Searcher -> AStarSearcher ->
# SearcherMPP); we put just the parts we use into one class. We also left out the
# display(...) lines that print the search as it runs, since we never print them.

# A search problem. PitStopProblem below fills in each method.
class Search_problem(object):

    # @author AIPython (searchProblem.py)
    # @task Returns the start node
    # @lab Got from AIPython searchProblem.py - the same Search_problem class Labs 3A, 3B and 3C build on
    # @param none
    # @output start node
    def start_node(self):
        raise NotImplementedError("start_node")

    # @author AIPython (searchProblem.py)
    # @task True if node is a goal
    # @lab Got from AIPython searchProblem.py (Labs 3A-3C)
    # @param node - a node
    # @output True or False
    def is_goal(self, node):
        raise NotImplementedError("is_goal")

    # @author AIPython (searchProblem.py)
    # @task Returns the arcs out of node
    # @lab Got from AIPython searchProblem.py (Labs 3A-3C)
    # @param node - a node
    # @output list of Arc
    def neighbors(self, node):
        raise NotImplementedError("neighbors")

    # @author AIPython (searchProblem.py)
    # @task Heuristic value of node, 0 unless a problem gives a better guess
    # @lab Got from AIPython searchProblem.py - Lab 3C shows that h = 0 turns A* into lowest-cost search
    # @param n - a node
    # @output number
    def heuristic(self, n):
        return 0


# One arc: from a node, to a node, with a cost and an action name.
class Arc(object):

    # @author AIPython (searchProblem.py)
    # @task Stores one arc
    # @lab Got from AIPython searchProblem.py - Labs 3A and 3B build their graphs out of Arcs
    # @param from_node - where the arc starts, to_node - where it ends, cost - non-negative cost, action - action name
    # @output None
    def __init__(self, from_node, to_node, cost=1, action=None):
        self.from_node = from_node
        self.to_node = to_node
        self.cost = cost
        # Lowest-cost search only works if no action has a negative cost.
        assert cost >= 0, f"Cost cannot be negative: cost={cost}"
        self.action = action


# A path: an earlier path plus one more arc, so it remembers its total cost.
class Path(object):

    # @author AIPython (searchProblem.py)
    # @task Makes a path, either just a start node or an older path plus one arc
    # @lab Got from AIPython searchProblem.py - Lab 3B's priority is path.cost, which this class keeps
    # @param initial - a node or a Path, arc - the arc added (None for a start node)
    # @output None
    def __init__(self, initial, arc=None):
        self.initial = initial
        self.arc = arc
        # The cost of a path is the cost of the shorter path before it plus this arc.
        if arc is None:
            self.cost = 0
        else:
            self.cost = initial.cost + arc.cost

    # @author AIPython (searchProblem.py)
    # @task Returns the node at the end of the path
    # @lab Got from AIPython searchProblem.py (Labs 3A-3C)
    # @param none
    # @output node
    def end(self):
        if self.arc is None:
            return self.initial
        else:
            return self.arc.to_node


# The frontier: a priority queue that always hands back the cheapest path.
class FrontierPQ(object):

    # @author AIPython (searchGeneric.py)
    # @task Makes an empty priority queue
    # @lab Got from AIPython searchGeneric.py - the FrontierPQ we used for lowest-cost search in Lab 3B (and heappush/heappop in Lab 4.2)
    # @param none
    # @output None
    def __init__(self):
        self.frontier_index = 0     # how many paths have been added
        self.frontierpq = []        # the heap of (value, index, path)

    # @author AIPython (searchGeneric.py)
    # @task True if the queue is empty
    # @lab Got from AIPython searchGeneric.py (Lab 3B)
    # @param none
    # @output True or False
    def empty(self):
        return self.frontierpq == []

    # @author AIPython (searchGeneric.py)
    # @task Adds a path with the value to minimize
    # @lab Got from AIPython searchGeneric.py (Lab 3B)
    # @param path - a Path, value - cost + heuristic
    # @output None
    def add(self, path, value):
        # The index breaks ties: when two paths have the same value, the one
        # added most recently comes out first (that's why it's negative).
        self.frontier_index += 1
        heapq.heappush(self.frontierpq, (value, -self.frontier_index, path))

    # @author AIPython (searchGeneric.py)
    # @task Removes and returns the path with the smallest value
    # @lab Got from AIPython searchGeneric.py (Lab 3B)
    # @param none
    # @output Path
    def pop(self):
        # heappop always gives back the smallest value; we only need the path.
        (_, _, path) = heapq.heappop(self.frontierpq)
        return path


# A* search with multiple-path pruning (MPP): a node already explored is skipped.
# With a heuristic of 0 this is exactly Uniform-Cost Search.
class SearcherMPP(object):

    # @author AIPython (searchGeneric.py, searchMPP.py)
    # @task Sets up the searcher with the start path on the frontier
    # @lab Got from AIPython searchMPP.py - the SearcherMPP we ran in Lab 3C
    # @param problem - a Search_problem
    # @output None
    def __init__(self, problem):
        self.problem = problem
        self.frontier = FrontierPQ()
        self.num_expanded = 0         # this becomes "states explored" in our results
        self.explored = set()         # every state we've already expanded
        self.add_to_frontier(Path(problem.start_node()))

    # @author AIPython (searchGeneric.py)
    # @task Adds a path with value = cost so far + heuristic
    # @lab Got from AIPython searchGeneric.py - f = g + h from Lab 3C (with h = 0 it is Lab 3B's g only)
    # @param path - a Path
    # @output None
    def add_to_frontier(self, path):
        value = path.cost + self.problem.heuristic(path.end())
        self.frontier.add(path, value)

    # @author AIPython (searchMPP.py)
    # @task Returns the cheapest path to a goal, or None if there is none
    # @lab Got from AIPython searchMPP.py - Lab 3C's A* with multiple-path pruning
    # @param none
    # @output Path or None
    def search(self):
        # Keep going until there's nothing left to try.
        while not self.frontier.empty():
            # Take out the path with the smallest cost + heuristic.
            self.path = self.frontier.pop()
            # Pruning: if we've already expanded this state, skip it - we got
            # there more cheaply before.
            if self.path.end() not in self.explored:
                self.explored.add(self.path.end())
                self.num_expanded += 1
                # Goal reached: this is the cheapest way to get there.
                if self.problem.is_goal(self.path.end()):
                    self.solution = self.path
                    return self.path
                else:
                    # Not the goal yet: add one new path for every legal next action.
                    neighs = self.problem.neighbors(self.path.end())
                    for arc in neighs:
                        self.add_to_frontier(Path(self.path, arc))
        # The frontier ran out without reaching the goal, so there's no solution.
        return None
# ----- end of copied AIPython code -----

# Soft constraint 2 is preferring the fastest crew member. When the car must hold for
# traffic, a slow and fast crew finish at the same time, so they both cost the same.
# An extra tiny search cost on wheel changes makes the search pick the faster crew.
# It is too small to change the reported time.
TIE_BREAK = 0.000001


'''search problem for one pit stop'''
class PitStopProblem(Search_problem):

    # @author Jessamine Magalona
    # @task sets up the pit stop as an AIPython search problem
    # @lab Learned from Labs 3A-3C - we fill in AIPython's Search_problem the same way the labs' graph problems do
    # @param params - PitParams for the stop, start - PitState to start from (None = pit-lane entry), wheel_cost - {member: seconds} per wheel change, use_heuristic - True = A*, False = UCS (h=0)
    # @output None
    def __init__(self, params, start=None, wheel_cost=None, use_heuristic=True):
        self.params = params

        # Normally we start at pit-lane entry. When the organizer replans after a
        # stuck nut, it passes in the state the car is in right now instead.
        if start is None:
            start = initial_state(params)

        self.start = start

        # If nobody gave us wheel costs, use the best case: 0.4s x each person's
        # speed factor (a factor of 0.9 -> 0.36s, 1.4 -> 0.56s).
        if wheel_cost is None:
            wheel_cost = {}
            for m in params.speed_factors:
                wheel_cost[m] = round(BASE_WHEEL_TIME * params.speed_factors[m], 3)

        self.wheel_cost = wheel_cost
        # True = A*, False = UCS. This is the ONLY difference between our two searches.
        self.use_heuristic = use_heuristic

    # @author Jessamine Magalona
    # @task Returns the state the search starts from (search_problem method)
    # @lab Learned from Labs 3A-3C - every search problem gives a start node
    # @param none
    # @output the start PitState
    def start_node(self):
        return self.start

    # @author Jessamine Magalona
    # @task Goal test from the design - the car has been released
    # @lab Learned from Labs 3A-3C - every search problem gives a goal test
    # @param state - a PitState
    # @output True if released
    def is_goal(self, state):
        # goal test - the car has been released
        return state.released

    # @author Jessamine Magalona
    # @task Lists every legal action from state s as an AIPython Arc, in the design's
    #       fixed order: approach, clear debris, raise, change wheel (wheel outer loop,
    #       member inner loop), release, or hold until the lane is clear.
    # @lab Learned from Lab 3B (neighbors are Arcs with costs) and Lab 4.3 (only legal choices: one person per task)
    # @param s - the current PitState
    # @output list of Arc(from_state, to_state, cost, action name)
    def neighbors(self, s):
        arcs = []
        used = members_used(s)     # members who already did a wheel can't do another

        # Each "if" below is one action. It's only added when its rules are met,
        # so the search can never build an illegal pit stop.

        # Car hasn't stopped yet -> the only thing to do is drive in and stop.
        if not s.car_stopped:
            s2 = self.next_state(s, APPROACH_TIME)
            s2.car_stopped = True
            arcs.append(Arc(s, s2, APPROACH_TIME, "approach_and_stop"))

        # Debris in the box -> clear it before anything else (rule H7).
        if s.car_stopped and not s.debris_clear and not s.car_up:
            s2 = self.next_state(s, DEBRIS_TIME)
            s2.debris_clear = True
            arcs.append(Arc(s, s2, DEBRIS_TIME, "clear_debris"))

        # Stopped and box clear -> we can lift the car onto the jacks.
        if s.car_stopped and s.debris_clear and not s.car_up and not s.released:
            s2 = self.next_state(s, RAISE_TIME)
            s2.car_up = True
            arcs.append(Arc(s, s2, RAISE_TIME, "raise_car"))

        # Car is up -> any free crew member can change any wheel that isn't done yet.
        # This makes one option for every (wheel, member) pair, and the search
        # works out which combination is fastest.
        if s.car_up:
            for i in range(4):                                  # wheel = outer loop
                if s.wheels_done[i] is None:
                    for m in sorted(self.params.ready):         # member = inner loop
                        if m not in used:                       # Hard constraint 5
                            cost = self.wheel_cost[m]
                            s2 = self.next_state(s, cost)
                            # Tuples can't be changed, so copy into a list, write
                            # this member's id into wheel i, and turn it back into a tuple.
                            done = list(s.wheels_done)
                            done[i] = m
                            s2.wheels_done = tuple(done)
                            action = f"change_wheel({WHEELS[i]},m{m})"
                            # The tiny TIE_BREAK makes faster people win ties (see top).
                            arcs.append(Arc(s, s2, cost * (1 + TIE_BREAK), action))

        # All four wheels done -> release the car, but only if the lane is clear (H4).
        # If traffic is still coming, the only move is to wait until it clears.
        all_done = None not in s.wheels_done
        if all_done and s.car_up and not s.released:
            if s.lane_clear:                                    # Hard constraint 4
                s2 = self.next_state(s, RELEASE_TIME)
                s2.car_up = False
                s2.released = True
                arcs.append(Arc(s, s2, RELEASE_TIME, "lower_car_and_release"))
            else:
                # Wait exactly as long as it takes for the lane to clear.
                wait = round(self.params.lane_free_at - s.elapsed, 3)
                s2 = self.next_state(s, wait)
                arcs.append(Arc(s, s2, wait, "hold"))
        return arcs

    # @author Jessamine Magalona
    # @task A* estimate of time left: wheels left x cheapest unused member + 0.3s release.
    #       Never overestimates (admissible), so A* finds the same cost as UCS.
    #       Returns 0 for UCS, and infinity if not enough crew are left.
    # @lab Learned from Lab 3C - an admissible heuristic (never too high) still finds the cheapest path, and scale 0 = UCS
    # @param s - a PitState
    # @output estimated seconds to the goal
    def heuristic(self, s):
        # UCS uses no guess at all (0). We also return 0 once we're finished.
        if not self.use_heuristic or s.released:
            return 0
        # Work out who is still free to change a wheel.
        used = members_used(s)
        unused = []
        for m in self.params.ready:
            if m not in used:
                unused.append(m)
        r = wheels_left(s)
        # More wheels left than free crew? This path can never finish, so we tell
        # A* it's "infinitely" far away and it won't bother with it.
        if r > len(unused):
            return math.inf            # not enough crew left: no solution from here
        # All wheels done: only the release is left.
        if r == 0:
            return RELEASE_TIME
        # Pretend the fastest free member could do every remaining wheel. The real
        # time can only be the same or longer, so this guess is never too high.
        cheapest = min(self.wheel_cost[m] for m in unused)
        return r * cheapest + RELEASE_TIME

    # ---- helper ----------------------------------------------------------------
    # @author Jessamine Magalona
    # @task Copies s and adds the action's time (and updates lane_clear).
    # @lab Learned from AIPython stripsForwardPlanner - an action makes a new state from a copy of the old one
    # @param s - the current PitState, cost - seconds the action takes
    # @output the new PitState
    def next_state(self, s, cost):
        s2 = copy_state(s)
        # Move the clock forward by how long this action takes.
        s2.elapsed = round(s.elapsed + cost, 3)
        # Once the clock passes the time the traffic clears, the lane is clear.
        s2.lane_clear = s2.elapsed >= self.params.lane_free_at
        return s2


# @author Jessamine Magalona
# @task Runs UCS or A* with AIPython's SearcherMPP (Lab 3C: MPP with h=0 is
#       lowest-cost search) and records the rubric's measurements.
# @lab Got from Lab 3C's run_search() - make the searcher, call search(), return a dictionary of cost, expanded and path
# @param params - PitParams, algo - "astar" or "ucs", start - PitState to start from (None = pit-lane entry), wheel_cost - {member: seconds}, or None for best case
# @output {algo, found, path, cost, expanded, runtime_ms}
def run_search(params, algo="astar", start=None, wheel_cost=None):
    # algo == "astar" is True for A* and False for UCS -- that one True/False is the
    # only difference between the two searches.
    problem = PitStopProblem(params, start, wheel_cost, algo == "astar")
    searcher = SearcherMPP(problem)          # AIPython A* + explored set
    # Time just the search itself, for the runtime column in the results table.
    t0 = time.perf_counter()
    path = searcher.search()                 # returns None when the frontier empties
    runtime_ms = (time.perf_counter() - t0) * 1000
    # Everything the rubric's results table asks for, in one dictionary.
    result = {"algo": algo, "found": path is not None, "path": path, "cost": None,
              "expanded": searcher.num_expanded, "runtime_ms": round(runtime_ms, 3)}
    # Only fill in the cost if a path was actually found.
    if path is not None:
        result["cost"] = round(path.cost, 3)
    return result
   
            

      
      
            
            
            
            
