
import subprocess
import platform
import re

def check_device(ip_address):

    try:
        if platform.system().lower() == "windows":
            command = ["ping", "-n", "1", "-w", "1500", ip_address]
        else:
            command = ["ping", "-c", "1", "-W", "2", ip_address]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=4
        )

        if result.returncode == 0:
            match = re.search(
                r"time[=<]\s*([\d.]+)\s*ms",
                result.stdout,
                re.IGNORECASE
            )

            latency = match.group(1) if match else "Less than 1"

            return {
                "ip": ip_address,
                "status": "Online",
                "latency": latency + " ms"
            }

        return {
            "ip": ip_address,
            "status": "Offline",
            "latency": "N/A"
        }

    except subprocess.TimeoutExpired:
        return {
            "ip": ip_address,
            "status": "Offline",
            "latency": "N/A"
        }

    except Exception as error:
        return {
            "ip": ip_address,
            "status": "Error",
            "latency": str(error)
        }
