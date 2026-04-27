import requests

#Create a fallback empty list that captures last valid API response in case of crashes
fallback = []

def get_vehicles():
    #set fallback as global to allow updates within the function
    global fallback

    url = "https://api-v3.mbta.com/vehicles"

    params = {
        "filter[route_type]": "0,1", 
        'include': 'trip'
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        # Ensure that the response is valid before processing
        if response.ok:
            data = response.json()

            if "data" not in data:
                return fallback
            
            trip_lookup = {}

            for item in data.get("included", []):
                if item["type"] == "trip":
                    trip_lookup[item["id"]] = item["attributes"].get("headsign")

            vehicles = []

            for v in data["data"]:
                attr = v["attributes"]
                
                if attr["latitude"] is not None and attr["longitude"] is not None:
                    trip_id = v["relationships"]["trip"]["data"]["id"]
                    headsign = trip_lookup.get(trip_id, "Unknown")
                    vehicles.append({
                        "lat": attr["latitude"],
                        "lon": attr["longitude"],
                        "route": v["relationships"]["route"]["data"]["id"],
                        "direction": attr["direction_id"],
                        'vehicle_id': v['id'],
                        "headsign": headsign # temporary fallback
                    })

            # Only update fallback if valid data exists
            if len(vehicles) > 0:
                fallback = vehicles

            return vehicles

        else:
            return fallback

    except Exception:
        # Handles timeout, connection errors, etc.
        return fallback
    
    

def get_stops():
    url = "https://api-v3.mbta.com/stops"

    params = {
        "filter[route_type]": "0,1"  # rail only
    }

    response = requests.get(url, params=params)
    data = response.json()

    stops = []
    seen = set()

    for s in data.get("data", []):
        attr = s.get("attributes", {})
        relationships = s.get("relationships", {})

        lat = attr.get("latitude")
        lon = attr.get("longitude")
        name = attr.get("name")

        # Skip bad data safely
        if lat is None or lon is None or name is None:
            continue

        # Use name as current uniqueness key
        key = name.strip().lower()

        if key not in seen:
            seen.add(key)

            stops.append({
                "id": s.get("id"),           
                "name": name,
                "lat": lat,
                "lon": lon
            })

    return stops