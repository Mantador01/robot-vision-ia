import json
import asyncio
from connector import RobotWebSocketServer 
from motor import motorsHunter, motorsThief, motors

def load_config(file_path ="../config.json"):
    with open(file_path, "r") as file:
        return json.load(file)

config = load_config()

robotID = config["robot_id"]
print(robotID)

M = motors()
if(robotID == "1"):
    print("I'm Hunter")
    M = motorsHunter(100, 75, 300)
if(robotID == "2"):
    print("I'm Thief")
    M = motorsThief(100, 100, 35, 0)

print("Instantiated motor class:", type(M))
API = RobotWebSocketServer(M)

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
M.process_order("Stop")
workWebsocket()
