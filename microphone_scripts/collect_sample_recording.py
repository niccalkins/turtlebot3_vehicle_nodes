"""This script is used to record an audio sample to use with signal correlation.

We record sound data with a Bruel & Kjaer 1/4" type 4958 microphone. This is
connected to channel 0 on the daqhat. The user has the ability to request
a sampling rate of the daqhat, and specify how long they want to record a
sample for in seconds. This script will also print out a spectrogram and
a time history of the RMS decibel value to reference.
"""

import csv
import time
from time import sleep
from datetime import datetime
from daqhats import mcc172, OptionFlags, SourceType
import matplotlib.pyplot as plt
import numpy as np

def main():
    """Performs setup, then starts recording an audio sample."""

    # Specify how long you want to record a sample for in seconds
    sample_time = 10
    # Requested sample rate in Hz
    req_sample_rate = 51.2e3  # samples/second
    # Calculate the change in time with every sample
    dt = sample_time / req_sample_rate

    # Files are saved in a csv format in this directory
    directory = '/home/pi/microphone_scripts/sample_recording_files'
    # Create a filename for the csv file
    file_name = '8000hz_tone'
    # Create the filepath to this csv file
    file_path = f'{directory}/{file_name}.csv'
    
    # Perform setup
    print("Beginning a new test")
    # Setup the microphone and daqhat
    hat, daq_params = setup_mic(sample_time, req_sample_rate)
    # Setup the csv file with the header information
    setup_csv(daq_params, file_path)

    # Conduct the mic scan
    print("Beginning scan")
    # Collect the data
    data = conduct_mic_scan(hat, daq_params)
    # Get the actual scan rate from the daq params
    actual_scan_rate = daq_params[2]
    # Estimate the test time based off the length of the data and the actual scan rate
    test_time = len(data) / actual_scan_rate

    # Verify we have enough samples to match the time we spent recording
    print("We have enough samples to represent "+str(test_time)+" seconds")
    # Save our test data to a csv file
    with open(file_path, mode="a", newline="", encoding="utf-8") as file:
        log = csv.writer(file)
        # Write to the csv file
        log.writerows(data.reshape(-1,1))
    print("Microphone data saved")

    # Create a figure to visualize the sample data
    print("Creating sample recording figure")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8),constrained_layout=True)
    fig.suptitle(f"{file_name}_sample_results", fontsize=30)
    ax1, x_lim = spectrogram(ax1, data, actual_scan_rate)
    ax2 = rms_vs_time(ax2, dt, data, x_lim)

    # Save the figure to the directory
    plt.savefig(f"{directory}/{file_name}_figure.png")
    print("Recording figure created")
    print("Test complete")

def setup_mic(sample_time, req_sample_rate):
    """This script sets up the microphone and daqhat for a recording.

    Reference:
    https://github.com/mccdaq/daqhats/blob/master
    /examples/python/mcc172/continuous_scan.py

    Returns a hat object for our daqhat and a list of daqhat
    parameters: IEPE mode, requested scan rate, actual scan
    rate, the channel_mask, and the expected number of samples.
    """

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

    # The daqhat has its own default sensitivity of 1000 mV/mechanical unit
    # We want to set our own sensitivity so that every voltage datapoint (in mV)
    # is adjusted with our microphone's sensitivity, then nondimensionalized with
    # the reference pressure for air. This line effectively means that our daqhat will
    # take in the voltage data (in mV) from the microphone, and then return the 
    # nondimensionalized pressure data with hat.a_in_scan_read for us to save.
    mic_sensitivity = 12.9 #12.9 mV/Pa mic sensitivity
    pref = 20e-6
    hat.a_in_sensitivity_write(channels[0], mic_sensitivity*pref)   

    # Configure the clock and wait for sync to complete
    hat.a_in_clock_config_write(SourceType.LOCAL, req_sample_rate)

    synced = False
    while not synced:
        (_source_type, actual_scan_rate, synced) = hat.a_in_clock_config_read()
        if not synced:
            sleep(0.005)
        
    # Initialize parameters for a test, this is the number of samples
    # we expect to get after recording for the user defined set_time
    num_samples = int(sample_time * actual_scan_rate)
    
    # Put relevant information into a list
    daq_params = [iepe_enable, req_sample_rate, actual_scan_rate, channel_mask, num_samples]
    return hat, daq_params

