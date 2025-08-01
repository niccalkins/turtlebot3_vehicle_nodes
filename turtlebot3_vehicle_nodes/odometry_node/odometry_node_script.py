#!/usr/bin/env python3

"""This script is responsible for collecting odometry data to track
the position of the vehicle during an experiment.

This odometry data may come from the Turtlebot's built in odom topic,
in which case this data is a dead reckoning estimation of the position
based on the encoders on the driving Dynamixel servo motors at the
bottom of the robot. Note that the position data from this topic is in
meters.

This odometry data may also come from the DSIM lab's Vicon motion capture
system. In this case, the position data is transmitted via UDP server and
client communication over the DSIM Overwatch Wifi network. Note that the
position data from this topic is in millimeters. While the position data
is fairly reliable, the orientation data used to estimate the vehicle's
heading is not very good.
"""

import time
import socket
import struct
import argparse
import threading
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from ros_esc_interfaces.msg import Timekeeper

class OdometryNode(Node):
    """This initializes the Odometry node.

    If we're collecting Odometry messages from the Turtlebot's encoders
    on the Dynamixel driving servo motors, we simply subscribe to the
    odom topic that is created when launching the vehicle bringup launch file.
    
    If we're collecting Odometry messages from the Vicon system,
    we initialize the UDP client. The object is initialized with the IP
    address of the Vicon computer, given as SERVER_IP, and given the
    SERVER_PORT number. Both of these numbers will not change.
    """

    def __init__(self, SERVER_IP='192.168.1.4', SERVER_PORT=12346):
        """This initializes the object."""

        super().__init__('odometry_publisher')

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to publish odometry readings. By default the ",
            "odometry data comes from the encoders on the vehicle's driving ",
            "servo motors, which gives a dead reckoning estimate of position. ",
            "However, odometry data may also come from an active Vicon motion ",
            "capture system setup for the lab environment. This position data ",
            "typically more reliable than the default dead reckoning method. ",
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
        odom_method_msg = "\n".join([
            "Please enter the method used to collect odometry data, either ",
            "'dead_reckoning' or 'vicon'."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('input_timekeeping_topic', type=str, help=inp_timekeeper_topic_msg)
        parser.add_argument('output_topic', type=str, help=out_topic_msg)
        parser.add_argument('--odom_method', type=str,
                            help=odom_method_msg, dest="method")
        args = parser.parse_args()

        # Initialize variables
        self.start_time = None

        # Create a subscriber to the timekeeping topic
        # This will tell give timekeeping information to reference
        self.timekeeping_subscriber = self.create_subscription(
            Timekeeper, args.input_timekeeping_topic, self.timekeeping_callback, 10
        )

        # Create a publisher to the output topic
        self.odom_publisher = self.create_publisher(
            Odometry, args.output_topic, 10
        )

        # If we're using the dead reckoning method to collect odometry messages
        if args.method == 'dead_reckoning':
            # Set the odometry mode
            self.odom_mode = 'dead_reckoning'

            # Create a subscriber to the built in odometry topic
            # This will tell give odometry information to reference
            self.odom_subscriber = self.create_subscription(
                Odometry, '/odom', self.odom_callback, 10
            )

        # If we're using the vicon method to collect odometry messages
        elif args.method == 'vicon':
            # Set the odometry mode
            self.odom_mode = 'vicon'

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

    def odom_callback(self, msg: Odometry):
        """This function collects the Odometry messages from the built in odom topic.
        
        This function merely relays the position and orientation data from the Odometry
        messages it receives. However this node will publish this data with the appropriate
        timestamp which is referenced to the start time of the experiment.
        """

        # Get the position
        position = [
            msg.pose.pose.position.x,
            msg.pose.pose.position.y,
            msg.pose.pose.position.z
        ]

        # Get the orientation
        orientation = [
            msg.pose.pose.orientation.x,
            msg.pose.pose.orientation.y,
            msg.pose.pose.orientation.z,
            msg.pose.pose.orientation.w
        ]

        # Publish the reading
        self.publish_reading(position, orientation)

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
                # Convert units of mm to meters for position data
                position = [x/1000 for x in message[:3]]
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
            self.odom_publisher.publish(odom_msg)

    def close_socket(self):
        """This shuts down the communication with the vicon."""

        # Check if we're using the vicon mode
        if self.odom_mode == 'vicon':
            # Close the socket
            self.client_socket.close()
            # Print a termination message
            self.get_logger().info(" Socket is Closed.")

def main(args=None):
    """This initializes and launches the node."""

    # Initialize ROS
    rclpy.init(args=args)
    # Create the node
    node = OdometryNode()

    # This runs continuously
    try:
        rclpy.spin(node)
    # Until a user presses ctrl+c
    except KeyboardInterrupt:
        pass
    # Shutdown the vicon communication if necessary
    # Shutdown ROS
    finally:
        # We wait for a keyboard interrupt, and then run the following
        # Close the socket if needed
        node.close_socket()
        # Destroy our node
        node.destroy_node()
        # Shutdown ros2 communications
        rclpy.try_shutdown()

if __name__ == "__main__":
    main()
