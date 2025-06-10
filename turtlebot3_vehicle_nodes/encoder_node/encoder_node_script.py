#!/usr/bin/env python3

"""The purpose of this script is to publish rotary encoder readings that
measure the angular position of the sensor frame as it spins atop the
turtlebot. This encoder node reads the feedback PWM signal from the
Parallax 360 Feedback servo motor and converts the PWM to an angular
position in radians. The user is able to set the publishing & sampling
rate of this encoder node with an optional command line argument.
"""

import os
import time
import sys
sys.path.append(os.path.expanduser(
    "~/ros2_ws/src/turtlebot3_vehicle_nodes/turtlebot3_vehicle_nodes"
))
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
            "frame in units of radians."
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
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('input_timekeeping_topic', type=str, help=inp_timekeeper_topic_msg)
        parser.add_argument('output_topic', type=str, help=out_topic_msg)
        parser.add_argument('--publish_rate', type=int,
                            help=publish_rate_msg, dest="rate")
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
        # Ensure we have the data we need to publish
        if angle is not None:
            # Publish this reading with ros2 communications
            ros_msg = StampedFloat64MultiArray()
            # Add the header
            ros_msg.header = "Encoder Reading"
            # Convert degrees to radians, add the data
            ros_msg.data = [float(angle/180*np.pi)]

            # If we have a timestamp, publish with a timestamp
            # we don't necessairly need a timestamp to publish with this node
            if self.start_time is not None:
                # Get the current time
                current_time = time.time()
                # Subtract the start time to get the experiment time
                experiment_time = current_time - self.start_time
                # Add this timestamp to the message
                ros_msg.timestamp = experiment_time

            # Publish the message
            self.encoder_publisher.publish(msg=ros_msg)

def setup_pins():
    """This function sets up the pins on the RPI for PWM use.

    Note the Raspberry Pi GPIO pin 23 is used to receive encoder PWM readings.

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
    """Performs setup, then starts recording data from encoder."""

    # Set up our pins and raspberry pi
    encoder = setup_pins()

    # Initialize ros2 communications
    rclpy.init(args=args)
    # Create a node inside this program
    # Pass our encoder into our node
    node = EncoderNode(encoder)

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
