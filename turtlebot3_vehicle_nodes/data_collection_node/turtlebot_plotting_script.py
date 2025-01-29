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
import csv
import numpy as np
import sympy as sp
import matplotlib.pyplot as plt
from sympy.utilities.lambdify import lambdify
from sympy.parsing.sympy_parser import parse_expr

def main():
    """This function creates plots to visualize the test data."""

    # Specify plot style variables here
    dpi_level = 300
    tick_size = 25
    axis_label_size = 35
    legend_label_size = 20
    fonttype = 'Times New Roman'
    figsize = (8,8)
    # Organize into a list
    plot_style = [
        dpi_level,
        tick_size,
        axis_label_size,
        legend_label_size,
        fonttype,
        figsize
    ]

    # Set override to true if you want to override figures already created in a test folder
    override = False

    # Specify the directory where the test data folders are saved
    directory = '/home/pi/turtlebot_rotating_mic_tests'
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

    # Get the encoder data
    warn_msg = "There is no encoder file to collect data from."
    assert 'encoder.csv' in test_folder_contents, warn_msg
    filepath = f'{test_folder_directory}/encoder.csv'
    encoder_tstamps, encoder_data = read_data_file(filepath)

    # Get the cost value data
    warn_msg = "There is no cost value file to collect data from."
    assert 'cost_value.csv' in test_folder_contents, warn_msg
    filepath = f'{test_folder_directory}/cost_value.csv'
    cost_tstamps, cost_data = read_data_file(filepath)

    # Get the filter value data
    warn_msg = "There is no filter value file to collect data from."
    assert 'filter_value.csv' in test_folder_contents, warn_msg
    filepath = f'{test_folder_directory}/filter_value.csv'
    filter_tstamps, filter_data = read_data_file(filepath)

    # Get the control value data
    warn_msg = "There is no control value file to collect data from."
    assert 'control_value.csv' in test_folder_contents, warn_msg
    filepath = f'{test_folder_directory}/control_value.csv'
    control_tstamps, control_data = read_data_file(filepath)

    # Create the figures, save to the test folder directory
    plot_cost_vs_time(plot_style, cost_tstamps, cost_data, test_folder_directory)
    plot_filter_vs_time(plot_style, filter_tstamps, filter_data, test_folder_directory)
    plot_control_vs_time(plot_style, control_tstamps, control_data, test_folder_directory)

def read_data_file(filepath):
    """This function extracts the data from a csv file given the filepath.

    Note in every csv file, there are timestamps in the first column of the
    data. This function returns a list of those timestamps, and the rest of
    the data with the timestamps removed.
    """

    # Initialize a variable for the prevous timestamp
    prev_tstamp = -1
    prev_len = None
    with open(filepath, mode='r', newline="", encoding='utf-8') as file:
        reader = csv.reader(file)
        # Save the data to two lists
        timestamps = []
        data = []
        for row in reader:
            # Get the current timestamp
            tstamp = row[0]
            # If the current timestamp matches the prev timestamp
            # then we ingnore a duplicate line
            if prev_tstamp == tstamp:
                # Ignore the duplicate line, continue to next iteration
                continue
            # If the line has more data than the previous line, meaning
            # something got overwritten, we ignore it
            if prev_len != len(row) and prev_len is not None:
                # Ignore the overwritten line, continue to next iteration
                continue
            # Otherwise this runs
            # The first entry is always a timestamp
            timestamps.append(float(row[0]))
            # Convert the data to floats
            data_list = [float(x) for x in row[1:]]
            # Everything afterwards is data
            data.append(data_list)
            # Update the prev timestamp
            prev_tstamp = tstamp
            # Update the previous row length
            prev_len = len(row)

    # Convert to numpy array
    data = np.array(data)
    # Return the lists of timestamps and data
    return timestamps, data

def plot_cost_vs_time(plot_style, tstamps, cost_data, filepath):
    """This function plots a time history of the cost value.

    Note cost_data is an array where each line represents all
    the cost values taken at a particular time step.
    """

    # Unpack the plot style list
    dpi_level = plot_style[0]
    tick_size = plot_style[1]
    axis_label_size = plot_style[2]
    legend_label_size = plot_style[3]
    fonttype = plot_style[4]
    figsize = plot_style[5]

    # Plot the cost value versus time
    # This removes the error from pylint about the variable 'ax'
    # pylint: disable=invalid-name
    fig, ax = plt.subplots(1, 1, figsize=figsize, constrained_layout=True) # pylint: disable=unused-variable
    # pylint: enable=invalid-name

    # Initialize a variable to store the max cost value, used to set axis limits
    max_cost = 0

    # Loop through each column in cost_data, each column
    # represents a separate cost value measurement from a sensor
    for i in range(len(cost_data[0])):
        sensor_cost = cost_data[:,i].tolist()
        ax.plot(tstamps,sensor_cost,label=f'Sensor {i+1} Cost Value')
        # Check if greater than the max_cost value
        if max(sensor_cost) > max_cost:
            max_cost = max(sensor_cost)//1+1

    # Adjust the tick size
    ax.tick_params(axis='both', which='major', labelsize=tick_size)
    # Set the axes limits
    ax.set_xlim([0,tstamps[-1]])
    ax.set_ylim([0,max_cost])
    # Set the axes labels
    ax.set_xlabel("Time (sec)", fontsize=axis_label_size, fontname=fonttype)
    ax.set_ylabel("Cost Value", fontsize=axis_label_size, fontname=fonttype)
    ax.grid(True)
    ax.legend(fontsize=legend_label_size)

    # Save the figure to the designated filepath
    plt.savefig(f'{filepath}/cost_value_history.png', dpi=dpi_level)
    plt.close()  # Close the current figure

