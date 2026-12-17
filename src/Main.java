package edu.f1;

import javafx.application.Application;
import javafx.application.Platform;
import javafx.scene.Scene;
import javafx.scene.control.Label;
import javafx.scene.control.Button;
import javafx.scene.control.ComboBox;
import javafx.scene.control.TextArea;
import javafx.scene.layout.VBox;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.stage.Stage;

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.List;

/*
 * User interface for the F1 Pit Stop Agent.
 * The window is written in JavaFX, but the agent itself is in Python.
 * When RUN PIT STOP is clicked, this window starts the Python file src/run_from_ui.py with the dropdown choices, it will read everything it prints,
 * and then it will put information into the different panels on the screen.
 * The window always shows the same results from the same Pit Organizer that main.py uses (which is the output ran in the terminal).
 */
public class Main extends Application {

    // Status panels which get filled in with the agent's results after each run
    private Label carInfo;
    private Label crewInfo;
    private Label agentInfo;

    // this is where the comparison table, the plan and the decision trace are shown
    private TextArea output;

    // The dropdowns
    private ComboBox<String> scenarioBox;
    private ComboBox<String> algorithmBox;
    private ComboBox<String> modeBox;
    private ComboBox<String> eventBox;

    private Button runButton;

    // text shown before anything has been run and after the Reset button is hit 
    private static final String CAR_START =
        "Weather: -\n" + "Pit Lane: -\n" + "Debris: -\n" + "Brakes: -";
    private static final String CREW_START =
        "Ready Members: -\n" + "Tire Compound: -\n" + "Tires in Stock: -";
    private static final String AGENT_START =
        "Coordinator: Waiting\n" +
        "Search: Ready\n" +
        "Planner: Ready\n" +
        "Constraint Checker: Ready\n" +
        "Uncertainty Handler: Ready";
    private static final String OUTPUT_START =
        "Choose a scenario, algorithm, cost mode and event, then click RUN PIT STOP.";

    // @author John Wagner
    // @task Builds the window (title, dropdowns, the three status panels, buttons and results box)
    // @param stage - the window JavaFX gives us
    // @output None
    @Override
    public void start(Stage stage) {

        // main title
        Label title = new Label("F1 PIT WALL");

        title.setStyle(
            "-fx-font-size: 30px;" +
            "-fx-font-weight: bold;" +
            "-fx-text-fill: white;"
        );

        Label subtitle = new Label(
            "HIERARCHICAL PIT STOP MANAGEMENT SYSTEM"
        );

        subtitle.setStyle(
            "-fx-text-fill: lightgray;" +
            "-fx-font-size: 12px;"
        );

        // dropdowns - the inputs the agent is run with
        scenarioBox = new ComboBox<String>();
        scenarioBox.getItems().addAll(
            "S1 - Baseline",
            "S2 - Debris",
            "S3 - 1.5s limit (impossible)",
            "S4 - Rain",
            "S5 - Lane traffic",
            "S6 - Stuck nut",
            "S7 - Three crew",
            "S8 - Memory",
            "S9 - No intermediates"
        );
        scenarioBox.setValue("S1 - Baseline");

        algorithmBox = new ComboBox<String>();
        algorithmBox.getItems().addAll("A*", "UCS");
        algorithmBox.setValue("A*");

        modeBox = new ComboBox<String>();
        modeBox.getItems().addAll("E - Expected cost", "B - Best case");
        modeBox.setValue("E - Expected cost");

        eventBox = new ComboBox<String>();
        eventBox.getItems().addAll(
            "Scenario default",
            "Random",
            "Stuck nut FR",
            "Slow wheel RL",
            "All normal"
        );
        eventBox.setValue("Scenario default");

        HBox choices = new HBox(20);
        choices.getChildren().addAll(
            createChoice("SCENARIO", scenarioBox),
            createChoice("ALGORITHM", algorithmBox),
            createChoice("COST MODE", modeBox),
            createChoice("EVENT", eventBox)
        );
        choices.setAlignment(Pos.CENTER);

        // Vehicle information
        Label carStatus = new Label("CAR STATUS");
        carInfo = new Label(CAR_START);

        // Crew information
        Label crewStatus = new Label("CREW STATUS");
        crewInfo = new Label(CREW_START);

        // Agent information
        Label agentStatus = new Label("AGENT STATUS");
        agentInfo = new Label(AGENT_START);

        // Run button - runs the agent in Python
        runButton = new Button("RUN PIT STOP");

        runButton.setOnAction(event -> runPitStop());

        // Reset button
        Button resetButton = new Button("RESET");

        resetButton.setOnAction(event -> {
            carInfo.setText(CAR_START);
            crewInfo.setText(CREW_START);
            agentInfo.setText(AGENT_START);
            output.setText(OUTPUT_START);
        });

        // information panels
        VBox carPanel = createPanel(carStatus, carInfo);
        VBox crewPanel = createPanel(crewStatus, crewInfo);
        VBox agentPanel = createPanel(agentStatus, agentInfo);

        // arrange the panels horizontally
        HBox panels = new HBox(20);
        panels.getChildren().addAll(
            carPanel, crewPanel, agentPanel
        );

        panels.setAlignment(Pos.CENTER);

        // arrange buttons
        HBox buttons = new HBox(15);
        buttons.getChildren().addAll(
            runButton, resetButton
        );

        buttons.setAlignment(Pos.CENTER);

        // output box includes the comparison table, plan, what happened, and the decision trace
        output = new TextArea(OUTPUT_START);
        output.setEditable(false);
        output.setWrapText(false);
        output.setStyle(
            "-fx-control-inner-background: #292d36;" +
            "-fx-text-fill: white;" +
            "-fx-font-family: 'monospace';" +
            "-fx-font-size: 12px;"
        );
        VBox.setVgrow(output, Priority.ALWAYS);

        // the main layout
        VBox mainLayout = new VBox(20);

        mainLayout.setPadding(new Insets(30));

        mainLayout.setAlignment(Pos.TOP_CENTER);

        mainLayout.getChildren().addAll(
            title,
            subtitle,
            choices,
            panels,
            buttons,
            output
        );

        mainLayout.setStyle(
            "-fx-background-color: #17191f;"
        );

        // Create scene
        Scene scene = new Scene(mainLayout, 1200, 850);

        // Display application
        stage.setTitle("F1 Pit Stop Agent");

        stage.setScene(scene);

        stage.show();
    }

