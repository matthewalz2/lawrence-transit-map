from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.mbta import get_vehicles, get_stops

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "MBTA API running"}

@app.get("/vehicles")
def vehicles():
    return get_vehicles()

@app.get("/stops")
def stops():
    return get_stops()