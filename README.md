# Turtlebot3 Vehicle Nodes

This package enables ESC testing with a turtlebot with a rotating sensor frame. This
package includes several ROS2 nodes built specifically to work with the microphone sensors
and servo motors used in the vehicle construction. Please use the turtlebot launch file
to configure and start and experiment. This package is intended to be used with ros_esc and
extremum-seeking from the DSIM Lab Gitlab.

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

for those who have access to the DSIM Lab Gitlab group. Otherwise one will need to download
the package directly via some compressed file.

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

## On Startup:

Everytime the turtlebot is powered on, there are some tasks that need to be completed
before starting an experiment. Please manually enter these commands into the terminal
to ensure the rotating frame servo motor is operational, and that the RPi has the
correct time for documentation.

To activate the servo motor, use the following command, and then use the password
"turtlebot" to activate the pigpio daemon.
```
sudo pigpiod
```

To set the date and time on the RPi, use the following command.
This must be done everytime the turtlebot is turned on, since the date resets.
```
sudo date -s "{Month} {Day} {Hour}:{Min} {Year}"
```
For example
```
sudo date -s "Jan 29 9:53 2025"
```

## To Start An Experiment:

This package contains launch files which start an experiment with this turtlebot.
These following steps are all handled by the xml launch file within this package. 
The launch procedure goes as follows:

1. Launch the turtlebot bringup
2. Launch the ros2 nodes that are necessary for an experiment

Use the following commands to start an experiment.

```
user@machine:~$ cd ~/turtlebot3_ws
user@machine:~$ colcon build --packages-select turtlebot3_vehicle_nodes ros_esc
user@machine:~$ source install/setup.bash
user@machine:~$ ros2 launch turtlebot3_vehicle_nodes vehicle.launch.xml
```