    // @author John Wagner
    // @task Reads the dropdowns and runs the agent in the background so the window won't freeze
    // @param none
    // @output None
    private void runPitStop() {

        // turns the dropdown text into the words that the python file will take 
        String scenario = scenarioBox.getValue().split(" ")[0];     
        String algorithm;
        if (algorithmBox.getValue().equals("UCS"))
        {
            algorithm = "ucs";
        } 
        else
        {
            algorithm = "astar";
        }
        String mode = modeBox.getValue().substring(0, 1);            
        String event = eventCode(eventBox.getValue());

        // showing that it's working - so the user knows its running
        agentInfo.setText(
            "Coordinator: Processing Request\n" +
            "Search: Running\n" +
            "Planner: Waiting\n" +
            "Constraint Checker: Waiting\n" +
            "Uncertainty Handler: Waiting"
        );
        output.setText("Running " + scenario + " ...");
        runButton.setDisable(true);

        // running python in the background so the window wont freeze at all
        // then put the results on screen - JavaFX must update on its own when implementing this 
        Thread worker = new Thread(() -> {
            String result = runAgent(scenario, algorithm, mode, event);
            Platform.runLater(() -> {
                showResult(result);
                runButton.setDisable(false);
            });
        });
        worker.setDaemon(true);
        worker.start();
    }

    // @author John Wagner
    // @task Puts each part of the agent's output into its panel and the results box
    // @param result - everything the Python agent printed
    // @output None
    private void showResult(String result) {

        // if the markers are missing, python didn't run properly so show the message
        if (!result.contains("#REPORT")) {
            agentInfo.setText("Coordinator: Error\n(see the message below)");
            output.setText(result);
            return;
        }

        carInfo.setText(section(result, "CAR"));
        crewInfo.setText(section(result, "CREW"));
        agentInfo.setText(section(result, "AGENT"));
        output.setText(
            "UCS vs A* on this stop\n" +
            section(result, "COMPARE") + "\n\n" +
            section(result, "REPORT") + "\n\n" +
            section(result, "TRACE")
        );
    }

    // @author John Wagner
    // @task Turns the event dropdown text into the word the Python file expects
    // @param choice - the dropdown text
    // @output "default", "random", "stuck_FR", "slow_RL" or "normal"
    static String eventCode(String choice) {
        if (choice.equals("Random")) {
            return "random";
        }
        if (choice.equals("Stuck nut FR")) {
            return "stuck_FR";
        }
        if (choice.equals("Slow wheel RL")) {
            return "slow_RL";
        }
        if (choice.equals("All normal")) {
            return "normal";
        }
        return "default";
    }

