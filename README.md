# Turtlebot3 Vehicle Nodes

This package enables ESC testing with a turtlebot with a rotating sensor frame. This package includes several ROS2 nodes built specifically to work with the sensors and servo motors used in the vehicle construction. Please use the turtlebot launch file to configure and start and experiment. This package is intended to be used with ros_esc, ros_esc_interfaces, and extremum-seeking packages from the DSIM Lab Gitlab.

![Visualization of the turtlebot vehicle with a rotating sensor frame.](/turtlebot3_rotating_sensor_model.jpg)

## Author Information

Nicholas Calkins

Dynamic Systems and Intelligent Machines (DSIM)

San Diego State University (SDSU)

email: ncalkins8746@sdsu.edu

## Installation Instructions

This package can either be downloaded via git using 

```
user@machine:~$ git clone https://gitlab.com/dsim-lab/robots/turtlebot-3/turtlebot3_vehicle_nodes.git
```

for those who have access to the DSIM Lab Gitlab group. Otherwise one will need to download the package directly via some compressed file.

This package is designed to be used with
- ROS2 Humble

This package has several dependencies that need to be installed prior to use 
- The extremum-seeking package from the DSIM Lab Gitlab, can be downloaded and installed via git using

```
user@machine:~$ cd ~
user@machine:~$ git clone https://gitlab.com/dsim-lab/extremum-seeking/extremum-seeking.git
user@machine:~$ cd extremum-seeking
user@machine:~$ ~/extremum-seeking$ pip install -e .
```

- The ros_esc package from the DSIM Lab Gitlab, can be downloaded via git using
```
user@machine:~$ git clone https://gitlab.com/dsim-lab/ros-packages/ros-esc.git
```

## Servo Motor Calibration:

When installing this package on a newly built Turtlebot 3 vehicle, one may need to calibrate the Parallax 360 Servo Motor that drives the rotation of the sensor frame.

The user should first calibrate the encoder zero degree angle [with the following calibration script](turtlebot3_vehicle_nodes/calibrate_encoder_zero_angle.py) so that zero degrees corresponds to the rotating sensor frame pointing directly in front of the vehicle. With this script, the user should also make any adjustments to the encoder readings to account for different gear ratios used. The user should modify [the parallax servo communication script](turtlebot3_vehicle_nodes/parallax_360_servo_communication.py) under the read PWM object to ensure the encoder readings are accurate.

Next the user must calibrate the servo speed [with the following calibration script](turtlebot3_vehicle_nodes/calibrate_servo_speed.py). This script sweeps through several choice PWM command values and estimates the rotation speed of the sensor frame in units of RPM. The script fits a line to the data points and prints the linear fit to the terminal. This linear fit is used to calculate the appropriate PWM command to send to the servo for the user's arbitrary choice of RPM speed. The user should modify [the parallax servo communication script](turtlebot3_vehicle_nodes/parallax_360_servo_communication.py) under the write PWM object to ensure the motor speeds are accurate.

## To Start An Experiment:

Note please activate the Pigpio Daemon before experiments with the following command:
```
user@machine:~$ sudo pigpiod
```
And enter the password "turtlebot" when prompted. This setups up the GPIO pins on the Raspberry Pi so they can be used to both power the servo motor and read the signals from the encoder.

Note please set the date and time before experiments with the following command:
```
user@machine:~$ sudo date -s "{Month} {Day} {Hour}:{Min} {Year}"
```
For example
```
user@machine:~$ sudo date -s "Jan 29 9:53 2025"
```

This package contains [several launch files](launch) which start an experiment with this turtlebot. These following steps are all handled by the xml launch files within this package. The launch procedure goes as follows:

1. Launch the turtlebot bringup
2. Launch the node for the sensor of interest for the extremum seeking experiment
2. Launch the remaining ros2 nodes that are necessary for an experiment

As an example, use the following commands to start an light source extremum seeking experiment.

```
user@machine:~$ cd ~/ros2_ws
user@machine:~$ colcon build --packages-select turtlebot3_vehicle_nodes ros_esc ros_esc_interfaces
user@machine:~$ source install/setup.bash
user@machine:~$ ros2 launch turtlebot3_vehicle_nodes light_esc_experiment.launch.xml
```

The user has the ability to set and alter parameters before starting an experiment. These can be passed in as additional command line arguments when launching the launch xml file. Launch command examples written as bash scripts can be found in the [bash scripts](bash_scripts) directory.

## To Manually Shutdown Processes

To view active ros processes use the following command
```
user@machine:~$  ps aux | grep ros
```
The process ID is the second entry in the line for each process

To view the process command name, make use of the process id {PID} and the following command
```
ps -p {PID} -o comm=
```

To kill that process with that command name {CMD_NAME} use the following command
```
pkill -9 {CMD_NAME}
```