#!/usr/bin/env python3

"""This script is responsible for collecting microphone data sent
via a serial connection to the RPi responsible for running ROS topics.
This node will establish the serial connection, read the mic data as
it comes in, then relay that data using a user defined ROS topic.
"""

import serial
import struct
import argparse
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray

class MicrophoneNode(Node):
    """This node publishes microphone data it receives from a serial connection."""

    def __init__(self):
        super().__init__("microphone_node")

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to publish readings from a Bruel & Kjaer 20kHz ",
            "Precision Array Type 4958 Microphone connected to a MCC 172 Daqhat. ",
            "The data collection and analysis is all handled by a separate RPi, ",
            "however any results are sent via a serial connection to this RPi ",
            "responsible for running the ROS nodes. Upon execution, this node ",
            "reads microphone data it gets from the serial connection, and relays ",
            "it using ROS communication. The user must specify an output topic to ",
            "publish the data to. Note that this node publishes Float64MultiArray ",
            "messages to the output topic."
        ])
        out_topic_msg = "\n".join([
            "Please enter the output topic you want this node to publish to, ",
            "e.g. '/microphone_chatter'."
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
        self.ser = serial.Serial('/dev/ttyS0', 115200, timeout=5)

        # Create a publisher that publishes the microphone data
        self.microphone_publisher = self.create_publisher(
            Float64MultiArray, args.output_topic, 100
        )

        # Create a subscriber to the output topic
        # This will print out the data we're publishing in the terminal
        if args.display:
            self.microphone_subscriber = self.create_subscription(
                Float64MultiArray, args.output_topic, self.print_data, 10
            )
        
        # Gather the serial data
        self.gather_serial_data()

    def gather_serial_data(self):
        """This gathers data from the serial connection."""

        # Using the serial connection to the other RPi publishing the mic data
        with self.ser:
            # This runs continuously
            while True:
                # Get the byte read from the serial connection
                # one float is represented by 4 bytes
                line = self.ser.read(4)
                # Convert this to a float value
                self.output = struct.unpack('f', line)[0]
                # Publish this value to the ROS output topic
                self.publish_reading()

    def publish_reading(self):
        """This publishes the microphone data with ROS communication."""

        # Create the message
        msg = Float64MultiArray()
        msg.data = [self.output]
        # Publish the message to the mic_chatter topic
        self.microphone_publisher.publish(msg)

    def print_data(self,msg=Float64MultiArray):
        """This function subscribes to the data this node is publishing and prints to terminal."""

        self.get_logger().info("Microphone Reading: "+str(msg.data))

def main(args=None):
    """This initializes and runs the microphone node."""

    # Initialize ros2 communications
    rclpy.init(args=args)
    # Create a node, give it our configured hat object
    node = MicrophoneNode()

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
