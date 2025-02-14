# Description:

This subpackage is created to support the custom microphone data collection setup
used on the turtlebot. The turtlebot features two Raspberry Pi boards, one is
solely used for collecting, analyzing, and transmitting microphone data, the
other board is used to run the ROS2 nodes and processes as setup within the
launch file. The goal of these two separate RPi boards is to have one board
dedicated to getting a quality measurement of the acoustic cost function, while
the other performs all other tasks related to ROS communication, computations,
commands etc. The two RPi boards communicate via a serial connection to transfer
this data from the "Data Collection RPi" to the "ROS Processing RPi". Please
use the following setup instructions to get the desired setup.

![RPi setup picture](/microphone_scripts/rpi_board_setup.png)

## Setup Instructions:

### Step 1: Wiring Connections
The two Raspberry Pi boards must both have a power connection. Please use
one of the usb ports or one of the 5V pins to supply power to both boards. 
The Tx and Rx GPIO pins on these boards are what enable the serial communication 
between them. Please wire the Tx pin on board one to the Rx pin on board two, and
the Rx pin on board one to the Tx pin on board two.

### Step 2: Enable Serial Communication
The serial communication uses the '/dev/ttyS0' device on the Raspberry Pis.
On both of the boards, the user will have to adjust some settings in order
to enable this communication. Please add the following line:
```
enable_uart=1
```
to the following file:
```
/boot/firmware/config.txt
```
in both boards. This enables the serial interface on the boards.

### Step 3: Add Pi User to Dialup Group
The "pi" user must be added to the dialup group in order for the
communication to work. These commands add the user to that group in order
to avoid permissions errors. Use the following command:
```
sudo usermod -a -G dialup pi
```
Now one needs to ensure read access and change the group from tty to dialout with:
```
sudo systemctl mask serial-getty@ttyS0.service
```
Now, please reboot the RPi and ensure the following chages were completed
correctly. Use the following command:
```
ls -l /dev/ttyS0
```
And verify the output is similar to the following:
```
crw-rw---- 1 root dialout 4, 64 Nov 21 21:19 /dev/ttyS0
```
Please complete this procedure on both boards.

### Step 4: Create Executable on Data Collection RPi
Some contents of this folder need to be downloaded and installed on the
data collection RPi. The [mic scan script](/microphone_scripts/mic_scan_script.py),
the [data analysis functions script](/microphone_scripts/data_analysis_functions.py),
and the [setup file](/microphone_scripts/setup.py) are needed to make a
mic_scan executable on that RPi. Please download those two files into a
folder called microphone_scripts under the ~ directory on the RPi. Then
use one of the following methods to create the mic_scan executable:

Method 1:
```
cd ~
pip install -e ~/microphone_scripts
```

Method 2:
```
cd ~/microphone_scripts
sudo chmod +x mic_scan_script.py
```

This executable can now be used to start a microphone scan. See the example
below on what command to use.

## Additional Documentation:

The microphone sensor used is a Bruel & Kjaer 1/4" type 4958 microphone.
https://www.bksv.com/media/doc/bp2342.pdf

In addition a MCC 172 Measurement Computing DAQ board is used for data acquisition. 
https://files.digilent.com/datasheets/DS-MCC-172.pdf
https://mccdaq.github.io/daqhats/index.html

The sampling rate used for on the daqhat is set to 51.2 kHz. The daqhat has a
default sensitivity value of 1000 mV/mechanical unit as described in the documentation.
This script overrides this value with the microphone's sensitivity of 12.9 mV/Pa
during setup. Each mV data point captured by the daqhat is therefore converted to a
pressure reading in Pascals.

The mic_scan executable when installed on the data collection RPi will set up the
microphone and then records continuously until the user stops execution with ctrl + c
on that RPi. Samples from the daqhat are stored on a rotating buffer, which gets read
continuously (about 37 Hz or 37 times a second) by this executable. Once this data is
collected it is then ready for analyzed by a method written in the 
[data analysis functions script](/microphone_scripts/data_analysis_functions.py).
This generates a cost value which is then put through a low pass filter. The output
of this low pass filter is then sent via the serial connection to the ROS processing
RPi. The ROS porocessing RPi uses this as a cost value in experimentation.

## Example of Launching This Executable:
Please note that a command similar to this must be run on the data collection RPi
after the executable has been installed. This must be run prior to starting an
experiment. One can stop this process simply by pressing ctrl + c.

Method 1:
```
mic_scan {filepath_to_script}/data_analysis_functions.py {analysis_function} --omega_l {float} --publish_hz {float} --display
```

Method 2:
```
cd ~/microphone_scripts
./mic_scan_script.py {filepath_to_script}/data_analysis_functions.py {analysis_function} --omega_l {float} --publish_hz {float} --display
```
