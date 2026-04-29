const map = L.map('map').setView([42.3601, -71.0589], 12);

// Base map
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 18
}).addTo(map);

let vehicleMarkers = {};
let previousPositions = {};
let speedHistory = {};
let delayScores = {};
let stopsData = [];


// -----------------------------
// Status Widget
// -----------------------------
async function updateWidgetStatus() {
  try {
    const res = await fetch("http://127.0.0.1:8000/status");
    const data = await res.json();

    const statusEl = document.getElementById("line-status");
    const updatedEl = document.getElementById("last-updated");
    const widget = document.getElementById("status_widget");

    if (!statusEl || !widget) return;

    // MAIN STATE
    statusEl.innerText = data.state;

    // LAST UPDATED (you weren’t using this before)
    if (updatedEl && data.last_updated) {
      updatedEl.innerText = `Updated: ${data.last_updated}`;
    }

    // COLOR
    if (data.state === "STABLE") {
      widget.style.borderLeft = "6px solid green";
    } else if (data.state === "UNSTABLE") {
      widget.style.borderLeft = "6px solid orange";
    } else {
      widget.style.borderLeft = "6px solid red";
    }

  } catch (err) {
    console.log("Widget error:", err);
  }
}


// -----------------------------
// Helper: Near Stop
// -----------------------------
function isNearStop(lat, lon) {
  let threshold = 0.002;

  for (let s of stopsData) {
    let dLat = lat - s.lat;
    let dLon = lon - s.lon;
    let dist = Math.sqrt(dLat * dLat + dLon * dLon);

    if (dist < threshold) return true;
  }

  return false;
}

function snapToRail(lat, lon) {
  let closestPoint = null;
  let minDist = Infinity;

  for (let i = 0; i < railCoords.length - 1; i++) {
    let [lon1, lat1] = railCoords[i];
    let [lon2, lat2] = railCoords[i + 1];

    let dx = lon2 - lon1;
    let dy = lat2 - lat1;

    let t = ((lon - lon1) * dx + (lat - lat1) * dy) / (dx * dx + dy * dy);
    t = Math.max(0, Math.min(1, t));

    let projLon = lon1 + t * dx;
    let projLat = lat1 + t * dy;

    let dLat = lat - projLat;
    let dLon = lon - projLon;
    let dist = dLat * dLat + dLon * dLon;

    if (dist < minDist) {
      minDist = dist;
      closestPoint = [projLat, projLon];
    }
  }

  return closestPoint || [lat, lon];
}

// -----------------------------
// Load Stops FIRST
// -----------------------------
async function loadStops(){
  const res = await fetch("http://127.0.0.1:8000/stops");
  const data = await res.json();

  stopsData = data;

  data.forEach(s => {
    L.circleMarker([s.lat, s.lon], {
      radius: 3,
      color: 'grey'
    }).addTo(map)
    .bindPopup(s.name);
  });
}

// -----------------------------
// Animation (IMPROVED)
// -----------------------------
function animateMarker(marker, start, end, duration = 4500) {
  let startTime = performance.now();

  function animate(currentTime) {
    let elapsed = currentTime - startTime;
    let t = elapsed / duration;

    if (t > 1) t = 1;

    // 🔥 Smooth easing (fixes choppiness)
    let ease = t < 0.5
      ? 2 * t * t
      : 1 - Math.pow(-2 * t + 2, 2) / 2;

    let lat = start.lat + (end.lat - start.lat) * ease;
    let lon = start.lon + (end.lon - start.lon) * ease;

    marker.setLatLng([lat, lon]);

    if (t < 1) {
      requestAnimationFrame(animate);
    }
  }

  requestAnimationFrame(animate);
}

