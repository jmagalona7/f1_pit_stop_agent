''' Uncertainty - what can go wrong during a wheel change, how likely it is and what the agent
                   remembers about each crew member.
                - Assumptions for the wheel changes - normal, stuck, slow
    Memory counts each crew member's past results. The more often someone has been slow, the higher
    the chance of being slow next time.
'''
# The starting chance of each result, and the extra seconds each one adds.
# (88% of wheel changes go normally, 10% are a bit slow, 2% get a stuck nut.)
PRIOR = {"normal": 0.88, "slow": 0.10, "stuck": 0.02}
DELAY = {"normal": 0.0, "slow": 0.6, "stuck": 2.5}

# The starting chances count like 10 made-up past wheel changes, so one bad
# result doesn't make someone look terrible straight away.
K = 10


class Memory(object):
    """Remembers each crew member's past results and who worked recent stops."""

    # @author Mackenzie Mann
    # @task Creates the memory, optionally filled with a scenario's past results.
    # @lab Learned from Lab 2 - the AdaptiveTopLayer keeps a dictionary of past failures as its memory
    # @param history - {member: {"normal": n, "slow": n, "stuck": n}} or None
    # @output None
    def __init__(self, history=None):
        self.outcomes = {}      # e.g. {0: {"normal": 5, "slow": 1, "stuck": 0}}
        self.recent = []        # who worked each recent stop, e.g. [[0, 1, 2, 3]]
        # If the scenario gives us a history, copy each member's counts in.
        if history is not None:
            for member in history:
                self.outcomes[member] = {"normal": 0, "slow": 0, "stuck": 0}
                for result in history[member]:
                    self.outcomes[member][result] = history[member][result]

    # @author Mackenzie Mann
    # @task Looks up one member's past result counts.
    # @lab Not from a lab - a simple dictionary lookup with a default
    # @param member - crew id
    # @output {"normal": n, "slow": n, "stuck": n}, all 0 if they have no history
    def counts(self, member):
        if member in self.outcomes:
            return self.outcomes[member]
        # Someone we've never seen before: no results yet.
        return {"normal": 0, "slow": 0, "stuck": 0}

    # @author Mackenzie Mann
    # @task Saves one wheel result (the monitor calls this after every wheel).
    # @lab Learned from Lab 2 - record_failure() adds one to a count each time something happens
    # @param member - crew id, result - "normal", "slow" or "stuck"
    # @output None
    def record(self, member, result):
        # First result for this person? Start their counts at 0.
        if member not in self.outcomes:
            self.outcomes[member] = {"normal": 0, "slow": 0, "stuck": 0}
        self.outcomes[member][result] += 1

    # @author Mackenzie Mann
    # @task Saves who worked this stop. Only the last 20 stops are kept.
    # @lab Not from a lab - our own fairness memory from the design (S3)
    # @param members - list of crew ids
    # @output None
    def end_stop(self, members):
        self.recent.append(members)
        if len(self.recent) > 20:
            self.recent.pop(0)          # drop the oldest stop

    # @author Mackenzie Mann
    # @task Counts how many recent stops each member worked (used for fairness, S3).
    # @lab Learned from Lab 2 - counting into a dictionary the same way record_failure() does
    # @param none
    # @output {member: number of stops}
    def recent_uses(self):
        uses = {}
        # Go through each saved stop, and each person who worked it, and count them.
        for stop in self.recent:
            for member in stop:
                if member in uses:
                    uses[member] += 1
                else:
                    uses[member] = 1
        return uses


# @author Mackenzie Mann
# @task Works out one member's chance of normal / slow / stuck.
#       chance = (times it happened + 10 x starting chance) / (wheels done + 10)
#       Example: 5 slow out of 5 -> (5 + 10 x 0.10) / (5 + 10) = 0.40
# @lab Not from a lab - our own probability model from the design (counts from memory blended with the starting chances)
# @param counts - {"normal": n, "slow": n, "stuck": n} from memory
# @output {"normal": chance, "slow": chance, "stuck": chance}
def member_probs(counts):
    # How many wheels this person has done in total.
    total = counts.get("normal", 0) + counts.get("slow", 0) + counts.get("stuck", 0)
    probs = {}
    # With no history, this gives back the starting chances exactly. The more
    # history someone has, the more their real results count.
    for result in PRIOR:
        probs[result] = (counts.get(result, 0) + K * PRIOR[result]) / (total + K)
    return probs


