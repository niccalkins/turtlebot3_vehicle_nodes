#!/usr/bin/env python3

"""This script is responsible for collecting photoresistor data sent
via a serial connection to the RPi responsible for running ROS topics.
This node will establish the serial connection, read the data as
it comes in, then relay that data using a user defined ROS topic.
"""

import time
import socket
import struct
import argparse
import threading
import rclpy
import numpy as np
from rclpy.node import Node
from nav_msgs.msg import Odometry
from ros_esc_interfaces.msg import Timekeeper

class UDPClientNode(Node):
    """This initializes the UDP client node.
    
    The object is initialized with the IP address of the Vicon computer,
    given as SERVER_IP, and given the SERVER_PORT number. Both of these
    numbers will not change.
    """

    def __init__(self, SERVER_IP='192.168.1.4', SERVER_PORT=12346):
        """This initializes the object."""

        super().__init__('vicon_odometry_publisher')

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to publish readings from an active Vicon system. ",
            "The user must specify an output topic to publish the data to. ",
            "Note that this node publishes Odometry messages to the ",
            "output topic."
        ])
        inp_timekeeper_topic_msg = "\n".join([
            "Please enter the input timekeeper topic to collect timekeeping info from, ",
            "e.g. '/timekeeper_chatter'."
        ])
        out_topic_msg = "\n".join([
            "Please enter the output topic you want this node to publish to, ",
            "e.g. '/vicon_odom_chatter'."
        ])
        display_msg = "\n".join([
            "Use this option to display the data this node is publishing in the terminal. ",
            "No data is printed to terminal by default."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('input_timekeeping_topic', type=str, help=inp_timekeeper_topic_msg)
        parser.add_argument('output_topic', type=str, help=out_topic_msg)
        parser.add_argument('--display', action=argparse.BooleanOptionalAction,
                             default=False, help=display_msg, dest="display")
        args = parser.parse_args()

        # Initialize variables
        self.start_time = None

        # Create a subscriber to the timekeeping topic
        # This will tell give timekeeping information to reference
        self.timekeeping_subscriber = self.create_subscription(
            Timekeeper, args.input_timekeeping_topic, self.timekeeping_callback, 10
        )

        # Create a publisher to the output topic
        self.vicon_publisher = self.create_publisher(
            Odometry, args.output_topic, 10
        )

        # Create a subscriber to the output topic
        # This will print out the data we're publishing in the terminal
        if args.display:
            self.vicon_subscriber = self.create_subscription(
                Odometry, args.output_topic, self.print_data, 10
            )

        # Initialize the data collection
        # Create a socket object for UDP communication
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        # Send an initial message to establish communication
        initial_message = "Hello, server! Ready to receive data."
        self.client_socket.sendto(initial_message.encode('utf-8'), (SERVER_IP, SERVER_PORT))
        self.get_logger().info(f"Sent initial message to server at {SERVER_IP}:{SERVER_PORT}")

        # Gather the vicon data
        # Create a thread, targeting gather_vicon_data
        vicon_data_thread = threading.Thread(target=self.gather_vicon_data, args=())
        # Start the thread
        vicon_data_thread.start()

    def timekeeping_callback(self, msg: Timekeeper):
        """This function collects the timekeeper information to reference."""

        # Collect the start time of the experiment to reference
        self.start_time = msg.start_time

    def print_data(self, msg=Odometry):
        """This function subscribes to the data this node is publishing and prints to terminal."""

        # Get the vehicle's position
        x = msg.pose.pose.position.x # pylint: disable=invalid-name
        y = msg.pose.pose.position.y # pylint: disable=invalid-name
        z = msg.pose.pose.position.z # pylint: disable=invalid-name

        # Get the vehicle's quaternions
        # For reference, see eqns (11a-c):
        # https://danceswithcode.net/engineeringnotes/quaternions/quaternions.html
        qw = msg.pose.pose.orientation.w # pylint: disable=invalid-name
        qx = msg.pose.pose.orientation.x # pylint: disable=invalid-name
        qy = msg.pose.pose.orientation.y # pylint: disable=invalid-name
        qz = msg.pose.pose.orientation.z # pylint: disable=invalid-name

        data_array = np.array([x, y, z, qw, qx, qy, qz])
        self.get_logger().info("Vicon Reading: "+str(data_array))

    def gather_vicon_data(self):
        """This receives data from the Vicon and relays it with ROS communication."""

        # This runs while we have an active communication link
        try:
            while True:
                # Receive data from the server
                data, server_address = self.client_socket.recvfrom(1024)
                # Format the data to seven sig figs
                message = struct.unpack('7f', data)

                # Organize the data into position and orientation arrays
                position = message[:3]
                orientation = message[3:]

                # Publish the reading
                self.publish_reading(position, orientation)

        # This runs if the communication is interrupted
        except KeyboardInterrupt:
            print("\nClient stopped.")

    def publish_reading(self, position, orientation):
        """This publishes the vicon data with ROS communication."""

        # Ensure we have a start time to reference
        if self.start_time is not None:
            # Create Odometry message
            odom_msg = Odometry()
            odom_msg.header.frame_id = "odom_frame"

            # Add the data
            odom_msg.pose.pose.position.x = position[0]
            odom_msg.pose.pose.position.y = position[1]
            odom_msg.pose.pose.position.z = position[2]
            odom_msg.pose.pose.orientation.x = orientation[0]
            odom_msg.pose.pose.orientation.y = orientation[1]
            odom_msg.pose.pose.orientation.z = orientation[2]
            odom_msg.pose.pose.orientation.w = orientation[3]

            # Get the current time
            current_time = time.time()
            # Subtract the start time to get the experiment time
            experiment_time = current_time - self.start_time
            # Add this timestamp to the message
            odom_msg.header.stamp.sec = int(experiment_time//1)
            odom_msg.header.stamp.nanosec = int(experiment_time%1*1e9)

            # Publish the message
            self.vicon_publisher.publish(odom_msg)

    def close_socket(self):
        """This shuts down the communication with the vicon."""

        # Close the socket
        self.client_socket.close()
        # Print a termination message
        self.get_logger().info(" Socket is Closed.")

def main(args=None):
    """This initializes and launches the node."""

    # Initialize ROS
    rclpy.init(args=args)
    # Create the node
    node = UDPClientNode()

    # This runs continuously
    try:
        rclpy.spin(node)
    # Until a user presses ctrl+c
    except KeyboardInterrupt:
        pass
    # Shutdown the vicon communication
    # Shutdown ROS
    finally:
        # We wait for a keyboard interrupt, and then run the following
        # Close the socket
        node.close_socket()
        # Destroy our node
        node.destroy_node()
        # Shutdown ros2 communications
        rclpy.try_shutdown()

if __name__ == "__main__":
    main()
