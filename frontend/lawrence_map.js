const API_BASE = "http://127.0.0.1:8000";

const map = L.map("map").setView([42.7070, -71.1631], 13);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "&copy; OpenStreetMap contributors"
}).addTo(map);

const routeLayer = L.layerGroup().addTo(map);
const stopLayer = L.layerGroup().addTo(map);

let routePolylines = [];
let allStops = [];
let routeStops = {};

async function loadRouteShapes() {
  const response = await fetch(`${API_BASE}/route-shapes`);
  const routeShapes = await response.json();

  const routeFilter = document.getElementById("routeFilter");
  const addedRoutes = new Set();

  routeShapes.forEach(shape => {
    const route = shape.route;
    const latlngs = shape.points.map(point => [point.lat, point.lon]);

    const polyline = L.polyline(latlngs, {
      color: route.color,
      weight: 4,
      opacity: 0.75
    }).bindPopup(
      `<strong>Route ${route.short_name}</strong><br>${route.long_name}`
    );

    polyline.routeId = route.route_id;
    polyline.addTo(routeLayer);
    routePolylines.push(polyline);

    if (!addedRoutes.has(route.route_id)) {
      addedRoutes.add(route.route_id);

      const option = document.createElement("option");
      option.value = route.route_id;
      option.textContent = `Route ${route.short_name}: ${route.long_name}`;
      routeFilter.appendChild(option);
    }
  });

  return routeShapes.length;
}

async function loadStops() {
  const response = await fetch(`${API_BASE}/stops`);
  allStops = await response.json();

  const routeStopsResponse = await fetch(`${API_BASE}/route-stops`);
  routeStops = await routeStopsResponse.json();

  drawStops(allStops);

  return allStops.length;
}

function drawStops(stops) {
  stopLayer.clearLayers();

  stops.forEach(stop => {
    L.circleMarker([stop.lat, stop.lon], {
      radius: 4,
      color: "#111827",
      fillColor: "#ffffff",
      fillOpacity: 1,
      weight: 1.5
    })
      .bindPopup(`<strong>${stop.stop_name}</strong><br>Stop ID: ${stop.stop_id}`)
      .addTo(stopLayer);
  });
}

function setupRouteFilter() {
  document.getElementById("routeFilter").addEventListener("change", function () {
    const selectedRoute = this.value;
    const visibleRoutes = [];

    routePolylines.forEach(polyline => {
      if (selectedRoute === "all" || polyline.routeId === selectedRoute) {
        polyline.setStyle({
          opacity: 0.9,
          weight: 5
        });

        visibleRoutes.push(polyline);
      } else {
        polyline.setStyle({
          opacity: 0.08,
          weight: 2
        });
      }
    });

    if (selectedRoute === "all") {
      drawStops(allStops);
    } else {
      drawStops(routeStops[selectedRoute] || []);
    }

    if (visibleRoutes.length > 0) {
      const group = L.featureGroup(visibleRoutes);
      map.fitBounds(group.getBounds(), {
        padding: [40, 40]
      });
    }
  });
}

async function start() {
  try {
    const shapeCount = await loadRouteShapes();
    const stopCount = await loadStops();

    setupRouteFilter();

    document.getElementById("line-status").textContent =
      `Loaded ${shapeCount} route shapes and ${stopCount} stops`;
  } catch (error) {
    console.error(error);
    document.getElementById("line-status").textContent =
      "Error loading transit data";
  }
}

start();