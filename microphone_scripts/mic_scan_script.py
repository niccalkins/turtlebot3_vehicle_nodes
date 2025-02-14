#!/usr/bin/env python

"""This script uses a daqhat board to record and process microphone data.
This microphone data is converted to a cost value using a user set data
analysis mode. This data is then sent via a serial connection to another
separate Raspberry Pi on the Turtlebot vehicle. This separate Raspberry Pi
will use this cost value data to run other ROS nodes during an experiment.
"""

# Use the following command to export the path to this script
# export PATH=/home/pi/turtlebot3_micarray/mic_scan_script.py:$PATH

import serial
import struct
import argparse
import importlib.util
import time
from time import sleep
from daqhats import mcc172, OptionFlags, SourceType

class Low_Pass_Filter():
    """This object is used to filter microphone data."""

    def __init__(self, omega_l):
        """This initializes the filter."""

        # Note that the filter parameter satisfies:
        # omega_l = 1 / tau
        # where tau is the filter time constant
        # note cutoff frequency omega_l = 2*pi*f_c

        # Initialize the filter parameter
        self.omega_l = omega_l
    
    def differential_equation(self, z, y):
        return self.omega_l*(y - z)
    
    def filter_output(self, z, *args):
        # pylint: disable=unused-argument
        return z

