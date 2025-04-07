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
import matplotlib.pyplot as plt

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
    directory = os.path.expanduser(
        '~/turtlebot_rotating_mic_tests'
    )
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

    # Plot the vicon data if it exists
    if 'vicon_odom.csv' in test_folder_contents:
        # Create the filepath
        filepath = f'{test_folder_directory}/vicon_odom.csv'
        # Collect the data and timestamps
        odom_tstamps, odom_data = read_data_file(filepath)
        # Extract the odometry data
        position, orientation = extract_odom_data(odom_data)

        # Plot the path of the vehicle as it seeks the source
        plot_path(
            plot_style, odom_tstamps, position, orientation,
            encoder_tstamps, encoder_data, test_folder_directory
        )
        # Plot the x position versus time
        plot_state_vs_time(plot_style, odom_tstamps, position[0], test_folder_directory,
                        ["x_position_history", "X Position (m)"])
        # Plot the y position versus time
        plot_state_vs_time(plot_style, odom_tstamps, position[1], test_folder_directory,
                        ["y_position_history", "Y Position (m)"])
        # Plot the yaw angle versus time
        plot_state_vs_time(plot_style, odom_tstamps, orientation[2], test_folder_directory,
                        ["yaw_angle_history", "Yaw Angle (rad)"])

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

def extract_odom_data(odom_data): # pylint: disable=too-many-locals
    """This function organizes the position and orientation data into lists."""

    # Note the odom data list has the following data organized by column
    # x, y, z, qw, qx, qy, qz

    # Extract the data from the columns
    x_data = (odom_data[:,0]/1000).tolist()
    y_data = (odom_data[:,1]/1000).tolist()
    z_data = (odom_data[:,2]/1000).tolist()
    qw_data = odom_data[:,3].tolist()
    qx_data = odom_data[:,4].tolist()
    qy_data = odom_data[:,5].tolist()
    qz_data = odom_data[:,6].tolist()
    # Calculate roll, pitch, yaw from quaternions
    roll_data = []
    pitch_data = []
    yaw_data = []
    for value in enumerate(qw_data):
        # Get the index i
        i = value[0]

        # Initialize variables
        quat_w, quat_x, quat_y, quat_z = qw_data[i], qx_data[i], qy_data[i], qz_data[i]
        # Calculate and convert to degrees
        roll_data.append(
            np.arctan2(
                2*(quat_w*quat_x+quat_y*quat_z),
                quat_w**2-quat_x**2-quat_y**2+quat_z**2
                )
        )
        pitch_data.append(
            np.arcsin(
                2*(quat_w*quat_y-quat_x*quat_z)
                )
        )
        yaw_data.append(
            np.arctan2(
                2*(quat_w*quat_z+quat_x*quat_y),
                quat_w**2+quat_x**2-quat_y**2-quat_z**2
            )
        )

    # Format into position and orientation data
    position = [x_data,y_data,z_data]
    orientation = [roll_data,pitch_data,yaw_data]

    return position, orientation

