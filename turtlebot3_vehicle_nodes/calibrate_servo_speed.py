"""This script is used to calibrate the Parallax 360 Feedback
Servo motor speed. This script will be used to create a model
of command PWM vs motor RPM. Please note that the frame should
be allowed to spin freely in a continuous 360 degree loop. If
there are any cables or other connections that will impede this,
please have them removed until this calibration test is complete.

Note please perform this calibration test after
calibrating the servo motor encoder zero angle.

Note please initialize the pigpio daemon with:

'sudo pigpiod'

and the password:

'turtlebot'

before running this script.
"""

import os
import csv
import time
import numpy as np
import pigpio
import matplotlib.pyplot as plt
from parallax_360_servo_communication import write_pwm, read_pwm

class speed_test:
    """This is used to conduct tests which estimate the servo's speed vs PWM signal."""

    def __init__(self, command, encoder, filepath, test_pwms, total_estimates):
        
        # Initialize variables
        self.command = command
        self.encoder = encoder
        self.filepath = filepath
        self.test_pwms = test_pwms
        self.total_estimates = total_estimates
        self.larger_pwms_spin_ccw = True
        
    def conduct_spin_direction_test(self):
        """This conducts a test to see if larger PWM values correspond to ccw rotation.
        
        This function spins the motor at a PWM value of 1530. It reads the encoder
        value and determines if this larger PWM value corresponds to clockwise
        or counterclockwise rotation.

        Note the PWM range 1460 - 1520 corresponds to no rotation.
        The larger PWM's are defined as a signal above 1520,
        the smaller PWM's are defined as a signal below 1460.
        """

        # Print a message to state that testing is starting
        print("Spin Direction Testing Starting...")

        # Loop until we obtain an intial reading
        while True:
            # Obtain the initial angular position
            init_pos = self.encoder.read()
            # If the reading is a float value, we can stop the loop
            if init_pos is not None:
                break
            
        # Print the initial angular position
        print("Initial Angular Position: " + str(init_pos))

        # Start the motor at a slow speed
        self.command.send_pwm_command(1530)
        # Run for a short period of time
        time.sleep(1)
        # Stop the motor
        self.command.stop()

        # Obtain the final angular position
        final_pos = self.encoder.read()

        # Print the final angular position
        print("Final Angular Position: " + str(final_pos))

        # If there was a zero crossing going clockwise
        if 270 < final_pos and init_pos < 90:
            # Indicate that larger pwms spin cw
            self.larger_pwms_spin_ccw = False

        # If there was a zero crossing going counterclockwise
        elif 270 < init_pos and final_pos < 90:
            # Indicate that larger pwms spin ccw
            self.larger_pwms_spin_ccw = True

        # If there was no zero crossing
        else:
            # If the motor spun clockwise,
            # final angle should be smaller than initial
            if final_pos < init_pos:
                # Indicate that larger pwms spin cw
                self.larger_pwms_spin_ccw = False

            # If the motor spun counterclockwise,
            # final angle should be larger than initial
            else:
                # Indicate that larger pwms spin ccw
                self.larger_pwms_spin_ccw = True

        # Print the results of the test
        print("Spin Direction Testing Results:")
        if self.larger_pwms_spin_ccw:
            print("Larger PWMS greater than 1520 spin counterclockwise.")
            print("Smaller PWMS less than 1460 spin clockwise.")
        else:
            print("Larger PWMS greater than 1520 spin clockwise.")
            print("Smaller PWMS less than 1460 spin counterclockwise.")

        # Add delay
        time.sleep(5)

    def conduct_speed_test(self):
        """This conducts speed tests for all PWM values in the desired list."""

        # Create a new file at this location, overwrite one if it exists
        with open(self.filepath, mode="w", newline="",encoding="utf-8") as file:
            log = csv.writer(file)

        # Print a message to state that testing is starting
        print("Speed Testing Starting...")

        # Loop through all entries in the desired test PWM list
        for pwm in self.test_pwms:
            # Initialize some variables
            self.prev_angle = None
            self.prev_time = None
            num_estimates = 0
            rpm_estim = None

            # Determine if the PWM value corresponds to ccw rotation
            # If this is considered a larger PWM value
            if pwm > 1510:
                if self.larger_pwms_spin_ccw:
                    # Larger PWM spins counterclockwise
                    spinning_ccw = True
                else:
                    # Larger PWM spins clockwise
                    spinning_ccw = False

            # If this is considered a smaller PWM value
            else:
                if self.larger_pwms_spin_ccw:
                    # Smaller PWM spins clockwise
                    spinning_ccw = False
                else:
                    # Smaller PWM spins counterclockwise
                    spinning_ccw = True

            # Print out what PWM value we're testing
            print("Testing PWM value of : "+str(pwm))
            # Start the motor
            self.command.send_pwm_command(pwm)

            # This runs until we have all the estimates we want
            while num_estimates < self.total_estimates:
                # Read the encoder
                reading = self.encoder.read()

                # Check if we have an encoder measurement
                if reading is not None:
                    # Get the encoder measurement
                    current_angle = reading*np.pi/180 # convert to radians
                    # Get the current timestamp
                    current_time = time.time()

                    # Publish an rpm estimate every time we pass zero degrees
                    # Estimate the rpm if we pass zero
                    rpm_estim = self.publish_rpm_estimate(current_angle, current_time, spinning_ccw)
                
                # Check if we have an rpm estimate
                if rpm_estim is not None:
                    # Save the result
                    # Data will be written in the following format
                    # PWM Command Signal, RPM Estimate
                    with open(self.filepath, mode="a", newline="",encoding="utf-8") as file:
                        log = csv.writer(file)
                        # Write the data to the file
                        log.writerow([pwm, rpm_estim])
                    # Increment the number of estimates
                    num_estimates += 1

            # Stop the motor
            self.command.stop()
            # Pause for a few seconds before looping again
            time.sleep(5)
        
        # Print a message once testing is complete
        print("Speed Testing Complete.")
    
    def publish_rpm_estimate(self, current_angle, current_time, spinning_ccw):
        """This function publishes estimates of the angular velocity."""

        # Initialize the output
        output = None

        # If there is no previous angle to compare to
        if self.prev_angle is None:
            self.prev_angle = current_angle
        
        # If there was a zero crossing going ccw
        elif (
            spinning_ccw
            and
            current_angle < np.pi and self.prev_angle > np.pi
        ):
            # If there was no previous timestamp to compare to, we set one
            if self.prev_time is None:
                self.prev_time = current_time
            else:
                # Compare the current time to the timestamp when we last had a zero crossing
                dt = current_time - self.prev_time
                # If the previous time stamp is too close to the current time stamp
                if dt < 0.5:
                    self.prev_time = None
                # Otherwise print the RPM estimate
                else:
                    # Calculate an estimate of the RPM, 1 rotation in dt seconds * 60 sec/min
                    output = 1/dt*60
                    # Update the saved timestamp
                    self.prev_time = current_time

        # If there was a zero crossing going cw
        elif (
            (not spinning_ccw)
            and
            current_angle > np.pi and self.prev_angle < np.pi
        ):
            # If there was no previous timestamp to compare to, we set one
            if self.prev_time is None:
                self.prev_time = current_time
            else:
                # Compare the current time to the timestamp when we last had a zero crossing
                dt = current_time - self.prev_time
                # If the previous time stamp is too close to the current time stamp
                if dt < 0.5:
                    self.prev_time = None
                # Otherwise print the RPM estimate
                else:
                    # Calculate an estimate of the RPM, 1 rotation in dt seconds * 60 sec/min
                    output = -1/dt*60
                    # Update the saved timestamp
                    self.prev_time = current_time

        # Update the saved angle
        self.prev_angle = current_angle

        return output

    def read_csv(self):
        """This function reads the test csv data file."""

        # Read the data from the csv file
        with open(self.filepath, mode='r', newline="", encoding='utf-8') as file:
            reader = csv.reader(file)
            # Initialize lists to save the data
            pwm_data = []
            rpm_data = []
            # Loop through every row in the csv file
            for row in reader:
                # Append our lists
                pwm_data.append(float(row[0]))
                rpm_data.append(float(row[1]))

        return pwm_data, rpm_data

    def filter_erroneous_values(self, pwm_data, rpm_data):
        """This gets rid of erroneous values based on the median of a dataset."""

        # Initialize a list to hold filtered data
        filtered_pwm_data = []
        filtered_rpm_data = []

        # Loop through all pwms in the test pwms
        for pwm in self.test_pwms:
            # Find all indices for a particular PWM value
            indices = np.where(np.array(pwm_data)==pwm)
            # Convert from array to list
            indices = indices[0].tolist()
            # Get the rpm estimates at these indices
            dataset = [rpm_data[int(x)] for x in indices]
            # Get the median of this dataset
            med = np.median(dataset)
            # Reject values that aren't close to this median
            # Define a tolerance
            tol = 3 # represents +- 3 rpm tolerance
            # Define a counter to count how many values we don't reject
            for i in range(len(dataset)):
                if (dataset[i] <= med + tol) and (dataset[i] >= med - tol):
                    filtered_rpm_data.append(dataset[i])
                    filtered_pwm_data.append(pwm)

        return filtered_pwm_data, filtered_rpm_data

    def plot_results(self):
        """This function plots the results of the PWM vs RPM sweep."""

        # Get the data from the csv file
        pwm_data, rpm_data = self.read_csv()
        # Filter out erroneous values
        pwm_data, rpm_data = self.filter_erroneous_values(pwm_data, rpm_data)

        # Plot the PWM signal versus RPM estimate
        # This removes the error from pylint about the variable 'ax'
        # pylint: disable=invalid-name
        fig, ax = plt.subplots(1, 1, figsize=(12,8), constrained_layout=True) # pylint: disable=unused-variable
        # pylint: enable=invalid-name
        ax.scatter(pwm_data, rpm_data, c='b', label="Data Points")
        # Adjust the tick size
        ax.tick_params(axis='both', which='major', labelsize=25)
        # Set the axes limits
        ax.set_xlim([1350,1650])
        ax.set_ylim([-80,80])
        # Set the axes labels
        ax.set_xlabel("Command Signal PWM", fontsize=35)
        ax.set_ylabel("Motor Speed (RPM)", fontsize=35)
        ax.grid(True)

        # Get the linear regressions
        ccw_polyfit, cw_polyfit, pwm_dict = self.poly_fit_data(pwm_data,rpm_data)

        # Get some points to plot with these fits
        larger_pwms = np.linspace(1530,1630,100)
        smaller_pwms = np.linspace(1350,1450,100)

        # If larger pwms indicate counterclockwise rotation
        if pwm_dict["larger_pwms"] == "ccw":
            # Use the larger pwm points with the counterclockwise linear regression
            larger_pwms_polyfit = [ccw_polyfit[0]*x+ccw_polyfit[1] for x in larger_pwms]
            # Plot the linear fit on the graph
            ax.plot(
                larger_pwms, larger_pwms_polyfit, 'k',
                label='CCW Linear Fit: '+str(ccw_polyfit[0])
                +' * (PWM) + '+str(ccw_polyfit[1])
            )
            # Use the smaller pwm points with the clockwise linear regression
            smaller_pwms_polyfit = [cw_polyfit[0]*x+cw_polyfit[1] for x in smaller_pwms]
            # Plot the linear fit on the graph
            ax.plot(
                smaller_pwms, smaller_pwms_polyfit, 'g',
                label='CW Linear Fit: '+str(cw_polyfit[0])
                +' * (PWM) + '+str(cw_polyfit[1])
            )
        
        # If smaller pwms indicate counterclockwise rotation
        else:
            # Use the larger pwm points with the clockwise linear regression
            larger_pwms_polyfit = [cw_polyfit[0]*x+cw_polyfit[1] for x in larger_pwms]
            # Plot the linear fit on the graph
            ax.plot(
                larger_pwms, larger_pwms_polyfit, 'k',
                label='CW Linear Fit: '+str(cw_polyfit[0])
                +' * (PWM) + '+str(cw_polyfit[1])
            )
            # Use the smaller pwm points with the counterclockwise linear regression
            smaller_pwms_polyfit = [ccw_polyfit[0]*x+ccw_polyfit[1] for x in smaller_pwms]
            # Plot the linear fit on the graph
            ax.plot(
                smaller_pwms, smaller_pwms_polyfit, 'g',
                label='CCW Linear Fit: '+str(ccw_polyfit[0])
                +' * (PWM) + '+str(ccw_polyfit[1])
            )

        # Add a legend
        ax.legend(loc="upper left")
        # Save the figure to the designated filepath
        save_filepath = os.path.expanduser(
            "~/ros2_ws/src/turtlebot3_vehicle_nodes/turtlebot3_vehicle_nodes"
        )
        fig_name = "servo_speed_calibration_results"
        plt.savefig(f'{save_filepath}/{fig_name}.png', dpi=300)
        plt.close()  # Close the current figure

        # Indicate to the user to save the curve fit results
        print("\n".join([
            "Please use these clockwise and counterclockwise ",
            "linear regressions within the parallax 360 servo ",
            "communication script in the write pwm object."
            ])
        )

    def poly_fit_data(self, pwm_data, rpm_data):
        """This function creates linear fits of the cw and ccw parts of the results."""

        # Split up test data into cw and ccw parts
        split_index = pwm_data.index(1540)

        # Check the rpm value at this index
        if self.larger_pwms_spin_ccw:
            # Everything at and above this index is ccw data
            ccw_pwm_data = np.array(pwm_data[split_index:])
            ccw_rpm_data = np.array(rpm_data[split_index:])
            # Everything below this index is cw data
            cw_pwm_data = np.array(pwm_data[:split_index])
            cw_rpm_data = np.array(rpm_data[:split_index])
            # Initialize a dictionary to hold semantic results
            pwm_dict = {"larger_pwms": "ccw", "smaller_pwms": "cw"}
        
        else:
            # Everything at and above this index is cw data
            cw_pwm_data = np.array(pwm_data[split_index:])
            cw_rpm_data = np.array(rpm_data[split_index:])
            # Everything below this index is ccw data
            ccw_pwm_data = np.array(pwm_data[:split_index])
            ccw_rpm_data = np.array(rpm_data[:split_index])
            # Initialize a dictionary to hold semantic results
            pwm_dict = {"larger_pwms": "cw", "smaller_pwms": "ccw"}

        # Create a linear polyfit of the ccw data
        ccw_polyfit = np.polyfit(ccw_pwm_data, ccw_rpm_data, 1)
        # Print out this linear regression
        print("Counterclockwise linear regression: "+str(ccw_polyfit[0])+" * (PWM) + "+str(ccw_polyfit[1]))

        # Create a linear polyfit of the cw data
        cw_polyfit = np.polyfit(cw_pwm_data, cw_rpm_data, 1)
        # Print out this linear regression
        print("Clockwise linear regression: "+str(cw_polyfit[0])+" * (PWM) + "+str(cw_polyfit[1]))

        return ccw_polyfit, cw_polyfit, pwm_dict

