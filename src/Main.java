package edu.f1;

import javafx.application.Application;
import javafx.scene.Scene;
import javafx.scene.control.Label;
import javafx.scene.control.Button;
import javafx.scene.layout.VBox;
import javafx.scene.layout.HBox;
import javafx.scene.layout.BorderPane;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.stage.Stage;

public class Main extends Application {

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
            panels,
            buttons
        );

        mainLayout.setStyle(
            "-fx-background-color: #17191f;"
        );

        // Create scene
        Scene scene = new Scene(mainLayout, 1000, 600);

        // Display application
        stage.setTitle("F1 Pit Stop Agent");

        stage.setScene(scene);

        stage.show();
    }

    // Creates an information panel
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

    public static void main(String[] args) {

        launch(args);

    }
}
