import json
import asyncio
from connector import APIconnector 
from motor import motorsME

def load_config(file_path ="../config.json"):
    with open(file_path, "r") as file:
        return json.load(file)


config = load_config()
API = APIconnector(config["api_url"])
M = motorsME()
robotID = config["robot_id"]

order = ""


def work():
    global order
    while True:
        order = API.GET("/order/" + robotID)["orderTodo"]
        print(order)
        M.process_order(order)

print("Starting")
M.process_order("OPEN")
work()
# async def control_motors():
#     """Simulate motor control."""

# async def fetch_data():
#     """Fetch commands from the API in a loop."""

# async def main():
#     """Run both tasks concurrently."""
#     await asyncio.gather(fetch_data(), control_motors())



# print(API.GET("/order/0"))

# Run the event loop
# asyncio.run(main())
