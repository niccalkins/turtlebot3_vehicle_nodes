#!/usr/bin/env python3

"""The purpose of this script is to publish rotary encoder readings that
measure the angular position of the sensor frame as it spins atop the
turtlebot. This script creates an encoder node which reads the feedback
signal from the Parallax 360 Feedback servo motor and converts the PWM
to an angular position in radians. This node publishes Float64 messages
to the output topic. The user is able to set the publishing & sampling
rate of this encoder node with an optional command line argument.
"""

import os
import time
import sys
filepath = os.path.expanduser(
    "~/turtlebot3_ws/src/turtlebot3_vehicle_nodes/turtlebot3_vehicle_nodes"
)
sys.path.append(filepath)
import argparse
import rclpy
from rclpy.node import Node
import pigpio
import numpy as np
from ros_esc_interfaces.msg import Timekeeper, StampedFloat64MultiArray
from parallax_360_servo_communication import read_pwm

class EncoderNode(Node):
    """This node publishes the angular position of the rotating frame."""

    def __init__(self,encoder):
        # Call the constructor of the upper class
        super().__init__("encoder_node")

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to publish absolute rotary encoder readings from the ",
            "Parallax 360 Feedback servo motor driving the rotation of the sensor frame. ",
            "Upon execution, this node publishes the angular positions of the rotating ",
            "frame in units of radians. The user must specify an output topic to publish ",
            "data to. Note that this node publishes Float64 messages to the output topic."
        ])
        inp_timekeeper_topic_msg = "\n".join([
            "Please enter the input timekeeper topic to collect timekeeping info from, ",
            "e.g. '/timekeeper_chatter'."
        ])
        out_topic_msg = "\n".join([
            "Please enter the output topic you want this node to publish to, ",
            "e.g. '/encoder_chatter'."
        ])
        publish_rate_msg = "\n".join([
            "Please enter a desired publishing rate for this node."
        ])
        display_msg = "\n".join([
            "Use this option to display the data this node is publishing in the terminal. ",
            "No data is printed to terminal by default."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('input_timekeeping_topic', type=str, help=inp_timekeeper_topic_msg)
        parser.add_argument('output_topic', type=str, help=out_topic_msg)
        parser.add_argument('--publish_rate', type=int,
                            help=publish_rate_msg, dest="rate")
        parser.add_argument('--display', action=argparse.BooleanOptionalAction,
                             default=False, help=display_msg, dest="display")
        args = parser.parse_args()

        # Setup items needed to read the servo motor feedback
        # Initialize objects
        self.encoder = encoder
        # Initialize variables
        self.start_time = None
        # Define the publishing & sampling rate for the encoder
        if args.rate is not None:
            publish_rate = args.rate
        else:
            publish_rate = 20 # Units of Hz

        # Create a subscriber to the timekeeping topic
        # This will tell give timekeeping information to reference
        self.timekeeping_subscriber = self.create_subscription(
            Timekeeper, args.input_timekeeping_topic, self.timekeeping_callback, 10
        )

        # Create a publisher to the output topic
        # This will publish the angular position of the rotating frame
        self.encoder_publisher = self.create_publisher(
            StampedFloat64MultiArray, args.output_topic, 10
        )

        # Create a callback function to publish encoder readings
        self.publish_timer = self.create_timer(1/publish_rate, self.publish_reading)

        # Create a subscriber to the output topic
        # This will print out the data we're publishing in the terminal
        if args.display:
            self.encoder_subscriber = self.create_subscription(
                StampedFloat64MultiArray, args.output_topic, self.print_data, 10
            )

    def timekeeping_callback(self, msg: Timekeeper):
        """This function collects the timekeeper information to reference."""

        # Collect the start time of the experiment to reference
        self.start_time = msg.start_time

    def encoder_read(self):
        """This function reads the PWM from the feedback pin and converts to an angular position."""

        # Get the current angle measurement from the feedback pin
        angle = self.encoder.read()
        
        return angle

    def publish_reading(self):
        """This function publishes the reading."""

        # Get the encoder reading
        angle = self.encoder_read()
        if angle is None:
            pass
        else:
            # Publish this reading with ros2 communications
            ros_msg = StampedFloat64MultiArray()
            # Add the header
            ros_msg.header = "Encoder Reading"
            # Convert degrees to radians, add the data
            ros_msg.data = [float(angle/180*np.pi)]

            # If we have a timestamp, publish with a timestamp
            if self.start_time is not None:
                # Get the current time
                current_time = time.time()
                # Subtract the start time to get the experiment time
                experiment_time = current_time - self.start_time
                # Add this timestamp to the message
                ros_msg.timestamp = experiment_time

            # Publish the message
            self.encoder_publisher.publish(msg=ros_msg)

    def print_data(self, msg=StampedFloat64MultiArray):
        """This function subscribes to the data this node is publishing and prints to terminal."""

        self.get_logger().info("Encoder Reading: "+str(msg.data)+" radians")

def setup_pins():
    """This function sets up the pins on the RPI for PWM use.

    Note the GPIO pin 23 is used to receive encoder PWM readings.

    See the following link for more information on PWM generation:
    https://www.electronicwings.com/raspberry-pi/raspberry-pi-pwm-generation-using-python-and-c
    """

    # Create a pi object
    pi_obj = pigpio.pi()
    # Setup the feedback pin
    fbk_pin = 23
    # Create a read pwm object
    encoder = read_pwm(pi_obj, fbk_pin)

    return encoder

def main(args=None):
    """Performs setup, then starts recording data from encoder.

    This uses ros2 communications to create an encoder node.
    This node will create a publisher that publishes data, and
    a subscriber that subscribes to that data and prints
    to the log.
    """

    # Set up our pins and raspberry pi
    encoder = setup_pins()

    # Initialize ros2 communications
    rclpy.init(args=args)
    # Create a node inside this program
    # Pass our encoder into our node
    node = EncoderNode(encoder)

    # We use the spin() function to keep a node alive, it will run continuously
    # until you kill the node with ctrl + c. While the node is kept alive, all of
    # the node callbacks are able to be run. We keep this node alive to communicate with
    # ros2 functionalities until we want to kill it.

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
