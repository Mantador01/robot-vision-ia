import requests
import json

"""
This file is to deal with the connection to the API 
to easily send, receive and read from the API
"""

def load_config(file_path : str ="config.json") -> str:
    with open(file_path, "r") as file:
        return json.load(file)

config = load_config()
api_url = config["api_url"]

def apiGET(end_point : str):
    """
    POST the payload to the API choosen end point
    the payload is a json file containing data to send to the API
    -> json
    """
    try:
        response : str = requests.get(api_url + end_point)
        response.raise_for_status()

        return response.json()
    except requests.exceptions.RequestException as e:
        print("[ERROR] in " + end_point + " [GET]: ", e)

def apiPOST(end_point : str, payload):
    """
    POST the payload to the API choosen end point
    the payload is a json file containing data to send to the API
    -> void
    """
    try:
        response = requests.post(api_url + end_point, json=payload)
        response.raise_for_status() 

        print("Response Status Code:", response.status_code)
    except requests.exceptions.RequestException as e:
        print("[ERROR] in " + end_point + " [POST]: ", e)