# @author Mackenzie Mann
# @task Expected extra time for one wheel: 0.6 x chance of slow + 2.5 x chance of stuck.
#       With the starting chances this is 0.6 x 0.10 + 2.5 x 0.02 = 0.11 s.
# @lab Not from a lab - expected value (chance x cost, added up) from the design
# @param probs - {"normal": chance, "slow": chance, "stuck": chance}
# @output seconds
def expected_delay(probs):
    # A normal wheel adds nothing, so only slow and stuck count.
    return DELAY["slow"] * probs["slow"] + DELAY["stuck"] * probs["stuck"]


# @author Mackenzie Mann
# @task Wheel time for each member, handed to the search.
#       Mode "B" (best case) = 0.4 x speed factor.
#       Mode "E" (expected)  = 0.4 x speed factor + their expected delay.
# @lab Not from a lab - these become the arc costs the search uses (like the weighted edges in Lab 3B)
# @param params - PitParams, memory - Memory, mode - "E" or "B"
# @output {member: seconds}
def wheel_costs(params, memory, mode="E"):
    costs = {}
    for member in params.speed_factors:
        # Best-case time first...
        cost = 0.4 * params.speed_factors[member]
        # ...then in expected mode, add how much they usually lose to slow/stuck wheels.
        if mode == "E":
            cost = cost + expected_delay(member_probs(memory.counts(member)))
        costs[member] = round(cost, 3)
    return costs


# @author Mackenzie Mann
# @task Adds up the expected delay of every wheel change in a plan.
# @lab Not from a lab - adds up expected_delay() over the plan
# @param plan - list of Steps, memory - Memory
# @output seconds
def expected_plan_delay(plan, memory):
    total = 0.0
    for step in plan:
        if step.action == "change_wheel":
            total = total + expected_delay(member_probs(memory.counts(step.member)))
    return round(total, 3)


# @author Mackenzie Mann
# @task Compares the options two ways: lowest best-case time, and lowest
#       expected time. The agent goes with the expected time.
# @lab Learned from Lab 4.2 next_patient() - go through the options and keep the one with the smallest value
# @param options - list of {"name", "best", "expected", "mode"}
# @output {best_case_pick, expected_pick, expected_pick_mode, options}
def choose(options):
    # Start by assuming the first option is best in both ways, then look for better ones.
    best_pick = options[0]
    expected_pick = options[0]
    for option in options:
        if option["best"] < best_pick["best"]:
            best_pick = option
        if option["expected"] < expected_pick["expected"]:
            expected_pick = option
    return {"best_case_pick": best_pick["name"],
            "expected_pick": expected_pick["name"],
            "expected_pick_mode": expected_pick.get("mode"),
            "options": options}


# @author Mackenzie Mann
# @task Builds one option for choose(): one wheel done by one member (used in test T8).
# @lab Not from a lab - a helper for the T8 test
# @param name - option name, speed_factor - the member's speed factor, probs - the member's chances
# @output {"name", "best", "expected"}
def option_for_member(name, speed_factor, probs):
    best = round(0.4 * speed_factor, 3)
    expected = round(best + expected_delay(probs), 3)
    return {"name": name, "best": best, "expected": expected}


# @author Mackenzie Mann
# @task Picks normal, slow or stuck at random using the chances.
#       Pick a random number from 0 to 1: below 0.88 is normal, the next 0.10 is
#       slow, and the rest is stuck.
# @lab Learned from the Phase 3 rubric (fixed seeds) - random.Random(seed) gives the same "random" results every run
# @param probs - {"normal": chance, "slow": chance, "stuck": chance}, rng - random.Random with a fixed seed (so runs repeat)
# @output "normal", "slow" or "stuck"
def sample_outcome(probs, rng):
    x = rng.random()
    if x < probs["normal"]:
        return "normal"
    if x < probs["normal"] + probs["slow"]:
        return "slow"
    return "stuck"


# @author Mackenzie Mann
# @task Decides whether a new plan is needed: yes for a stuck nut, or if the
#       stop is now going over the time limit (reported only once). A slow
#       wheel on its own does not need a new plan.
# @lab Learned from Lab 2 (retry when the lower layer fails) and Lab 4.3 (a new percept makes the agent replan)
# @param result - the wheel's result, projected - how long the stop now looks like it will take (s), max_time - the time limit (s), or None if there isn't one, already_over - True if going over the limit was already reported
# @output (True or False, reason)
def should_replan(result, projected, max_time, already_over=False):
    # A stuck nut always needs a new plan.
    if result == "stuck":
        return True, "stuck wheel nut (+2.5 s)"
    # Going over the time limit gets reported once (so we don't keep replanning for it).
    if max_time is not None and projected > max_time and not already_over:
        return True, f"projected stationary time {projected:.2f}s is over the {max_time:.2f}s limit"
    # Anything else (normal or just slow): keep going with the same plan.
    return False, ""




