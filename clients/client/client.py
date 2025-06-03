import json
import asyncio
from connector import APIconnector 
from connector import RobotWebSocketServer 
from motor import motorsME

def load_config(file_path ="../config.json"):
    with open(file_path, "r") as file:
        return json.load(file)


config = load_config()
M = motorsME()
API = RobotWebSocketServer(M)
robotID = config["robot_id"]

order = ""

def workWebsocket():
    global order
    loop = asyncio.get_event_loop()
    loop.run_until_complete(API.start())

    # while True:
    #     order = API.currentResponse
    #     print("order to process: ", order)
    #     M.process_order(order)

print("Starting")
M.process_order("OPEN")
# M.process_order("Stop")
workWebsocket()
