package edu.f1;

import javafx.application.Application;
import javafx.scene.Scene;
import javafx.scene.control.Label;
import javafx.scene.control.Button;
import javafx.scene.control.ComboBox;
import javafx.scene.control.TextArea;
import javafx.scene.layout.VBox;
import javafx.scene.layout.HBox;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.stage.Stage;

import java.io.BufferedReader;
import java.io.InputStreamReader;

/*
 * The window for the F1 Pit Stop Agent
 * The agent itself is in Python, so when you click RUN PIT STOP, the window runs src/run_from_ui.py with the dropdown choices, reads what
 * it prints, and puts each part into the correct panel on the screen
 */
public class Main extends Application {

    // @author John Wagner
    // @task builds the window: title, dropdowns, the three status panels, buttons and the results box
    // @param stage - the window JavaFX gives us
    // @output None
    @Override
    public void start(Stage stage) {

        // Main title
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

        // the four dropdowns - these are the choices the agent takes
        ComboBox<String> scenarioBox = new ComboBox<String>();
        scenarioBox.getItems().addAll("S1 - Baseline", "S2 - Debris", "S3 - 1.5s limit (impossible)",
                                      "S4 - Rain", "S5 - Lane traffic", "S6 - Stuck nut",
                                      "S7 - Three crew", "S8 - Memory", "S9 - No intermediates");
        scenarioBox.setValue("S1 - Baseline");

        ComboBox<String> algorithmBox = new ComboBox<String>();
        algorithmBox.getItems().addAll("A*", "UCS");
        algorithmBox.setValue("A*");

        ComboBox<String> modeBox = new ComboBox<String>();
        modeBox.getItems().addAll("E - Expected cost", "B - Best case");
        modeBox.setValue("E - Expected cost");

        ComboBox<String> eventBox = new ComboBox<String>();
        eventBox.getItems().addAll("Scenario default", "Random", "Stuck nut FR", "Slow wheel RL", "All normal");
        eventBox.setValue("Scenario default");
        scenarioBox.setPrefWidth(220);
        algorithmBox.setPrefWidth(220);
        modeBox.setPrefWidth(220);
        eventBox.setPrefWidth(220);
        // put the dropdowns side by side
        HBox choices = new HBox(20);
        choices.getChildren().addAll(scenarioBox, algorithmBox, modeBox, eventBox);
        choices.setAlignment(Pos.CENTER);

        // Vehicle information
        Label carStatus = new Label("CAR STATUS");
        Label carInfo = new Label(
            "Weather: Dry\n" +
            "Pit Lane: Clear\n" +
            "Debris: None\n" +
            "Brakes: Normal"
        );

        // Crew information
        Label crewStatus = new Label("CREW STATUS");
        Label crewInfo = new Label(
            "Ready Members: 6 / 6\n" +
            "Tire Compound: Medium\n" +
            "Tires in Stock: Yes"
        );

        // Agent information
        Label agentStatus = new Label("AGENT STATUS");
        Label agentInfo = new Label(
            "Coordinator: Waiting\n" +
            "Search: Ready\n" +
            "Planner: Ready\n" +
            "Constraint Checker: Ready\n" +
            "Uncertainty Handler: Ready"
        );

        // the results box at the bottom - shows the comparison table, the plan and the decision trace
        TextArea output = new TextArea("Choose the options, then click RUN PIT STOP.");
        output.setEditable(false);
        output.setPrefHeight(300);
        output.setStyle("-fx-font-family: 'monospace';");

        // Run button
        Button runButton = new Button("RUN PIT STOP");

        runButton.setOnAction(event -> {
            agentInfo.setText(
                "Coordinator: Processing Request\n" +
                "Search: Running\n" +
                "Planner: Waiting\n" +
                "Constraint Checker: Waiting\n" +
                "Uncertainty Handler: Waiting"
            );

            // turn the dropdown choices into the words the Python file expects
            // "S6 - Stuck nut" -> "S6" (the first 2 letters) to give to python
            String scenario = scenarioBox.getValue().substring(0, 2);

            String algorithm = "astar";
            if (algorithmBox.getValue().equals("UCS")) {
                algorithm = "ucs";
            }

            // "E - Expected cost" -> "E" (the first letter)
            String mode = modeBox.getValue().substring(0, 1);

            String eventChoice = "default";
            if (eventBox.getValue().equals("Random")) {
                eventChoice = "random";
            }
            if (eventBox.getValue().equals("Stuck nut FR")) {
                eventChoice = "stuck_FR";
            }
            if (eventBox.getValue().equals("Slow wheel RL")) {
                eventChoice = "slow_RL";
            }
            if (eventBox.getValue().equals("All normal")) {
                eventChoice = "normal";
            }

            // run the Python agent and get back everything it printed
            String result = runAgent(scenario, algorithm, mode, eventChoice);

            // if the #REPORT marker isn't there, we learned that Python didn't work,so we are just showing what it said
            if (!result.contains("#REPORT")) {
                output.setText(result);
                return;
            }

            // put each part in its spot 
            // Python prints ithis order:
            // #CAR, #CREW, #COMPARE, #AGENT, #REPORT, #TRACE)
            carInfo.setText(between(result, "#CAR", "#CREW"));
            crewInfo.setText(between(result, "#CREW", "#COMPARE"));
            agentInfo.setText(between(result, "#AGENT", "#REPORT"));
            output.setText(between(result, "#COMPARE", "#AGENT") + "\n\n"
                         + between(result, "#REPORT", "#TRACE") + "\n\n"
                         + between(result, "#TRACE", "THE END"));
        });

        // Reset button
        Button resetButton = new Button("RESET");

        resetButton.setOnAction(event -> {
            agentInfo.setText(
                "Coordinator: Waiting\n" +
                "Search: Ready\n" +
                "Planner: Ready\n" +
                "Constraint Checker: Ready\n" +
                "Uncertainty Handler: Ready"
            );
            output.setText("Choose the options, then click RUN PIT STOP.");
        });

        // Information panels
        VBox carPanel = createPanel(carStatus, carInfo);
        VBox crewPanel = createPanel(crewStatus, crewInfo);
        VBox agentPanel = createPanel(agentStatus, agentInfo);

        // Arrange panels horizontally
        HBox panels = new HBox(20);
        panels.getChildren().addAll(
            carPanel, crewPanel, agentPanel
        );

        panels.setAlignment(Pos.CENTER);

        // Arrange buttons
        HBox buttons = new HBox(15);
        buttons.getChildren().addAll(
            runButton, resetButton
        );

        buttons.setAlignment(Pos.CENTER);

        // Main layout
        VBox mainLayout = new VBox(30);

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

        // Create scene (taller than before so the dropdowns and results box fit)
        Scene scene = new Scene(mainLayout, 1000, 900);

        // Display application
        stage.setTitle("F1 Pit Stop Agent");

        stage.setScene(scene);

        stage.show();
    }

