import axios from 'axios';
import type { BusLocation, BusListResponse, RoutesResponse } from '../types/bus';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

export const busService = {
  getAllBuses: async (): Promise<BusListResponse> => {
    const response = await api.get<BusListResponse>('/api/buses');
    return response.data;
  },

  getBusById: async (busId: string): Promise<BusLocation> => {
    const response = await api.get<BusLocation>(`/api/buses/${busId}`);
    return response.data;
  },

  getAllRoutes: async (): Promise<RoutesResponse> => {
    const response = await api.get<RoutesResponse>('/api/routes');
    return response.data;
  },

  healthCheck: async (): Promise<{ status: string; timestamp: string }> => {
    const response = await api.get('/api/health');
    return response.data;
  },
};

// SSE Types
export interface SSEBusData {
  buses: BusLocation[];
  total: number;
  timestamp: string;
}

export type SSEConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'error';

export interface SSECallbacks {
  onUpdate: (data: SSEBusData) => void;
  onStatusChange?: (status: SSEConnectionStatus) => void;
  onError?: (error: Event) => void;
}

/**
 * Creates an SSE connection to receive real-time bus location updates.
 * Returns a cleanup function to close the connection.
 */
export const createBusStream = (callbacks: SSECallbacks): (() => void) => {
  const { onUpdate, onStatusChange, onError } = callbacks;

  onStatusChange?.('connecting');

  const eventSource = new EventSource(`${API_BASE_URL}/api/stream/buses`);

  eventSource.onopen = () => {
    onStatusChange?.('connected');
  };

  eventSource.onmessage = (event) => {
    try {
      const data: SSEBusData = JSON.parse(event.data);
      onUpdate(data);
    } catch (err) {
      console.error('Error parsing SSE data:', err);
    }
  };

  eventSource.onerror = (error) => {
    console.error('SSE connection error:', error);
    onError?.(error);

    if (eventSource.readyState === EventSource.CLOSED) {
      onStatusChange?.('disconnected');
    } else {
      onStatusChange?.('error');
    }
  };

  // Return cleanup function
  return () => {
    eventSource.close();
    onStatusChange?.('disconnected');
  };
};

export default api;
