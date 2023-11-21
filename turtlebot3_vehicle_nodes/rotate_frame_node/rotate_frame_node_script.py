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

import sys
sys.path.append("/home/pi/turtlebot3_ws/src/turtlebot3_vehicle_nodes/turtlebot3_vehicle_nodes")
import argparse
import time
import numpy as np
import rclpy
from rclpy.node import Node
import pigpio
from std_msgs.msg import Float64, Float64MultiArray
from parallax_360_servo_communication import write_pwm

class RotateFrame(Node):
    """This class enables the rotation of the sensor frame atop the turtlebot."""

    # pylint: disable=too-many-instance-attributes

    def __init__(self, pi_obj, command):
        super().__init__("encoder_node")

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to control the velocity of the rotating sensor frames ",
            "attached to the Turtlebot. The user must specify one input topic to ",
            "subscribe to. This node expects Float64 messages containing encoder ",
            "information from that input topic. This node publishes Float64 messages ",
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
        spin_msg = "\n".join([
            "Please input the type of spin you want to execute, input 'full' for a ",
            "full 360 degree ccw rotation, or 'bnf' for spinning back and forth in ",
            "a set envelope."
        ])
        start_position_msg = "\n".join([
            "Please input the initial angular position of the rotating sensor frame ",
            "in units of degrees. If no entry is given, the default position is zero ",
            "degrees."
        ])
        speed_msg = "\n".join([
            "Please input the speed you would like the frame to spin at in units RPM. If no ",
            "entry is given, the default speed is 20 RPM."
        ])
        envelope_msg = "\n".join([
            "Please input an envelope you would like the frame to spin inside in units ",
            "of degrees. If no entry is given, the default envelope is [-90,90]. Note ",
            "this envelope will only be used if the 'bnf' spin type is selected."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('input_enc_topic', type=str, help=input_enc_msg)
        parser.add_argument('output_timekeeper_topic', type=str, help=output_timekeeper_msg)
        parser.add_argument('spin_type', type=str, help=spin_msg)
        parser.add_argument("--starting_position", type=float, help=start_position_msg,dest="start_pos")
        parser.add_argument("--speed", type=float, help=speed_msg,dest="speed")
        parser.add_argument("--envelope", nargs=2, type=float, help=envelope_msg,dest="envelope")
        args = parser.parse_args()

        # Initialize the spin type based on user input, reject unknown entries
        if args.spin_type not in ("bnf","full"):
            raise Exception("Unknown spin type: "+args.spin_type)
        # Set the spin type
        self.spin_type = args.spin_type

        # Set the initial angular position
        if args.start_pos is not None:
            # Covert the desired starting angle to radians,
            # and ensure the starting angle is positive
            self.starting_angle = (args.start_pos*np.pi/180)%(2*np.pi)
        else:
            self.starting_angle = 0 # default in degrees/rads

        # Set the speed in RPM
        if args.speed is not None:
            self.rpm = args.speed
        else:
            self.rpm = 20 # default

        # Set the range of the spin envelope
        if args.envelope is not None:
            # Convert the input in degrees to radians
            self.range = [x*np.pi/180 for x in args.envelope]
        else:
            self.range = [-np.pi/2,np.pi/2]

        # Initialize objects and variables
        self.ang_pos = None
        self.spin_dir = None
        self.past_time = None
        self.prev_ang_pos = None
        self.current_time = None
        self.command = command
        self.pi_obj = pi_obj

        # Create a subscriber to the input encoder topic
        # This allows us to extract the rotating frame's angular positions
        self.encoder_subscriber = self.create_subscription(
            Float64MultiArray, args.input_enc_topic, self.encoder_callback, 10
        )

        # Create a publisher to the output timekeeper topic
        # This allows us to publish timekeeping information.
        # This is important because this helps correlate timings with any
        # time dependent cost functions, filters, or controllers
        self.timekeeper_publisher = self.create_publisher(
            Float64, args.output_timekeeper_topic, 50
        )

        # Define the rate we use to check if we're close to the desired angle
        ang_pos_rate = 20 # checks per second
        # Create a callback function that performs the checks
        self.ang_pos_timer = self.create_timer(1/ang_pos_rate,self.check_ang_pos)

    def start_spinning(self):
        """This function is used to start spinning after initial setup.
        
        This function will run after the angular position of the rotating 
        frame is moved to match the desired starting angle.
        """

        # If the spin type selected is back and forth
        # we need to use encoder data to check if we're
        # within the designated spin envelope
        if self.spin_type == 'bnf':
            # Define the rate we use to check if we're in the spin envelope
            envel_rate = 20 # checks per second
            # Create a callback function that performs the checks
            self.envel_timer = self.create_timer(1/envel_rate,self.check_envelope)

        # Define the rate we use to publish timekeeping information
        timekeeper_rate = 20 # Units of Hz
        # Get the start time to reference
        self.start_time = time.time()
        # Create a callback function to publish timekeeping information
        self.timekeeper_timer = self.create_timer(
            1/timekeeper_rate, self.publish_timekeeper_reading
        )

        # If spin dir is True, we're spinning counterclockwise
        # If spin dir is False, we're spinning clockwise
        # Initialize our spin direction
        self.spin_dir = False
        # Start spinning counterclockwise
        self.spin_servo(self.rpm)

    def spin_servo(self, speed):
        """This function spins the servo motor at a set speed and direction.

        Note the servo spins faster when it is going ccw, we scale the pwm
        so that the motor spins cw and ccw at roughly the same speed."""

        # To spin counterclockwise
        if self.spin_dir:
            self.command.set_speed(speed)
        # To spin clockwise
        else:
            self.command.set_speed(-speed)

    def stop_servo(self):
        """This function immediately stops the motor."""

        # Stop the motor
        self.command.stop()
        # Release pigpio resources
        self.pi_obj.stop()

    def check_ang_pos(self):
        """This function is used to set the angular position of the rotating frame.

        This will be used to reset the frame's angular position to before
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
            self.spin_servo(10)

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
                # we can start spinning like normal
                self.start_spinning()

    def check_envelope(self):
        """This function checks to make sure our current angular position is within our envelope.

        It commands the servo to spin the opposite direction if we're outside of the envelope.
        """

        # Check if we have an encoder reading
        if self.ang_pos is None:
            pass
        else:
            # Check if we're outside of the range of the spin envelope
            if self.ang_pos > self.range[1] and self.ang_pos < np.pi:
                # Set direction to cw to return to envelope
                self.spin_dir = False
                # Spin the servo
                self.spin_servo(self.rpm)
            # Check if we're outside of the range of the spin envelope
            elif self.ang_pos < (2*np.pi)+self.range[0] and self.ang_pos > np.pi:
                # Set direction to ccw to return to envelope
                self.spin_dir = True
                # Spin the servo
                self.spin_servo(self.rpm)
            # If we're inside the range of the spin envelope, we don't have
            # to change the direction or issue any new commands
            else:
                pass

    def encoder_callback(self, msg: Float64MultiArray):
        """This function returns the arm's angular position from the input encoder topic."""

        # Note the encoder angles are in radians
        self.ang_pos = msg.data[0]

    def publish_timekeeper_reading(self):
        """This function publishes our current test time."""

        # Get the time elapsed since the start
        t_current = time.time() - self.start_time
        # Construct the message
        msg = Float64()
        msg.data = float(t_current)
        # Publish the message to the output topic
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
