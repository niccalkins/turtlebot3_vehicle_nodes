#!/usr/bin/env python3

"""The purpose of this script is to publish angular velocity commands
to a rotating sensor frame as it spins atop the turtlebot. This script
creates a rotate frame node which sends PWM command signals to the Parallax
360 Feedback servo motor. This node subscribes to a user specified input
topic which sends encoder information. This node expects Float64 messages
from this input topic.

To begin a test, the instant the first velocity command gets sent to the
motor is considered the test's 'start time'. This node is responsible for
publishing timekeeping information based off this start time to sync up any
time dependent components used. This node publishes Float64 messages
containing timekeeping information to this output topic.

The user has the freedom to alter the parameters of the rotating
sensor frame's spinning. The user can input an initial position, a
speed in RPM, a spin type, and an envelope to spin within if the back
and forth spin type is selected. Note these are all accomplished with
optional command line arguments.
"""

import os
import json
import sys
filepath = os.path.expanduser(
    "~/turtlebot3_ws/src/turtlebot3_vehicle_nodes/turtlebot3_vehicle_nodes"
)
sys.path.append(filepath)
import argparse
import time
import numpy as np
import rclpy
from rclpy.node import Node
import pigpio
from parallax_360_servo_communication import write_pwm
from ros_esc_interfaces.msg import Timekeeper, StampedFloat64MultiArray
from ros_esc.config_parsing import parse_object_config

