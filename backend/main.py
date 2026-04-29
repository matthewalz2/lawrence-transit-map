print('main.py loaded')

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.mbta import get_stops
from backend.reliability_engine import run_reliability_engine
from backend.shared.state import vehicle_cache, status_dictionary
import threading

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# START RELIABILITY ENGINE
# -----------------------------
@app.on_event("startup")
def start_engine():
    print("Starting Reliability Engine Thread...")
    thread = threading.Thread(target=run_reliability_engine)
    thread.daemon = True
    thread.start()

# -----------------------------
# ROUTES
# -----------------------------
@app.get("/")
def root():
    return {"message": "MBTA API running"}

# ✅ USE CACHE (THIS FIXES 429)
@app.get("/vehicles")
def vehicles():
    return vehicle_cache

@app.get("/stops")
def stops():
    return get_stops()

@app.get("/status")
def status():
    return status_dictionary