    // @author Mackenzie Mann
    // @task runs the Python agent with the 4 choices and gives back everything it printed
    // @param scenario - like "S6", algorithm - "astar" or "ucs", mode - "E" or "B", eventChoice - like "default"
    // @output all the text Python printed
    static String runAgent(String scenario, String algorithm, String mode, String eventChoice) {
        // mac call Python "python3" and windows calls it "python"
        // so have to make sure we include that difference in code so we could all run 
        String python = "python3";
        if (System.getProperty("os.name").startsWith("Windows")) {
            python = "python";
        }

        String text = "";
        try {
            // this is the same as typing this in the terminal python3 src/run_from_ui.py S6 astar E default
            ProcessBuilder builder = new ProcessBuilder(python, "src/run_from_ui.py",
                                                        scenario, algorithm, mode, eventChoice);
            // send python's error messages to the same place, so we can see them too
            builder.redirectErrorStream(true);
            Process process = builder.start();

            // read what Python prints, one line at a time, and add it to text
            BufferedReader reader = new BufferedReader(new InputStreamReader(process.getInputStream()));
            String line = reader.readLine();
            while (line != null) {
                text = text + line + "\n";
                line = reader.readLine();
            }
            reader.close();
        } catch (Exception e) {
            // exception thrown if Python couldn't be started at all
            text = "Could not run Python: " + e.getMessage()
                 + "\nRun the window from the project folder, and check that " + python + " works in a terminal.";
        }
        return text;
    }

    // @author Mackenzie Mann
    // @task gives back the text between two markers, like everything between "#CAR" and "#CREW"
    // @param text - everything Python printed, start - the first marker, end - the next marker
    // @output the text in between, without extra blank lines
    static String between(String text, String start, String end) {
        // find where the start marker is, and skip past it
        int from = text.indexOf(start) + start.length();
        
        // find where the end marker is (if there isn't one, go to the end of the text)
        int to = text.indexOf(end);
        if (to == -1) {
            to = text.length();
        }
        
        // .trim() takes off the blank lines at the start and end
        return text.substring(from, to).trim();
    }

    // @author John Wagner
    // @task creates an information panel
    // @param heading - the panel's title, information - the panel's text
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

        // let long lines wrap so they fit in the panel
        information.setWrapText(true);

        VBox panel = new VBox(15);

        panel.setPadding(new Insets(20));

        panel.setPrefWidth(280);

        panel.setPrefHeight(250);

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
    // @task starts the JavaFX window
    // @param args - words typed after the program name (we don't use any)
    // @output None
    public static void main(String[] args) {

        launch(args);

    }
}

