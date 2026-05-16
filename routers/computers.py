import subprocess
from fastapi import APIRouter, HTTPException
from config import config

router = APIRouter(prefix="/computers", tags=["computers"])

def send_wol(mac: str):
    subprocess.run(
        ["wol", mac, "-i", config.get("broadcast_ip", "192.168.0.255")],
        check=True
    )

def send_shutdown(host: str):
    subprocess.run(
        ["ssh", f"{host}", "shutdown /s /t 0"],
        check=True
    )

@router.post("/wake/{device}")
def wake_computer(device: str):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "computer":
        raise HTTPException(status_code=404, detail="Computer not found")

    mac = devices[device]["mac"]

    try:
        for _ in range(3):
            send_wol(mac)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"status": "sent", "device": device}

@router.post("/shutdown/{device}")
def shutdown_computer(device: str):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "computer":
        raise HTTPException(status_code=404, detail="Computer not found")

    device_info = devices[device]

    try:
        send_shutdown(device_info["host"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"status": "shutdown_sent", "device": device}
