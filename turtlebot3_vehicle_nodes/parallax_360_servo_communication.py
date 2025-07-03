"""This script is used to communicate with a Parallax Feedback 360
servo motor. The servo communications via PWM with a connected 
Raspberry Pi board. The user can issue PWM commands to get the servo
to rotate at a desired speed. The servo's built in absolute angular
encoder then sends feedback PWM signals back to the board. The
following classes can be used to help read and write PWM signals.
"""

import pigpio

class write_pwm:
    """This is used to send PWM commands to the servo given a desired speed.
    
    Note that there are two constraints being used here. The PWM constraints
    can be left to the upper and lower limits that the servo can tolerate.
    These come from the manufacturer's specifications in the data sheet. The
    speed constraints are used to set the allowable RPM range for the servo.
    These are more restrictive than the PWM constraints, they effectively
    limit the servo to a smaller range of PWM signals.
    """

    def __init__(self, pi, gpio):
        # Initialize a pi object
        self.pi = pi
        # Initialize the GPIO pin used to send commands
        self.gpio = gpio
        # Initialize the min and max PWM signals we can sent to the servo
        # These 
        self.min_pw = 1280
        self.max_pw = 1720
        # Initialize some more restrictive speed constraints 
        # to ensure we don't come close to the servo's limits
        self.min_speed = -50 # units RPM
        self.max_speed = 50 # units RPM

        # Speed versus PWM model for clockwise rotation
        # These results were determined experimentally
        self.cw_slope = -0.6311995161522762 # RPM/PWM
        self.cw_offset = 955.8627845548483 # y intercept

        # Speed versus PWM model for clockwise rotation
        # These results were determined experimentally
        self.ccw_slope = -0.6194075556930467 # RPM/PWM
        self.ccw_offset = 909.2592343295009 # y intercept

    def send_pwm_command(self, pwm_signal):
        """This function sets the PWM signal on the GPIO pin directly.
        
        Note this function will check to make sure the requested PWM
        signal is within the min and max pulsewidth signal.
        """
        
        # Ensure the pwm signal requested falls within the allowed limits
        pwm_command = max(min(self.max_pw, pwm_signal), self.min_pw)
        # Send the pwm command using the command GPIO pin 
        self.pi.set_servo_pulsewidth(user_gpio = self.gpio, pulsewidth = pwm_command)
        
    def calculate_pwm(self, speed):
        """This function calculates a PWM signal given a desired speed.
        
        This function will used the experimentally determined PWM
        models to calculate the PWM signal that correlates to the
        desired speed. 
        
        Note the models are different depending on if the desired
        speed is positive for counterclockwise rotation, or if
        the desired speed is negative for clockwise rotation.
        """

        # If we want counterclockwise rotation
        if speed > 0:
            # Calculate the pwm signal
            pwm_signal = (speed - self.ccw_offset)/self.ccw_slope
        # If we want clockwise rotation
        if speed < 0:
            # Calculate the pwm signal
            pwm_signal = (speed - self.cw_offset)/self.cw_slope
        # If we want no rotation
        elif speed == 0:
            # Set the pwm signal for zero rotation
            pwm_signal = 1500
        
        return int(pwm_signal)

    def set_speed(self, speed):
        """This function allows a user to set the speed (in RPM) of the servo.
        
        We first ensure that the desired speed is within our speed constraints,
        then we calculate the PWM signal required based on our speed vs pwm model.
        Finally we issue that command. Note this function can be used to command
        clockwise and counterclockwise rotation.
        """

        # Ensure the desired speed falls within the speed constraints
        speed = max(min(self.max_speed, speed), self.min_speed)
        # Calculate the necessary PWM signal for this desired speed
        pwm_signal = self.calculate_pwm(speed)
        # Send this command to the servo
        self.send_pwm_command(pwm_signal)

    def stop(self):
        """This sets the speed of the servo to zero."""

        # A PWM signal of 1500 equates to zero rotation
        pwm_signal = 1500
        # Send this command to the servo
        self.send_pwm_command(pwm_signal)

class read_pwm:
    """This is used to read PWM feedback from the servo's absolute rotary encoder.
    
    This class is used to get the duty cycle on the feedback GPIO pin. This can
    then be used to calculate the angular position of the servo using the equation 
    provided in the spec sheet.
    """

    def __init__(self, pi, gpio):
        # Initialize a pi object
        self.pi = pi
        # Initialize the GPIO pin used to receive feedback signals
        self.gpio = gpio
        # Setup the GPIO pin for receiving input signals
        self.pi.set_mode(gpio=self.gpio, mode=pigpio.INPUT)
        # The servo will send PWM signals at a frequency of 910 Hz
        # see the specifications sheet for more information
        pwm_freq = 910
        # Convert this frequency to a period in microseconds
        self.duty_cycle_period = 1/pwm_freq*1e6
        # Setup the GPIO pin for this frequency
        self.pi.set_PWM_frequency(self.gpio,pwm_freq)
        # Setup a variable to save the duty cycle information
        self.duty_cycle = None
        # Setup a variable to store the rising edge timing information
        self.rising_tick = None
        # Setup a callback function that will calculate the duty cycle
        self.cb = self.pi.callback(user_gpio=self.gpio, edge=pigpio.EITHER_EDGE, func=self.duty_cycle_callback)


        ### Please specify the zero offset here from calibration tests
        self.zero_offset = 310

    def duty_cycle_callback(self, gpio, edge, tick):
        """This function calculates the duty cycle based off the tick timings of rising and falling edges."""
        
        # If we encounter a falling edge
        if edge == 0:
            # If we've seen a rising edge, calculate the duty cycle
            try:
                # Calculate the duty cycle
                # duty cycle = (time high) / (time cycle) = (rising edge tick - falling edge tick) / (period)
                self.duty_cycle = 100*pigpio.tickDiff(self.rising_tick, tick)/self.duty_cycle_period
            # If we first encounter a falling edge without seeing a rising edge
            # this will pass us along until we get to a rising edge
            except Exception:
                pass

        # If we encounter a rising edge
        elif edge == 1: 
            # Save the rising edge tick information
            self.rising_tick = tick

    def read(self):
        """This function returns the angular position of the servo.
        
        This angular position is a function of the most recently measured
        duty cycle. It is then converted to an anuglar position using the
        equation from the Parallax 360 Feedback Servo spec sheet. Finally
        the angle is then calibrated.
        """

        if self.duty_cycle is not None:
            # Setup the duty cycle min and max
            duty_cycle_min = 3.185
            duty_cycle_max = 96.005

            # Specify units in a circle
            units_full_circle = 360

            # Calculate the angular position in units full circle
            ang_pos = (self.duty_cycle-duty_cycle_min)*units_full_circle/(duty_cycle_max-duty_cycle_min+1)

            # Subtract the zero offset angle from the result
            ang_pos = int(ang_pos) - self.zero_offset

            # Ensure negative angles get converted to positive ones
            if ang_pos < 0:
                # Redefine the angle in a positive representation
                ang_pos = 360 + ang_pos

            # Return the angular position in degrees
            return ang_pos

        else:
            # Pass until we get a duty cycle measurement
            pass

    def cancel(self):
        """This function cancels the callback function"""

        self.callback.cancel()
