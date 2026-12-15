import type { Feature, FeatureCollection, LineString, MultiPolygon, Point, Polygon } from 'geojson';

export type Mode = 'day' | 'twilight';
export type RingKind = 'max-q' | 'high-plume';

/** Properties on every ring in data/rings-day.geojson and data/rings-twilight.geojson. */
export interface RingProps {
  site_id: string;
  site: string;
  mode: Mode;
  kind: RingKind;
  label: string;
  status: 'active' | 'planned';
  planned: boolean;
  vehicle: string;
  event: string;
  event_time: string;
  altitude_m: number;
  altitude_ft: number;
  reference_flight: string;
  /** Why this flight was used when it didn't fly from the site itself. */
  flight_note?: string;
  altitude_source: string;
  plain_horizon_mi: number;
  reach_min_mi: number;
  reach_max_mi: number;
  color: string;
}

/** Properties on points in data/sites.geojson. Launch sites with rings carry the ring fields; pins do not. */
export interface SiteProps {
  id: string;
  name: string;
  status: 'active' | 'planned' | 'suborbital' | 'no-rings';
  note?: string;
  vehicle?: string;
  vehicle_height_m?: number;
  vehicle_height_source?: string;
  flight?: string;
  flight_note?: string;
  source?: string;
  location_source?: string;
  pad_elevation?: string;
  status_source?: string;
  maxq_altitude_m?: number;
  meco_altitude_m?: number;
  lastburn_altitude_m?: number;
  color_day?: string;
  color_twilight?: string;
}

export interface ContourProps {
  elevation_m: number;
  elevation_ft: number;
  label: string;
}

export interface ReliefInfo {
  image: string;
  bounds: [[number, number], [number, number]];
  source: string;
}

export type RingFeature = Feature<Polygon | MultiPolygon, RingProps>;
export type RingCollection = FeatureCollection<Polygon | MultiPolygon, RingProps>;
export type SiteCollection = FeatureCollection<Point, SiteProps>;
export type ContourCollection = FeatureCollection<LineString, ContourProps>;
