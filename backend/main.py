print("main.py loaded")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import csv
from pathlib import Path
from collections import defaultdict

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def read_csv_file(filename):
    path = DATA_DIR / filename
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


@app.get("/")
def root():
    return {"message": "Lawrence / MVRTA GTFS API running"}


@app.get("/stops")
def get_stops():
    stops = read_csv_file("stops.txt")

    return [
        {
            "stop_id": stop["stop_id"],
            "stop_name": stop["stop_name"],
            "lat": float(stop["stop_lat"]),
            "lon": float(stop["stop_lon"]),
        }
        for stop in stops
        if stop.get("stop_lat") and stop.get("stop_lon")
    ]


@app.get("/routes")
def get_routes():
    routes = read_csv_file("routes.txt")

    return [
        {
            "route_id": route["route_id"],
            "short_name": route["route_short_name"],
            "long_name": route["route_long_name"],
            "color": "#" + route.get("route_color", "2563eb"),
        }
        for route in routes
    ]


@app.get("/route-shapes")
def get_route_shapes():
    routes = read_csv_file("routes.txt")
    trips = read_csv_file("trips.txt")
    shapes = read_csv_file("shapes.txt")

    route_lookup = {
        r["route_id"]: {
            "route_id": r["route_id"],
            "short_name": r["route_short_name"],
            "long_name": r["route_long_name"],
            "color": "#" + r.get("route_color", "2563eb"),
        }
        for r in routes
    }

    shape_to_route = {}

    for trip in trips:
        route_id = trip.get("route_id")
        shape_id = trip.get("shape_id")

        if route_id and shape_id and shape_id not in shape_to_route:
            shape_to_route[shape_id] = route_lookup.get(route_id)

    grouped_shapes = defaultdict(list)

    for row in shapes:
        grouped_shapes[row["shape_id"]].append(
            {
                "lat": float(row["shape_pt_lat"]),
                "lon": float(row["shape_pt_lon"]),
                "sequence": int(row["shape_pt_sequence"]),
            }
        )

    result = []

    for shape_id, points in grouped_shapes.items():
        route = shape_to_route.get(shape_id)

        if not route:
            continue

        points = sorted(points, key=lambda p: p["sequence"])

        result.append(
            {
                "shape_id": shape_id,
                "route": route,
                "points": points,
            }
        )

    return result


@app.get("/route-stops")
def get_route_stops():
    trips = read_csv_file("trips.txt")
    stops = read_csv_file("stops.txt")
    stop_times = read_csv_file("stop_times.txt")

    stop_lookup = {
        s["stop_id"]: {
            "stop_id": s["stop_id"],
            "stop_name": s["stop_name"],
            "lat": float(s["stop_lat"]),
            "lon": float(s["stop_lon"]),
        }
        for s in stops
        if s.get("stop_lat") and s.get("stop_lon")
    }

    trip_to_route = {
        t["trip_id"]: t["route_id"]
        for t in trips
        if t.get("trip_id") and t.get("route_id")
    }

    route_stops = defaultdict(dict)

    for st in stop_times:
        trip_id = st.get("trip_id")
        stop_id = st.get("stop_id")

        route_id = trip_to_route.get(trip_id)

        if route_id and stop_id in stop_lookup:
            route_stops[route_id][stop_id] = stop_lookup[stop_id]

    return {
        route_id: list(stops_dict.values())
        for route_id, stops_dict in route_stops.items()
    }