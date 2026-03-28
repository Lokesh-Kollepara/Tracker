"""
Bus Tracker Backend

This service:
1. Polls the Verizon Fleetmatics API (or mock) for bus locations
2. Broadcasts location updates to connected clients via SSE
3. Serves route information to the frontend
"""

import os
import asyncio
import json
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

# ============================================================================
# Configuration
# ============================================================================

VERIZON_API_URL = os.getenv("VERIZON_API_URL", "http://localhost:8001")
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "30"))

# For future real Verizon integration
VERIZON_APP_ID = os.getenv("VERIZON_APP_ID", "")
VERIZON_TOKEN = os.getenv("VERIZON_TOKEN", "")


# ============================================================================
# Pydantic Models (App's internal format)
# ============================================================================

class BusLocation(BaseModel):
    bus_id: str
    bus_name: str
    latitude: float
    longitude: float
    speed: float  # km/h (converted from Verizon's mph)
    heading: float  # degrees
    last_updated: str
    route_name: Optional[str] = None
    driver_name: Optional[str] = None
    status: str  # "moving", "stopped", "idle"


class BusListResponse(BaseModel):
    buses: list[BusLocation]
    total: int


# ============================================================================
# Route Data (static, for display purposes)
# ============================================================================

BUS_ROUTES = {
    "BUS001": {
        "color": "#22c55e",  # green
        "route_name": "Floral Street Elementary Route",
        "driver_name": "John Smith",
        "path": [
            [42.2985, -71.7150],
            [42.2995, -71.7180],
            [42.3010, -71.7200],
            [42.3030, -71.7180],
            [42.3050, -71.7150],
            [42.3040, -71.7100],
            [42.3020, -71.7080],
            [42.2990, -71.7100],
            [42.2985, -71.7150],
        ],
        "stops": [
            {"name": "Floral Street School", "lat": 42.2985, "lng": -71.7150, "type": "school"},
            {"name": "Oak Hill Dr", "lat": 42.2995, "lng": -71.7180, "type": "stop"},
            {"name": "Maple Ave & Main St", "lat": 42.3010, "lng": -71.7200, "type": "stop"},
            {"name": "Century Dr", "lat": 42.3030, "lng": -71.7180, "type": "stop"},
            {"name": "Prospect St", "lat": 42.3050, "lng": -71.7150, "type": "stop"},
            {"name": "Lake St", "lat": 42.3040, "lng": -71.7100, "type": "stop"},
            {"name": "Grafton St", "lat": 42.3020, "lng": -71.7080, "type": "stop"},
        ],
    },
    "BUS002": {
        "color": "#3b82f6",  # blue
        "route_name": "Oak Middle School Route",
        "driver_name": "Jane Doe",
        "path": [
            [42.2920, -71.7200],
            [42.2900, -71.7230],
            [42.2880, -71.7280],
            [42.2860, -71.7250],
            [42.2850, -71.7200],
            [42.2870, -71.7150],
            [42.2900, -71.7170],
            [42.2920, -71.7200],
        ],
        "stops": [
            {"name": "Oak Middle School", "lat": 42.2920, "lng": -71.7200, "type": "school"},
            {"name": "Hartford Tpke", "lat": 42.2900, "lng": -71.7230, "type": "stop"},
            {"name": "Edgemere Blvd", "lat": 42.2880, "lng": -71.7280, "type": "stop"},
            {"name": "Lakewood Dr", "lat": 42.2860, "lng": -71.7250, "type": "stop"},
            {"name": "Cherry St", "lat": 42.2850, "lng": -71.7200, "type": "stop"},
            {"name": "North Quinsigamond Ave", "lat": 42.2870, "lng": -71.7150, "type": "stop"},
        ],
    },
    "BUS003": {
        "color": "#a855f7",  # purple
        "route_name": "Shrewsbury High School Route",
        "driver_name": "Mike Johnson",
        "path": [
            [42.3010, -71.7080],
            [42.3030, -71.7050],
            [42.3060, -71.7030],
            [42.3080, -71.7060],
            [42.3070, -71.7100],
            [42.3050, -71.7130],
            [42.3030, -71.7110],
            [42.3010, -71.7080],
        ],
        "stops": [
            {"name": "Shrewsbury High School", "lat": 42.3010, "lng": -71.7080, "type": "school"},
            {"name": "Holden St", "lat": 42.3030, "lng": -71.7050, "type": "stop"},
            {"name": "Gulf St", "lat": 42.3060, "lng": -71.7030, "type": "stop"},
            {"name": "Boylston St", "lat": 42.3080, "lng": -71.7060, "type": "stop"},
            {"name": "Stoney Hill Rd", "lat": 42.3070, "lng": -71.7100, "type": "stop"},
            {"name": "Green St", "lat": 42.3050, "lng": -71.7130, "type": "stop"},
        ],
    },
    "BUS004": {
        "color": "#f97316",  # orange
        "route_name": "Coolidge Elementary Route",
        "driver_name": "Sarah Wilson",
        "path": [
            [42.2880, -71.7250],
            [42.2860, -71.7280],
            [42.2840, -71.7320],
            [42.2820, -71.7300],
            [42.2830, -71.7260],
            [42.2850, -71.7230],
            [42.2870, -71.7240],
            [42.2880, -71.7250],
        ],
        "stops": [
            {"name": "Coolidge School", "lat": 42.2880, "lng": -71.7250, "type": "school"},
            {"name": "South St", "lat": 42.2860, "lng": -71.7280, "type": "stop"},
            {"name": "Old Mill Rd", "lat": 42.2840, "lng": -71.7320, "type": "stop"},
            {"name": "Walnut St", "lat": 42.2820, "lng": -71.7300, "type": "stop"},
            {"name": "Cedar Rd", "lat": 42.2830, "lng": -71.7260, "type": "stop"},
            {"name": "Pine Grove Ave", "lat": 42.2850, "lng": -71.7230, "type": "stop"},
        ],
    },
    "BUS005": {
        "color": "#ef4444",  # red
        "route_name": "Spring Street School Route",
        "driver_name": "Tom Brown",
        "path": [
            [42.2950, -71.7000],
            [42.2970, -71.6970],
            [42.2990, -71.6940],
            [42.3010, -71.6970],
            [42.3000, -71.7020],
            [42.2980, -71.7050],
            [42.2960, -71.7030],
            [42.2950, -71.7000],
        ],
        "stops": [
            {"name": "Spring Street School", "lat": 42.2950, "lng": -71.7000, "type": "school"},
            {"name": "Spring St & Route 9", "lat": 42.2970, "lng": -71.6970, "type": "stop"},
            {"name": "Boston Tpke", "lat": 42.2990, "lng": -71.6940, "type": "stop"},
            {"name": "Framingham Rd", "lat": 42.3010, "lng": -71.6970, "type": "stop"},
            {"name": "Memorial Dr", "lat": 42.3000, "lng": -71.7020, "type": "stop"},
            {"name": "Church Rd", "lat": 42.2980, "lng": -71.7050, "type": "stop"},
        ],
    },
}


