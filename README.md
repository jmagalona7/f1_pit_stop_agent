# F1 Pit Stop Agent

## Installation

1. Download the repository: on GitHub click Code -> Download Zip and unzip it. 
2. Ensure Python 3 is installed on your computer. 
3. Install a Java JDK if 'javac -version' does not print a version.
4. Download the JavaFX SDK from gluonhq.com/products/javafx for your operating system (macOS = aarch64) and unzip it.
5. On macOS, unblock JavaFX once: 'xattr -dr com.apple.quarantine PATH/javafx-sdk-25.0.5.1'

## Dependencies

- Python 3 : no extra packages are needed.
- Java JDK 21 or newer: for the window.
- JavaFX SDK: the same version number as your Java, for the window.

## Command examples

Open a terminal in the main project folder (the folder that contains the /src, /tests /results) before running the commands below.

- On Windows, use 'python' instead of 'python3'.

'''
python3 tests/test_agent.py
python3 src/main.py
python3 src/run_experiments.py
python3 src/run_from_ui.py S6 astar E default
'''

To open the window/UI (the unzipped JAVAFX should be in the same place as your project folder) runs these two commands:

- This means if your project is on your Desktop the unzipped file should also be in your Desktop. 

'''
javac --module-path ../javafx-sdk-25.0.5.1/lib --add-modules javafx.controls -d out src/Main.java
'''

'''
java --module-path ../javafx-sdk-25.0.5.1/lib --add-modules javafx.controls -cp out edu.f1.Main
'''

## Program inputs

| Input | Values |
|-------|--------|
| Scenario | S1–S9 (see 'scenarios/scenarios.md') |
| Algorithm | 'astar' (A\*) or 'ucs' (UCS) |
| Cost mode | 'E' (expected cost, uses each crew member's chance of a slow or stuck wheel) or 'B' (best case) |
| Event | 'default' (the scenario's own), 'random', 'stuck_FR', 'slow_RL' or 'normal' |

In the window these are the four dropdowns. In the terminal they are the four words after 'run_from_ui.py', in that same order.

## Expected outputs

| Command | Expected output |
|---------|-----------------|
| 'python3 tests/test_agent.py' | 'All 22 tests passed' |
| 'python3 src/main.py' | S1 released at 3.28s (2.28s stationary); S3 NO-GO, best possible 2.28s; S6 1 replan, released at 6.58s (5.58s stationary) |
| 'python3 src/run_experiments.py' | three tables, then 'Saved to results/results.txt' |
| Window/UI, RUN PIT STOP | the panels and results box filled with the agent's results |

| Scenario | Result |
|----------|--------|
| S1 Baseline | GO, 2.28s stationary (3.28s total) |
| S2 Debris | GO, 3.08s stationary, 8 actions |
| S3 1.5s limit | NO-GO, best possible stationary time 2.28s |
| S4 Rain | GO, 2.28s stationary |
| S5 Lane traffic | GO, one 0.52s hold, released at 3.80s |
| S6 Stuck nut | GO with 1 replan, 6.58s total (5.58s stationary), warning over the 5.0s limit |
| S7 Three crew | NO-GO, hard constraint H5 |
| S8 Memory | Mode B uses member 0, mode E avoids member 0 |
| S9 No intermediates | NO-GO, hard constraint H6 |

## Known issues

- The four wheel changes are modelled one after another, while a real crew changes all of the wheels at the same time.
- The fairness score (soft constraint S3) is calculated and shown, but it doesn't change which plan is chosen.
- The outcome chances (88% normal, 10% slow, 2% stuck) are assumptions, not real F1 data.
- Runtimes will be slightly different every run on every computer. Costs, States Explored, and Plans are always the same. 
- The window needs the JavaFX SDK. It can't be shown in GitHub Codespaces.
- The window calls 'python3' (macOS) or 'python' (Windows), so Python must work from a terminal under that name.
