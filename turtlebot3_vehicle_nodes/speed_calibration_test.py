"""This script is used to calibrate the Parallax 360 Feedback
Servo motor. This can be used to create a model of PWM vs RPM.
Please note that any sensor cables should not be connected 
to the rotating frame when performing this test. The frame 
should be allowed to spin freely.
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
        
    def conduct_speed_test(self):
        """This conducts speed tests for all PWM values in the desired list."""

        # Print a message to state that testing is starting
        print("Speed Testing Starting...")

        # Loop through all entries in the desired test PWM list
        for pwm in self.test_pwms:
            # Initialize some variables
            self.prev_angle = None
            self.prev_time = None
            num_estimates = 0
            rpm_estim = None

            # Publish an rpm estimate every time we pass zero degrees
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

                    # Estimate the rpm if we pass zero
                    rpm_estim = self.publish_rpm_estimate(current_angle, current_time)
                
                # Check if we have an rpm estimate
                if rpm_estim is not None:
                    # Save the result
                    # Data will be written in the following format
                    # PWM Command Signal, RPM Estimate
                    with open(self.filepath, mode="a", newline="",encoding="utf-8") as file:
                        log = csv.writer(file)
                        # Write the data to the file
                        log.writerow([pwm,rpm_estim])
                    # Increment the number of estimates
                    num_estimates += 1

            # Stop the motor
            self.command.stop()
            # Pause for a few seconds before looping again
            time.sleep(3)
        
        # Print a message once testing is complete
        print("Speed Testing Complete.")
    
    def publish_rpm_estimate(self, current_angle, current_time):
        """This function publishes estimates of the angular velocity."""

        # Initialize the output
        output = None

        # If there is no previous angle to compare to
        if self.prev_angle is None:
            self.prev_angle = current_angle
        
        # If there was a zero crossing going ccw
        elif current_angle < np.pi and self.prev_angle > np.pi:
            # If there was no previous timestamp to compare to, we set one
            if self.prev_time is None:
                self.prev_time = current_time
            else:
                # Compare the current time to the timestamp when we last had a zero crossing
                dt = current_time - self.prev_time
                # If the previous time stamp is too close to the current time stamp
                if dt < 0.5:
                    pass
                # Otherwise print the RPM estimate
                else:
                    # Calculate an estimate of the RPM, 1 rotation in dt seconds * 60 sec/min
                    output = 1/dt*60
                    # Update the saved timestamp
                    self.prev_time = current_time

        # If there was a zero crossing going cw
        elif current_angle > np.pi and self.prev_angle < np.pi:
            # If there was no previous timestamp to compare to, we set one
            if self.prev_time is None:
                self.prev_time = current_time
            else:
                # Compare the current time to the timestamp when we last had a zero crossing
                dt = current_time - self.prev_time
                # If the previous time stamp is too close to the current time stamp
                if dt < 0.5:
                    pass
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
        ax.scatter(pwm_data,rpm_data,c='b',label="Data Points")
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
        ccw_polyfit, cw_polyfit = self.poly_fit_data(pwm_data,rpm_data)
        # Get some points to plot with these fits
        ccw_pfit_pwm = np.linspace(1520,1630,100)
        ccw_pfit_rpm = [ccw_polyfit[0]*x+ccw_polyfit[1] for x in ccw_pfit_pwm]
        # Plot the linear fit on the graph
        ax.plot(ccw_pfit_pwm,ccw_pfit_rpm,'k',label='CCW Linear Fit: '+str(ccw_polyfit[0])+' * (PWM) + '+str(ccw_polyfit[1]))

        # Get some points to plot with these fits
        cw_pfit_pwm = np.linspace(1350,1460,100)
        cw_pfit_rpm = [cw_polyfit[0]*x+cw_polyfit[1] for x in cw_pfit_pwm]
        # Plot the linear fit on the graph
        ax.plot(cw_pfit_pwm,cw_pfit_rpm,'g',label='CW Linear Fit: '+str(cw_polyfit[0])+' * (PWM) + '+str(cw_polyfit[1]))
        ax.legend(loc="upper left")

        # Save the figure to the designated filepath
        save_filepath = os.path.expanduser(
            "~/turtlebot3_ws/src/turtlebot3_vehicle_nodes/turtlebot3_vehicle_nodes"
        )
        fig_name = "rotation_speed_test"
        plt.savefig(f'{save_filepath}/{fig_name}.png', dpi=300)
        plt.close()  # Close the current figure

    def poly_fit_data(self, pwm_data, rpm_data):
        """This function creates linear fits of the cw and ccw parts of the results."""

        # Split up test data into cw and ccw parts
        split_index = pwm_data.index(1520)
        # Everything at and above this index is ccw data
        ccw_pwm_data = np.array(pwm_data[split_index:])
        ccw_rpm_data = np.array(rpm_data[split_index:])
        # Create a linear polyfit of this data
        ccw_polyfit = np.polyfit(ccw_pwm_data,ccw_rpm_data,1)
        # Print out this linear regression
        print("Counterclockwise linear regression: "+str(ccw_polyfit[0])+" * (PWM) + "+str(ccw_polyfit[1]))

        # Everything below this index is cw data
        cw_pwm_data = np.array(pwm_data[:split_index])
        cw_rpm_data = np.array(rpm_data[:split_index])
        # Create a linear polyfit of this data
        cw_polyfit = np.polyfit(cw_pwm_data,cw_rpm_data,1)
        # Print out this linear regression
        print("Clockwise linear regression: "+str(cw_polyfit[0])+" * (PWM) + "+str(cw_polyfit[1]))

        return ccw_polyfit, cw_polyfit

def main():
    """This function performs the calibration test."""

    # Setup the pins
    command, encoder = setup_pins()

    # Get the filepath to the csv used to save test data
    filepath = os.path.expanduser(
        "~/turtlebot3_ws/src/turtlebot3_vehicle_nodes/turtlebot3_vehicle_nodes/speed_calibration_data.csv"
    )

    # Create a list of the PWM commands to loop through
    # From experimentation, the servo doesn't spin
    # when we command a PWM in the range of 1470 - 1510 
    ccw_pwms = np.linspace(1520,1630,12).tolist()
    cw_pwms = np.linspace(1350,1460,12).tolist()
    test_pwms = cw_pwms+ccw_pwms

    # Specify how many rpm estimates we want at each PWM value
    total_estimates = 15

    # Create a speed test argument that conducts the test for us
    test_obj = speed_test(command, encoder, filepath, test_pwms, total_estimates)

    try:
        # Run the experiment
        # test_obj.conduct_speed_test()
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