    // @author John Wagner
    // @task starts the Python agent (src/run_from_ui.py) with the choices and returns what it printed
    // @param scenario - e.g. "S6", algorithm - "astar" or "ucs", mode - "E" or "B", event - event code
    // @output everything Python printed, as text
    static String runAgent(String scenario, String algorithm, String mode, String event) {

        File root = findProjectRoot();
        if (root == null) {
            return "Could not find src/run_from_ui.py.\n" +
                   "Run the window from the project folder (the one that holds src/ and results/).";
        }

        // windows calls Python "python" and mac and Linux call it  python3
        String python = "python3";
        if (System.getProperty("os.name").toLowerCase().startsWith("windows")) {
            python = "python";
        }

        List<String> command = new ArrayList<String>();
        command.add(python);
        command.add("src" + File.separator + "run_from_ui.py");
        command.add(scenario);
        command.add(algorithm);
        command.add(mode);
        command.add(event);

        StringBuilder text = new StringBuilder();
        try {
            ProcessBuilder builder = new ProcessBuilder(command);
            builder.directory(root);
            //showing the python errors too 
            builder.redirectErrorStream(true);      
            Process process = builder.start();

            BufferedReader reader = new BufferedReader(
                new InputStreamReader(process.getInputStream())
            );
            String line = reader.readLine();
            while (line != null) {
                text.append(line).append("\n");
                line = reader.readLine();
            }
            reader.close();
            process.waitFor();
        } catch (Exception e) {
            return "Could not start Python (" + e.getMessage() + ").\n" +
                   "Make sure Python 3 is installed and '" + python + "' works in a terminal.";
        }
        return text.toString();
    }

    // @author John Wagner
    // @task Finds the project folder (src/run_from_ui.py in it), starting where the program was run from and going up a few folders
    // @param none
    // @output the project folder, or null if it can't be found
    static File findProjectRoot() {
        File dir = new File(System.getProperty("user.dir")).getAbsoluteFile();
        for (int i = 0; i < 5 && dir != null; i++) {
            if (new File(dir, "src" + File.separator + "run_from_ui.py").exists()) {
                return dir;
            }
            dir = dir.getParentFile();
        }
        return null;
    }

    // @author John Wagner
    // @task Returns the lines between #NAME and the next marker line
    // @param text - the agent's output, name - section name like CAR
    // @output that section's text
    static String section(String text, String name) {
        StringBuilder part = new StringBuilder();
        boolean inside = false;
        for (String line : text.split("\n")) {
            if (line.equals("#CAR") || line.equals("#CREW") || line.equals("#AGENT") ||
                line.equals("#COMPARE") || line.equals("#REPORT") || line.equals("#TRACE")) {
                inside = line.equals("#" + name);
                continue;
            }
            if (inside) {
                part.append(line).append("\n");
            }
        }
        return part.toString().trim();
    }

    // @author John Wagner
    // @task Creates a labelled dropdown
    // @param heading - label text, box - the dropdown
    // @output a VBox with the label above the dropdown
    private VBox createChoice(String heading, ComboBox<String> box) {

        Label label = new Label(heading);
        label.setStyle(
            "-fx-text-fill: lightgray;" +
            "-fx-font-size: 12px;" +
            "-fx-font-weight: bold;"
        );

        box.setPrefWidth(220);

        VBox choice = new VBox(5);
        choice.getChildren().addAll(label, box);
        return choice;
    }

    // @author John Wagner
    // @task Creates an information panel
    // @param heading - panel title, information - panel text
    // @output the panel
    private VBox createPanel(Label heading, Label information) {

        heading.setStyle(
            "-fx-text-fill: white;" +
            "-fx-font-size: 18px;" +
            "-fx-font-weight: bold;"
        );

        information.setStyle(
            "-fx-text-fill: lightgray;" +
            "-fx-font-size: 14px;"
        );
        information.setWrapText(true);

        VBox panel = new VBox(15);

        panel.setPadding(new Insets(20));

        panel.setPrefWidth(340);

        panel.setPrefHeight(230);

        panel.setAlignment(Pos.TOP_LEFT);

        panel.setStyle(
            "-fx-background-color: #292d36;" +
            "-fx-background-radius: 10;"
        );

        panel.getChildren().addAll(
            heading,
            information
        );

        return panel;
    }

    // @author John Wagner
    // @task Starts the JavaFX window
    // @param args - command-line words 
    // @output None
    public static void main(String[] args) {

        launch(args);

    }
}

