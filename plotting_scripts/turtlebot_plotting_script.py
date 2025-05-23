#!/usr/bin/env python3

"""This script can be used to plot the data collected in a test folder.
This script can make plots to display time histories of the encoder
value, cost value, filter values, controller commands. The user has
the option to modify some plotting settings. All figures are saved
within the test folder the data was gathered from. This script was
specifically written for the turtlebot mounted with a rotating
sensor frame.
"""

import os
import numpy as np
from ros_esc.helper_functions import extract_test_data
from ros_esc.plotting_scripts.plotting_helper_functions import init_plot_style
from ros_esc.plotting_scripts.plotting_vehicle_states import position_history, angular_position_history
from ros_esc.plotting_scripts.plotting_node_outputs import cost_history, filter_history, control_history
from ros_esc.plotting_scripts.plotting_trajectories import plot_2d_path

def main():
    """This function creates plots to visualize the test data."""

    # Define the rotating sensor frame's arm length
    global Arm_Length 
    Arm_Length = 0.1524 # 0.1524 meters is equal to 6"

    # Specify plot style variables here
    plot_style = init_plot_style()

    # Set override to true if you want to override figures already created in a test folder
    override = False

    # Specify the directory where the test data folders are saved
    # pylint: disable=line-too-long
    directory = os.path.expanduser(
        '~/turtlebot_rotating_sensor_tests'
    )
    # pylint: enable=line-too-long

    # Get a list of the contents of this directory
    directory_list = os.listdir(directory)
    # Loop through the contents of the list
    for item in directory_list:
        # Check if this item is a test folder
        if item[:4] == "Test":
            # Specify the directory to this test folder
            test_folder_directory = f'{directory}/{item}'
            # Get a list of the contents of this test folder directory
            test_folder_contents = os.listdir(test_folder_directory)

            # Check if there are already figures here
            figs_present = False
            for file in test_folder_contents:
                if file[-3:] == "png":
                    figs_present = True

            # If there are figures present in this test folder and we don't
            # want to override them, simply continue to the next test folder
            if figs_present and override is False:
                continue
            # If there are figures present in this test folder and we do
            # want to override them, then make new figures. If there are
            # no figures in this test folder, make new figures.
            make_figures(test_folder_directory, test_folder_contents, plot_style)

def make_figures(test_folder_directory, test_folder_contents, plot_style):
    """This function obtains the test data from the csv files, then creates plots."""

    # Extract the test data
    test_data = extract_test_data(test_folder_directory, test_folder_contents)

    # Add the arm length to the test data
    test_data["arm_length"] = Arm_Length

    # If there is odometry data to reference
    if "odom_tstamps" in test_data:
        # Vicon measures position in mm, convert to meters
        test_data["odom_position"][0] = np.array(test_data["odom_position"][0]) / 1000
        test_data["odom_position"][1] = np.array(test_data["odom_position"][1]) / 1000
        test_data["odom_position"][2] = np.array(test_data["odom_position"][2]) / 1000

        # Plot the x value time history
        position_history('X', plot_style, test_data, test_folder_directory)
        # Plot the y value time history
        position_history('Y', plot_style, test_data, test_folder_directory)
        # Plot the yaw angle time history
        angular_position_history('Yaw', plot_style, test_data, test_folder_directory)

        # Plot the vehicle path
        plot_2d_path(
            plot_style, test_data,
            test_folder_directory, source_info=None
        )

        # Plot the vehicle path with the sensor trajectory
        # Plot the vehicle path
        plot_2d_path(
            plot_style, test_data,
            test_folder_directory, with_sensor_pose=True,
            source_info=None
        )

    # Plot the cost values versus time
    cost_history(plot_style, test_data, test_folder_directory)

    # Plot the filter output values versus time
    filter_history(plot_style, test_data, test_folder_directory)

    # Plot the control values versus time
    control_history('Vx', plot_style, test_data, test_folder_directory)
    control_history('Wz', plot_style, test_data, test_folder_directory)

if __name__ == "__main__":
    main()
