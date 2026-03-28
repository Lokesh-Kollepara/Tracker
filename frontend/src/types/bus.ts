export interface BusLocation {
  bus_id: string;
  bus_name: string;
  latitude: number;
  longitude: number;
  speed: number;
  heading: number;
  last_updated: string;
  route_name: string | null;
  driver_name: string | null;
  status: 'moving' | 'stopped' | 'idle';
}

export interface BusListResponse {
  buses: BusLocation[];
  total: number;
}

export interface BusStop {
  name: string;
  lat: number;
  lng: number;
  type: 'school' | 'stop';
}

export interface BusRoute {
  bus_name: string;
  route_name: string;
  color: string;
  path: [number, number][];
  stops: BusStop[];
}

export interface RoutesResponse {
  routes: Record<string, BusRoute>;
}
