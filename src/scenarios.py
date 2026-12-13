''' Testing the Scenarios S1 to S9

    Every scenario is the baseline stop (S1) with one or two things changed, so it's
    easy to see what each one tests. The random stops for the experiments use a
    fixed seed, so they come out the same every run.
'''

import random

from pit_state import PitParams, make_crew
from uncertainty import Memory

# Speed factors from the design's worked trace (members 0 to 5, lower = faster).
FACTORS = {0: 0.9, 1: 1.0, 2: 1.1, 3: 1.2, 4: 1.3, 5: 1.4}

# Scripted wheel results, so a demo shows the same thing every time.
ALL_NORMAL = {"FL": "normal", "FR": "normal", "RL": "normal", "RR": "normal"}
STUCK_FR = {"FL": "normal", "FR": "stuck", "RL": "normal", "RR": "normal"}

SCENARIO_IDS = ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9"]

NAMES = {
    "S1": "Baseline: four Mediums, dry, no debris, lane clear",
    "S2": "Debris at the right-front",
    "S3": "Impossible request: out in under 1.5 seconds",
    "S4": "Rain: four Intermediates, one set in stock",
    "S5": "Pit-lane traffic: lane clear at 3.5s",
    "S6": "Stuck wheel nut on the front-right (debris, 5.0s limit)",
    "S7": "Only three crew members ready",
    "S8": "Memory: the fastest member has a history of slow stops",
    "S9": "Rain but no Intermediates in stock",
}

# What each scenario SHOULD do - main.py prints this next to the real result so
# you can check them against each other.
EXPECTED = {
    "S1": "GO. Best-case stationary 2.28s (total 3.28s).",
    "S2": "GO. clear_debris before raise_car; 3.08s stationary (total 4.08s), 8 actions.",
    "S3": "NO-GO. Best possible stationary time 2.28s is reported.",
    "S4": "GO. Wet-track rule H6 passes; 2.28s best case.",
    "S5": "GO. One 0.52s hold (2.98s to 3.50s), released at 3.80s.",
    "S6": "GO with 1 replan. Stuck nut adds 2.5s; total 6.58s (5.58s stationary), "
          "over the 5.0s limit.",
    "S7": "NO-GO. Hard constraint H5 needs four ready members.",
    "S8": "Best-case rule would use member 0; expected-cost rule uses member 4 instead.",
    "S9": "NO-GO. Hard constraint H6 (wet track needs intermediates in stock).",
}


# @author John Wagner
# @task Builds scenario S1..S9: starts from the baseline stop and changes a few inputs.
# @lab Learned from Lab 4.2 / Lab 4.3 main() - run the same agent on a normal case and then on a changed case (like a machine offline or a road closed)
# @param sid - scenario id, e.g. "S6"
# @output (request, params, events, memory, name, expected)
def load_scenario(sid):
    # Every scenario starts as the plain baseline stop (S1)...
    request = {"tire_compound": "medium", "tires_to_change": 4}
    # dict(FACTORS) makes a copy, so one scenario can't change another's crew.
    params = PitParams(dict(FACTORS))
    events = {}                             # scripted wheel outcomes (none = random)
    history = {}                            # past outcome counts for memory

    # ...and then changes just the one or two things it is testing.
    if sid == "S2":
        params.debris_present = True            # debris in the box
    elif sid == "S3":
        params.max_time = 1.5                   # impossible time limit
    elif sid == "S4":
        params.rain = True                      # wet track, asks for intermediates
        request["tire_compound"] = "intermediate"
    elif sid == "S5":
        params.lane_free_at = 3.5               # traffic until 3.5s
    elif sid == "S6":
        params.debris_present = True            # debris + limit + a stuck nut on FR
        params.max_time = 5.0
        events = dict(STUCK_FR)
    elif sid == "S7":
        params.ready = (0, 1, 2)                # only three crew ready
    elif sid == "S8":
        events = dict(ALL_NORMAL)               # member 0 has been slow 10 times before
        history = {0: {"normal": 0, "slow": 10, "stuck": 0}}
    elif sid == "S9":
        params.rain = True                      # rain but no intermediates in stock
        params.tires = {"medium": 2, "intermediate": 0}
        request["tire_compound"] = "intermediate"

    return request, params, events, Memory(history), NAMES[sid], EXPECTED[sid]


# @author John Wagner
# @task Makes one random stop for the experiments.
# @lab Learned from the Phase 3 rubric (fixed seeds) and Lab 3C's experiments (run the searches on many problems)
# @param rng - random.Random with a fixed seed
# @output (request, params)
def random_stop(rng):
    # Random crew speeds, debris about 30% of the time, traffic about a third of the time.
    params = PitParams(make_crew(rng.randint(0, 1000000)))
    params.debris_present = rng.random() < 0.3
    if rng.random() < 1 / 3:
        params.lane_free_at = round(rng.uniform(2.5, 4.5), 2)
    request = {"tire_compound": "medium", "tires_to_change": 4}
    return request, params


# @author John Wagner
# @task Makes n random stops with one seeded generator, so they repeat every run.
# @lab Learned from the Phase 3 rubric - fixed seeds make results repeatable
# @param n - number of stops, seed - random seed
# @output list of (request, params)
def random_stops(n=50, seed=42):
    # One generator for all the stops: same seed -> same 50 stops every time.
    rng = random.Random(seed)
    stops = []
    for i in range(n):
        stops.append(random_stop(rng))
    return stops




