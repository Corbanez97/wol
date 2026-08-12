import subprocess
from fastapi import APIRouter, HTTPException
from config import config

router = APIRouter(prefix="/computers", tags=["computers"])

def send_wol(mac: str):
    subprocess.run(
        ["wol", mac, "-i", config.get("broadcast_ip", "192.168.0.255")],
        check=True
    )

def send_shutdown(host: str, user: str = None):
    target = f"{user}@{host}" if user else host
    try:
        subprocess.run(
            ["ssh", "-o", "ConnectTimeout=2", target, "shutdown /s /t 0"],
            check=True,
            capture_output=True,
            text=True
        )
    except subprocess.CalledProcessError as e:
        if e.returncode != 255:
            raise e

def send_hibernate(host: str, user: str = None):
    target = f"{user}@{host}" if user else host
    try:
        subprocess.run(
            ["ssh", "-o", "ConnectTimeout=2", target, "%windir%\\System32\\rundll32.exe powrprof.dll,SetSuspendState Hibernate"],
            check=True,
            capture_output=True,
            text=True
        )
    except subprocess.CalledProcessError as e:
        if e.returncode != 255:
            raise e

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
        send_shutdown(device_info["host"], device_info.get("user"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"status": "shutdown_sent", "device": device}

@router.post("/hibernate/{device}")
def hibernate_computer(device: str):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "computer":
        raise HTTPException(status_code=404, detail="Computer not found")

    device_info = devices[device]

    try:
        send_hibernate(device_info["host"], device_info.get("user"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"status": "hibernate_sent", "device": device}

@router.get("/status/{device}")
def get_computer_status(device: str):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "computer":
        raise HTTPException(status_code=404, detail="Computer not found")

    device_info = devices[device]
    ip = device_info.get("ip")
    if not ip:
        raise HTTPException(status_code=400, detail="Computer IP not configured")

    import socket
    online = False
    try:
        # Check port 22 (SSH) with 0.5s timeout
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            if s.connect_ex((ip, 22)) == 0:
                online = True
    except Exception:
        pass

    return {"status": "online" if online else "offline", "online": online}

