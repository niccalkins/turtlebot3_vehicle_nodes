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

## To Start An Experiment:

Note please activate the Pigpiod Daemon before experiments with the following command:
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

This package contains launch files which start an experiment with this turtlebot. These following steps are all handled by the xml launch files within this package. The launch procedure goes as follows:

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