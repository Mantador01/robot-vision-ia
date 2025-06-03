import requests
import json
import asyncio
import websockets
from motor import motorsME


"""
This file is to deal with the connection to the API 
to easily send, receive and read from the API
"""

class APIconnector:
    def __init__(self, api_url):
        self.api_url = api_url

    def GET(self, end_point):
        """
        POST the payload to the API choosen end point
        the payload is a json file containing data to send to the API
        -> json
        """
        try:
            response = requests.get(self.api_url + end_point)
            response.raise_for_status()

            return response.json()
        except requests.exceptions.RequestException as e:
            print("[ERROR] in " + end_point + " [GET]: ", e)

    def POST(self, end_point, payload):
        """
        POST the payload to the API choosen end point
        the payload is a json file containing data to send to the API
        -> void
        """
        try:
            response = requests.post(self.api_url + end_point, json=payload)
            response.raise_for_status() 

            print("Response Status Code:", response.status_code)
        except requests.exceptions.RequestException as e:
            print("[ERROR] in " + end_point + " [POST]: ", e)


class APIconnectorWebsocket:
    def __init__(self, api_url, robot_id):
        self.api_url = api_url
        self.robot_id = robot_id
        self.currentResponse = "STOP"

    async def connect(self):
        async with websockets.connect(api_url) as websocket:
            # Send a message
            await websocket.send("Hello from ", robot_id)

            # Wait for a reply
            response = await websocket.recv()
            print("Received: ", response)
            
            self.currentResponse = response


class RobotWebSocketServer:
    def __init__(self, motor_handler, host='0.0.0.0', port=8080):
        self.host = host
        self.port = port
        self.motor_handler = motor_handler
        self.motor_handler.process_order("Stop")


    async def handle_client(self, websocket, path):
        print("Client connected")

        try:
            while True:
                try:
                    message = await websocket.recv()
                    print("Message received:", message)
                    self.motor_handler.process_order(message)
                except websockets.ConnectionClosed:
                    print("Connection closed.")
                    break

        except websockets.exceptions.ConnectionClosed:
            print("Client disconnected")

    async def start(self):
        print("Starting WebSocket server at ws:", self.host, ":", self.port)
        async with websockets.serve(self.handle_client, self.host, self.port):
            await asyncio.Future()  # Keep running forever


# # Entry point to run the server
if __name__ == "__main__":
    server = RobotWebSocketServer()
    asyncio.run(server.start())
