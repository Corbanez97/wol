import os
import json
from fastapi import APIRouter, HTTPException, Body
from config import config

router = APIRouter(prefix="/lock", tags=["lock"])

# Cache file to persist lock state across API restarts (useful for Tasker updates)
CACHE_FILE = os.path.join(os.path.dirname(__file__), "..", "lock_store.json")

def load_lock_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_lock_cache(cache):
    try:
        with open(CACHE_FILE, "w") as f:
            json.dump(cache, f, indent=4)
    except Exception:
        pass

# In-memory status cache initialized from file
lock_status_cache = load_lock_cache()

@router.get("/status/{device}")
def get_lock_status(device: str):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "lock":
        raise HTTPException(status_code=404, detail="Lock device not found")
    
    state = lock_status_cache.get(device, {"state": "unknown", "battery": None})
    return state

@router.post("/status/{device}")
def update_lock_status(device: str, status: str = Body(..., embed=True), battery: int = Body(None, embed=True)):
    devices = config.get("devices", {})
    if device not in devices or devices[device].get("type") != "lock":
        raise HTTPException(status_code=404, detail="Lock device not found")
        
    if status not in ["open", "closed", "locked", "unlocked", "unknown"]:
        raise HTTPException(status_code=400, detail="Invalid status value")
        
    state = {
        "state": status,
        "battery": battery
    }
    lock_status_cache[device] = state
    save_lock_cache(lock_status_cache)
    
    return {"status": "updated", "device": device, "state": state}
