''' User Interface Window

    A window with round "radio" buttons for every input and two buttons (Run and
    Compare). It's built the same way AIPython builds its GUIs (like searchGUI): with
    matplotlib's RadioButtons and Button widgets. Every button calls the same
    PitOrganizer that main.py uses, so the window and the terminal always agree.
'''

import matplotlib.pyplot as plt
from matplotlib.widgets import Button, RadioButtons

from pit_state import copy_params
from scenarios import SCENARIO_IDS, ALL_NORMAL, STUCK_FR, load_scenario
from pit_organizer import PitOrganizer, compare_algorithms
from reporter import explain, trace_text, metrics_table

# Short scenario names that fit next to a radio button.
SHORT_NAMES = {"S1": "S1 baseline", "S2": "S2 debris", "S3": "S3 1.5s limit",
               "S4": "S4 rain", "S5": "S5 lane traffic", "S6": "S6 stuck nut",
               "S7": "S7 three crew", "S8": "S8 memory", "S9": "S9 no inters"}

# What each "Injected event" choice means for the four wheels.
EVENTS = {
    "none (random)": {},
    "stuck nut FR": STUCK_FR,
    "slow wheel RL": {"FL": "normal", "FR": "normal", "RL": "slow", "RR": "normal"},
    "all normal": ALL_NORMAL,
}

# The list of scenario names shown in the Scenario box, in order S1 to S9.
SCENARIO_CHOICES = []
for sid in SCENARIO_IDS:
    SCENARIO_CHOICES.append(SHORT_NAMES[sid])

# Each group of radio buttons: label -> (choices, [left, bottom, width, height] in the figure)
# The positions are fractions of the window (0 = left/bottom edge, 1 = right/top edge).
FIELDS = {
    "Scenario":       (SCENARIO_CHOICES, [0.01, 0.60, 0.14, 0.34]),
    "Tire compound":  (["medium", "intermediate"], [0.01, 0.48, 0.14, 0.08]),
    "Weather":        (["dry", "rain"], [0.01, 0.36, 0.14, 0.08]),
    "Debris in box":  (["none", "right-front"], [0.01, 0.24, 0.14, 0.08]),
    "Lane clear at (s)": (["0.0", "3.5", "5.0"], [0.16, 0.81, 0.14, 0.13]),
    "Max stationary (s)": (["none", "1.5", "3.0", "5.0"], [0.16, 0.62, 0.14, 0.15]),
    "Ready crew":     (["6", "4", "3"], [0.16, 0.45, 0.14, 0.13]),
    "Algorithm":      (["astar", "ucs"], [0.16, 0.33, 0.14, 0.08]),
    "Cost mode":      (["E", "B"], [0.16, 0.21, 0.14, 0.08]),
    "Injected event": (["none (random)", "stuck nut FR", "slow wheel RL", "all normal"],
                       [0.01, 0.06, 0.14, 0.14]),
}


