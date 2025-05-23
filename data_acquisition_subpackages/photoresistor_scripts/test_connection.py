"""This script can be used to test the serial connection
between the Arduino processing the photoresistor measurements
and the Raspberry Pi running the ROS activities. Please run
this script before running an experiment to verify that the
data connection is working between the two boards.

Use the following command to print out the ports before
plugging in the Arduino via USB cable to the RPi 
ls /dev/tty*

Now use this command again after the Arduino is plugged in
to check the name of the new port it created
ls /dev/tty*

Please update the tty port in the serial object in this
script and the photoresistor node before use.
"""

import serial

def main():
    # Initialize the serial object
    ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=5)
    ser.reset_input_buffer()

    with ser:
        while True:
            # The Arduino board is sending data in a string
            line = ser.readline().decode('utf-8').rstrip()
            # The data is in the format:
            # v: (float), r: (float)
            print(line)

if __name__ == '__main__':
    main()
