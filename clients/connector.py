import requests
import json

"""
This file is to deal with the connection to the API 
to easily send, receive and read from the API
"""

class APIconnector:
    def __init__(self, api_url : str):
        self.api_url = api_url

    def GET(self, end_point : str):
        """
        POST the payload to the API choosen end point
        the payload is a json file containing data to send to the API
        -> json
        """
        try:
            response : str = requests.get(self.api_url + end_point)
            response.raise_for_status()

            return response.json()
        except requests.exceptions.RequestException as e:
            print("[ERROR] in " + end_point + " [GET]: ", e)

    def POST(self, end_point : str, payload):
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
