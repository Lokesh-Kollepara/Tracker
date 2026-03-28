# Bus Tracker

Real-time school bus tracking application with Verizon Fleetmatics integration.

## Architecture

```
┌─────────────────────┐     ┌─────────────────────┐     ┌─────────────────────┐
│   Mock Verizon      │     │   Backend           │     │   Frontend          │
│   Server            │     │   (FastAPI)         │     │   (React)           │
│   Port: 8001        │     │   Port: 8000        │     │   Port: 5173        │
├─────────────────────┤     ├─────────────────────┤     ├─────────────────────┤
│                     │     │                     │     │                     │
│ GET /rad/v1/        │◄────│ Polls every 30s     │     │ EventSource         │
│   vehicles/locations│     │                     │────►│ (SSE client)        │
│                     │     │ SSE /api/stream/    │     │                     │
│                     │     │   buses             │     │ Real-time map       │
└─────────────────────┘     └─────────────────────┘     └─────────────────────┘
      Mimics Verizon              Aggregator              Parent View
      Fleetmatics API             + SSE Server
```

## Quick Start

### 1. Start Mock Verizon Server
```bash
cd mock_verizon
pip install -r requirements.txt
uvicorn main:app --port 8001
```

### 2. Start Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --port 8000
```

### 3. Start Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 in your browser.

## Features

- Real-time bus location tracking via Server-Sent Events (SSE)
- Interactive map with bus routes and stops
- Live connection status indicator
- 5 simulated buses with routes around Shrewsbury, MA

## API Endpoints

### Backend (port 8000)

| Endpoint | Description |
|----------|-------------|
| `GET /api/buses` | Get all bus locations |
| `GET /api/buses/{id}` | Get specific bus location |
| `GET /api/stream/buses` | SSE stream for real-time updates |
| `GET /api/routes` | Get all bus routes |
| `GET /api/health` | Health check |

### Mock Verizon (port 8001)

| Endpoint | Description |
|----------|-------------|
| `GET /rad/v1/vehicles` | List all vehicles |
| `GET /rad/v1/vehicles/{id}/location` | Get vehicle location |
| `GET /rad/v1/vehicles/locations` | Get all vehicle locations |

## Switching to Real Verizon API

When you have Verizon Fleetmatics credentials:

1. Set environment variables:
```bash
export VERIZON_API_URL=https://fim.api.us.fleetmatics.com
export VERIZON_APP_ID=your-app-id
export VERIZON_TOKEN=your-token
```

2. Update backend authentication headers (in `backend/main.py`)

3. No frontend changes needed

## Tech Stack

- **Frontend**: React, TypeScript, Vite, Leaflet
- **Backend**: FastAPI, Python, httpx
- **Real-time**: Server-Sent Events (SSE)
