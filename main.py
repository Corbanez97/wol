from fastapi import FastAPI
from routers import computers, webos, lock
from config import config

app = FastAPI()

app.include_router(computers.router)
app.include_router(webos.router)
app.include_router(lock.router)

@app.get("/")
def root():
    return {"status": "ok"}

@app.get("/devices")
def list_devices():
    return {"devices": list(config.get("devices", {}).keys())}
