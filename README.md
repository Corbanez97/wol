# Wake-on-LAN (WOL) API

A simple FastAPI service designed to run on a Termux-hosted Android device (the always-on node) to manage local network devices via Wake-on-LAN and SSH shutdown commands.

## Project layout

```text
wol/
├─ main.py
├─ requirements.txt
└─ README.md
```

## What it does

- **Wake-on-LAN**: Sends magic packets to wake up configured devices on the local network using the Termux `wol` package.
- **Remote Shutdown**: Issues shutdown commands via SSH to configured devices.
- **REST API**: Exposes these functionalities over simple HTTP endpoints.

## Configured Devices

Devices are configured directly in `main.py` under the `DEVICES` dictionary. Each device requires:
- `mac`: MAC address for WOL.
- `ip`: IP address.
- `host`: Hostname or SSH alias for shutdown.
- `user`: SSH user.

## API Endpoints

- `GET /` - Health check. Returns `{"status": "ok"}`
- `GET /devices` - List available device keys.
- `POST /wake/{device}` - Sends 3 WOL magic packets to the specified device.
- `POST /shutdown/{device}` - Sends a shutdown command (`shutdown /s /t 0`) via SSH to the specified device.

## Local workflow

Edit the project locally in:

```text
android-always-on/wol/
```

To run the API locally for development:

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## Device-side setup

The project expects the following packages to be installed on the Termux device:
- `wol` (for sending magic packets)
- `openssh` (for sending shutdown commands)

Ensure that SSH keys are correctly set up on the Termux node to allow passwordless SSH into the target machines (e.g., your desktop) for the shutdown command to work seamlessly.

## Deployment

This API is meant to be managed alongside the `android-termux-dashboard` via PM2. 
If integrated into the dashboard's `ecosystem.config.cjs`, you can view logs and manage the service using:

```sh
pm2 logs wol-api
pm2 restart wol-api
```