def setup_csv(daq_params, file_path):
    """This function sets up a csv file to save data to.

    This function will save the data to a csv file called sample_recording.csv
    for use in postprocessing. This script will write a header for the csv file
    which records the date & time, as well as other daqhat parameters used to
    setup the device.
    """

    # Define the start time
    start_time = time.time()

    # Unpack list
    iepe_enable = daq_params[0]
    req_scan_rate = daq_params[1]
    actual_scan_rate = daq_params[2]

    # Get the date and time of the test
    now = datetime.now()
    date_time_str = now.strftime("%Y-%m-%d_%H-%M-%S")

    # Write the header row for csv file
    with open(file_path, mode="w", newline="", encoding="utf-8") as file:
        log = csv.writer(file)
        log.writerow(["Date Time String:"])
        log.writerow([date_time_str])
        log.writerow(["Start Time:"])
        log.writerow([start_time])
        log.writerow(["IEPE Power:"])
        if iepe_enable == 1:
            log.writerow(["ON"])
        else:
            log.writerow(["OFF"])
        log.writerow(["Requested Scan Rate: "+str(req_scan_rate)])
        log.writerow(["Actual Scan Rate: "+str(actual_scan_rate)])

        # Records the logger data in a list:
        # Each row contains raw data from the daqhat
        log.writerow(["Each datapoint is a nondimensionalized pressure value."])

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

def conduct_mic_scan(hat, daq_params):
    """This script starts a microphone scan which collects a set amount of samples.
    
    The daqhat will sample the microphone until it has taken enough
    samples to match num_samples. This num_samples is a function of 
    the desired test time and the actual scan rate of the daqhat.
    Once testing is complete, this script cleans up after itself.
    
    Returns: data (the nondimensionalized pressure data)."""

    # Get the necessary parameters
    channel_mask = daq_params[3]
    num_samples = daq_params[4]
    # Start the scan and collect the requested number of samples
    hat.a_in_scan_start(channel_mask, num_samples, OptionFlags.DEFAULT)
    # Get the scan data as a numpy array from the hat object
    data = hat.a_in_scan_read_numpy(num_samples,-5)[-1]
    # Stop sampling on the daqhat and cleanup
    hat.a_in_scan_stop()
    hat.a_in_scan_cleanup()

    print("Done scannning")
    return data

def spectrogram(ax, data, actual_scan_rate):
    """This function creates a spectrogram of the nondim. pressure data."""
    
    # We input our data list of nondimensionalized pressure values into the
    # specgram function. This function will put our data into the dB scale by default
    # i.e. it does the calculation 20*np.log10(data) for us
    spectrum, freqs, t, im = ax.specgram(data, Fs=actual_scan_rate, cmap='rainbow')
    ax.set_title("Spectrogram of Signal")
    ax.set_xlabel(r"Time ($t$) [s]")
    ax.set_ylabel(r"Frequency ($f$) [Hz]")
    plt.colorbar(im).set_label("Intensity [dB]")
    xlim = ax.get_xlim()
    return ax, xlim

def rms_vs_time(ax, dt, data, x_lim):
    """This function creates a RMS nondim. pressure vs time subplot."""

    # Initialize variables for tracking time
    time = 0
    timestamps = []
    # Initialize a variable to hold sound pressure level data
    spl_data = []
    # Specify the number of samples to use in an RMS calculation
    num_samples = 512

    # Initialize i
    i = 0
    # Loop over the dataset
    while i <= len(data) - num_samples:
        # Get a sub dataset to use in an rms calculation
        sub_dataset = data[i : i+num_samples]
        # Perform the rms calculation
        rms = np.sqrt(np.mean(np.square(sub_dataset)))
        # Get the decibel sound pressure level
        spl = 20*np.log10(rms)
        # Append to list
        spl_data.append(spl)
        # Update the timestamp
        time += dt*num_samples
        # Append to list
        timestamps.append(time)
        # Increment i
        i += num_samples

    ax.plot(timestamps,spl_data)
    ax.set_title("Sound Pressure Level of Signal")
    ax.set_xlabel(r"Time ($t$) [s]")
    ax.set_ylabel(r"Magnitude [dB]")
    ax.set_xlim(x_lim)

    return ax

if __name__ == "__main__":
    main()
