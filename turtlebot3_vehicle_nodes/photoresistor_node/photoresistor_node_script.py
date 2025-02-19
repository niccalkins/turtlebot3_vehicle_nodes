#!/usr/bin/env python3

"""This script is responsible for collecting photoresistor data sent
via a serial connection to the RPi responsible for running ROS topics.
This node will establish the serial connection, read the data as
it comes in, then relay that data using a user defined ROS topic.
"""

import serial
import struct
import argparse
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray

class PhotoresistorNode(Node):
    """This node publishes photoresistor data it receives from a serial connection."""

    def __init__(self):
        super().__init__("photoresistor_node")

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to publish readings from a photoresistor. ",
            "The user must specify an output topic to publish the data to. ",
            "Note that this node publishes Float64MultiArray messages to the ",
            "output topic."
        ])
        out_topic_msg = "\n".join([
            "Please enter the output topic you want this node to publish to, ",
            "e.g. '/photoresistor_chatter'."
        ])
        display_msg = "\n".join([
            "Use this option to display the data this node is publishing in the terminal. ",
            "No data is printed to terminal by default."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('output_topic', type=str, help=out_topic_msg)
        parser.add_argument('--display', action=argparse.BooleanOptionalAction,
                             default=False, help=display_msg, dest="display")
        args = parser.parse_args()

        # Initialize the serial object
        self.ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=5)
        self.ser.reset_input_buffer()

        # Create a publisher that publishes the photoresistor data
        self.photoresistor_publisher = self.create_publisher(
            Float64MultiArray, args.output_topic, 100
        )

        # Create a subscriber to the output topic
        # This will print out the data we're publishing in the terminal
        if args.display:
            self.photoresistor_subscriber = self.create_subscription(
                Float64MultiArray, args.output_topic, self.print_data, 10
            )
        
        # Gather the serial data
        self.gather_serial_data()

    def gather_serial_data(self):
        """This gathers data from the serial connection."""

        # Using the serial connection to get the photoresistor data
        with self.ser:
            # This runs continuously
            while True:
                # Get the data read from the serial connection
                value = self.ser.readline().decode('utf-8').rstrip()
                # Attempt to convert this value to a float
                try:
                    self.output = float(value)
                    # Publish this value to the ROS output topic
                    self.publish_reading()
                except ValueError:
                    pass

    def publish_reading(self):
        """This publishes the photoresistor data with ROS communication."""

        # Create the message
        msg = Float64MultiArray()
        msg.data = [self.output]
        # Publish the message to the output topic
        self.photoresistor_publisher.publish(msg)

    def print_data(self, msg=Float64MultiArray):
        """This function subscribes to the data this node is publishing and prints to terminal."""

        self.get_logger().info("Photoresistor Reading: "+str(msg.data))

def main(args=None):
    """This initializes and runs the photoresistor node."""

    # Initialize ros2 communications
    rclpy.init(args=args)
    # Create a node
    node = PhotoresistorNode()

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

if __name__ == '__main__':
    main()
