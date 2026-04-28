print('main.py loaded')
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.mbta import get_vehicles, get_stops
from backend.reliability_engine import run_reliability_engine, status_dictionary
import threading

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# START RELIABILITY ENGINE
# -----------------------------
@app.on_event("startup")
def start_engine():
    print("Starting Reliability Engine Thread...")
    thread = threading.Thread(target=run_reliability_engine)
    thread.daemon = True  # ensures it stops when server stops
    thread.start()


@app.get("/")
def root():
    return {"message": "MBTA API running"}

@app.get("/vehicles")
def vehicles():
    return get_vehicles()

@app.get("/stops")
def stops():
    return get_stops()

@app.get("/status")
def status():
    return status_dictionary