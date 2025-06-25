#!/usr/bin/env python3

"""This script is responsible for collecting photoresistor data sent
via a serial connection to the RPi responsible for running ROS topics.
This node will establish the serial connection, read the data as
it comes in, then relay that data using a user defined ROS topic.
"""

import time
import serial
import argparse
import threading
import rclpy
from rclpy.node import Node
from ros_esc_interfaces.msg import Timekeeper, StampedFloat64MultiArray

class PhotoresistorNode(Node):
    """This node publishes photoresistor data it receives from a serial connection."""

    def __init__(self):
        super().__init__("photoresistor_node")

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to publish readings from a photoresistor. ",
            "The user can select if they would like to utilize Voltage or ",
            "Resistance readings from the photoresistor sensor.",
        ])
        inp_timekeeper_topic_msg = "\n".join([
            "Please enter the input timekeeper topic to collect timekeeping info from, ",
            "e.g. '/timekeeper_chatter'."
        ])
        out_topic_msg = "\n".join([
            "Please enter the output topic you want this node to publish to, ",
            "e.g. '/photoresistor_chatter'."
        ])
        value_of_interest_msg = "\n".join([
            "Please select the value of interest to operate with from the photoresistor, ",
            "either 'Voltage' or 'Resistance'."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('input_timekeeping_topic', type=str, help=inp_timekeeper_topic_msg)
        parser.add_argument('output_topic', type=str, help=out_topic_msg)
        parser.add_argument('mode', type=str, help=value_of_interest_msg)
        args = parser.parse_args()

        # Initialize variables
        self.start_time = None
        self.output = None
        # Initialize the serial object
        self.ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=5)
        self.ser.reset_input_buffer()

        # Create a subscriber to the timekeeping topic
        # This will tell give timekeeping information to reference
        self.timekeeping_subscriber = self.create_subscription(
            Timekeeper, args.input_timekeeping_topic, self.timekeeping_callback, 10
        )

        # Create a publisher that publishes the photoresistor data
        self.photoresistor_publisher = self.create_publisher(
            StampedFloat64MultiArray, args.output_topic, 100
        )

        # Initialize the mode for the selected value of interest
        # The value of interest may either be Voltage or Resistance
        warn_msg = "Please select either 'Voltage' or 'Resistance' for the photoresistor node."
        assert args.mode in ['Voltage', 'Resistance'], warn_msg
        # Initialize the mode
        self.mode = args.mode

        # Gather the serial data
        # Create a thread, targeting gather_serial_data
        serial_data_thread = threading.Thread(target=self.gather_serial_data, args=())
        # Start the thread
        serial_data_thread.start()

    def timekeeping_callback(self, msg: Timekeeper):
        """This function collects the timekeeper information to reference."""

        # Collect the start time of the experiment to reference
        self.start_time = msg.start_time

    def gather_serial_data(self):
        """This gathers data from the serial connection."""

        # Using the serial connection to get the photoresistor data
        with self.ser:
            # This runs continuously
            while True:
                # Try to parse the data string
                try:
                    # The Arduino board is sending data in a string
                    values = self.ser.readline().decode('utf-8').rstrip()
                    
                    # The data is in the format:
                    # v: (float), r: (float)

                    # Split the string by the comma
                    values_list = values.split(',')

                    # Split the first entry by spaces
                    entry_one = values_list[0].split(' ')
                    # The voltage value is the last entry
                    # Multiply by negative one to ensure
                    # we are doing a minimization problem
                    voltage = float(entry_one[-1]) * -1

                    # Split the second entry by spaces
                    entry_two = values_list[1].split(' ')
                    # The resistance value is the last entry
                    resistance = float(entry_two[-1])

                    # If the user selects the Voltage mode
                    if self.mode == 'Voltage':
                        self.output = voltage
                    # If the user selects the Resistance mode
                    else:
                        self.output = resistance

                    # Publish this value to the ROS output topic
                    self.publish_reading()
                
                # If an error is encountered, skip to the beginning of the loop
                except:
                    continue

    def publish_reading(self):
        """This publishes the photoresistor data with ROS communication."""

        # Ensure we have a start time and output value to reference
        if self.start_time is not None and self.output is not None:
            # Create the message
            msg = StampedFloat64MultiArray()
            # Add the header depending on the mode
            if self.mode == "Voltage":
                msg.header = "Photoresistor Voltage (V) Value"
            else:
                msg.header = "Photoresistor Resistance (ohms) Value"
            # Add the data
            msg.data = [self.output]

            # Get the current time
            current_time = time.time()
            # Subtract the start time to get the experiment time
            experiment_time = current_time - self.start_time
            # Add this timestamp to the message
            msg.timestamp = experiment_time

            # Publish the message to the output topic
            self.photoresistor_publisher.publish(msg)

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
