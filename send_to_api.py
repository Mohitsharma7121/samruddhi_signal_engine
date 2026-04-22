import requests

def send_signals(data):
    url = "http://localhost:8000/signals"

    try:
        response = requests.post(url, json=data)
        print("API Response:", response.json())
    except Exception as e:
        print("API Error:", str(e))