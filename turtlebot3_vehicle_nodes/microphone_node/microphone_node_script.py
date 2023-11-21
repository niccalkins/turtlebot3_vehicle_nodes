#!/usr/bin/env python3

"""The purpose of this script is to publish decibel readings from a 
Bruel & Kjaer 20kHz Precision Array Type 4958 Microphone connected to
a MCC 172 Daqhat. This script creates a microphone node which collects
the readings on the Daqhat buffer and uses an RMS calculation to convert
nondimensionalized data to a decibel value. This node publishes Float64 
messages to the output topic. This microphone will sample at 51.2 kHz
by default. The user is able to set a publishing rate of this microphone
node with an optional command line argument. This publishing rate is the
number of dB samples published to the output topic every second. This
integer value is also used to set the size of the daqhat buffer.
"""

import argparse
from time import sleep
import rclpy
from rclpy.node import Node
import numpy as np
# from daqhats_utils import chan_list_to_mask
from daqhats import mcc172, OptionFlags, SourceType
from std_msgs.msg import Float64MultiArray

class MicrophoneNode(Node):
    """This node publishes microphone data in decibels."""

    def __init__(self, hat_obj, sample_rate):
        super().__init__("microphone_node")

        # For parsing the input arguments
        description_msg = "\n".join([
            "This node is used to publish readings from a Bruel & Kjaer 20kHz ",
            "Precision Array Type 4958 Microphone connected to a MCC 172 Daqhat. ",
            "Upon execution, this node publishes microphone data in units of dB. ",
            "The user must specify an output topic to publish decibel data to. ",
            "Note that this node publishes Float64 messages to the output topic."
        ])
        out_topic_msg = "\n".join([
            "Please enter the output topic you want this node to publish to, ",
            "e.g. '/microphone_chatter'."
        ])
        publish_rate_msg = "\n".join([
            "Please enter a desired publishing rate for this node."
        ])
        display_msg = "\n".join([
            "Use this option to display the data this node is publishing in the terminal. ",
            "No data is printed to terminal by default."
        ])
        parser = argparse.ArgumentParser(description=description_msg)
        parser.add_argument('output_topic', type=str, help=out_topic_msg)
        parser.add_argument('--publish_rate', type=int,
                            help=publish_rate_msg, dest="rate")
        parser.add_argument('--display', action=argparse.BooleanOptionalAction,
                             default=False, help=display_msg, dest="display")
        args = parser.parse_args()

        # Initialize the daqhat object
        self.hat_obj = hat_obj

        # Create a publisher that publishes the decibel data
        self.microphone_publisher = self.create_publisher(
            Float64MultiArray, args.output_topic, 100
        )

        # Create a subscriber to the output topic
        # This will print out the data we're publishing in the terminal
        if args.display:
            self.microphone_subscriber = self.create_subscription(
                Float64MultiArray, args.output_topic, self.print_data, 10
            )

        # Set the publishing rate for microphone data
        if args.rate is not None:
            publish_rate = args.rate
        else:
            publish_rate = 5 # Units of Hz
        # Convert to a timer period
        timer_period = 1/publish_rate # in units of seconds
        # Calculate the number of samples taken in one timer period
        # This sets the size of the buffer on the daqhat
        self.num_samples = int(timer_period*sample_rate)

        # Create a callback function to publish microphone readings
        self.publish_timer = self.create_timer(timer_period,self.publish_reading)

    # We create a callback function used by the publisher
    def publish_reading(self):
        """Reads data from the daqhat, then publishes the SPL value.

        Reads data from the specified channels on the specified DAQ HAT devices
        and publishes the data using ros2 communication.  This executes continuously
        until the user stops the scan.

        Requires:
            hat (mcc172): The mcc172 HAT device object.

        Publishes:
            Sound Pressure Level (SPL) data
        """

        # Read the result from the daqhat buffer
        read_result = self.hat_obj.a_in_scan_read_numpy(self.num_samples, timeout=0.0)

        # Check for an overrun error
        if read_result.hardware_overrun:
            print("\n\nHardware overrun\n")
        if read_result.buffer_overrun:
            print("\n\nBuffer overrun\n")

        # Get the nondimensionalized data
        non_dim_mic_data = read_result.data

        # Do an RMS calculation on all the data points we got from the buffer
        rms = np.sqrt(1/len(non_dim_mic_data)*np.sum(np.square(non_dim_mic_data)))
        # Convert to decibels
        spl = 20*np.log10(rms)
        # Create the message
        msg = Float64MultiArray()
        msg.data = [float(spl)]
        # Publish the message to the mic_chatter topic
        self.microphone_publisher.publish(msg)

    def shutdown_mic(self):
        """This function shutsdown the daqhat when the node is killed."""

        # Shutdown the daqhat scan
        self.hat_obj.a_in_scan_stop()
        self.hat_obj.a_in_scan_cleanup()

    def print_data(self,msg=Float64MultiArray):
        """This function subscribes to the data this node is publishing and prints to terminal."""

        self.get_logger().info("Microphone Reading: "+str(msg.data)+" dB")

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