# ============================================================================
# SSE Client Management
# ============================================================================

class SSEManager:
    """Manages SSE connections and broadcasts updates to all clients."""

    def __init__(self):
        self.clients: list[asyncio.Queue] = []
        self.latest_data: dict = {"buses": [], "total": 0, "timestamp": None}

    async def add_client(self) -> asyncio.Queue:
        queue = asyncio.Queue()
        self.clients.append(queue)
        # Send current data immediately
        if self.latest_data["timestamp"]:
            await queue.put(self.latest_data)
        return queue

    def remove_client(self, queue: asyncio.Queue):
        if queue in self.clients:
            self.clients.remove(queue)

    async def broadcast(self, data: dict):
        self.latest_data = data
        for queue in self.clients:
            await queue.put(data)

    @property
    def client_count(self) -> int:
        return len(self.clients)


sse_manager = SSEManager()


# ============================================================================
# Verizon API Client
# ============================================================================

async def fetch_bus_locations_from_verizon() -> list[BusLocation]:
    """
    Fetch bus locations from Verizon Fleetmatics API (or mock).
    Transforms Verizon's response format to our app's format.
    """
    buses = []

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            # Fetch all vehicle locations
            response = await client.get(f"{VERIZON_API_URL}/rad/v1/vehicles/locations")
            response.raise_for_status()
            data = response.json()

            for loc in data.get("Locations", []):
                vehicle_number = loc["VehicleNumber"]
                route_info = BUS_ROUTES.get(vehicle_number, {})

                # Convert mph to km/h
                speed_kmh = loc["Speed"] * 1.60934

                # Determine status based on speed
                if speed_kmh < 2:
                    status = "stopped"
                elif speed_kmh < 10:
                    status = "idle"
                else:
                    status = "moving"

                bus = BusLocation(
                    bus_id=vehicle_number,
                    bus_name=loc["VehicleName"],
                    latitude=loc["Location"]["Latitude"],
                    longitude=loc["Location"]["Longitude"],
                    speed=round(speed_kmh, 1),
                    heading=loc["Heading"],
                    last_updated=loc["LastUpdated"],
                    route_name=route_info.get("route_name"),
                    driver_name=route_info.get("driver_name"),
                    status=status,
                )
                buses.append(bus)

        except httpx.HTTPError as e:
            print(f"Error fetching from Verizon API: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")

    return buses


