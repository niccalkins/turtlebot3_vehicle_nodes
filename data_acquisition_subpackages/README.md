# Description:

This folder contains subpackages made for interfacing with various sensors.
The Turtlebot vehicle uses one Raspberry Pi board to manage all ROS activities
related to extremum seeking as well as issuing commands and receiving feedback
from the Parallax servo motor driving the rotating frame. In order to ease the
computational effort on this main Raspberry Pi, additional "data collection"
boards should be added to the Turtlebot vehicle as an intermediary link between
a sensor and the main RPi. These data processing boards should handle any and all
additonal computations needed to transform a sensor reading into a "cost value".
Then, the data collection board only needs to relay this cost value to the main
RPi board running extremum seeking tasks via a serial communication of some sort.

For example, a separate RPi and MCC 172 Daqhat board can be used to process and
analyze microphone data, compute a cost value, and relay that value continuously.
Another example, a separate Arduino board can be used to process and analyze data
it reads from one of its analog pins, convert those readings into a cost value,
and again relay that value continuously.

By separating the data acquisition and analysis from the main Raspberry Pi conducting
exteremum seeking tasks, we reduce the lag in the system and ease the computational
effort when spread across multiple boards.