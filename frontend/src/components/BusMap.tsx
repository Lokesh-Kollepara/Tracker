import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from 'react-leaflet';
import L from 'leaflet';
import type { BusLocation, BusRoute } from '../types/bus';
import { useEffect } from 'react';
import 'leaflet/dist/leaflet.css';

// Custom bus icon
const createBusIcon = (status: string, routeColor: string) => {
  return L.divIcon({
    className: 'custom-bus-icon',
    html: `
      <div style="
        background-color: ${routeColor};
        width: 32px;
        height: 32px;
        border-radius: 50%;
        border: 3px solid white;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        display: flex;
        align-items: center;
        justify-content: center;
        ${status === 'stopped' ? 'animation: pulse 1s infinite;' : ''}
      ">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="white">
          <path d="M4 16c0 .88.39 1.67 1 2.22V20c0 .55.45 1 1 1h1c.55 0 1-.45 1-1v-1h8v1c0 .55.45 1 1 1h1c.55 0 1-.45 1-1v-1.78c.61-.55 1-1.34 1-2.22V6c0-3.5-3.58-4-8-4s-8 .5-8 4v10zm3.5 1c-.83 0-1.5-.67-1.5-1.5S6.67 14 7.5 14s1.5.67 1.5 1.5S8.33 17 7.5 17zm9 0c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5zm1.5-6H6V6h12v5z"/>
        </svg>
      </div>
    `,
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    popupAnchor: [0, -16],
  });
};

// School icon
const createSchoolIcon = (color: string) => {
  return L.divIcon({
    className: 'school-icon',
    html: `
      <div style="
        background-color: white;
        width: 28px;
        height: 28px;
        border-radius: 4px;
        border: 3px solid ${color};
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        display: flex;
        align-items: center;
        justify-content: center;
      ">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="${color}">
          <path d="M12 3L1 9l4 2.18v6L12 21l7-3.82v-6l2-1.09V17h2V9L12 3zm6.82 6L12 12.72 5.18 9 12 5.28 18.82 9zM17 15.99l-5 2.73-5-2.73v-3.72L12 15l5-2.73v3.72z"/>
        </svg>
      </div>
    `,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
};

// Bus stop icon
const createStopIcon = (color: string, isSelected: boolean) => {
  const size = isSelected ? 20 : 16;
  const opacity = isSelected ? 1 : 0.8;
  return L.divIcon({
    className: 'stop-icon',
    html: `
      <div style="
        background-color: ${color};
        width: ${size}px;
        height: ${size}px;
        border-radius: 50%;
        border: 2px solid white;
        box-shadow: 0 1px 3px rgba(0,0,0,0.3);
        opacity: ${opacity};
        display: flex;
        align-items: center;
        justify-content: center;
      ">
        <div style="
          width: ${size * 0.4}px;
          height: ${size * 0.4}px;
          background-color: white;
          border-radius: 50%;
        "></div>
      </div>
    `,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
};

interface MapCenterProps {
  center: [number, number] | null;
}

function MapCenter({ center }: MapCenterProps) {
  const map = useMap();

  useEffect(() => {
    if (center) {
      map.flyTo(center, 14, { duration: 1 });
    }
  }, [center, map]);

  return null;
}

interface BusMapProps {
  buses: BusLocation[];
  routes: Record<string, BusRoute>;
  selectedBusId: string | null;
  onBusSelect: (busId: string) => void;
}

export default function BusMap({ buses, routes, selectedBusId, onBusSelect }: BusMapProps) {
  const defaultCenter: [number, number] = [42.2959, -71.7128]; // Shrewsbury, MA

  const selectedBus = buses.find(b => b.bus_id === selectedBusId);
  const mapCenter = selectedBus
    ? [selectedBus.latitude, selectedBus.longitude] as [number, number]
    : null;

  return (
    <MapContainer
      center={defaultCenter}
      zoom={13}
      style={{ height: '100%', width: '100%' }}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      <MapCenter center={mapCenter} />

      {/* Draw routes as polylines */}
      {Object.entries(routes).map(([busId, route]) => {
        const isSelected = selectedBusId === busId;
        return (
          <Polyline
            key={`route-${busId}`}
            positions={route.path as [number, number][]}
            pathOptions={{
              color: route.color,
              weight: isSelected ? 5 : 3,
              opacity: isSelected ? 1 : 0.6,
              dashArray: isSelected ? undefined : '10, 5',
            }}
          />
        );
      })}

      {/* Draw bus stops */}
      {Object.entries(routes).map(([busId, route]) => {
        const isSelected = selectedBusId === busId;
        const stops = route.stops || [];

        return stops.map((stop, index) => {
          // Use school icon for schools, stop icon for regular stops
          const icon = stop.type === 'school'
            ? createSchoolIcon(route.color)
            : createStopIcon(route.color, isSelected);

          return (
            <Marker
              key={`stop-${busId}-${index}`}
              position={[stop.lat, stop.lng]}
              icon={icon}
            >
              <Popup>
                <div style={{ minWidth: '150px' }}>
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    marginBottom: '4px'
                  }}>
                    <span style={{
                      display: 'inline-block',
                      width: '10px',
                      height: '10px',
                      borderRadius: '50%',
                      backgroundColor: route.color,
                    }}></span>
                    <span style={{
                      fontSize: '10px',
                      color: '#666',
                      textTransform: 'uppercase',
                      fontWeight: '600',
                    }}>
                      {stop.type === 'school' ? 'School' : `Stop #${index}`}
                    </span>
                  </div>
                  <h3 style={{ margin: '0 0 4px 0', fontSize: '13px', fontWeight: '600' }}>
                    {stop.name}
                  </h3>
                  <p style={{ margin: '0', fontSize: '11px', color: '#666' }}>
                    {route.route_name}
                  </p>
                </div>
              </Popup>
            </Marker>
          );
        });
      })}

      {/* Draw bus markers (on top of everything) */}
      {buses.map((bus) => {
        const route = routes[bus.bus_id];
        const routeColor = route?.color || '#6b7280';

        return (
          <Marker
            key={bus.bus_id}
            position={[bus.latitude, bus.longitude]}
            icon={createBusIcon(bus.status, routeColor)}
            eventHandlers={{
              click: () => onBusSelect(bus.bus_id),
            }}
            zIndexOffset={1000}
          >
            <Popup>
              <div style={{ minWidth: '200px' }}>
                <h3 style={{ margin: '0 0 8px 0', fontSize: '14px', color: routeColor }}>{bus.bus_name}</h3>
                <p style={{ margin: '4px 0', fontSize: '12px' }}>
                  <strong>Route:</strong> {bus.route_name || 'N/A'}
                </p>
                <p style={{ margin: '4px 0', fontSize: '12px' }}>
                  <strong>Driver:</strong> {bus.driver_name || 'N/A'}
                </p>
                <p style={{ margin: '4px 0', fontSize: '12px' }}>
                  <strong>Speed:</strong> {bus.speed} km/h
                </p>
                <p style={{ margin: '4px 0', fontSize: '12px' }}>
                  <strong>Status:</strong>{' '}
                  <span style={{
                    color: bus.status === 'moving' ? '#22c55e' : bus.status === 'idle' ? '#eab308' : '#ef4444',
                    fontWeight: 'bold',
                    textTransform: 'capitalize'
                  }}>
                    {bus.status}
                  </span>
                </p>
                <p style={{ margin: '4px 0', fontSize: '10px', color: '#666' }}>
                  Updated: {new Date(bus.last_updated).toLocaleTimeString()}
                </p>
              </div>
            </Popup>
          </Marker>
        );
      })}
    </MapContainer>
  );
}