class PitStopGUI(object):
    """The window. Every button calls the same PitOrganizer as main.py."""

    # @author John Wagner
    # @task Builds the window like AIPython's GUIs: matplotlib RadioButtons for each
    #       choice and Buttons for Run and Compare.
    # @lab Learned from AIPython's GUIs (searchGUI uses matplotlib Buttons) and Lab 2 (matplotlib for showing the agent)
    # @param none
    # @output None
    def __init__(self):
        self.fig = plt.figure(figsize=(14, 9))
        self.fig.canvas.manager.set_window_title("F1 Pit Stop Agent")
        # Make one box of round buttons for each choice, placed where FIELDS says.
        self.radios = {}
        for label in FIELDS:
            choices = FIELDS[label][0]
            position = FIELDS[label][1]
            ax = self.fig.add_axes(position)
            ax.set_title(label, fontsize=9, loc="left")
            # active=0 means the first choice starts selected.
            self.radios[label] = RadioButtons(ax, choices, active=0)
        # Clicking a scenario fills in all the other boxes to match it.
        self.radios["Scenario"].on_clicked(self.on_scenario_chosen)

        # The two buttons. on_clicked says which method runs when it's clicked.
        self.run_button = Button(self.fig.add_axes([0.16, 0.06, 0.14, 0.05]), "Run pit stop")
        self.run_button.on_clicked(self.run)
        self.compare_button = Button(self.fig.add_axes([0.16, 0.13, 0.14, 0.05]),
                                     "Compare UCS vs A*")
        self.compare_button.on_clicked(self.compare)

        self.out = self.fig.add_axes([0.32, 0.02, 0.67, 0.96])  # the output area
        # Start with S1's values showing and a short instruction.
        self.fill_from_scenario()
        self.show("Choose a scenario and options, then click 'Run pit stop'.")

    # ---- radio-button helpers ----------------------------------------------------
    # @author John Wagner
    # @task Reads the selected choice in one group.
    # @lab Not from a lab - matplotlib's RadioButtons keeps the clicked choice in value_selected
    # @param label - group name
    # @output selected text
    def get(self, label):
        return self.radios[label].value_selected

    # @author John Wagner
    # @task Selects a choice in one group.
    # @lab Not from a lab - matplotlib's RadioButtons picks a choice by its position with set_active()
    # @param label - group name, value - choice to select
    # @output None
    def set(self, label, value):
        choices = FIELDS[label][0]
        # Only select it if it's actually one of the choices in that box.
        if value in choices:
            self.radios[label].set_active(choices.index(value))

    # @author John Wagner
    # @task Gets the selected scenario's id.
    # @lab Not from a lab - small text helper
    # @param none
    # @output e.g. "S6"
    def scenario_id(self):
        return self.get("Scenario").split(" ")[0]          # "S6 stuck nut" -> "S6"

    # @author John Wagner
    # @task Runs when a scenario is clicked.
    # @lab Learned from AIPython's GUIs - each button gets a method that runs when it's clicked
    # @param label - clicked choice
    # @output None
    def on_scenario_chosen(self, label):
        self.fill_from_scenario()

    # @author John Wagner
    # @task Sets every choice to the selected scenario's own values.
    # @lab Not from a lab - copies the scenario's inputs into the boxes
    # @param none
    # @output None
    def fill_from_scenario(self):
        request, params, events, memory, name, expected = load_scenario(self.scenario_id())
        # Go box by box and click the choice that matches this scenario.
        self.set("Tire compound", request["tire_compound"])
        if params.rain:
            self.set("Weather", "rain")
        else:
            self.set("Weather", "dry")
        if params.debris_present:
            self.set("Debris in box", "right-front")
        else:
            self.set("Debris in box", "none")
        self.set("Lane clear at (s)", str(params.lane_free_at))
        if params.max_time is None:
            self.set("Max stationary (s)", "none")
        else:
            self.set("Max stationary (s)", str(params.max_time))
        self.set("Ready crew", str(len(params.ready)))
        # Find which event choice matches this scenario's scripted events.
        for choice in EVENTS:
            if EVENTS[choice] == events:
                self.set("Injected event", choice)

    # @author John Wagner
    # @task Loads the scenario, then applies the selected choices on top.
    # @lab Not from a lab - turns the clicked choices into the agent's inputs
    # @param none
    # @output (request, params, events, memory)
    def build_inputs(self):
        request, params, events, memory, name, expected = load_scenario(self.scenario_id())
        # Start from the scenario, then overwrite each input with what's clicked.
        request["tire_compound"] = self.get("Tire compound")
        # Work on a copy so we never change the saved scenario itself.
        params = copy_params(params)
        params.rain = (self.get("Weather") == "rain")
        params.debris_present = (self.get("Debris in box") != "none")
        # The choices are text, so turn them into numbers with float().
        params.lane_free_at = float(self.get("Lane clear at (s)"))
        if self.get("Max stationary (s)") == "none":
            params.max_time = None
        else:
            params.max_time = float(self.get("Max stationary (s)"))
        # "4 ready" means crew members 0-3 are ready, and so on.
        n_ready = int(self.get("Ready crew"))
        params.ready = (0, 1, 2, 3, 4, 5)[:n_ready]
        events = EVENTS[self.get("Injected event")]
        return request, params, events, memory

    # ---- buttons -------------------------------------------------------------------
    # @author John Wagner
    # @task Run button: runs the Pit Organizer and shows the report; prints the trace.
    # @lab Learned from AIPython's GUIs (a button runs the algorithm and redraws) - calls the same organizer as main.py
    # @param event - matplotlib click event
    # @output None
    def run(self, event):
        request, params, events, memory = self.build_inputs()
        organizer = PitOrganizer(memory, self.get("Algorithm"), self.get("Cost mode"))
        result = organizer.run(request, params, events)
        # The report goes in the window; the long trace goes to the terminal.
        self.show(explain(result) + "\n\n(Decision trace printed in the terminal.)")
        print(trace_text(result))
        print()

    # @author John Wagner
    # @task Compare button: shows the UCS vs A* table.
    # @lab Learned from Lab 3A comparison_table() - same table as the experiments, for whatever stop is clicked
    # @param event - matplotlib click event
    # @output None
    def compare(self, event):
        request, params, events, memory = self.build_inputs()
        rows = compare_algorithms(params, memory, self.get("Cost mode"))
        self.show("UCS vs A* on the same stop\n\n" + metrics_table(rows))

    # @author John Wagner
    # @task Writes text into the output area.
    # @lab Not from a lab - matplotlib text drawing
    # @param text - text to show
    # @output None
    def show(self, text):
        # Wipe the old text, hide the axis lines, write the new text, and redraw.
        self.out.clear()
        self.out.axis("off")
        self.out.text(0, 1, text, va="top", ha="left", family="monospace", fontsize=8.5,
                      wrap=True)
        self.fig.canvas.draw_idle()


# Like the labs' main(): this part only runs when you press Run on this file.
if __name__ == "__main__":
    PitStopGUI()
    plt.show()




