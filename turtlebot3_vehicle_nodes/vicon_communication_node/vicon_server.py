import socket
import struct
import vicon_dssdk
from vicon_dssdk import ViconDataStream
import time
import numpy as np

def vicon_tracker_udp_server(HOST="192.168.1.4", PORT=12346):

    # Create a socket object for UDP Communication with the data of the Vicon Tracker API
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # Bind the socket to the specified host and port
    server_socket.bind((HOST, PORT))
    print(f"UDP server is listening on {HOST}:{PORT}")

    # Wait for a client to connect by receiving an initial message
    print("Waiting for a client to connect...")
    data, client_address = server_socket.recvfrom(1024)  # Buffer size of 1024 bytes
    print(f"Connection established with client at {client_address}")


    # Setup the Vicon Client comm
    client = ViconDataStream.Client()
    client.Connect('localhost:801') # connects to the active Vicon Tracker
    print(client.IsConnected())

    if client.IsConnected():
        print("Vicon Tracker connected successfully!")
        client.EnableMarkerData()
        client.GetFrame()
        client.EnableSegmentData()
        client.GetFrame()

        while True:
            try:
                # Get a frame of data from Vicon Tracker
                client.GetFrame()

                # Fetch segment global translation for the robot or marker
                subject_names = client.GetSubjectNames()
                if not subject_names:
                    print("No subjects found in Vicon Tracker.")
                    continue

                segment_name = subject_names[0]  # Assuming we are tracking the first subject
                segment_translation = client.GetSegmentGlobalTranslation(segment_name, segment_name)
                translation = segment_translation[0]  # This contains (x, y, z) coordinates

                rotation = client.GetSegmentGlobalRotationQuaternion(segment_name, segment_name)


                # Prepare message to send to the client
                message = [translation[0], translation[1], translation[2],
                            rotation[0][0], rotation[0][1], rotation[0][2],
                            rotation[0][3]]

                data = struct.pack('7f', *message)



                # Send data as a JSON string to the client
                server_socket.sendto(data, client_address)

                print(f"Sent to client {client_address}: {message}")

                # Sleep for a short period before fetching the next frame
                time.sleep(0.1)

            except Exception as e:
                print(f"Error: {e}")
                break

    else:
        print("Failed to connect to Vicon Tracker.")

    # Clean up socket
    server_socket.close()

if __name__ == "__main__":
    vicon_tracker_udp_server()