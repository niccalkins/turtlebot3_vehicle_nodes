"""This script can be used to test the serial connection
between the Raspberry Pi processing the microphone measurements
and the Raspberry Pi running the ROS activities. Please run
this script before running an experiment to verify that the
data connection is working between the two boards.
"""

import serial
import struct

def main():
    # Initialize the serial object
    ser = serial.Serial('/dev/ttyS0', 115200, timeout=5)
    ser.reset_input_buffer()

    with ser:
        while True:
            # Get the byte read from the serial connection
            # one float is represented by 4 bytes
            line = ser.read(4)
            # Convert this to a float value
            output = struct.unpack('f', line)[0]
            # Print this value to terminal
            print(output)

if __name__ == '__main__':
    main()
