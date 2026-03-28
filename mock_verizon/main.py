"""
Mock Verizon Fleetmatics Server

This server mimics the Verizon Fleetmatics (REVEAL) API for development and testing.
When real Verizon credentials are available, the backend can switch to the real API
by changing the VERIZON_API_URL environment variable.

API Reference: https://fim.us.fleetmatics.com/
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import math
from datetime import datetime, timezone

app = FastAPI(
    title="Mock Verizon Fleetmatics API",
    description="Simulates Verizon Connect REVEAL Real-time Aggregated Data API",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Pydantic Models (matching Verizon Fleetmatics response format)
# ============================================================================

class LatLon(BaseModel):
    Latitude: float
    Longitude: float


class VehicleLocation(BaseModel):
    VehicleNumber: str
    VehicleName: str
    Location: LatLon
    Speed: float  # mph (Verizon uses mph)
    Heading: float  # degrees (0-360)
    LastUpdated: str  # ISO 8601 format
    IgnitionStatus: str  # "On", "Off"
    Address: Optional[str] = None
    Odometer: Optional[float] = None


class VehicleInfo(BaseModel):
    VehicleNumber: str
    VehicleName: str
    VIN: Optional[str] = None
    Make: Optional[str] = None
    Model: Optional[str] = None
    Year: Optional[int] = None
    LicensePlate: Optional[str] = None
    GroupName: Optional[str] = None


class VehicleListResponse(BaseModel):
    Vehicles: list[VehicleInfo]
    TotalCount: int


# ============================================================================
# Mock Data - School Buses in Shrewsbury, MA
# ============================================================================

# Route paths for each bus (list of [lat, lng] waypoints)
BUS_ROUTES = {
    "BUS001": {
        "path": [
            [42.2985, -71.7150],  # Floral Street School
            [42.2995, -71.7180],
            [42.3010, -71.7200],
            [42.3030, -71.7180],
            [42.3050, -71.7150],
            [42.3040, -71.7100],
            [42.3020, -71.7080],
            [42.2990, -71.7100],
            [42.2985, -71.7150],  # Back to school
        ],
    },
    "BUS002": {
        "path": [
            [42.2920, -71.7200],  # Oak Middle School
            [42.2900, -71.7230],
            [42.2880, -71.7280],
            [42.2860, -71.7250],
            [42.2850, -71.7200],
            [42.2870, -71.7150],
            [42.2900, -71.7170],
            [42.2920, -71.7200],  # Back to school
        ],
    },
    "BUS003": {
        "path": [
            [42.3010, -71.7080],  # Shrewsbury High
            [42.3030, -71.7050],
            [42.3060, -71.7030],
            [42.3080, -71.7060],
            [42.3070, -71.7100],
            [42.3050, -71.7130],
            [42.3030, -71.7110],
            [42.3010, -71.7080],  # Back to school
        ],
    },
    "BUS004": {
        "path": [
            [42.2880, -71.7250],  # Coolidge School
            [42.2860, -71.7280],
            [42.2840, -71.7320],
            [42.2820, -71.7300],
            [42.2830, -71.7260],
            [42.2850, -71.7230],
            [42.2870, -71.7240],
            [42.2880, -71.7250],  # Back to school
        ],
    },
    "BUS005": {
        "path": [
            [42.2950, -71.7000],  # Spring Street School
            [42.2970, -71.6970],
            [42.2990, -71.6940],
            [42.3010, -71.6970],
            [42.3000, -71.7020],
            [42.2980, -71.7050],
            [42.2960, -71.7030],
            [42.2950, -71.7000],  # Back to school
        ],
    },
}

MOCK_VEHICLES = {
    "BUS001": {
        "VehicleName": "Bus #1 - Floral Street School",
        "VIN": "1HVBBABN0YH123456",
        "Make": "Blue Bird",
        "Model": "Vision",
        "Year": 2022,
        "LicensePlate": "SCH-001",
        "GroupName": "Elementary Routes",
    },
    "BUS002": {
        "VehicleName": "Bus #2 - Oak Middle School",
        "VIN": "1HVBBABN0YH123457",
        "Make": "Blue Bird",
        "Model": "Vision",
        "Year": 2021,
        "LicensePlate": "SCH-002",
        "GroupName": "Middle School Routes",
    },
    "BUS003": {
        "VehicleName": "Bus #3 - Shrewsbury High",
        "VIN": "1HVBBABN0YH123458",
        "Make": "Thomas Built",
        "Model": "Saf-T-Liner C2",
        "Year": 2023,
        "LicensePlate": "SCH-003",
        "GroupName": "High School Routes",
    },
    "BUS004": {
        "VehicleName": "Bus #4 - Coolidge School",
        "VIN": "1HVBBABN0YH123459",
        "Make": "Blue Bird",
        "Model": "Vision",
        "Year": 2022,
        "LicensePlate": "SCH-004",
        "GroupName": "Elementary Routes",
    },
    "BUS005": {
        "VehicleName": "Bus #5 - Spring Street School",
        "VIN": "1HVBBABN0YH123460",
        "Make": "IC Bus",
        "Model": "CE Series",
        "Year": 2021,
        "LicensePlate": "SCH-005",
        "GroupName": "Elementary Routes",
    },
}

# Simulated addresses along routes
ADDRESSES = [
    "123 Main St, Shrewsbury, MA",
    "456 Oak Hill Dr, Shrewsbury, MA",
    "789 Maple Ave, Shrewsbury, MA",
    "101 Century Dr, Shrewsbury, MA",
    "202 Prospect St, Shrewsbury, MA",
    "303 Lake St, Shrewsbury, MA",
    "404 Grafton St, Shrewsbury, MA",
]


# ============================================================================
# Simulation Logic
# ============================================================================

def interpolate_position(path: list, progress: float) -> tuple:
    """
    Get position along the route path based on progress (0.0 to 1.0).
    Returns (lat, lng, heading)
    """
    if not path:
        return (0, 0, 0)

    total_segments = len(path) - 1
    if total_segments <= 0:
        return (path[0][0], path[0][1], 0)

    # Which segment are we on?
    segment_progress = progress * total_segments
    segment_index = int(segment_progress)
    segment_index = min(segment_index, total_segments - 1)

    # Progress within current segment
    local_progress = segment_progress - segment_index

    # Interpolate between two points
    start = path[segment_index]
    end = path[segment_index + 1]

    lat = start[0] + (end[0] - start[0]) * local_progress
    lng = start[1] + (end[1] - start[1]) * local_progress

    # Calculate heading (bearing)
    delta_lng = end[1] - start[1]
    delta_lat = end[0] - start[0]
    heading = math.degrees(math.atan2(delta_lng, delta_lat))
    if heading < 0:
        heading += 360

    return (lat, lng, heading)


def get_simulated_location(vehicle_number: str) -> VehicleLocation:
    """
    Simulate realistic bus movement along the route.
    Position is time-based so it's consistent across calls.
    """
    vehicle = MOCK_VEHICLES.get(vehicle_number)
    route = BUS_ROUTES.get(vehicle_number)

    if not vehicle or not route:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_number} not found")

    path = route["path"]

    # Calculate progress along route (cycles every 5 minutes = 300 seconds)
    cycle_duration = 300  # seconds for full route
    time_offset = hash(vehicle_number) % 120  # Offset each bus differently
    current_time = datetime.now(timezone.utc).timestamp()
    progress = ((current_time + time_offset) % cycle_duration) / cycle_duration

    # Get interpolated position
    lat, lng, heading = interpolate_position(path, progress)

    # Simulate speed (15-35 mph typical school bus speed)
    # Slower near stops (at waypoints)
    waypoint_proximity = min(progress % (1.0 / len(path)), (1.0 / len(path)) - (progress % (1.0 / len(path))))
    near_stop = waypoint_proximity < 0.02

    if near_stop:
        speed = 5.0  # Slowing at stop
        ignition = "On"
    else:
        speed = 20.0 + (hash(f"{vehicle_number}-{int(current_time / 30)}") % 15)
        ignition = "On"

    # Pick a simulated address
    address_index = int(progress * len(ADDRESSES)) % len(ADDRESSES)

    return VehicleLocation(
        VehicleNumber=vehicle_number,
        VehicleName=vehicle["VehicleName"],
        Location=LatLon(Latitude=round(lat, 6), Longitude=round(lng, 6)),
        Speed=round(speed, 1),
        Heading=round(heading, 1),
        LastUpdated=datetime.now(timezone.utc).isoformat(),
        IgnitionStatus=ignition,
        Address=ADDRESSES[address_index],
        Odometer=round(15000 + (current_time % 10000) / 10, 1),
    )


# ============================================================================
# API Endpoints (matching Verizon Fleetmatics RAD API)
# ============================================================================

@app.get("/")
async def root():
    return {
        "service": "Mock Verizon Fleetmatics API",
        "version": "1.0.0",
        "documentation": "https://fim.us.fleetmatics.com/",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/rad/v1/vehicles", response_model=VehicleListResponse)
async def get_all_vehicles():
    """
    Get list of all vehicles.

    Real Verizon endpoint: GET https://fim.api.us.fleetmatics.com/rad/v1/vehicles
    """
    vehicles = [
        VehicleInfo(
            VehicleNumber=vnum,
            VehicleName=vdata["VehicleName"],
            VIN=vdata.get("VIN"),
            Make=vdata.get("Make"),
            Model=vdata.get("Model"),
            Year=vdata.get("Year"),
            LicensePlate=vdata.get("LicensePlate"),
            GroupName=vdata.get("GroupName"),
        )
        for vnum, vdata in MOCK_VEHICLES.items()
    ]
    return VehicleListResponse(Vehicles=vehicles, TotalCount=len(vehicles))


@app.get("/rad/v1/vehicles/{vehicle_number}/location", response_model=VehicleLocation)
async def get_vehicle_location(vehicle_number: str):
    """
    Get current location for a specific vehicle.

    Real Verizon endpoint: GET https://fim.api.us.fleetmatics.com/rad/v1/vehicles/{vehicle_number}/location

    Headers required for real API:
        Authorization: Atmosphere atmosphere_app_id={APP_ID}, Bearer {TOKEN}
        Accept: application/json
    """
    return get_simulated_location(vehicle_number)


@app.get("/rad/v1/vehicles/locations")
async def get_all_vehicle_locations():
    """
    Get current locations for all vehicles (batch endpoint).

    This is a convenience endpoint that may or may not exist in the real API.
    """
    locations = [get_simulated_location(vnum) for vnum in MOCK_VEHICLES.keys()]
    return {"Locations": locations, "TotalCount": len(locations)}