// -----------------------------
// Vehicles
// -----------------------------
async function loadVehicles() {
  if (stopsData.length === 0) return;

  const res = await fetch("http://127.0.0.1:8000/vehicles");
  const data = await res.json();

  let currentIds = new Set();

  data.forEach(v => {
    let id = v.vehicle_id;
    let prev = previousPositions[id];
    currentIds.add(id);

    let color =
      v.route.includes("Red") ? "red" :
      v.route.includes("Green") ? "green" :
      v.route.includes("Blue") ? "blue" :
      v.route.includes("Orange") ? "orange" :
      "gray";

    let speed = 0;

    if (prev) {
      let dLat = v.lat - prev.lat;
      let dLon = v.lon - prev.lon;

      let distance = Math.sqrt(dLat * dLat + dLon * dLon);
      let dt = (Date.now() - prev.time) / 1000;

      if (dt > 0 && dt < 15) {
        speed = distance / dt;
      }
    }

    if (!speedHistory[id]) speedHistory[id] = [];
    speedHistory[id].push(speed);

    if (speedHistory[id].length > 5) {
      speedHistory[id].shift();
    }

    let avgSpeed =
      speedHistory[id].reduce((a, b) => a + b, 0) /
      speedHistory[id].length;

    let slowThreshold =
      v.route.includes("Green") ? 0.0003 :
      v.route.includes("Red") ? 0.0005 :
      v.route.includes("Blue") ? 0.0006 :
      0.0005;

    let verySlowThreshold = slowThreshold * 0.15;

    let nearStop = isNearStop(v.lat, v.lon);

    let isVerySlow = avgSpeed < verySlowThreshold;
    let isSlow = avgSpeed < slowThreshold;

    if (!delayScores[id]) delayScores[id] = 0;

    if (!nearStop && isVerySlow) {
      delayScores[id] += 0.5;
    } else if (!nearStop && isSlow) {
      delayScores[id] += 0.25;
    } else {
      delayScores[id] -= 2;
    }

    delayScores[id] = Math.max(0, Math.min(10, delayScores[id]));

    let isDelayed = delayScores[id] >= 8;
    let isSlowing = delayScores[id] >= 3;

    let opacity = 0.8;
    let radius = 6 + delayScores[id] * 0.4;

    if (isDelayed) {
      color = "black";
      opacity = 1.0;
    } else if (isSlowing) {
      opacity = 0.5;
    }

    // -----------------------------
    // Marker (IMPROVED BLOCK)
    // -----------------------------
    if (vehicleMarkers[id]) {

      let currentLatLng = vehicleMarkers[id].getLatLng();

      let snappedStart = snapToRail(currentLatLng.lat, currentLatLng.lng);
      let snappedEnd = snapToRail(v.lat, v.lon);

      let dLat = snappedEnd[0] - snappedStart[0];
      let dLon = snappedEnd[1] - snappedStart[1];
      let dist = Math.sqrt(dLat * dLat + dLon * dLon);

      // 🔥 Ignore tiny jitter
      if (dist < 0.00005) {
        return;
      }

      if (dist > 0.01) {
        vehicleMarkers[id].setLatLng(snappedEnd);

      } else if (prev) {

        let dt = (Date.now() - prev.time);

        // 🔥 Stable timing (fixes choppiness)
        dt = Math.max(4000, Math.min(dt * 1.3, 8000));

        // prevent hard stops
if (dist < 0.0002 && prev) {
  return;
}
        
        animateMarker(
          vehicleMarkers[id],
          { lat: snappedStart[0], lon: snappedStart[1] },
          { lat: snappedEnd[0], lon: snappedEnd[1] },
          dt
        );

      } else {
        vehicleMarkers[id].setLatLng(snappedEnd);
      }

      vehicleMarkers[id].setStyle({
        color: color,
        fillColor: color,
        fillOpacity: opacity,
        radius: radius
      });

      vehicleMarkers[id].setPopupContent(
        `${v.route} - ${v.headsign}` +
        (isDelayed ? " ⚠️ Delayed" : "")
      );

    } else {
      let marker = L.circleMarker([v.lat, v.lon], {
        radius: radius,
        color: color,
        fillColor: color,
        fillOpacity: opacity
      });

      marker.addTo(map)
        .bindPopup(`${v.route} - ${v.headsign}`);

      vehicleMarkers[id] = marker;
    }

    previousPositions[id] = {
      lat: v.lat,
      lon: v.lon,
      time: Date.now()
    };
  });

  Object.keys(vehicleMarkers).forEach(id => {
    if (!currentIds.has(id)) {
      map.removeLayer(vehicleMarkers[id]);
      delete vehicleMarkers[id];
      delete previousPositions[id];
      delete speedHistory[id];
      delete delayScores[id];
    }
  });
}

// -----------------------------
// Rail line fetching
// -----------------------------
let railCoords = [];

async function loadRailLines() {
  const res = await fetch("rail_lines.geojson");
  const data = await res.json();

  let layer = L.geoJSON(data, {
    style: {
      color: "black",
      weight: 4
    }
  }).addTo(map);

  data.features.forEach(f => {
    if (f.geometry.type === "LineString") {
      railCoords.push(...f.geometry.coordinates);
    } else if (f.geometry.type === "MultiLineString") {
      f.geometry.coordinates.forEach(line => {
        railCoords.push(...line);
      });
    }
  });

  map.fitBounds(layer.getBounds());
}

function pollWidget() {
  updateWidgetStatus();
  setTimeout(pollWidget, 5000);
}


// -----------------------------
// Startup order
// -----------------------------
async function start() {
  await loadStops();
  await loadRailLines();
  loadVehicles();
  pollVehicles();
  pollWidget(); // 🔥 ADD THIS LINE
}

async function pollVehicles() {
  await loadVehicles();
  setTimeout(pollVehicles, 3000);
}

start();