def setup_mic():
    """This script configures the daqhat to vehicle's setup

    Reference:
    https://github.com/mccdaq/daqhats/blob/master
    /examples/python/mcc172/continuous_scan.py
    """

    # Enable IEPE for better results
    iepe_enable = 1  # 1 for on, 0 for off
    # Selecting the MCC_172 DAQ Hat (0 = bottom daq, 1 = top daq)
    address = 0
    # Define hat as the daq hat
    hat_obj = mcc172(address)
    # Using only one channel on the MCC 172 daqhat
    # Sampling at channel 0 on the daq
    channels = [0]
    # Needs this to tell scan what channel to read from
    channel_mask = chan_list_to_mask(channels)
    # Enable iepe on channel 0
    hat_obj.iepe_config_write(channels[0], iepe_enable)
    # Initialize variables
    options = OptionFlags.CONTINUOUS
    # Set the sampling rate
    sample_rate = 51.2e3  # units of Hz
    # Set the maximum samples per channel
    samples_per_channel = 1600000    # change this to avoid buffer overruns

    # The daqhat has its own default sensitivity of 1000 mV/mechanical unit
    # We want to set our own sensitivity so that every voltage datapoint (in mV)
    # is adjusted with our microphone's sensitivity to convert mV to pressure in
    # Pa, then nondimensionalized with the reference pressure for air, creating
    # a unitless quantity. This effectively means that our daqhat will return
    # nondimensionalized data with hat.a_in_scan_read for us to save
    pref = 20e-6    # Reference pressure for air in Pa
    mic_sensitivity = 12.9 # mV/Pa mic sensitivity
    hat_obj.a_in_sensitivity_write(channels[0], mic_sensitivity*pref)

    # Configure the clock and wait for sync to complete
    hat_obj.a_in_clock_config_write(SourceType.LOCAL, sample_rate)
    synced = False
    while not synced:
        (_source_type, actual_scan_rate, synced) = hat_obj.a_in_clock_config_read()
        if not synced:
            sleep(0.005)

    # Save variables in a list called params
    params = [actual_scan_rate,channel_mask,samples_per_channel,options]

    return hat_obj, params

def main(args=None):
    """Performs setup, then starts recording data from mic."""

    # Perform setup
    hat_obj, daq_params = setup_mic()
    # Unpack params
    sample_rate = daq_params[0]
    channel_mask = daq_params[1]
    samples_per_channel = daq_params[2]
    options = daq_params[3]
    # Start a scan
    hat_obj.a_in_scan_start(channel_mask, samples_per_channel, options)

    # Initialize ros2 communications
    rclpy.init(args=args)
    # Create a node, give it our configured hat object
    node = MicrophoneNode(hat_obj, sample_rate)

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # We wait for a keyboard interrupt, and then run the following
        # Shutdown our daqhat
        node.shutdown_mic()
        # Destroy our node
        node.destroy_node()
        # Shutdown ros2 communications
        rclpy.try_shutdown()

if __name__ == '__main__':
    main()