def plot_path(plot_style, odom_tstamps, position, orientation, encoder_tstamps, encoder_data, filepath):
    """This function plots the path of the turtlebot."""

    # Unpack the plot style list
    dpi_level = plot_style[0]
    tick_size = plot_style[1]
    axis_label_size = plot_style[2]
    legend_label_size = plot_style[3]
    fonttype = plot_style[4]
    figsize = plot_style[5]

    # Get the largest value from the x and y data, this sets our axes limits
    max_val = max(max([np.abs(x) for x in position[0]]),max([np.abs(y) for y in position[1]]))
    if max_val//1 < 1:
        # Get the axis limit from this value
        axis_lim = max_val//1+1.5
    else:
        # Get the axis limit from this value
        axis_lim = max_val//1+1

    # Create a plot for the positional (x,y) data
    # This removes the error from pylint about the variable 'ax'
    # pylint: disable=invalid-name
    fig, ax = plt.subplots(1, 1, figsize=figsize, constrained_layout=True) # pylint: disable=unused-variable
    # pylint: enable=invalid-name

    # Plot the seeker trajectory
    ax.plot(position[0],position[1],'k',label='Seeker Trajectory')
    # Set the axes limits
    ax.set_xlim([-axis_lim,axis_lim])
    ax.set_ylim([-axis_lim,axis_lim])
    # Adjust the tick size
    ax.tick_params(axis='both', which='major', labelsize=tick_size)
    # Set the axes labels
    ax.set_xlabel("X [m]", fontsize=axis_label_size, fontname=fonttype)
    ax.set_ylabel("Y [m]", fontsize=axis_label_size, fontname=fonttype)
    # Create the grid
    ax.grid(True)

    # Plot the initial positions as points
    ax.scatter(position[0][0], position[1][0], c='g',
                s=200, label="Seeker's Initial Position", zorder=2)
    ax.legend(fontsize=legend_label_size)
    # Save the figure to the designated filepath
    plt.savefig(f'{filepath}/vehicle_path.png', dpi=dpi_level)
    plt.close()  # Close the current figure

    # Create the same figure but with the sensor position also plotted
    # This removes the error from pylint about the variable 'ax'
    # pylint: disable=invalid-name
    fig, ax = plt.subplots(1, 1, figsize=figsize, constrained_layout=True) # pylint: disable=unused-variable
    # pylint: enable=invalid-name

    # Create empty lists to hold sensor pose data
    sensor_pose_xdata = []
    sensor_pose_ydata = []
    # Create a variable for the encoder timestamp index
    enc_tstamp_index = 0
    # Loop over all odom timestamps
    for entry in enumerate(odom_tstamps):
        # Get the index
        index = entry[0]
        # Get the odometry timestamp
        odom_tstamp = entry[1]
        # Get the position of the vehicle
        x_pos = position[0][index]
        y_pos = position[1][index]
        # Get the yaw angle of the vehicle
        yaw = orientation[2][index]

        # Create a variable to track timestamp error
        tstamp_error = None

        # Loop until we find the encoder timestamp that best matches the odometry timestamp
        while True:
            # Check if we've passed the final index
            if enc_tstamp_index > len(encoder_tstamps)-1:
                break

            # Get the encoder timestamp based off of the index from the last iteration
            enc_tstamp = encoder_tstamps[enc_tstamp_index]
            # Calculate the error between the odom and encoder timestamps
            current_error = np.abs(odom_tstamp - enc_tstamp)

            # If this was the first value tested
            if tstamp_error is None:
                # Set the best value of timestamp error
                tstamp_error = current_error
                # Increment the index
                enc_tstamp_index += 1
            else:
                # If the current error is better than previous
                if current_error < tstamp_error:
                    # Set the best value of timestamp error
                    tstamp_error = current_error
                    # Increment the index
                    enc_tstamp_index += 1
                
                # If the current error got worse than previous
                elif current_error > tstamp_error:
                    # Get the previous index of the best matching timestamps
                    enc_tstamp_index = enc_tstamp_index - 1
                    # Get the encoder value at this index
                    phi = encoder_data[enc_tstamp_index]
                    # Break out of the loop
                    break

        # Set the arm length
        d = 0.1524 # this is 6" represented in meters
        
        # Now knowing the best matching encoder reading, calculate the sensor pose
        sensor_x = x_pos + d*np.cos(yaw + phi)
        sensor_y = y_pos + d*np.sin(yaw + phi)
        sensor_pose_xdata.append(sensor_x)
        sensor_pose_ydata.append(sensor_y)

    # Plot the seeker trajectory
    ax.plot(position[0], position[1], 'k', label='Seeker Trajectory')
    # Plot the sensor trajectory
    ax.plot(sensor_pose_xdata,sensor_pose_ydata,'b',label='Sensor Trajectory')
    # Plot the initial positions as points
    ax.scatter(position[0][0], position[1][0], c='g',
                s=200, label="Seeker's Initial Position", zorder=2)
    # Set the axes limits
    ax.set_xlim([-axis_lim, axis_lim])
    ax.set_ylim([-axis_lim, axis_lim])
    # Adjust the tick size
    ax.tick_params(axis='both', which='major', labelsize=tick_size)
    # Set the axes labels
    ax.set_xlabel("X [m]", fontsize=axis_label_size, fontname=fonttype)
    ax.set_ylabel("Y [m]", fontsize=axis_label_size, fontname=fonttype)
    # Create the grid
    ax.grid(True)
    # Create the legend
    ax.legend(fontsize=legend_label_size)
    # Save the figure to the designated filepath
    plt.savefig(f'{filepath}/vehicle_path_with_sensor_pose.png', dpi=dpi_level)
    plt.close()  # Close the current figure

def plot_state_vs_time(plot_style, tstamps, data, filepath, names):
    """This function is used to plot a state (x, y, theta) versus time."""

    # Unpack the plot style list
    dpi_level = plot_style[0]
    tick_size = plot_style[1]
    axis_label_size = plot_style[2]
    fonttype = plot_style[4]
    figsize = plot_style[5]

    # Unpack the names list
    fig_name = names[0]
    axis_name = names[1]

    # Create the figure
    # This removes the error from pylint about the variable 'ax'
    # pylint: disable=invalid-name
    fig, ax = plt.subplots(1, 1, figsize=figsize, constrained_layout=True) # pylint: disable=unused-variable
    # pylint: enable=invalid-name

    ax.plot(tstamps,data,'k')
    # Adjust the tick size
    ax.tick_params(axis='both', which='major', labelsize=tick_size)
    # Set the axes limits
    ax.set_xlim([0,tstamps[-1]])
    ax.set_ylim([min(data)//1-1,max(data)//1+1])
    # Set the axes labels
    ax.set_xlabel("Time (sec)", fontsize=axis_label_size, fontname=fonttype)
    ax.set_ylabel(axis_name, fontsize=axis_label_size, fontname=fonttype)
    ax.grid(True)
    # Save the figure to the designated filepath
    plt.savefig(f'{filepath}/{fig_name}.png', dpi=dpi_level)
    plt.close()  # Close the current figure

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
    # ax.set_ylim([0,max_cost])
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
        ax.set_ylim([-10, 10])
        # Set the axes labels
        ax.set_xlabel("Time (sec)", fontsize=axis_label_size, fontname=fonttype)
        ax.set_ylabel(f"Filter Output Value {i+1}", fontsize=axis_label_size, fontname=fonttype)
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
    ax.set_ylim([-1, 1])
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
    ax.set_ylim([-1, 1])
    # Set the axes labels
    ax.set_xlabel("Time (sec)", fontsize=axis_label_size, fontname=fonttype)
    ax.set_ylabel("Angular Velocity (rad/s)", fontsize=axis_label_size, fontname=fonttype)
    ax.grid(True)
    # Save the figure to the designated filepath
    plt.savefig(f'{filepath}/control_value_wz_history.png', dpi=dpi_level)
    plt.close()  # Close the current figure

if __name__ == "__main__":
    main()
