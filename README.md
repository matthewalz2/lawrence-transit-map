# MBTA Real-Time Analytics Project

## Overview

This project is a real-time transit analytics platform that visualizes MBTA train locations, computes movement and speed, and highlights early signs of delays using live API data.

## Features

* Live train tracking using MBTA API
* Smooth real-time updates with Leaflet.js
* Speed-based visualization (slow vs moving trains)
* Destination-based labeling using headsigns
* Stop-level mapping

## Tech Stack

* Python (FastAPI)
* JavaScript (Leaflet)
* MBTA V3 API

## How It Works

1. Backend fetches live vehicle and trip data
2. Frontend renders trains and updates positions
3. Speed is calculated using time-based position changes
4. Slow trains are visually highlighted

## Future Work

* Delay detection using persistent slow speeds
* Congestion clustering
* Ripple effect modeling across the network
