const map = L.map('map').setView([42.3601, -71.0589], 12);

// Base map
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 18
}).addTo(map);


let vehicleMarkers = {};
let previousPositions = {};

async function loadVehicles() {
  const res = await fetch("http://127.0.0.1:8000/vehicles");
  const data = await res.json();

  let currentIds = new Set();

  data.forEach(v => {
    let id = v.vehicle_id;
    let prev = previousPositions[id];
    currentIds.add(id);

    let directionLabel = v.direction === 0 ? "Direction 0" : "Direction 1";

    let color;
    if (v.route.includes("Red")) {
      color = "red";
    } else if (v.route.includes("Green")) {
      color = "green";
    } else if (v.route.includes("Blue")) {
      color = "blue";
    } else if (v.route.includes("Orange")) {
      color = "orange";
    } else {
      color = "gray";
    }

// Movement calculation
let movement = 0;
let speed = 0;
let opacity = 0.8;

if (prev) {
  let dLat = v.lat - prev.lat;
  let dLon = v.lon - prev.lon;

  let dt = (Date.now() - prev.time) / 1000; // time in seconds
  let distance = Math.sqrt(dLat * dLat + dLon * dLon); // simple distance formula (Euclidean)
  speed = distance / dt; // speed = distance / time

  movement = Math.abs(dLat) + Math.abs(dLon);
  console.log("Speed:", speed);
}

// Now this uses the correct movement
if (prev) {
  if (speed < 0.0002) {
    opacity = 0.2; //stopped/stationary
  } else if (speed < 0.0006) {
    opacity = 0.5; //slow
  } else {
    opacity = 0.8; //normal 
  }
}

    // Smooth movement logic
    if (vehicleMarkers[id]) {
  vehicleMarkers[id].setLatLng([v.lat, v.lon]);

  vehicleMarkers[id].setStyle({
    color: color,
    fillColor: color,
    fillOpacity: opacity
  });

  vehicleMarkers[id].setPopupContent(`${v.route} - ${v.headsign}`);
}
    else {
      let marker = L.circleMarker([v.lat, v.lon], {
        radius: 6,
        color: color,
        fillColor: color,
        fillOpacity: opacity,
      });

      marker.addTo(map)
        .bindPopup(`${v.route} - ${v.headsign}`);

      vehicleMarkers[id] = marker;
    }

    // Store current position for next iteration
    previousPositions[id] = {
      lat: v.lat,
      lon: v.lon,
      time: Date.now()
    };
  });

  // Remove trains that disappeared
  Object.keys(vehicleMarkers).forEach(id => {
    if (!currentIds.has(id)) {
      map.removeLayer(vehicleMarkers[id]);
      delete vehicleMarkers[id];
      delete previousPositions[id]; // clean memory
    }
  });
}

// Initial load
loadVehicles();


async function loadStops(){
    const res = await fetch("http://127.0.0.1:8000/stops");
    const data = await res.json();

    data.forEach(s => {
        L.circleMarker([s.lat, s.lon], {
            radius: 3,
            color: 'grey'
        }).addTo(map)
        .bindPopup(s.name);
    });
}

// Load Stops
loadStops();

//Refresh vehicles every 5 seconds
async function pollVehicles() {
  await loadVehicles();         // wait until request + rendering finishes
  setTimeout(pollVehicles, 5000); // then wait 5 seconds
}

pollVehicles();