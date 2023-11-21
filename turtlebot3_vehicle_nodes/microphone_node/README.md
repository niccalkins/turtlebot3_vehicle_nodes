# Node Description:

This node is used with a Bruel & Kjaer 20kHz Precision Array Type 4958
Microphone connected to a MCC 172 Daqhat. This microphone will sample at 51.2 kHz
by default. This node is responsible for setting up the daqhat to for use
in experiments. It is important to note that the daqhat has its own default 
sensitivity of 1000 mV/mechanical unit. This has been altered since we want 
to set our own sensitivity so that every voltage datapoint (in mV) is adjusted
with the microphone's sensitivity factor of 12.9 mV/Pa. Using this factor, the
daqhat converts all mV readings to pressure in Pa. We have then made another
adjustment so that these pressure readings are then nondimensionalized by the
reference pressure for air, 20 e^-6 pascals. After doing this, every data point
on the daqhat buffer is a nondimensional value. This sensitivity altering is 
all done by using the daqhat function a_in_sensitivity_write().

The user has the freedom to alter the publishing rate of microphone sensor data. 
Note this publishing rate is different than the sampling rate of the microphone.
The microphone will always sample at 51.2 kHz, however the user can decide how many
data points they want published every second with this setting. This pushing rate is
used to set the size of the daqhat buffer. When the node is going to publish a reading
it takes every nondimensional data point from the daqhat buffer and then does an
RMS calculation using the equation below. Note that n is equal to the buffer size.

$$ RMS\_ Result = \sqrt(\frac{1}{n} \sum_{i} x_{i}^{2})$$

It then converts this RMS result to a sound pressure level reading (in units of
decibels) using the equation below. This decibel value is then published to the 
output topic.

$$ SPL = 20log_{10}(RMS\_ Result)$$

## ROS Communication:

Output Topic Publishing:

- Output Topic: The node publishes Float64 messages which contain microphone dB readings.

## Example of Launching This Node:

```
cd ~/turtlebot3_ws
colcon build --packages-select turtlebot3_vehicle_nodes
source install/setup.bash
ros2 run turtlebot3_vehicle_nodes microphone_node {output_topic} --publish_rate {desired_publishing_rate} --display
```
