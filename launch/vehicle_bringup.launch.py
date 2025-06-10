#!/usr/bin/python3
# -*- coding: utf-8 -*-

"""This script is used to complete the turtlebot vehicle bringup."""

from launch import LaunchDescription
from launch.actions import ExecuteProcess

# pylint: disable=too-many-locals
# pylint: disable=too-many-statements

def generate_launch_description():
    """This function creates a launch description to launch the robot."""

    # Start the Turtlebot Bringup:
    turtlebot_bringup = ExecuteProcess(
        cmd=[
            'ros2','launch',
            'turtlebot3_bringup',
            'robot.launch.py'
        ],
        output='screen'
    )

    # Create and return launch description object
    return LaunchDescription(
        [
            turtlebot_bringup,
        ]
    )
