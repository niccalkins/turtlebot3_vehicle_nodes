import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'turtlebot3_vehicle_nodes'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), 
            glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='pi',
    maintainer_email='pi@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            # Note this follows the following format:
            # {node_name} = {folder_name}.{subfolder_name}.{script_name}:{function_name}
            "encoder_node = turtlebot3_vehicle_nodes.encoder_node.encoder_node_script:main",
            "rotate_frame_node = turtlebot3_vehicle_nodes.rotate_frame_node.rotate_frame_node_script:main",
            "microphone_node = turtlebot3_vehicle_nodes.microphone_node.microphone_node_script:main",
            "photoresistor_node = turtlebot3_vehicle_nodes.photoresistor_node.photoresistor_node_script:main",
            "vicon_communication_node = turtlebot3_vehicle_nodes.vicon_communication_node.vicon_communication_node_script:main",
            "data_collection_node = turtlebot3_vehicle_nodes.data_collection_node.data_collection_node_script:main",
        ],
    },
)
