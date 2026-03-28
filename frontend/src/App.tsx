import { useState, useEffect } from 'react';
import BusMap from './components/BusMap';
import BusList from './components/BusList';
import { busService, createBusStream, type SSEConnectionStatus } from './services/api';
import type { BusLocation, BusRoute } from './types/bus';
import './App.css';

function App() {
  const [buses, setBuses] = useState<BusLocation[]>([]);
  const [routes, setRoutes] = useState<Record<string, BusRoute>>({});
  const [selectedBusId, setSelectedBusId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [connectionStatus, setConnectionStatus] = useState<SSEConnectionStatus>('connecting');

  // Fetch routes once on mount
  useEffect(() => {
    const fetchRoutes = async () => {
      try {
        const response = await busService.getAllRoutes();
        setRoutes(response.routes);
      } catch (err) {
        console.error('Error fetching routes:', err);
      }
    };
    fetchRoutes();
  }, []);

  // SSE connection for real-time bus updates
  useEffect(() => {
    const cleanup = createBusStream({
      onUpdate: (data) => {
        setBuses(data.buses);
        setLastUpdated(new Date(data.timestamp));
        setLoading(false);
        setError(null);
      },
      onStatusChange: (status) => {
        setConnectionStatus(status);
        if (status === 'error' || status === 'disconnected') {
          setError('Connection lost. Attempting to reconnect...');
        } else if (status === 'connected') {
          setError(null);
        }
      },
      onError: () => {
        setError('Failed to connect to bus tracker. Make sure the API server is running.');
      },
    });

    return cleanup;
  }, []);

  const handleBusSelect = (busId: string) => {
    setSelectedBusId(busId === selectedBusId ? null : busId);
  };

  const getStatusColor = () => {
    switch (connectionStatus) {
      case 'connected':
        return '#22c55e';
      case 'connecting':
        return '#f59e0b';
      case 'error':
      case 'disconnected':
        return '#ef4444';
      default:
        return '#6b7280';
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>Bus Tracker</h1>
        <div className="header-info">
          <span className="connection-status" style={{ color: getStatusColor() }}>
            <span
              className="status-dot"
              style={{ backgroundColor: getStatusColor() }}
            />
            {connectionStatus === 'connected' ? 'Live' : connectionStatus}
          </span>
          {lastUpdated && (
            <span className="last-updated">
              Last updated: {lastUpdated.toLocaleTimeString()}
            </span>
          )}
        </div>
      </header>

      {error && (
        <div className="error-banner">
          {error}
        </div>
      )}

      <main className="app-main">
        <aside className="sidebar">
          <BusList
            buses={buses}
            routes={routes}
            selectedBusId={selectedBusId}
            onBusSelect={handleBusSelect}
            loading={loading}
          />
        </aside>

        <section className="map-container">
          <BusMap
            buses={buses}
            routes={routes}
            selectedBusId={selectedBusId}
            onBusSelect={handleBusSelect}
          />
        </section>
      </main>
    </div>
  );
}

export default App;
