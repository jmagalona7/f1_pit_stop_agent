''' Uncertainity - what can go wrong during a wheel change, how likely it is and what the agent
                   remembers about each crew member.
                - Assumptions for the wheel changes - normal, stuck, slow
    Memory counts each crew member's past results. The more often someone has been slow, the higher
    the change of being slow next time.
'''
# The starting chance of each result, and the extra seconds each one adds.
PRIOR = {"normal": 0.88, "slow": 0.10, "stuck": 0.02}
DELAY = {"normal": 0.0, "slow": 0.6, "stuck": 2.5}

# The starting chances count like 10 made-up past wheel changes, so one bad
# result doesn't make someone look terrible straight away.
K = 10


class Memory(object):
    """Remembers each crew member's past results and who worked recent stops."""

    # @author Mackenzie Mann
    # @task Creates the memory, optionally filled with a scenario's past results.
    # @param history - {member: {"normal": n, "slow": n, "stuck": n}} or None
    # @output None
    def __init__(self, history=None):
        self.outcomes = {}      # e.g. {0: {"normal": 5, "slow": 1, "stuck": 0}}
        self.recent = []        # who worked each recent stop, e.g. [[0, 1, 2, 3]]
        if history is not None:
            for member in history:
                self.outcomes[member] = {"normal": 0, "slow": 0, "stuck": 0}
                for result in history[member]:
                    self.outcomes[member][result] = history[member][result]

    # @author Mackenzie Mann
    # @task Looks up one member's past result counts.
    # @param member - crew id
    # @output {"normal": n, "slow": n, "stuck": n}, all 0 if they have no history
    def counts(self, member):
        if member in self.outcomes:
            return self.outcomes[member]
        return {"normal": 0, "slow": 0, "stuck": 0}

    # @author Mackenzie Mann
    # @task Saves one wheel result (the monitor calls this after every wheel).
    # @param member - crew id
    # @param result - "normal", "slow" or "stuck"
    # @output None
    def record(self, member, result):
        if member not in self.outcomes:
            self.outcomes[member] = {"normal": 0, "slow": 0, "stuck": 0}
        self.outcomes[member][result] += 1

    # @author Mackenzie Mann
    # @task Saves who worked this stop. Only the last 20 stops are kept.
    # @param members - list of crew ids
    # @output None
    def end_stop(self, members):
        self.recent.append(members)
        if len(self.recent) > 20:
            self.recent.pop(0)          # drop the oldest stop

    # @author Mackenzie Mann
    # @task Counts how many recent stops each member worked (used for fairness, S3).
    # @param none
    # @output {member: number of stops}
    def recent_uses(self):
        uses = {}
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
# @param counts - {"normal": n, "slow": n, "stuck": n} from memory
# @output {"normal": chance, "slow": chance, "stuck": chance}
def member_probs(counts):
    total = counts.get("normal", 0) + counts.get("slow", 0) + counts.get("stuck", 0)
    probs = {}
    for result in PRIOR:
        probs[result] = (counts.get(result, 0) + K * PRIOR[result]) / (total + K)
    return probs


# @author Mackenzie Mann
# @task Expected extra time for one wheel: 0.6 x chance of slow + 2.5 x chance of stuck.
#       With the starting chances this is 0.6 x 0.10 + 2.5 x 0.02 = 0.11 s.
# @param probs - {"normal": chance, "slow": chance, "stuck": chance}
# @output seconds
def expected_delay(probs):
    return DELAY["slow"] * probs["slow"] + DELAY["stuck"] * probs["stuck"]


# @author Mackenzie Mann
# @task Wheel time for each member, handed to the search.
#       Mode "B" (best case) = 0.4 x speed factor.
#       Mode "E" (expected)  = 0.4 x speed factor + their expected delay.
# @param params - PitParams
# @param memory - Memory
# @param mode - "E" or "B"
# @output {member: seconds}
def wheel_costs(params, memory, mode="E"):
    costs = {}
    for member in params.speed_factors:
        cost = 0.4 * params.speed_factors[member]
        if mode == "E":
            cost = cost + expected_delay(member_probs(memory.counts(member)))
        costs[member] = round(cost, 3)
    return costs


# @author Mackenzie Mann
# @task Adds up the expected delay of every wheel change in a plan.
# @param plan - list of Steps
# @param memory - Memory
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
# @param options - list of {"name", "best", "expected", "mode"}
# @output {best_case_pick, expected_pick, expected_pick_mode, options}
def choose(options):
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
# @param name - option name
# @param speed_factor - the member's speed factor
# @param probs - the member's chances
# @output {"name", "best", "expected"}
def option_for_member(name, speed_factor, probs):
    best = round(0.4 * speed_factor, 3)
    expected = round(best + expected_delay(probs), 3)
    return {"name": name, "best": best, "expected": expected}


# @author Mackenzie Mann
# @task Picks normal, slow or stuck at random using the chances.
#       Pick a random number from 0 to 1: below 0.88 is normal, the next 0.10 is
#       slow, and the rest is stuck.
# @param probs - {"normal": chance, "slow": chance, "stuck": chance}
# @param rng - random.Random with a fixed seed (so runs repeat)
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
# @param result - the wheel's result
# @param projected - how long the stop now looks like it will take (s)
# @param max_time - the time limit (s), or None if there isn't one
# @param already_over - True if going over the limit was already reported
# @output (True or False, reason)
def should_replan(result, projected, max_time, already_over=False):
    if result == "stuck":
        return True, "stuck wheel nut (+2.5 s)"
    if max_time is not None and projected > max_time and not already_over:
        return True, f"projected stationary time {projected:.2f}s is over the {max_time:.2f}s limit"
    return False, ""

