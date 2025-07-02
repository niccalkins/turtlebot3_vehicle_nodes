"""This script is used to calibrate the zero angle of the
encoder on the Parallax 360 Feedback Servo motor. By default,
this encoder reads the angular position data of the servo
motor, however we would like to adjust this so that the encoder
reading yields the angular position of the rotating sensor
frame. To do so, one must first calibrate the encoder so that
it's zero degree angle corresponds to the rotating sensor
frame pointing directly ahead of the Turtlebot vehicle. This
script continuously prints the encoder reading to the terminal,
allowing a user to move the rotating sensor frame by hand
until it points directly ahead. At this position, whatever
reading the encoder is measuring is considered the zero offset
angle, which must then be adjusted in the parallax 360 servo
communication script under the read pwm object for use in all
experiments.

If further adjustments need to be made to the encoder reading
after this to account for gear ratios, please code all additonal
changes in the same read pwm object.

Note please perform this calibration test before trying to
calibrate the servo motor speed.

Note please initialize the pigpio daemon with:

'sudo pigpiod'

and the password:

'turtlebot'

before running this script.
"""

import pigpio
from parallax_360_servo_communication import read_pwm

def main():
    """This function performs the calibration test."""

    # Setup the pins
    encoder = setup_pins()

    # Continuously loops
    while True:
        try:
            # Continuously print the encoder's angular position
            # reading in degrees to the terminal
            print(encoder.read())

        except KeyboardInterrupt:
            # Print a final message
            print("\n".join([
                "Please initialize the zero offset angle ",
                "within the parallax 360 servo communication ",
                "script in the read pwm object."
                ])
            )
            # Break from the loop
            break

def setup_pins():
    """This function sets up the pins on the RPI for PWM use.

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

if __name__ == "__main__":
    main()
