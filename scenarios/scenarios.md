# Scenarios

The 9 scenarios are built in 'src/scenarios.py'. 

Each one starts from the baseline stop (S1) and changes only the inputs it tests. 

## Baseline inputs (S1)

| Input | Value |
|-------|-------|
| Request | 4 tires, compound `medium` |
| Crew speed factors | member 0: 0.9, 1: 1.0, 2: 1.1, 3: 1.2, 4: 1.3, 5: 1.4 (wheel time = 0.4s × factor, so 0.36s to 0.56s) |
| Ready crew | 0, 1, 2, 3, 4, 5 |
| Weather | dry |
| Debris in the box | none |
| Pit lane clear at | 0.0s (no traffic) |
| Tires in stock | medium: 2 sets, intermediate: 1 set |
| Pit-lane speed | 78 km/h (limit 80 km/h) |
| Brake temperatures | 500°C on each wheel (safe window 200–1000°C) |
| Time limit | none |
| Memory | empty (starting chances: 88% normal, 10% slow, 2% stuck) |
| Wheel outcomes | random, seed 42 |

Action times:
- 1.0s to approach and stop
- 0.8s to clear debris
- 0.3s to raise the car
- 0.3s to lower and release it
- 0.4s × the crew member's factor per wheel

## The scenarios

| ID | Name | Change from the baseline | What it tests | Expected result |
|---|---|---|---|---|
| S1 | Baseline | none | a normal stop | GO, 2.28s stationary (3.28s total) |
| S2 | Debris | debris in the box | H7: debris cleared before raise_car | GO, 3.08s stationary (4.08s total), 8 actions |
| S3 | Impossible request | time limit 1.5s | constraint failure: the limit cannot be met | NO-GO, best possible stationary time 2.28s |
| S4 | Rain | rain, request `intermediate` | H6: wet track needs intermediates | GO, 2.28s best case |
| S5 | Lane traffic | lane clear at 3.5s | H4: no release into traffic | GO, one 0.52s hold (2.98s to 3.50s), released at 3.80s |
| S6 | Stuck nut | debris, 5.0s limit, scripted stuck nut on FR | uncertainty: event alert and replan (D5) | GO with 1 replan, 6.58s total (5.58s stationary), warning over the limit |
| S7 | Three crew | only members 0, 1, 2 ready | H5: each crew member changes one wheel | NO-GO, H5 |
| S8 | Memory | member 0 has 10 slow results in memory; all wheels scripted normal | memory changing the choice (mode B vs mode E) | mode B uses member 0; mode E avoids member 0 |
| S9 | No intermediates | rain, request `intermediate`, 0 intermediate sets | H6 with no wet tires in stock | NO-GO, H6 |

S1, S3 and S6 are the demo cases: the baseline, the constraint failure and the uncertainty case.
