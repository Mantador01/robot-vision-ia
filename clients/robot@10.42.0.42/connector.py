import requests
import json
import asyncio
import websockets
from motor import motorsHunter, motorsThief, motors


"""
This file is to deal with the connection to the API 
to easily send, receive and read from the API
"""

class RobotWebSocketServer:
    def __init__(self, motor_handler, host='0.0.0.0', port=8080):
        self.host = host
        self.port = port
        self.motor_handler = motor_handler
        self.motor_handler.process_order("Stop")


    async def handle_client(self, websocket, path):
        print("Client connected")

        # Start both coroutines
        receive_task = asyncio.ensure_future(self.receive_commands(websocket))
        send_task = asyncio.ensure_future(self.send_sensor_data(websocket))

        done, pending = await asyncio.wait(
            [receive_task, send_task],
            return_when=asyncio.FIRST_EXCEPTION
        )

        for task in pending:
            task.cancel()

        print("Client disconnected")

    async def receive_commands(self, websocket):
        while True:
            message = await websocket.recv()
            print("<- Message received:", message)

            try:
                if message:
                    self.motor_handler.process_order(message)
            except Exception as e:
                print("Invalid message or error:", e)

    async def send_sensor_data(self, websocket):
        last_sent = None
        while True:
            try :
                state_str = self.motor_handler.fetch_sensor_information()
            
                if state_str != last_sent:
                    await websocket.send(state_str)
                    print("-> Sent sensor update:", state_str)
                    last_sent = state_str
            except Exception as e:
                print("Erreur capteur :", e)
                return False

            await asyncio.sleep(0.1)


    async def start(self):
        print("Starting WebSocket server at ws:", self.host, ":", self.port)
        async with websockets.serve(self.handle_client, self.host, self.port):
            await asyncio.Future()  # Keep running forever