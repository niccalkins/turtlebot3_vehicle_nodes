#!/usr/bin/python3
# -*- coding: utf-8 -*-

"""This script is used to launch all the ROS2 nodes necessary for
a test with the turtlebot 3 vehicle.
"""

from launch import LaunchDescription
from launch.actions import ExecuteProcess

# pylint: disable=too-many-locals
# pylint: disable=too-many-statements

def generate_launch_description():
    """This function creates a launch description for the robot."""

    ### Initialize Variables
    # Entity name
    entity_name = 'tb3_6'
    # Set the initial position of the rotating frame in degrees
    rotating_frame_initial_angular_position = -90
    # Set the encoder publishing rate
    encoder_publish_rate = 40

    # Select if you would like to collect vicon data for this experiment
    # This requires different setups for the data collection node depending
    # on if the experiment is collecting or not collecting this information
    collect_vicon_data = True

    # Initialize Configuration filepaths
    # pylint: disable=line-too-long
    rotate_frame_node_config = '/home/pi/turtlebot3_ws/src/turtlebot3_vehicle_nodes/config_files/rotate_frame_config_files/turtlebot_bnf_rotation.json'
    filter_node_config = '/home/pi/turtlebot3_ws/src/turtlebot3_vehicle_nodes/config_files/filter_config_files/tb_directional_filter_bnf_spinning.json'
    controller_node_config = '/home/pi/turtlebot3_ws/src/turtlebot3_vehicle_nodes/config_files/controller_config_files/tb_directional_controller.json'
    # pylint: enable=line-too-long

    # Select what sensor to use to gather cost values
    # Different sensors require different ROS communication setups
    # Please enter a sensor from the following list:
    # ["microphone", "photoresistor"]
    sensor_name = "photoresistor"

    # If photoresistor is selected, please specify if
    # 'Voltage' or 'Resistance' measurements are desired
    sensor_datatype = 'Resistance'

    # Please describe details about the sensor and the type of data it is collecting
    if sensor_name == "microphone":
        # Please describe how we are using the microphone to compute a cost value
        sensor_datatype = "RMS Sound Pressure Level"
        # Please describe the cost value's units
        sensor_units = "Decibels"

    elif sensor_name == "photoresistor":
        # If we're collecting voltage data
        if sensor_datatype == "Voltage":
            sensor_units = "Volts"
        # If we're collecting resistance data
        if sensor_datatype == "Resistance":
            sensor_units = "Ohms"
    
    # Compile information into a string separated by commas
    physical_sensor_info = sensor_name+","+sensor_datatype+","+sensor_units

    # Directory to save the test folders to
    data_collection_filepath = '/home/pi/turtlebot_rotating_sensor_tests'

    ### Initialize Package Names
    tb3_nodes_pkg = 'turtlebot3_vehicle_nodes'
    esc_nodes_pkg = 'ros_esc'


    ### Initialize ros2 node communication, this is where we tell the nodes
    # what topic to subscribe to for input data, and what topic to publish
    # to to make output data avaliable.

    # Timekeeper topic name
    timekeeper_topic = f'{entity_name}/timekeeper_chatter'

    # Encoder Node (1 input topic, 1 output topic):
    encoder_inp_timekeeper_topic = timekeeper_topic
    encoder_out_topic = f'{entity_name}/encoder_chatter'

    # Rotate Frame Node (1 input topic, 1 output topic):
    rotate_frame_inp_enc_topic = encoder_out_topic
    rotate_frame_out_timekeeper_topic = timekeeper_topic

    # Microphone Node (1 input topic, 1 output topic):
    microphone_inp_timekeeper_topic = timekeeper_topic
    microphone_out_topic = f'{entity_name}/microphone_chatter'

    # Photoresistor Node (1 input topic, 1 output topic):
    photoresistor_inp_timekeeper_topic = timekeeper_topic
    photoresistor_out_topic = f'{entity_name}/photoresistor_chatter'

    # Vicon Communication Node (1 input topic, 1 output topic):
    vicon_comm_inp_timekeeper_topic = timekeeper_topic
    vicon_comm_out_topic = f'{entity_name}/vicon_chatter'

    # Filter Node (3 input topics, 1 output topic):
    # If we're collecting cost values from the microphone
    if sensor_name == "microphone":
        filter_inp_cost_topic = microphone_out_topic
    # If we're collecting cost values from the photoresistor
    elif sensor_name == "photoresistor":
        filter_inp_cost_topic = photoresistor_out_topic
    filter_inp_encoder_topic = encoder_out_topic
    filter_inp_timekeeper_topic = timekeeper_topic
    filter_out_topic = f'{entity_name}/filter_chatter'

    # Controller Node (3 input topics, 2 output topics):
    control_inp_value_topic = filter_out_topic
    control_inp_state_topic = '/odom'
    control_inp_timekeeper_topic = timekeeper_topic
    control_out_control_topic = f'{entity_name}/control_value_chatter'
    control_out_twist_topic = '/cmd_vel'

    # Data Collection Node (5 input topics):
    data_collection_inp_timekeeper_topic = timekeeper_topic
    data_collection_inp_encoder_topic = encoder_out_topic
    # If we're collecting cost values from the microphone
    if sensor_name == "microphone":
        data_collection_inp_cost_topic = microphone_out_topic
    # If we're collecting cost values from the photoresistor
    elif sensor_name == "photoresistor":
        data_collection_inp_cost_topic = photoresistor_out_topic
    data_collection_inp_vicon_topic = vicon_comm_out_topic
    data_collection_inp_filter_topic = filter_out_topic
    data_collection_inp_control_topic = control_out_control_topic


    ### Create launch description, use execute process to run terminal commands
    # Launch the Encoder Node
    encoder_node_launch = ExecuteProcess(
        cmd=[
            'ros2','run',
            tb3_nodes_pkg,
            'encoder_node',

            # User specified topics
            encoder_inp_timekeeper_topic,
            encoder_out_topic,

            # Uncomment the following to set the publish rate of the encoder:
            '--publish_rate',
            str(encoder_publish_rate),

            # Uncomment the following to view data in terminal:
            # '--display'
        ],
        output='screen'
    )

    # Launch the Rotate Frame Node
    rotate_frame_node_launch = ExecuteProcess(
        cmd=[
            'ros2','run',
            tb3_nodes_pkg,
            'rotate_frame_node',

            # User specified topics
            rotate_frame_inp_enc_topic,
            rotate_frame_out_timekeeper_topic,

            # User input rotate frame config filepath
            rotate_frame_node_config,

            # Set the starting position of the rotating frame
            "--starting_position",
            str(rotating_frame_initial_angular_position),
        ],
        output='screen'
    )

    # Launch the Microphone Node
    microphone_node_launch = ExecuteProcess(
        cmd=[
            'ros2','run',
            tb3_nodes_pkg,
            'microphone_node',

            # User specified topics
            microphone_inp_timekeeper_topic,
            microphone_out_topic,

            # Uncomment the following to view data in terminal:
            # '--display'
        ],
        output='screen'
    )

    # Launch the Photoresistor Node
    photoresistor_node_launch = ExecuteProcess(
        cmd=[
            'ros2','run',
            tb3_nodes_pkg,
            'photoresistor_node',

            # User specified topics
            photoresistor_inp_timekeeper_topic,
            photoresistor_out_topic,

            # User desired measurement mode
            sensor_datatype,

            # Uncomment the following to view data in terminal:
            # '--display'
        ],
        output='screen'
    )

    # Launch the Vicon Communication Node
    vicon_comm_node_launch = ExecuteProcess(
        cmd=[
            'ros2','run',
            tb3_nodes_pkg,
            'vicon_communication_node',

            # User specified topics
            vicon_comm_inp_timekeeper_topic,
            vicon_comm_out_topic,

            # Uncomment the following to view data in terminal:
            # '--display'
        ],
        output='screen'
    )

    # Launch the Filter Node
    filter_node_launch = ExecuteProcess(
        cmd=[
            'ros2','run',
            esc_nodes_pkg,
            'filter_node',

            # User specified topics
            filter_inp_cost_topic,
            filter_inp_encoder_topic,
            filter_inp_timekeeper_topic,
            filter_out_topic,

            # User input filter config file
            '--filter_file',
            filter_node_config,

            # Uncomment the following to specify if we combine encoder 
            # data with the cost function data and input this into the filter
            '--encoder_data',

            # Uncomment the following to view data in terminal
            # '--display'
        ],
        output='screen'
    )

    # Launch the Controller Node
    controller_node_launch = ExecuteProcess(
        cmd=[
            'ros2','run',
            esc_nodes_pkg,
            'controller_node',

            # User specified topics
            control_inp_value_topic,
            control_inp_state_topic,
            control_inp_timekeeper_topic,
            control_out_control_topic,
            control_out_twist_topic,

            # User input controller config filepath
            controller_node_config,

            # Uncomment the following to view data in terminal:
            # '--display'
        ],
        output='screen'
    )

    # If we're collecting vicon information for this experiment
    if collect_vicon_data:
        # Launch the Data Collection Node
        data_collection_node_launch = ExecuteProcess(
            cmd = [
                'ros2','run',
                tb3_nodes_pkg,
                'data_collection_node',

                # User specified data collection filepath
                data_collection_filepath,

                # User specified filter, and controller
                rotate_frame_node_config,
                filter_node_config,
                controller_node_config,

                # User specified topics
                data_collection_inp_timekeeper_topic,
                data_collection_inp_encoder_topic,
                data_collection_inp_cost_topic,
                data_collection_inp_filter_topic,
                data_collection_inp_control_topic,

                # Give the optional input vicon topic
                "--collect_vicon_data",
                data_collection_inp_vicon_topic,

                # Give optional details about the sensor used
                "--physical_sensor_information",
                physical_sensor_info,
            ],
            output='screen'
        )
    # If we're not collecting vicon data for this experiment
    else:
        # Launch the Data Collection Node
        data_collection_node_launch = ExecuteProcess(
            cmd = [
                'ros2','run',
                tb3_nodes_pkg,
                'data_collection_node',

                # User specified data collection filepath
                data_collection_filepath,

                # User specified filter, and controller
                rotate_frame_node_config,
                filter_node_config,
                controller_node_config,

                # User specified topics
                data_collection_inp_timekeeper_topic,
                data_collection_inp_encoder_topic,
                data_collection_inp_cost_topic,
                data_collection_inp_filter_topic,
                data_collection_inp_control_topic,

                # Give optional details about the sensor used
                "--physical_sensor_information",
                physical_sensor_info
            ],
            output='screen'
        )

    # Create the launch description list
    # If we're collecting cost values from the microphone
    if sensor_name == "microphone":
        # Launch our nodes
        launch_des_list = [
        encoder_node_launch,
        rotate_frame_node_launch,
        microphone_node_launch,
        filter_node_launch,
        controller_node_launch,
        data_collection_node_launch,
    ]

    # If we're collecting cost values from the photoresistor
    elif sensor_name == "photoresistor":
        # Launch our nodes
        launch_des_list = [
        encoder_node_launch,
        rotate_frame_node_launch,
        photoresistor_node_launch,
        filter_node_launch,
        controller_node_launch,
        data_collection_node_launch,
    ]

    # If we're collecting vicon information for this experiment
    if collect_vicon_data:
        launch_des_list.append(vicon_comm_node_launch)

    # Create and return launch description object
    return LaunchDescription(
        launch_des_list
    )
