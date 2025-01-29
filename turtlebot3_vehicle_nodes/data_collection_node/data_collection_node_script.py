#!/usr/bin/env python3

"""The purpose of this script is to subscribe to active ROS2 nodes,
collect the data they are publishing, and then save to a csv file
for documentation. This node creates a "Test" folder which is appended
with the date and time the experiment was conducted. Within this test
folder, there will be four csv files which contain encoder data,
cost value data, filter output data, and controller output data.
In addition, there will be a comments text file where the filter 
configuration, and control function used to conduct the experiment
will be written out and recorded for future reference. The user can
select a directory to put these "Test" folders in by editing the
main launch file.
"""

import os
import csv
import json
import argparse
from datetime import datetime
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64, Float64MultiArray
from sensor_msgs.msg import PointCloud
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry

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
        filter_filepath_msg = "Please enter the filepath to the filter used for this test."
        controller_filepath_msg = "Please enter the filepath to the controller script used for this test."
        control_function_name_msg = "Please enter the name of the control function used."
        inp_encoder_topic_msg = "Please enter the input topic to take encoder data from."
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
        parser.add_argument('filter_filepath', type=str, help=filter_filepath_msg)
        parser.add_argument('controller_filepath', type=str, help=controller_filepath_msg)
        parser.add_argument('control_function_name', type=str, help=control_function_name_msg)
        # These arguments tell this node what topics to collect data from
        parser.add_argument('input_timekeeper_topic', type=str, help=inp_timekeeper_topic_msg)
        parser.add_argument('input_encoder_topic', type=str, help=inp_encoder_topic_msg)
        parser.add_argument('input_cost_topic', type=str, help=inp_cost_topic_msg)
        parser.add_argument('input_filter_topic', type=str, help=inp_filter_topic_msg)
        parser.add_argument('input_control_topic', type=str, help=inp_control_topic_msg)
        args = parser.parse_args()

        # Initialize the time variable
        self.current_time = 0
        # Save the cost function string
        self.cost_function = args.cost_function
        # Save the filter used as a string
        with open(args.filter_filepath,'r',encoding='utf-8') as file:
            self.filter_str = file.read()
        # Save the controller used as a string
        # Parse custom controller input, get the control function used
        # Parse that configuration to return the control function
        self.controller_str = parse_config(
            args.controller_filepath, 
            args.control_function_name
        )

        # Create a subscriber to the input timekeeper topic
        self.timekeeper_subscriber = self.create_subscription(
            Float64, args.input_timekeeper_topic, self.timekeeper_callback, 10
        )

        # Create a subscriber to the input encoder topic
        self.encoder_subscriber = self.create_subscription(
            Float64MultiArray, args.input_encoder_topic, self.encoder_callback, 10
        )

        # Create a subscriber to the input cost value topic
        self.cost_value_subscriber = self.create_subscription(
            Float64MultiArray, args.input_cost_topic, self.cost_callback, 10
        )

        # Create a subscriber to the input filter value topic
        self.filter_value_subscriber = self.create_subscription(
            Float64MultiArray, args.input_filter_topic, self.filter_callback, 10
        )

        # Create a subscriber to the input controller value topic
        self.control_value_subscriber = self.create_subscription(
            Twist, args.input_control_topic, self.controller_callback, 10
        )

        # Initialize variables
        self.encoder_data = None
        self.cost_data = None
        self.filter_data = None
        self.control_data = None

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
        # Create a csv filepath to hold cost value information
        self.cost_filepath = f"{new_folder}/cost_value.csv"
        # Create a csv filepath to hold filter value information
        self.filter_filepath = f"{new_folder}/filter_value.csv"
        # Create a csv filepath to hold control value information
        self.control_filepath = f"{new_folder}/control_value.csv"
        # Create a comments file to hold relevant information
        self.comments_filepath = f"{new_folder}/comments.txt"
        # Write the cost function, filter, and controller used
        # for this test to the comment file to reference
        self.make_comment_file()

    def timekeeper_callback(self,msg=Float64):
        """This function collects the current timekeeper time.

        This time is saved and used as a timestamp in other
        callback functions when writing to the csv file. Every
        time we get a new value from the timekeeper topic, we
        append the data we have to the csv files.
        """

        # Collect the current time
        self.current_time = msg.data

        # Save our data to the csv files
        self.append_csv_file(self.encoder_filepath,self.encoder_data)
        self.append_csv_file(self.cost_filepath,self.cost_data)
        self.append_csv_file(self.filter_filepath,self.filter_data)
        self.append_csv_file(self.control_filepath,self.control_data)

    def encoder_callback(self,msg=Float64MultiArray):
        """This function collects the encoder information."""

        # Get the encoder reading
        self.encoder_data = [msg.data[0]]

    def cost_callback(self,msg=Float64MultiArray):
        """This function collects the cost value information.

        The cost value is an array of variable length.
        The function will write data organized in the following columns:
        timestamp, cost_value_1, cost_value_2, cost_value_3, ....
        """

        # Collect the cost value
        self.cost_data = [msg.data[0]]

    def filter_callback(self,msg=Float64MultiArray):
        """This function collects the filter value information.

        The filter value is an array of variable length.
        The function will write data organized in the following columns:
        timestamp, filter_value_1, filter_value_2, filter_value_3, ....
        """

        # Collect the filter value
        self.filter_data = msg.data

    def controller_callback(self,msg=Twist):
        """This function collects the controller output twist information.

        The control value is an array of variable length.
        The function will write data organized in the following columns:
        timestamp, vx, vy, vz, wx, wy, wz
        """

        # Parse a twist message to get velocities
        self.control_data = [msg.linear.x,msg.linear.y,msg.linear.z,
                             msg.angular.x,msg.angular.y,msg.angular.z]

    def make_comment_file(self):
        """This function creates a comments file after the user has stopped the test.

        The cost function, filter, and controller used are all recorded in this comment file.
        """

        # Define a string to separate the comment file sections
        separator = "-------------------------------------------------------------------"
        # Create the comments file
        with open(self.comments_filepath, mode="w", encoding='utf-8') as comment:
            comment.write(separator)

            # Leave space at the top for user comments
            comment.write("\nUser Comments:")
            comment.write("\n")
            comment.write("\n")
            comment.write("\n")
            comment.write("\n"+separator)

            # Record the date and time the simulation was conducted
            comment.write("\nSimulation Conducted At:")
            comment.write("\n"+self.date_time_str)
            comment.write("\n"+separator)

            # Record the filter used
            comment.write("\nFilter Used:")
            comment.write("\n"+self.filter_str)
            comment.write("\n"+separator)

            # Record the controller used
            comment.write("\nController Used:")
            comment.write("\n"+self.controller_str)
            comment.write("\n"+separator)

    def append_csv_file(self,filepath,data):
        """This function appends the csv file with the data and a timestamp."""

        # Check that the data variable isn't None, if there isn't data don't write anything
        if data is not None:
            # Append the odometry csv file
            with open(filepath, mode="a", newline="",encoding="utf-8") as file:
                log = csv.writer(file)
                # Insert the timestamp at the front of the data list
                data.insert(0,self.current_time)
                # Write the data to the file
                log.writerow(data)

def parse_config(controller_file, function_name):
    """This function parses a dictionary where the controller is specified.

    This function will read the file at the specified filepath. It searches
    for the specified function, then returns the function text as a string.
    """

    # Get the filepath to the controller script
    filepath = controller_file
    # Get the script name from the filepath
    script_name = filepath.split("/")[-1]
    # Remove the tag at the end of the script name
    script_name = script_name.split(".")[0]
    # Get the name of the function to look for in that file
    funct_name = function_name

    # Open the script at the filepath
    with open(filepath, mode='r', encoding='utf-8') as file:
        # Read the file
        file_text = file.read()
        # Split the string of text up by defined methods
        split_text = file_text.split("def ")
        # Loop through the split strings
        for entry in enumerate(split_text):
            # Get the text for this segment
            text = entry[1]
            # If the first part of this string matches the
            # name of the function we are using
            if text[:len(funct_name)] == funct_name:
                # Collect the control function written as a string
                control_function_str = "def "+text

    return control_function_str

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
    