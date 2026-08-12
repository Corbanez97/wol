import json
import os
from fastapi import APIRouter, HTTPException, Body
from config import config
from pywebostv.connection import WebOSClient
from pywebostv.controls import ApplicationControl, SourceControl, SystemControl
from wakeonlan import send_magic_packet

router = APIRouter(prefix="/webos", tags=["webos"])

STORE_FILE = os.path.join(os.path.dirname(__file__), "..", "webos_store.json")

def load_store():
    if os.path.exists(STORE_FILE):
        with open(STORE_FILE, "r") as f:
            return json.load(f)
    return {}

def save_store(store):
    with open(STORE_FILE, "w") as f:
        json.dump(store, f)

def check_tv_port(ip: str, port: int = 3000, timeout: float = 0.5) -> bool:
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            return s.connect_ex((ip, port)) == 0
    except Exception:
        return False

def get_client(device: str):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "tv":
        raise HTTPException(status_code=404, detail="TV not found")
    
    tv_config = devices[device]
    ip = tv_config.get("ip")
    if not ip:
        raise HTTPException(status_code=400, detail="TV IP not configured")
        
    if not check_tv_port(ip):
        raise HTTPException(status_code=503, detail="TV is offline or unreachable")
        
    try:
        client = WebOSClient(ip)
        client.connect()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to connect: {str(e)}")
        
    store = load_store()
    for status in client.register(store):
        if status == WebOSClient.PROMPTED:
            print("Please accept the connection prompt on the TV!")
        elif status == WebOSClient.REGISTERED:
            save_store(store)
            
    return client

@router.post("/turn_on/{device}")
def turn_on(device: str):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "tv":
        raise HTTPException(status_code=404, detail="TV not found")
        
    mac = devices[device].get("mac")
    if not mac:
        raise HTTPException(status_code=400, detail="TV MAC not configured")
        
    try:
        send_magic_packet(mac)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    return {"status": "sent", "device": device}

@router.post("/turn_off/{device}")
def turn_off(device: str):
    client = get_client(device)
    system = SystemControl(client)
    system.power_off()
    return {"status": "shutdown_sent", "device": device}

@router.post("/app/{device}")
def start_app(device: str, app_id: str = Body(..., embed=True)):
    client = get_client(device)
    app_control = ApplicationControl(client)
    apps = app_control.list_apps()
    
    # Try to find app by title or app ID
    target_app = next((app for app in apps if app_id.lower() in app["id"].lower() or app_id.lower() in app["title"].lower()), None)
    
    if not target_app:
        raise HTTPException(status_code=404, detail="App not found")
        
    app_control.launch(target_app)
    return {"status": "app_started", "app": target_app["title"]}

@router.post("/source/{device}")
def change_input(device: str, input_label: str = Body(..., embed=True)):
    client = get_client(device)
    source_control = SourceControl(client)
    sources = source_control.list_sources()
    
    clean_label = input_label.lower().replace("_", "")
    target_source = None
    for s in sources:
        s_data = s.data if hasattr(s, "data") and isinstance(s.data, dict) else s
        try:
            s_label = (s_data.get("label") or "").lower()
        except Exception:
            try:
                s_label = (s_data["label"] or "").lower()
            except Exception:
                s_label = ""
                
        try:
            s_id = (s_data.get("id") or "").lower()
        except Exception:
            try:
                s_id = (s_data["id"] or "").lower()
            except Exception:
                s_id = ""
                
        try:
            s_app_id = (s_data.get("appId") or "").lower()
        except Exception:
            try:
                s_app_id = (s_data["appId"] or "").lower()
            except Exception:
                s_app_id = ""

        if (clean_label in s_label or 
            clean_label in s_id or 
            clean_label in s_app_id):
            target_source = s
            break
    
    if not target_source:
        raise HTTPException(status_code=404, detail="Source not found")
        
    source_control.set_source(target_source)
    
    # Get returned label safely
    res_label = ""
    if target_source:
        t_data = target_source.data if hasattr(target_source, "data") and isinstance(target_source.data, dict) else target_source
        try:
            res_label = t_data.get("label") or ""
        except Exception:
            try:
                res_label = t_data["label"] or ""
            except Exception:
                pass
    return {"status": "input_changed", "source": res_label}

@router.get("/apps/{device}")
def list_apps(device: str):
    client = get_client(device)
    app_control = ApplicationControl(client)
    apps = app_control.list_apps()
    return {"apps": [app.data for app in apps]}

@router.get("/sources/{device}")
def list_sources(device: str):
    client = get_client(device)
    source_control = SourceControl(client)
    sources = source_control.list_sources()
    return {"sources": [source.data for source in sources]}

@router.get("/status/{device}")
def get_tv_status(device: str):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "tv":
        raise HTTPException(status_code=404, detail="TV not found")

    tv_config = devices[device]
    ip = tv_config.get("ip")
    if not ip:
        raise HTTPException(status_code=400, detail="TV IP not configured")

    import socket
    online = False
    for port in [3000, 3001]:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                if s.connect_ex((ip, port)) == 0:
                    online = True
                    break
        except Exception:
            pass

    res = {"status": "online" if online else "offline", "online": online}
    if online:
        try:
            client = get_client(device)
            from pywebostv.controls import ApplicationControl, SourceControl
            
            app_control = ApplicationControl(client)
            current_app = app_control.get_current()
            res["current_app"] = current_app
            
            source_control = SourceControl(client)
            sources = source_control.list_sources()
            
            current_source = None
            for s in sources:
                s_data = s.data if hasattr(s, "data") and isinstance(s.data, dict) else s
                try:
                    s_label = s_data.get("label") or ""
                except Exception:
                    try:
                        s_label = s_data["label"] or ""
                    except Exception:
                        s_label = ""
                        
                try:
                    s_id = s_data.get("id") or ""
                except Exception:
                    try:
                        s_id = s_data["id"] or ""
                    except Exception:
                        s_id = ""
                        
                try:
                    s_app_id = s_data.get("appId") or ""
                except Exception:
                    try:
                        s_app_id = s_data["appId"] or ""
                    except Exception:
                        s_app_id = ""

                if current_app and (current_app == s_id or current_app == s_app_id):
                    current_source = {
                        "id": s_id,
                        "label": s_label,
                        "appId": s_app_id
                    }
                    break
            res["current_source"] = current_source
        except Exception as e:
            res["error"] = str(e)

    return res


