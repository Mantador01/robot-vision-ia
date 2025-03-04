import json
import asyncio
from connector import APIconnector 

def load_config(file_path : str ="config.json") -> str:
    with open(file_path, "r") as file:
        return json.load(file)


config = load_config()
order : str = ""
API = APIconnector(config["api_url"])


async def control_motors():
    """Simulate motor control."""

async def fetch_data():
    """Fetch commands from the API in a loop."""

async def main():
    """Run both tasks concurrently."""
    await asyncio.gather(fetch_data(), control_motors())



print(API.GET("/order/0"))

# Run the event loop
asyncio.run(main())