class RotateFrame(Node):
    """This class enables the rotation of the sensor frame atop the turtlebot."""

    # pylint: disable=too-many-instance-attributes

    def __init__(self, pi_obj, command):
        super().__init__("encoder_node")

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to control the velocity of the rotating sensor frames ",
            "attached to the Turtlebot. The user must specify one input topic to ",
            "subscribe to. This node expects StampedFloat64MultiArray messages containing encoder ",
            "information from that input topic. This node publishes Timekeeper messages ",
            "containing the timekeeping information to a user specified output topic."
            ])
        input_enc_msg = "\n".join([
            "Please enter the input topic that is sending the encoder data, ",
            "e.g. '/encoder_chatter'."
        ])
        output_timekeeper_msg = "\n".join([
            "Please enter the output topic that to publish timekeeping information to, ",
            "e.g. '/timekeeper_chatter'."
        ])
        rot_frame_config = "\n".join([
            "Please input the filepath to a rotate frame configuration file to use."
        ])
        start_position_msg = "\n".join([
            "Please input the initial angular position of the rotating sensor frame ",
            "in units of degrees. If no entry is given, the default position is zero ",
            "degrees."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('input_enc_topic', type=str, help=input_enc_msg)
        parser.add_argument('output_timekeeper_topic', type=str, help=output_timekeeper_msg)
        parser.add_argument('config', type=str, help=rot_frame_config)
        parser.add_argument("--starting_position", type=float, help=start_position_msg,dest="start_pos")
        args = parser.parse_args()

        # Open the json file
        with open(args.config, encoding='utf-8') as file:
            # Convert into a dictionary
            config_dict = json.load(file)
        # Loop through the entries in the config dict
        for entry in config_dict:
            # Get the velocity controller dictionary
            velo_controller_dict = config_dict[entry]
            # Parse the spin profile configuration
            spin_profile_obj = parse_object_config(velo_controller_dict)
            # Save the spin profile object
            self.spin_profile = spin_profile_obj

        # Set the initial angular position
        if args.start_pos is not None:
            # Ensure the starting angle is positive
            self.starting_angle = args.start_pos % 360
        else:
            self.starting_angle = 0 # default in degrees/rads

        # Initialize objects and variables
        self.ang_pos = None
        self.spin_dir = None
        self.command = command
        self.pi_obj = pi_obj

        # Create a subscriber to the input encoder topic
        # This allows us to extract the rotating frame's angular positions
        self.encoder_subscriber = self.create_subscription(
            StampedFloat64MultiArray, args.input_enc_topic, self.encoder_callback, 10
        )

        # Create a publisher to the output timekeeper topic
        # This allows us to publish timekeeping information.
        # This is important because this helps correlate timings with any
        # time dependent cost functions, filters, or controllers
        self.timekeeper_publisher = self.create_publisher(
            Timekeeper, args.output_timekeeper_topic, 50
        )

        # Define the rate we use to check if we're close to the desired angle
        ang_pos_rate = 20 # checks per second
        # Create a callback function that performs the checks
        self.ang_pos_timer = self.create_timer(1/ang_pos_rate, self.set_init_position)

    def set_init_position(self):
        """This function is used to set the initial angular position of the rotating frame.

        This will be used to reset the frame's angular position to the desired location before
        beginning an experiment and tracking the time.
        """

        # Check if we have an encoder reading
        if self.ang_pos is None:
            pass
        else:
            # Define the current angle
            current_angle = self.ang_pos
            # Convert desired angle to radians
            des_angle = self.starting_angle * np.pi/180
            # Set a tolerance for the desired angle, we will set
            # the rotating frame to an angular position within this bound
            tol = 0.122173 # this is in radians, equals about +-7 degrees

            # If the spin direction has not yet been set
            if self.spin_dir is None:
                # If the desired angle is larger than the current angle
                if des_angle > current_angle:
                    # Calculate the error between desired and current angle
                    # if we rotate going counterclockwise
                    err_ccw = des_angle - current_angle
                    # Calculate the error between desired and current angle
                    # if we rotate going clockwise
                    err_cw = 2*np.pi + current_angle - des_angle
                # If the current angle is larger than the desired angle
                else:
                    # Calculate the error between desired and current angle
                    # if we rotate going counterclockwise
                    err_ccw = 2*np.pi + des_angle - current_angle
                    # Calculate the error between desired and current angle
                    # if we rotate going clockwise
                    err_cw = current_angle - des_angle

                # If it's a shorter distance to rotate cw
                if err_cw < err_ccw:
                    self.spin_dir = False
                # If it's a shorter distance to rotate ccw
                else:
                    self.spin_dir = True
            
            # Spin the servo at a slow speed
            if self.spin_dir:
                self.command.set_speed(15)
            else:
                self.command.set_speed(-15)

            # Check if we're close to the desired angular position
            if current_angle >= des_angle - tol and current_angle <= des_angle + tol:
                # Stop the motor
                self.command.stop()
                # Cancel the timer when we're reached the desired position
                # This stops the timer from starting future callbacks of this function
                self.ang_pos_timer.cancel()
                # Pause briefly
                time.sleep(10)
                # Once we've set the starting position,
                # we can start the experiment

                # Define the rate we use to publish timekeeping information
                timekeeper_rate = 20 # Units of Hz
                # Get the start time to reference
                self.start_time = time.time()
                # Create a callback function to publish timekeeping information
                self.timekeeper_timer = self.create_timer(
                    1/timekeeper_rate, self.publish_timekeeper_reading
                )

                # Reset the spin direction to None
                self.spin_dir = None

                # Specify a rate at which to send velocity commands to the servo
                command_rate = 20 # in Hz
                # Create a callback function to publish velocity commands to the servo
                self.command_timer = self.create_timer(
                    1/command_rate, self.spin_servo
                )

    def spin_servo(self):
        """This function is used to start spinning after initial setup.
        
        This function will run after the angular position of the rotating 
        frame is moved to match the desired starting angle. This function
        uses the spin profile object to get a desired velocity as a function
        of time, the angular position, and the current spin direction.
        This desired velocity is turned into a command to send to the servo
        motor.
        """

        # Get the current time
        current_time = time.time()
        # Subtract the reference start time from the current time
        experiment_time = current_time - self.start_time

        # Get the angular position
        phi = self.ang_pos
        # Convert angles larger than 180 degrees to negative angles
        if phi > np.pi:
            phi = phi - 2*np.pi

        # Get the spin direction
        # If spin_dir is True, we're spinning counterclockwise
        # If spin_dir is False, we're spinning clockwise
        direction = self.spin_dir

        # Get the velocity to publish
        speed = self.spin_profile.velocity_output(experiment_time, phi, direction)
        # Convert from rad/s back to rpm,
        # The set_speed method requires a speed in rpm
        speed *= 60/(2*np.pi)
        # Send this velocity command to the servo
        self.command.set_speed(speed)

        # Update the spin direction knowing the speed value
        if np.sign(speed) == 1:
            # Positive sign denotes counterclockwise rotation
            self.spin_dir = True
        elif np.sign(speed) == -1:
            # Negative sign denotes clockwise rotation
            self.spin_dir = False

    def stop_servo(self):
        """This function immediately stops the motor."""

        # Stop the motor
        self.command.stop()
        # Release pigpio resources
        self.pi_obj.stop()

    def encoder_callback(self, msg: StampedFloat64MultiArray):
        """This function returns the arm's angular position from the input encoder topic."""

        # Note the encoder angles are in radians
        self.ang_pos = msg.data[0]

    def publish_timekeeper_reading(self):
        """This function publishes timekeeper information."""

        # Construct the message
        msg = Timekeeper()
        # Add the start time of the experiment
        msg.start_time = self.start_time
        # Add the timekeeping mode for a real life experiment
        msg.mode = "real time"
        # Publish the message
        self.timekeeper_publisher.publish(msg)
        
def setup_pins():
    """This function sets up the pins on the RPI for PWM use.

    See the following link for more information on PWM generation:
    https://www.electronicwings.com/raspberry-pi/raspberry-pi-pwm-generation-using-python-and-c
    """

    # Create a pi object
    pi_obj = pigpio.pi()
    # Setup the feedback pin
    cmd_pin = 18
    # Create a write pwm object
    command = write_pwm(pi_obj, cmd_pin)

    return pi_obj, command

def main(args=None):
    """Performs setup, then starts sending PWM velocity commands to the servo."""

    # Set up our pins and raspberry pi
    pi_obj, command = setup_pins()

    # Initialize ros2 communications
    rclpy.init(args=args)
    # Create a node inside this program
    # Pass our pi, and the pins into our node
    node = RotateFrame(pi_obj, command)

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # We wait for a keyboard interrupt, and then run the following
        # Stop our servo motor from spinning
        node.stop_servo()
        # Destroy our node
        node.destroy_node()
        # Shutdown ros2 communications
        rclpy.try_shutdown()

if __name__ == "__main__":
    main()
