import json
import os

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return {"broadcast_ip": "192.168.0.255", "devices": {}}
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

config = load_config()