class Mic_Scan():
    """This object is used to record data with the microphone."""

    def __init__(self):
        """This initializes the microphone scan object."""

        # For parsing the input arguments
        description_msg = "\n".join([
            "The user can select the cutoff frequency of the low pass filter with ",
            "the omega_l parameter, the publishing frequency for output data, and ",
            "the computational mode to use with the microphone scan data."
        ])
        filepath_msg = "\n".join([
            "Please enter the absolute filepath to a .py script to reference."
        ])
        analysis_funct_msg = "\n".join([
            "Please enter the name of the computation function within the .py ",
            "script to use to operate on input microphone data."
        ])
        omega_msg = "\n".join([
            "Please select a filter parameter omega_l for the low pass filter. ",
            "Note that the filter parameter omega_l satisfies the following: ",
            "omega_l = 1 / tau, where tau is the filter time constant. Note that ",
            "the cufoff frequency omega_l = 2 * pi * f_c."
        ])
        publish_freq_msg = "\n".join([
            "Please enter the desired publishing frequency of the output data in Hz, ",
            "please note that the maximum publishing frequency is about 37 Hz."
        ])
        display_msg = "\n".join([
            "Use this option to print the data this executable is sending over the ",
            "serial connection. No data is printed to terminal by default."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('filepath', type=str, help=filepath_msg)
        parser.add_argument('funct_name', type=str, help=analysis_funct_msg)
        parser.add_argument('--omega_l', type=float,
                            help=omega_msg, dest="omega_l")
        parser.add_argument('--publish_hz', type=int,
                            help=publish_freq_msg, dest="publish_hz")
        parser.add_argument('--display', action=argparse.BooleanOptionalAction,
                             default=False, help=display_msg, dest="display")
        args = parser.parse_args()

        # Initialize the analysis function
        self.analysis_funct = get_analysis_function(args.filepath, args.funct_name)
        # Create the serial connection object
        self.ser = serial.Serial('/dev/ttyS0', baudrate=115200)
        # Initialize the output
        self.output = None

        # Initialize the low pass filter
        if args.omega_l is not None:
            # Set with user input value
            self.lpf = Low_Pass_Filter(args.omega_l)
        else:
            # Create the default value
            omega_l = 40.0 # rad/sec
            # Set with default value
            self.lpf = Low_Pass_Filter(omega_l)
        # Initialize the state vector for the low pass filter
        self.z_state = 0

        # Initialize the publishing frequency for this object
        if args.publish_hz is not None:
            # Set the publishing period with user input value
            self.pub_period = 1 / args.publish_hz # in sec
        else: 
            # Set the publishing period with default value
            self.pub_period = 1.0 # in sec, i.e. 1 Hz
        
        # Initialize the printing boolean
        if args.display:
            self.print_results = True
        else:
            self.print_results = False

    def setup_mic(self):
        """This script configures the daqhat to TB3-6's setup.

        This script adds the hat object and a list of parameters to
        the microphone recording object's variables

        Reference:
        https://github.com/mccdaq/daqhats/blob/master
        /examples/python/mcc172/continuous_scan.py
        """

        # Initialize variables
        # Enable IEPE for better results
        iepe_enable = 1  # 1 for on, 0 for off
        # Selecting the MCC_172 DAQ Hat (0 = bottom daq, 1 = top daq)
        address = 0
        # Define hat as the daq hat
        hat = mcc172(address)
        # Using only one channel on the MCC 172 daqhat
        # Sampling at channel 0 on the daq, 1 for channel 1
        channels = [0]
        num_channels = len(channels)
        # Needs this to tell scan what channel to read from
        channel_mask = chan_list_to_mask(channels)
        # Turns iepe on or off on channel 0
        hat.iepe_config_write(channels[0], iepe_enable)
        # Setup a continuous scan
        options = OptionFlags.CONTINUOUS
        # Set the desired sample rate
        sample_rate = 51.2e3  # in Hz
        # Adjust the number of samples per channel held in the buffer
        samples_per_channel = 160000

        
        # The daqhat has its own default sensitivity of 1000 mV/mechanical unit
        # We want to set our own sensitivity so that every voltage datapoint (in mV)
        # is adjusted with our microphone's sensitivity.

        # Define the microphone's sensitivity in mV/Pa
        mic_sensitivity = 12.9
        # Change the daqhat's default sensitivity
        hat.a_in_sensitivity_write(channels[0], mic_sensitivity)

        # Configure the clock and wait for sync to complete
        hat.a_in_clock_config_write(SourceType.LOCAL, sample_rate)

        synced = False
        while not synced:
            (_source_type, actual_scan_rate, synced) = hat.a_in_clock_config_read()
            if not synced:
                sleep(0.005)

        # Save variables in a list called params
        self.params = [channel_mask, num_channels, samples_per_channel, options]
        # Save the hat object
        self.hat_obj = hat

    def shutdown_mic(self):
        """This function stops the microphone from recording."""

        # Shutdown the daqhat
        self.hat_obj.a_in_scan_stop()
        self.hat_obj.a_in_scan_cleanup()
        # Shutdown the serial connection
        self.ser.close()

    def read_data(self):
        """Reads data from the daqhat, then processes the nondimensionalized data."""

        # Unpack parameters list
        channel_mask = self.params[0]
        samples_per_channel = self.params[2]
        options = self.params[3]

        # Since the continuous option is being used, the samples_per_channel
        # parameter is ignored if the value is less than the default internal
        # buffer size (10000 * num_channels in this case). If a larger internal
        # buffer size is desired, set the value of this parameter accordingly.
        
        # Start the scan
        self.hat_obj.a_in_scan_start(channel_mask, samples_per_channel, options)

        # Setup how many samples we want to read from the daqhat buffer
        # A -1 denotes that we read all avaliable data from the buffer
        read_request_size = -1

        # A timeout of 0 immediately returns what is in the buffer
        timeout = 0.0

        # Initialize timing variables
        prev_time = None
        current_time = None
        start_time = time.time()
        num_readings = 0

        while True:
            # Save the current time
            current_time = time.time()

            # Read the result from the daqhat buffer
            read_result = self.hat_obj.a_in_scan_read_numpy(read_request_size, timeout)

            # Check for an overrun error
            if read_result.hardware_overrun:
                print("\n\nHardware overrun\n")
                break
            if read_result.buffer_overrun:
                print("\n\nBuffer overrun\n")
                break

            # By returning all avaliable data with a read request size of -1,
            # we periodically get an array of length 84, we neglect that reading
            # and only process arrays of length 1363, which is seen the most.

            # If we have samples to process and a previous timestamp
            if len(read_result.data) == 1363 and prev_time is not None:
                # Calculate the difference in time
                dt = current_time - prev_time
                # Process the data with the analysis function
                cost_value = self.analysis_funct(read_result.data)

                # Filter the output value
                if cost_value is not None:
                    # Put this value through a low pass filter
                    self.output = self.lpf.filter_output(self.z_state, cost_value)
                    # Update our filter state
                    self.z_state += dt * self.lpf.differential_equation(self.z_state, cost_value)

                # Compare the current time with the publishing period
                # Determine if we need to publish data
                if ((current_time - start_time) // self.pub_period) != num_readings:
                    # Publish the result
                    self.publish_result()
                    # Increment the counter
                    num_readings += 1
                    
            # Update the timestamp
            prev_time = current_time

    def publish_result(self):
        """This function publishes data using pyserial."""

        # Only publish if we have an output value
        if self.output is not None:
            # Convert our output to a packed message
            output_msg = struct.pack("f", self.output)
            # Send that message over serial
            self.ser.write(output_msg)
            
            # If the user has selected the display option
            if self.print_results:
                # Print the output to the terminal
                print(self.output)

def chan_list_to_mask(chan_list):
    # type: (list[int]) -> int
    """
    This function returns an integer representing a channel mask to be used
    with the MCC daqhats library with all bit positions defined in the
    provided list of channels to a logic 1 and all other bit positions set
    to a logic 0.

    Args:
        chan_list (int): A list of channel numbers.

    Returns:
        int: A channel mask o:f all channels defined in chan_list.

    """
    chan_mask = 0

    for chan in chan_list:
        chan_mask |= 0x01 << chan

    return chan_mask

def get_analysis_function(filepath, funct_name):
    """This gets the analysis function given the filepath and the function name."""

    # Get the script name from the filepath
    script_name = filepath.split("/")[-1]
    # Remove the tag at the end of the script name
    script_name = script_name.split(".")[0]

    # Specify the module that needs to be imported
    spec = importlib.util.spec_from_file_location(script_name, filepath)
    # Creates a new module based on spec
    module = importlib.util.module_from_spec(spec)
    # Executes the module in its own namespace when a module is imported or reloaded
    spec.loader.exec_module(module)
    # Check if this is an object that exists in that script
    warn_msg = '\n'.join([
        "Analysis function '"+str(funct_name),
        "' does not exist in script at "+str(filepath)
    ])
    assert hasattr(module, funct_name), warn_msg
    # Get the correct controller object class from the module
    analysis_function = getattr(module, funct_name)

    return analysis_function

def main():
    """Performs setup, then starts recording data from microphone.
    
    This uses serial communications to send microphone data from
    one Raspberry Pi to another via a USB connection. All data from
    this script is put through a low pass filter, and only published
    at a user desired frequency.
    """

    # Initialize the Mic_Scan object
    mic_obj = Mic_Scan()
    # Perform setup
    mic_obj.setup_mic()

    try:
        # Record data 
        mic_obj.read_data()

    except KeyboardInterrupt:
        # Stop scanning
        mic_obj.shutdown_mic()

if __name__ == "__main__":
    main()