def main():
    """This function performs the calibration test."""

    # Setup the pins
    command, encoder = setup_pins()

    # Get the filepath to the csv used to save test data
    filepath = os.path.expanduser(
        "~/ros2_ws/src/turtlebot3_vehicle_nodes/turtlebot3_vehicle_nodes/servo_speed_calibration_data.csv"
    )

    # Create a list of the PWM commands to loop through
    # From experimentation, the servo doesn't spin
    # when we command a PWM in the range of 1460 - 1520 
    larger_pwms = np.linspace(1540,1630,10).tolist()
    smaller_pwms = np.linspace(1350,1440,10).tolist()
    test_pwms = smaller_pwms+larger_pwms

    # Specify how many rpm estimates we want at each PWM value
    total_estimates = 15

    # Create a speed test argument that conducts the test for us
    test_obj = speed_test(command, encoder, filepath, test_pwms, total_estimates)

    try:
        # Determine the spin direction of the servo
        test_obj.conduct_spin_direction_test()
        # Run the experiment
        # test_obj.conduct_speed_test()
        # Plot the results once complete
        test_obj.plot_results()
    except KeyboardInterrupt:
        # Stop the servo
        command.stop()

def setup_pins():
    """This function sets up the pins on the RPI for PWM use.

    See the following link for more information on PWM generation:
    https://www.electronicwings.com/raspberry-pi/raspberry-pi-pwm-generation-using-python-and-c
    """

    # Create a pi object
    pi_obj = pigpio.pi()

    # Setup the command pin
    cmd_pin = 18
    # Create a write pwm object
    command = write_pwm(pi_obj, cmd_pin)

    # Setup the feedback pin
    fbk_pin = 23
    # Create a read pwm object
    encoder = read_pwm(pi_obj, fbk_pin)

    return command, encoder

if __name__ == "__main__":
    main()