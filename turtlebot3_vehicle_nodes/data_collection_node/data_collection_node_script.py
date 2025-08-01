#!/usr/bin/env python3

"""The purpose of this script is to subscribe to active ROS2 nodes,
collect the data they are publishing, and then save to a csv file
for documentation. This node creates a "Test" folder which is appended
with the date and time the experiment was conducted. Within this test
folder, there will be csv files which contain encoder data,
cost value data, filter output data, and controller output data. If
the user has vicon communication enabled, an additional csv file
will be generated which contains odometry data from the Vicon system.
In addition, there will be a comments text file where the configuration
files and objects used will be written out and recorded for future
reference. The user can select a directory to put these "Test" folders
in by editing the main launch file.
"""

import os
import csv
import argparse
from datetime import datetime
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from ros_esc_interfaces.msg import Timekeeper, StampedFloat64MultiArray
from ros_esc.helper_functions import create_comment_file, create_experiment_parameters_dict

class DataCollection(Node):
    """This class creates a data collection node for use in experiments."""
    # pylint: disable=too-many-instance-attributes

    def __init__(self): # pylint: disable=too-many-locals
        super().__init__("data_collection_node")

        # Description messages for the input arguments
        description_msg = "\n".join([
            "This node is used to subscribe to active ROS2 topics, collect the data published ",
            "there, and then save to a csv file for documentation."
        ])
        filepath_msg = "Please enter the filepath where the test folder will be created and saved."
        rot_frame_filepath_msg = "Please enter the filepath to the rotate frame config used."
        filter_filepath_msg = "Please enter the filepath to the filter used for this test."
        controller_filepath_msg = "Please enter the filepath to the controller config used for this test."
        inp_encoder_topic_msg = "Please enter the input topic to take encoder data from."
        inp_odom_topic_msg = "Please enter the input topic to take odometry data from."
        inp_cost_topic_msg = "Please enter the input topic to take cost data from."
        inp_filter_topic_msg = "Please enter the input topic to take filter data from."
        inp_control_topic_msg = "Please enter the input topic to take control data from."
        inp_timekeeper_topic_msg = "Please enter the input topic to take timekeeper data from."
        physical_sensor_info_msg = '\n'.join([
            "Please enter the physical sensor's name, the sensor datatype, and the units "
            "as one large string with the information all separated by commas."
        ])


        # Add the arguments
        parser = argparse.ArgumentParser(description=description_msg)
        # This argument tells this node where to save test data
        parser.add_argument('filepath', type=str, help=filepath_msg)
        # These arguments tell the node some parameters used in the test
        # These parameters get printed into a comments file for reference
        parser.add_argument('rot_frame_filepath', type=str, help=rot_frame_filepath_msg)
        parser.add_argument('filter_filepath', type=str, help=filter_filepath_msg)
        parser.add_argument('controller_filepath', type=str, help=controller_filepath_msg)
        # These arguments tell this node what topics to collect data from
        parser.add_argument('input_timekeeper_topic', type=str, help=inp_timekeeper_topic_msg)
        parser.add_argument('input_encoder_topic', type=str, help=inp_encoder_topic_msg)
        parser.add_argument('input_odom_topic', type=str, help=inp_odom_topic_msg)
        parser.add_argument('input_cost_topic', type=str, help=inp_cost_topic_msg)
        parser.add_argument('input_filter_topic', type=str, help=inp_filter_topic_msg)
        parser.add_argument('input_control_topic', type=str, help=inp_control_topic_msg)
        parser.add_argument('--physical_sensor_information', type=str,
                            help=physical_sensor_info_msg, dest="physical_sensor_info")
        args = parser.parse_args()

        # Get the current time
        now = datetime.now()
        # Edit the date time string
        self.date_time_str = now.strftime("%Y-%m-%d_%H-%M-%S")
        # Create a default name for the new folder
        folder_title = f"Test_{self.date_time_str}"
        # Create the new folder to hold the test data
        filepath = os.path.expanduser(args.filepath)
        new_folder = f"{filepath}/{folder_title}"
        # Create the new folder in the desired filepath directory
        os.makedirs(new_folder,exist_ok=True)


        # Create a dictionary to hold csv and comment file filepaths
        self.filepaths = {}
        # Create a csv filepath to hold encoder information
        self.filepaths["encoder_csv"] = f"{new_folder}/encoder.csv"
        # Create a csv filepath to hold cost value information
        self.filepaths["cost_value_csv"] = f"{new_folder}/cost_value.csv"
        # Create a csv filepath to hold filter value information
        self.filepaths["filter_value_csv"] = f"{new_folder}/filter_value.csv"
        # Create a csv filepath to hold control value information
        self.filepaths["control_value_csv"] = f"{new_folder}/control_value.csv"
        # Create a comments file to hold relevant information
        self.filepaths["comments_txt"] = f"{new_folder}/comments.txt"
        # Create a csv filepath to hold odometry information
        self.filepaths["odometry_csv"] = f"{new_folder}/odometry.csv"

        # Indicate if the vicon communication node is being used
        if 'vicon' in args.input_odom_topic:
            self.odom_topic_name = 'vicon'
        # Indicate if the turtlebot's odom topic is being used
        elif 'odom' in args.input_odom_topic:
            self.odom_topic_name = 'odom'

        # Organize the config filepaths into a dictionary
        config_files_dict = {}
        config_files_dict["rotate_frame_config"] = os.path.expanduser(args.rot_frame_filepath)
        config_files_dict["filter_config"] = os.path.expanduser(args.filter_filepath)
        config_files_dict["controller_config"] = os.path.expanduser(args.controller_filepath)
        # Create a dictionary of the experiment parameters to use to write comments file
        self.exp_params = create_experiment_parameters_dict(config_files_dict)

        # Add in the information about our physical sensor
        if args.physical_sensor_info:
            # Split the string of information by commas
            split_string = args.physical_sensor_info.split(",")
            # The sensor name is the first entry
            self.exp_params["physical_sensor_name"] = split_string[0]
            # The sensor datatype is the second entry
            self.exp_params["physical_sensor_datatype"] = split_string[1]
            # The sensor units are the third entry
            self.exp_params["physical_sensor_units"] = split_string[2]

        # Indicate that we havn't made the comment text file yet,
        # we wait until the first timekeeper callback to make the
        # file with the timekeeper information
        self.made_comment_file = False

        # Create a subscriber to the input timekeeper topic
        self.timekeeper_subscriber = self.create_subscription(
            Timekeeper, args.input_timekeeper_topic, self.timekeeper_callback, 10
        )

        # Create a subscriber to the input encoder topic
        self.encoder_subscriber = self.create_subscription(
            StampedFloat64MultiArray, args.input_encoder_topic, self.encoder_callback, 10
        )

        # Create a subscriber to the input odom topic
        self.odom_subscriber = self.create_subscription(
            Odometry, args.input_odom_topic, self.odom_callback, 10
        )

        # Create a subscriber to the input cost value topic
        self.cost_value_subscriber = self.create_subscription(
            StampedFloat64MultiArray, args.input_cost_topic, self.cost_callback, 10
        )

        # Create a subscriber to the input filter value topic
        self.filter_value_subscriber = self.create_subscription(
            StampedFloat64MultiArray, args.input_filter_topic, self.filter_callback, 10
        )

        # Create a subscriber to the input controller value topic
        self.control_value_subscriber = self.create_subscription(
            StampedFloat64MultiArray, args.input_control_topic, self.controller_callback, 10
        )

    def timekeeper_callback(self, msg=Timekeeper):
        """This function collects the timekeeper information.

        This is used to collect the experiment's start time, and the
        timekeeping mode. The first time these are gathered, this method
        will print the comments file for reference.
        """

        # Collect the experiment start time
        start_time = msg.start_time
        # Collect the timekeeping mode
        timekeeping_mode = msg.mode
        # If we havn't made the comments file yet, make it
        if self.made_comment_file is False:
            # Convert the timekeeper info into strings and save in dict
            timekeeper_info = {
                "start_time": str(start_time),
                "timekeeper_mode": str(timekeeping_mode),
            }
            # Write the comment file to document the test
            create_comment_file(
                self.date_time_str, timekeeper_info,
                self.exp_params, self.filepaths["comments_txt"]
            )
            # Indicate we've created the comments file
            self.made_comment_file = True
        # Otherwise do nothing everytime this is called back
        else:
            pass

    def encoder_callback(self, msg=StampedFloat64MultiArray):
        """This function collects the encoder information."""

        # Get the encoder timestamp
        encoder_tstamp = [msg.timestamp]
        # Get the encoder reading
        encoder_value = [msg.data[0]]
        # Add the two lists together
        data = encoder_tstamp + encoder_value
        # Append the csv file
        append_csv_file(self.filepaths["encoder_csv"], data)

    def odom_callback(self, msg=Odometry):
        """This function collects the odom information."""

        # Get the timestamp from the message
        seconds = msg.header.stamp.sec
        nano_seconds = msg.header.stamp.nanosec
        odom_tstamp = seconds + nano_seconds*1e-9

        # Get the vehicle's position
        x = msg.pose.pose.position.x # pylint: disable=invalid-name
        y = msg.pose.pose.position.y # pylint: disable=invalid-name
        z = msg.pose.pose.position.z # pylint: disable=invalid-name

        # Note we have to use the quaternion angles given to us
        # by msg.pose.pose.orientation to calculate our r, p, y angles
        # For reference, see eqns (11a-c):
        # https://danceswithcode.net/engineeringnotes/quaternions/quaternions.html
        qw = msg.pose.pose.orientation.w # pylint: disable=invalid-name
        qx = msg.pose.pose.orientation.x # pylint: disable=invalid-name
        qy = msg.pose.pose.orientation.y # pylint: disable=invalid-name
        qz = msg.pose.pose.orientation.z # pylint: disable=invalid-name

        # Create our list of data
        # Saves the data in the following columns
        # [timestamp, x, y, z, qw, qx, qy, qz]
        data = [odom_tstamp, x, y, z, qw, qx, qy, qz]

        # Append the csv file
        append_csv_file(self.filepaths["odometry_csv"], data)

    def cost_callback(self, msg=StampedFloat64MultiArray):
        """This function collects the cost value information and writes to a csv file.

        The cost value is an array of variable length.
        The function will write data organized in the following columns:
        timestamp, cost_value_1, cost_value_2, cost_value_3, ....
        """

        # Collect the timestamp from this message
        cost_tstamp = [msg.timestamp]
        # Collect the cost values
        cost_data = msg.data.tolist()
        # Add the two lists together
        data = cost_tstamp + cost_data
        # Append the csv file with this data
        append_csv_file(self.filepaths["cost_value_csv"], data)

    def filter_callback(self, msg=StampedFloat64MultiArray):
        """This function collects the filter value information and writes to a csv file.

        The filter value is an array of variable length.
        The function will write data organized in the following columns:
        timestamp, filter_value_1, filter_value_2, filter_value_3, ....
        """

        # Collect the timestamp from this message
        filter_tstamp = [msg.timestamp]
        # Collect the filter value
        filter_data = msg.data.tolist()
        # Add the two lists together
        data = filter_tstamp + filter_data
        # Append the csv file with this data
        append_csv_file(self.filepaths["filter_value_csv"], data)

    def controller_callback(self, msg=StampedFloat64MultiArray):
        """This function collects the controller output twist information and writes to a csv file.

        The control value is an array of variable length.
        The function will write data organized in the following columns:
        timestamp, vx, vy, vz, wx, wy, wz
        """

        # Collect the timestamp from this message
        control_tstamp = [msg.timestamp]
        # Collect the controller value
        control_data = msg.data.tolist()
        # Add the two lists together
        data = control_tstamp + control_data
        # Append the csv file with this data
        append_csv_file(self.filepaths["control_value_csv"], data)

def append_csv_file(filepath, data):
    """This function appends the csv file with the data and a timestamp."""

    # Check that the data variable isn't None, if there isn't data don't write anything
    if data is not None:
        # Append the odometry csv file
        with open(filepath, mode="a", newline="",encoding="utf-8") as file:
            # Create the object
            log = csv.writer(file)
            # Write the data to the file
            log.writerow(data)

def main(args=None):
    """This will initialize and launch the data collection node."""

    rclpy.init(args=args)
    node = DataCollection()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # We wait for a keyboard interrupt, and then run the following
        # Destroy our node
        node.destroy_node()
        # Shutdown ros2 communications
        rclpy.try_shutdown()

if __name__ == "__main__":
    main()
    