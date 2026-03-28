import type { BusLocation, BusRoute } from '../types/bus';

interface BusListProps {
  buses: BusLocation[];
  routes: Record<string, BusRoute>;
  selectedBusId: string | null;
  onBusSelect: (busId: string) => void;
  loading: boolean;
}

export default function BusList({ buses, routes, selectedBusId, onBusSelect, loading }: BusListProps) {
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'moving':
        return '#22c55e';
      case 'idle':
        return '#eab308';
      case 'stopped':
        return '#ef4444';
      default:
        return '#6b7280';
    }
  };

  if (loading) {
    return (
      <div className="bus-list">
        <div className="bus-list-header">
          <h2>School Buses</h2>
        </div>
        <div className="loading">Loading buses...</div>
      </div>
    );
  }

  return (
    <div className="bus-list">
      <div className="bus-list-header">
        <h2>School Buses</h2>
        <span className="bus-count">{buses.length} active</span>
      </div>

      <div className="bus-items">
        {buses.map((bus) => {
          const route = routes[bus.bus_id];
          const routeColor = route?.color || '#6b7280';

          return (
            <div
              key={bus.bus_id}
              className={`bus-item ${selectedBusId === bus.bus_id ? 'selected' : ''}`}
              onClick={() => onBusSelect(bus.bus_id)}
              style={{
                borderLeft: `4px solid ${routeColor}`,
              }}
            >
              <div className="bus-item-header">
                <span
                  className="status-dot"
                  style={{ backgroundColor: routeColor }}
                />
                <span className="bus-name" style={{ color: routeColor }}>{bus.bus_name}</span>
              </div>

              <div className="bus-item-details">
                <div className="detail-row">
                  <span className="label">Route:</span>
                  <span className="value">{bus.route_name || 'N/A'}</span>
                </div>
                <div className="detail-row">
                  <span className="label">Driver:</span>
                  <span className="value">{bus.driver_name || 'N/A'}</span>
                </div>
                <div className="detail-row">
                  <span className="label">Speed:</span>
                  <span className="value">{bus.speed} km/h</span>
                </div>
                <div className="detail-row">
                  <span className="label">Status:</span>
                  <span
                    className="value status"
                    style={{ color: getStatusColor(bus.status) }}
                  >
                    {bus.status}
                  </span>
                </div>
              </div>

              <div className="bus-item-footer">
                Updated: {new Date(bus.last_updated).toLocaleTimeString()}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
