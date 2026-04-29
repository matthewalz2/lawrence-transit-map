import requests
import time
from collections import deque, Counter
from backend.shared.state import vehicle_cache, status_dictionary

print("NEW ENGINE RUNNING")

# -----------------------------
# State storage
# -----------------------------
position_history = {}
last_state = None
state_history = deque(maxlen=10)

# -----------------------------
# MBTA endpoint
# -----------------------------
MBTA_URL = "https://api-v3.mbta.com/vehicles"

PARAMS = {
    "filter[route_type]": "0,1",
    "include": "trip"
}


def run_reliability_engine():
    global position_history, last_state, state_history

    backoff_time = 6

    while True:
        print("Reliability Engine Running...")

        # -----------------------------
        # FETCH DATA (WITH HEADSIGNS)
        # -----------------------------
        try:
            response = requests.get(MBTA_URL, params=PARAMS, timeout=10)
            response.raise_for_status()
            data = response.json()

            raw_vehicles = data.get("data", [])
            included = data.get("included", [])

            # -----------------------------
            # BUILD TRIP LOOKUP
            # -----------------------------
            trip_lookup = {}

            for item in included:
                if item.get("type") == "trip":
                    trip_lookup[item["id"]] = item.get("attributes", {}).get("headsign")

            # -----------------------------
            # TRANSFORM DATA
            # -----------------------------
            transformed = []

            for v in raw_vehicles:
                attr = v.get("attributes", {})

                lat = attr.get("latitude")
                lon = attr.get("longitude")

                if lat is None or lon is None:
                    continue

                trip_id = v.get("relationships", {}).get("trip", {}).get("data", {}).get("id")
                headsign = trip_lookup.get(trip_id)

                # fallback if missing
                if not headsign:
                    headsign = v.get("relationships", {}).get("route", {}).get("data", {}).get("id", "Unknown")

                transformed.append({
                    "vehicle_id": v.get("id"),
                    "lat": lat,
                    "lon": lon,
                    "route": v.get("relationships", {}).get("route", {}).get("data", {}).get("id", "Unknown"),
                    "direction": attr.get("direction_id"),
                    "headsign": headsign
                })

            # -----------------------------
            # UPDATE CACHE (CRITICAL)
            # -----------------------------
            vehicle_cache.clear()
            vehicle_cache.extend(transformed)

            # reset backoff
            backoff_time = 6

        except Exception as e:
            print(f"Error fetching data: {e}")
            print(f"Backing off for {backoff_time} seconds...")
            time.sleep(backoff_time)
            backoff_time = min(backoff_time * 2, 60)
            return vehicle_cache
            continue

        print(f"Cycle complete. Retrieved {len(transformed)} vehicles.")

        # -----------------------------
        # RELIABILITY CALCULATION
        # -----------------------------
        speeds = []
        moving_count = 0
        now = time.time()

        for v in transformed:
            vid = v["vehicle_id"]
            lat = v["lat"]
            lon = v["lon"]

            if vid not in position_history:
                position_history[vid] = deque(maxlen=5)

            position_history[vid].append({
                "lat": lat,
                "lon": lon,
                "time": now
            })

            history = position_history[vid]

            if len(history) >= 2:
                first = history[0]
                last = history[-1]

                dlat = last["lat"] - first["lat"]
                dlon = last["lon"] - first["lon"]
                dt = last["time"] - first["time"]

                if dt > 0:
                    speed = ((dlat**2 + dlon**2) ** 0.5) / dt
                    speeds.append(speed)

                    if speed > 0.00001:
                        moving_count += 1

        # -----------------------------
        # DEFAULT VALUES
        # -----------------------------
        med_speed = 0
        moving_ratio = 0
        smoothed_state = last_state if last_state else "UNKNOWN"

        # -----------------------------
        # STATE LOGIC
        # -----------------------------
        if len(speeds) >= 5:
            sorted_speeds = sorted(speeds)
            n = len(sorted_speeds)

            if n % 2 == 0:
                med_speed = (sorted_speeds[n//2 - 1] + sorted_speeds[n//2]) / 2
            else:
                med_speed = sorted_speeds[n//2]

            moving_ratio = moving_count / len(transformed) if transformed else 0

            if med_speed > 0.00018 and moving_ratio > 0.5:
                state = "STABLE"
            elif med_speed > 0.00005 or moving_ratio > 0.3:
                state = "UNSTABLE"
            else:
                state = "UNRELIABLE"

            state_history.append(state)
            smoothed_state = Counter(state_history).most_common(1)[0][0]
            last_state = smoothed_state

        # -----------------------------
        # UPDATE STATUS (WIDGET)
        # -----------------------------
        status_dictionary["state"] = smoothed_state
        status_dictionary["moving_ratio"] = moving_ratio
        status_dictionary["last_updated"] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())

        print("-----------------------------\n")

        # -----------------------------
        # WAIT
        # -----------------------------
        time.sleep(8)


if __name__ == "__main__":
    run_reliability_engine()