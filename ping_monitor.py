
from ping3 import ping
import requests
import time

devices = {
    "Wi-Fi Router": "192.168.8.1",
    "Packet Tracer Router": "192.168.10.1",
    "Packet Tracer Switch": "192.168.10.2"
}

API_URL = "http://127.0.0.1:5000/api/update_devices"

print("===== NETWATCH LIVE MONITOR STARTED =====")

while True:

    results = []

    print("\n===== NETWATCH LIVE MONITOR =====")

    for name, ip in devices.items():

        response = ping(ip, timeout=2)

        if response is not None:
            status = "ONLINE"
            latency = round(response * 1000, 2)

            print(f"{name} ({ip}) - ONLINE - {latency} ms")

        else:
            status = "OFFLINE"
            latency = None

            print(f"{name} ({ip}) - OFFLINE")

        results.append({
            "name": name,
            "ip": ip,
            "status": status,
            "latency": latency
        })

    try:
        api_response = requests.post(
            API_URL,
            json=results,
            timeout=5
        )

        print("Dashboard Update:", api_response.status_code)

    except requests.exceptions.RequestException as error:
        print("Dashboard Connection Error:", error)

    time.sleep(5)
