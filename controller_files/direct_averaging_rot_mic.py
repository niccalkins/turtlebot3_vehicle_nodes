"""This script is a controller to be used with the direct averaging method configuration."""

import numpy as np

# pylint: disable=unused-argument
# The time and state arguments are unused but required
# to be used with the custom controller node

def control_function(time, state, filter_output):
    """ Here we're defining our vehicle control logic knowing the gradient relative to the turtlebot
    Args:
        time (float): current simulation time
        state (np.ndarray): (6,) vector of system states
        filter_output (np.ndarray): (2,) direction vector from directional filter
    """
    # define k gain
    k_v = 1
    k_w = 1

    # define lowpass omega values in the json file
    # omega_x = 0.05
    # omega_y = 0.35

    # Define motor constraints that limit our velocities
    radius = .033    # wheel radius in meters
    dist = .158    # horizontal distance between wheels in meters
    # Assuming maximum no load speed for the servo motor is 70rpm
    # https://emanual.robotis.com/docs/en/platform/turtlebot3/appendixes/
    max_rpm = 20
    omega_max = max_rpm/60*2*np.pi   # max angular velocity in rad/s
    max_vx = omega_max*radius         # maximum forward velocity
    max_wz = 2*omega_max*radius/dist     # maximum turning velocity while turning in place

    # Linear velocity vx
    v_x = k_v*np.tanh(filter_output[0])
    # Angular velocity wz
    w_z = k_w*np.arctan2(filter_output[1],filter_output[0])

    # Make sure these commands don't go over our vehicle constraints
    if np.abs(v_x) > max_vx:
        v_x = float(max_vx*np.sign(v_x))
    if np.abs(w_z) > max_wz:
        w_z = float(max_wz*np.sign(w_z))
    
    # # define the speeds
    # forward_velocity = k_v*np.tanh(filter_output[0])
    # angular_velocity = k_w*np.arctan2(filter_output[1],filter_output[0])
    # forward_velocity = k_v*filter_output[0]
    # angular_velocity = k_w*filter_output[1]

    # Return a list of commanded velocities
    # [vx, vy, vz, wx, wy, wz]
    return np.array([v_x,0,0,0,0,w_z])