# ============================================================================
# Background Polling Task
# ============================================================================

async def poll_verizon_and_broadcast():
    """Background task that polls Verizon API and broadcasts to SSE clients."""
    while True:
        try:
            buses = await fetch_bus_locations_from_verizon()
            data = {
                "buses": [bus.model_dump() for bus in buses],
                "total": len(buses),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            await sse_manager.broadcast(data)
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Polled {len(buses)} buses, {sse_manager.client_count} clients connected")
        except Exception as e:
            print(f"Error in polling task: {e}")

        await asyncio.sleep(POLL_INTERVAL_SECONDS)


# ============================================================================
# App Lifecycle
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start background polling task
    task = asyncio.create_task(poll_verizon_and_broadcast())
    print(f"Started polling Verizon API at {VERIZON_API_URL} every {POLL_INTERVAL_SECONDS}s")
    yield
    # Cleanup
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Bus Tracker API",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/")
async def root():
    return {
        "message": "Bus Tracker API",
        "version": "2.0.0",
        "verizon_api": VERIZON_API_URL,
        "poll_interval": POLL_INTERVAL_SECONDS,
    }


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "connected_clients": sse_manager.client_count,
    }


@app.get("/api/buses", response_model=BusListResponse)
async def get_all_buses():
    """
    Get all bus locations (REST endpoint for initial load).
    For real-time updates, use /api/stream/buses SSE endpoint.
    """
    buses = await fetch_bus_locations_from_verizon()
    return BusListResponse(buses=buses, total=len(buses))


@app.get("/api/buses/{bus_id}", response_model=BusLocation)
async def get_bus_location(bus_id: str):
    """Get a specific bus location by ID."""
    buses = await fetch_bus_locations_from_verizon()
    for bus in buses:
        if bus.bus_id == bus_id:
            return bus
    raise HTTPException(status_code=404, detail=f"Bus {bus_id} not found")


@app.get("/api/stream/buses")
async def stream_buses():
    """
    SSE endpoint for real-time bus location updates.

    Connect to this endpoint to receive bus location updates every 30 seconds.
    Data format: { "buses": [...], "total": N, "timestamp": "..." }
    """

    async def event_generator():
        queue = await sse_manager.add_client()
        try:
            while True:
                data = await queue.get()
                yield f"data: {json.dumps(data)}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            sse_manager.remove_client(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@app.get("/api/routes")
async def get_all_routes():
    """Get all bus routes with their paths, colors, and stops."""
    return {
        "routes": {
            bus_id: {
                "bus_name": f"Bus #{bus_id[-3:]} - {route_data['route_name'].split()[0]}",
                "route_name": route_data["route_name"],
                "color": route_data["color"],
                "path": route_data["path"],
                "stops": route_data.get("stops", []),
            }
            for bus_id, route_data in BUS_ROUTES.items()
        }
    }


@app.get("/api/routes/{bus_id}")
async def get_bus_route(bus_id: str):
    """Get a specific bus route."""
    if bus_id not in BUS_ROUTES:
        raise HTTPException(status_code=404, detail=f"Route for bus {bus_id} not found")

    route_data = BUS_ROUTES[bus_id]
    return {
        "bus_id": bus_id,
        "bus_name": f"Bus #{bus_id[-3:]} - {route_data['route_name'].split()[0]}",
        "route_name": route_data["route_name"],
        "color": route_data["color"],
        "path": route_data["path"],
        "stops": route_data.get("stops", []),
    }