def plot_filter_vs_time(plot_style, tstamps, filter_data, filepath):
    """This function plots a time history of the filter value.

    Note filter_data is an array where each line represents all
    the filter values taken at a particular time step.
    """

    # Unpack the plot style list
    dpi_level = plot_style[0]
    tick_size = plot_style[1]
    axis_label_size = plot_style[2]
    fonttype = plot_style[4]
    figsize = plot_style[5]

    # Loop through each column in filter_data, each column
    # represents a separate filter value output
    for i in range(len(filter_data[0])):
        # Plot the filter value versus time
        # This removes the error from pylint about the variable 'ax'
        # pylint: disable=invalid-name
        fig, ax = plt.subplots(1, 1, figsize=figsize, constrained_layout=True) # pylint: disable=unused-variable
        # pylint: enable=invalid-name

        # Extract the filter values and plot
        filter_value = filter_data[:,i].tolist()
        ax.plot(tstamps,filter_value,label=f'Filter Output Value {i+1}')
        # Adjust the tick size
        ax.tick_params(axis='both', which='major', labelsize=tick_size)
        # Set the axes limits
        ax.set_xlim([0,tstamps[-1]])
        ax.set_ylim([min(filter_value),max(filter_value)])
        # Set the axes labels
        ax.set_xlabel("Time (sec)", fontsize=axis_label_size, fontname=fonttype)
        ax.set_ylabel(f"Filter Output Value {i}", fontsize=axis_label_size, fontname=fonttype)
        ax.grid(True)

        # Save the figure to the designated filepath
        plt.savefig(f'{filepath}/filter_value_{i+1}_history.png', dpi=dpi_level)
        plt.close()  # Close the current figure

def plot_control_vs_time(plot_style, tstamps, control_data, filepath):
    """This function plots a time history of the control command value.

    Note control_data is an array where each line represents all
    the control values taken at a particular time step.
    """

    # Unpack the plot style list
    dpi_level = plot_style[0]
    tick_size = plot_style[1]
    axis_label_size = plot_style[2]
    fonttype = plot_style[4]
    figsize = plot_style[5]

    # Plot the forward velocity vx value versus time
    # This removes the error from pylint about the variable 'ax'
    # pylint: disable=invalid-name
    fig, ax = plt.subplots(1, 1, figsize=figsize, constrained_layout=True) # pylint: disable=unused-variable
    # pylint: enable=invalid-name

    # Extract the forward velocity vx values and plot
    vx_cmd = control_data[:,0].tolist()
    ax.plot(tstamps,vx_cmd,label='Forward Velocity Vx Command')
    # Adjust the tick size
    ax.tick_params(axis='both', which='major', labelsize=tick_size)
    # Set the axes limits
    ax.set_xlim([0,tstamps[-1]])
    ax.set_ylim([min(vx_cmd),max(vx_cmd)])
    # Set the axes labels
    ax.set_xlabel("Time (sec)", fontsize=axis_label_size, fontname=fonttype)
    ax.set_ylabel("Forward Velocity (m/s)", fontsize=axis_label_size, fontname=fonttype)
    ax.grid(True)
    # Save the figure to the designated filepath
    plt.savefig(f'{filepath}/control_value_vx_history.png', dpi=dpi_level)
    plt.close()  # Close the current figure


    # Plot the angular velocity wz value versus time
    # This removes the error from pylint about the variable 'ax'
    # pylint: disable=invalid-name
    fig, ax = plt.subplots(1, 1, figsize=figsize, constrained_layout=True) # pylint: disable=unused-variable
    # pylint: enable=invalid-name

    # Extract the angular velocity wz values and plot
    wz_cmd = control_data[:,5].tolist()
    ax.plot(tstamps,wz_cmd,label='Angular Velocity Wz Command')
    # Adjust the tick size
    ax.tick_params(axis='both', which='major', labelsize=tick_size)
    # Set the axes limits
    ax.set_xlim([0,tstamps[-1]])
    ax.set_ylim([min(wz_cmd),max(wz_cmd)])
    # Set the axes labels
    ax.set_xlabel("Time (sec)", fontsize=axis_label_size, fontname=fonttype)
    ax.set_ylabel("Angular Velocity (rad/s)", fontsize=axis_label_size, fontname=fonttype)
    ax.grid(True)
    # Save the figure to the designated filepath
    plt.savefig(f'{filepath}/control_value_wz_history.png', dpi=dpi_level)
    plt.close()  # Close the current figure

if __name__ == "__main__":
    main()
