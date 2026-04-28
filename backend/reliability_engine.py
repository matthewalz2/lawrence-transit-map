import requests
import time
from collections import deque, Counter

print("NEW ENGINE RUNNING")

# -----------------------------
# State storage
# -----------------------------
position_history = {}
last_state = None
state_history = deque(maxlen=10)
previous_smoothed_state = None

status_dictionary = {
    'state': None,
    'moving_ratio': 0,
    'last_updated': None
}

# -----------------------------
# MBTA endpoint
# -----------------------------
MBTA_URL = "https://api-v3.mbta.com/vehicles?filter[route]=Red"
print(MBTA_URL)


def run_reliability_engine():
    global position_history, last_state, state_history, previous_smoothed_state, status_dictionary
    
    while True:
        print('Reliability Engine Running...')

        # -----------------------------
        # Fetch data (MBTA API directly)
        # -----------------------------
        try:
            response = requests.get(MBTA_URL, timeout=5)
            response.raise_for_status()
            data = response.json()
            vehicles = data.get("data", [])
        except Exception as e:
            print(f'Error fetching data: {e}')
            time.sleep(3)
            continue

        print(f'Cycle complete. Retrieved {len(vehicles)} vehicles.')

        speeds = []
        moving_count = 0
        now = time.time()

        # -----------------------------
        # Process vehicles
        # -----------------------------
        for v in vehicles:
            vid = v.get("id")

            attr = v.get("attributes", {})
            lat = attr.get("latitude")
            lon = attr.get("longitude")

            # Skip invalid data
            if vid is None or lat is None or lon is None:
                continue

            # Initialize history
            if vid not in position_history:
                position_history[vid] = deque(maxlen=5)

            # Add new position
            position_history[vid].append({
                'lat': lat,
                'lon': lon,
                'time': now
            })

            history = position_history[vid]

            # Compute speed over window
            if len(history) >= 2:
                first = history[0]
                last = history[-1]

                dlat = last['lat'] - first['lat']
                dlon = last['lon'] - first['lon']
                dt = last['time'] - first['time']

                if dt > 0:
                    speed = ((dlat**2 + dlon**2)**0.5) / dt
                    speeds.append(speed)

                    if speed > 0.00001:
                        moving_count += 1

        # -----------------------------
        # Default values (prevents crashes)
        # -----------------------------
        med_speed = 0
        moving_ratio = 0
        smoothed_state = last_state if last_state else "UNKNOWN"

        # -----------------------------
        # Compute signals if enough data
        # -----------------------------
        if len(speeds) >= 5:
            sorted_speeds = sorted(speeds)
            n = len(sorted_speeds)

            if n % 2 == 0:
                med_speed = (sorted_speeds[n//2 - 1] + sorted_speeds[n//2]) / 2
            else:
                med_speed = sorted_speeds[n//2]

            moving_ratio = moving_count / len(vehicles) if len(vehicles) > 0 else 0

            print(f'Median speed: {med_speed:.6f}')
            print(f'Moving ratio: {moving_ratio:.2f}')

            # -----------------------------
            # State classification
            # -----------------------------
            if med_speed > 0.00018 and moving_ratio > 0.5:
                state = "STABLE"
            elif med_speed > 0.00005 or moving_ratio > 0.3:
                state = "UNSTABLE"
            else:
                state = "UNRELIABLE"

            print(f'Raw State: {state}')

            state_history.append(state)

            # -----------------------------
            # Smoothed state
            # -----------------------------
            smoothed_state = Counter(state_history).most_common(1)[0][0]
            print(f'Smoothed State: {smoothed_state}')

            # -----------------------------
            # Alerts
            # -----------------------------
            if previous_smoothed_state is not None:
                if smoothed_state != previous_smoothed_state:
                    print(f'State Change Detected: {previous_smoothed_state} -> {smoothed_state}')

                    if previous_smoothed_state == "STABLE" and smoothed_state == "UNRELIABLE":
                        print("Big Alert")
                    elif previous_smoothed_state == "STABLE" and smoothed_state == "UNSTABLE":
                        print("Medium Alert")
                    elif previous_smoothed_state == "UNSTABLE" and smoothed_state == "UNRELIABLE":
                        print("Alert")
                    elif previous_smoothed_state == "UNRELIABLE" and smoothed_state == "STABLE":
                        print("Recovery Alert")
                    elif previous_smoothed_state == "UNRELIABLE" and smoothed_state == "UNSTABLE":
                        print("Improvement Alert")
                    elif previous_smoothed_state == "UNSTABLE" and smoothed_state == "STABLE":
                        print("Recovery Alert")

            previous_smoothed_state = smoothed_state
            last_state = smoothed_state

        else:
            print("Not enough data — using last known state.")
            if last_state:
                print(f'Last State: {last_state}')

        # -----------------------------
        # Debug
        # -----------------------------
        print(f"Speeds computed: {len(speeds)}")
        print(f"Speeds sample: {speeds[:5] if speeds else 'None'}")
        print('-----------------------------\n')

        # -----------------------------
        # Update shared status dictionary
        # -----------------------------
        status_dictionary['state'] = smoothed_state
        status_dictionary['moving_ratio'] = moving_ratio
        status_dictionary['last_updated'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())

        # -----------------------------
        # Wait
        # -----------------------------
        time.sleep(3)


if __name__ == "__main__":
    run_reliability_engine()