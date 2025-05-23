# Description:

This subpackage is created to support the custom photoresistor data collection setup
used on the turtlebot. The turtlebot will feature one Raspberry Pi boards used to run
the ROS2 nodes and processes as setup within the launch file. An Arduino board is used
to power and measure data from a circuit featuring a photoresistor sensor. The goal of
these two separate boards is to have one board dedicated to getting a quality measurement
of the light based cost function, while the other performs all other tasks related to ROS
communication, computations, commands etc. The two boards communicate via a serial connection
to transfer this data from the "Data Collection Arduino" to the "ROS Processing RPi". Please
use the following setup instructions to get the desired setup.

## Setup Instructions:

### Step 1: Wiring Connections
The Arduino board and the Raspberry Pi are connected via a USB cable. This connection
enables the serial communication between the boards. Before use, one needs to verify
the name of the serial port the Arduino is using on the RPi. Please ssh into the RPi
board and run the following commands before plugging in the Arduino.

Use the following command to print out the ports before
plugging in the Arduino via USB cable to the RPi 
ls /dev/tty*

Now use this command again after the Arduino is plugged in
to check the name of the new port it created
ls /dev/tty*

Please update the tty port in the serial object in the test connection script
and the photoresistor node script before use.

### Step 2: Enable Serial Communication
On the RPi board, the user will have to adjust some settings in order
to enable serial communication. Please add the following line:
```
enable_uart=1
```
to the following file:
```
/boot/firmware/config.txt
```
This enables the serial interface on the RPi.

### Step 3: Add Pi User to Dialup Group
The "pi" user must be added to the dialup group on the RPi in order for the
communication to work. These commands add the user to that group in order
to avoid permissions errors. Use the following command:
```
sudo usermod -a -G dialup pi
```

### Step 4: Upload File on Data Collection Arduino
Some contents of this folder need to be downloaded and installed on the
data collection Arduino. The [photoresistor script](/photoresistor_scripts/photoresistor.ino),
is needed to calculate and publish data on the Arduino. Please upload
this file to that board. It will run continuously once the Arduino is
powered on.
