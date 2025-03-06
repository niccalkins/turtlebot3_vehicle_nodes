#!/usr/bin/env python3

"""The purpose of this script is to subscribe to active ROS2 nodes,
collect the data they are publishing, and then save to a csv file
for documentation. This node creates a "Test" folder which is appended
with the date and time the experiment was conducted. Within this test
folder, there will be csv files which contain encoder data,
cost value data, filter output data, and controller output data.
In addition, there will be a comments text file where the configuration
files and objects used will be written out and recorded for future
reference. The user can select a directory to put these "Test" folders
in by editing the main launch file.
"""

import os
import csv
import json
import argparse
from datetime import datetime
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from ros_esc_interfaces.msg import Timekeeper, StampedFloat64MultiArray
from ros_esc.config_parsing import parse_object_into_str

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
        controller_filepath_msg = "Please enter the filepath to the controller script used for this test."
        inp_encoder_topic_msg = "Please enter the input topic to take encoder data from."
        inp_vicon_topic_msg = "Please enter the input topic to take vicon data from."
        inp_cost_topic_msg = "Please enter the input topic to take cost data from."
        inp_filter_topic_msg = "Please enter the input topic to take filter data from."
        inp_control_topic_msg = "Please enter the input topic to take control data from."
        inp_timekeeper_topic_msg = "Please enter the input topic to take timekeeper data from."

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
        parser.add_argument('input_cost_topic', type=str, help=inp_cost_topic_msg)
        parser.add_argument('input_filter_topic', type=str, help=inp_filter_topic_msg)
        parser.add_argument('input_control_topic', type=str, help=inp_control_topic_msg)
        parser.add_argument('--collect_vicon_data', type=str,
                            help=inp_vicon_topic_msg, dest="input_vicon_topic")
        args = parser.parse_args()

        # Get the current time
        now = datetime.now()
        # Edit the date time string
        self.date_time_str = now.strftime("%Y-%m-%d_%H-%M-%S")
        # Create a default name for the new folder
        folder_title = f"Test_{self.date_time_str}"
        # Create the new folder to hold the test data
        new_folder = f"{args.filepath}/{folder_title}"
        # Create the new folder in the desired filepath directory
        os.makedirs(new_folder,exist_ok=True)

        # Create a csv filepath to hold encoder information
        self.encoder_filepath = f"{new_folder}/encoder.csv"
        # Create a csv filepath to hold vicon information
        self.vicon_filepath = f"{new_folder}/vicon_odom.csv"
        # Create a csv filepath to hold cost value information
        self.cost_filepath = f"{new_folder}/cost_value.csv"
        # Create a csv filepath to hold filter value information
        self.filter_filepath = f"{new_folder}/filter_value.csv"
        # Create a csv filepath to hold control value information
        self.control_filepath = f"{new_folder}/control_value.csv"
        # Create a comments file to hold relevant information
        self.comments_filepath = f"{new_folder}/comments.txt"

        # Save the rotate frame config used as a string
        with open(args.rot_frame_filepath, 'r', encoding='utf-8') as file:
            rotate_frame_config_str = file.read()
        # Save the rotate frame objects used as a string
        rotate_frame_controller_names = []
        rotate_frame_obj_list = []
        with open(args.rot_frame_filepath, 'r', encoding='utf-8') as file:
            # Convert into a dictionary
            config_dict = json.load(file)
        # Loop through the entries in the config dict
        for entry in config_dict:
            # Get the velocity controller dictionary
            velo_controller_dict = config_dict[entry]
            # Each entry name denotes the name of the velocity controller topic to publish to
            rotate_frame_controller_names.append(entry)
            # Parse the spin profile configuration
            spin_profile_obj_str = parse_object_into_str(velo_controller_dict)
            # Append to list
            rotate_frame_obj_list.append(spin_profile_obj_str)

        # Save the filter used as a string
        with open(args.filter_filepath,'r',encoding='utf-8') as file:
            filter_str = file.read()

        # Save the controller config used as a string
        with open(args.controller_filepath, 'r', encoding='utf-8') as file:
            # Convert the file into a string
            controller_config_str = file.read()
        # Save the controller object used as a string
        with open(args.controller_filepath, 'r', encoding='utf-8') as file:
            # Convert the file into a dictionary
            config_dict = json.load(file)
            # Get the controller object string
            controller_obj_str = parse_object_into_str(config_dict)
        
        # Save these strings into a list
        configs_as_strings = [
            rotate_frame_config_str, filter_str, controller_config_str
        ]
        objects_as_strings = [
            rotate_frame_obj_list, controller_obj_str
        ]
        names_as_strings = [
            rotate_frame_controller_names
        ]
        self.files_as_strings = [configs_as_strings, objects_as_strings, names_as_strings]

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

        # If we're collecting vicon data
        if args.input_vicon_topic is not None:
            # Create a subscriber to the input vicon topic
            self.vicon_subscriber = self.create_subscription(
                Odometry, args.input_vicon_topic, self.vicon_callback, 10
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
            # Convert the timekeeper info into strings and save into list
            timekeeper_info = [str(start_time), str(timekeeping_mode)]
            # Write the comment file to document the test
            create_comment_file(
                self.date_time_str, timekeeper_info,
                self.files_as_strings, self.comments_filepath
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
        append_csv_file(self.encoder_filepath, data)

    def vicon_callback(self, msg=Odometry):
        """This function collects the vicon information."""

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
        append_csv_file(self.vicon_filepath, data)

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
        append_csv_file(self.cost_filepath, data)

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
        append_csv_file(self.filter_filepath, data)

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
        append_csv_file(self.control_filepath, data)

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

def create_comment_file(date_time_str, timekeeper_info, files_as_strings, filepath):
    """This function creates a comments file to reference what was used for an experiment."""

    # Unpack the timekeeper info
    start_time = timekeeper_info[0]
    timekeeper_mode = timekeeper_info[1]
    # Unpack the lists
    configs_as_strings = files_as_strings[0]
    rotate_frame_config_str = configs_as_strings[0]
    filter_str = configs_as_strings[1]
    controller_config_str = configs_as_strings[2]


    objects_as_strings = files_as_strings[1]
    rotate_frame_obj_list = objects_as_strings[0]
    controller_obj_str = objects_as_strings[1]

    names_as_strings = files_as_strings[2]
    rotate_frame_controller_names = names_as_strings[0]


    # Define a string to separate the comment file sections
    separator = "-------------------------------------------------------------------"
    # Create the comments file
    with open(filepath, mode="w", encoding='utf-8') as comment:
        comment.write(separator)

        # Leave space at the top for user comments
        comment.write("\nUser Comments:")
        comment.write("\n")
        comment.write("\n")
        comment.write("\n")
        comment.write("\n"+separator)

        # Record the date and time the simulation was conducted
        comment.write("\nExperiment Conducted At:")
        comment.write("\n"+date_time_str)
        comment.write("\n"+separator)

        # Record the timekeeper start time
        comment.write("\nTimekeeper Information:")
        comment.write("\nStart Time:")
        comment.write("\n"+start_time)
        comment.write("\nTimekeeper Mode:")
        comment.write("\n"+timekeeper_mode)
        comment.write("\n"+separator)

        # Record the rotate frame config file used
        comment.write("\nRotate Frame Configuration Used:")
        comment.write("\n"+rotate_frame_config_str )
        comment.write("\n"+separator)

        # Record the rotate frame objects used
        for entry in enumerate(rotate_frame_controller_names):
            # Get the index
            index = entry[0]
            # Get the velocity controller name
            name = entry[1]
            # Get the object string
            obj_str = rotate_frame_obj_list[index]
            # Record the object string
            comment.write("\nRotate Frame Velocity Controller Name:")
            comment.write("\n"+name)
            comment.write("\n")
            comment.write("\nSpin Profile Object Used:")
            comment.write("\n"+obj_str)
            comment.write("\n"+separator)

        # Record the filter used
        comment.write("\nFilter Configuration Used:")
        comment.write("\n"+filter_str)
        comment.write("\n"+separator)

        # Record the controller used
        comment.write("\nController Configuration Used:")
        comment.write("\n"+controller_config_str)
        comment.write("\n"+separator)

        # Record the controller object used
        comment.write("\nController Object Used:")
        comment.write("\n"+controller_obj_str)
        comment.write("\n"+separator)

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
    