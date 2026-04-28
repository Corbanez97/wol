from fastapi import FastAPI, HTTPException
import subprocess

app = FastAPI()

# === CONFIG ===
DEVICES = {
    "desktop": {
        "mac": "04:42:1A:25:DA:91",
        "ip": "100.84.102.21",
        "host": "corbanezdesktop",
        "user": "lucas"
    }
}

BROADCAST_IP = "192.168.0.255"


def send_wol(mac: str):
    subprocess.run(
        ["wol", mac, "-i", BROADCAST_IP],
        check=True
    )


def send_shutdown(host: str):
    subprocess.run(
        ["ssh", f"{host}", "shutdown /s /t 0"],
        check=True
    )


@app.get("/")
def root():
    return {"status": "ok"}


@app.get("/devices")
def list_devices():
    return {"devices": list(DEVICES.keys())}


@app.post("/wake/{device}")
def wake_device(device: str):
    if device not in DEVICES:
        raise HTTPException(status_code=404, detail="Device not found")

    mac = DEVICES[device]["mac"]

    try:
        for _ in range(3):
            send_wol(mac)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"status": "sent", "device": device}


@app.post("/shutdown/{device}")
def shutdown_device(device: str):
    if device not in DEVICES:
        raise HTTPException(status_code=404, detail="Device not found")

    device_info = DEVICES[device]

    try:
        send_shutdown(device_info["host"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"status": "shutdown_sent", "device": device}
