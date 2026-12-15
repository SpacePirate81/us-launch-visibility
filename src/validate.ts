// Runtime checks for the JSON files the map loads, so a bad edit to a data file fails loudly instead of drawing wrong.
import type { ContourCollection, ReliefInfo, RingCollection, SiteCollection } from './types';

type Obj = Record<string, unknown>;
const isObj = (v: unknown): v is Obj => typeof v === 'object' && v !== null && !Array.isArray(v);
const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const isStr = (v: unknown): v is string => typeof v === 'string';
const isPos = (v: unknown): boolean =>
  Array.isArray(v) && v.length >= 2 && isNum(v[0]) && isNum(v[1]) && v[0] >= -180 && v[0] <= 180 && v[1] >= -90 && v[1] <= 90;

function isLinearRing(v: unknown): boolean {
  if (!Array.isArray(v) || v.length < 4 || !v.every(isPos)) return false;
  const a = v[0] as number[];
  const b = v[v.length - 1] as number[];
  return a[0] === b[0] && a[1] === b[1];
}
const isPolygonCoords = (v: unknown): boolean => Array.isArray(v) && v.length >= 1 && v.every(isLinearRing);

function fail(file: string, msg: string): never {
  throw new Error(`${file}: ${msg}`);
}

function collection(v: unknown, file: string): unknown[] {
  if (!isObj(v) || v['type'] !== 'FeatureCollection' || !Array.isArray(v['features'])) fail(file, 'not a FeatureCollection');
  return v['features'] as unknown[];
}

const COLOR = /^#[0-9A-Fa-f]{6}$/;

export function asRings(v: unknown, file: string): RingCollection {
  collection(v, file).forEach((f, i) => {
    if (!isObj(f) || !isObj(f['geometry']) || !isObj(f['properties'])) fail(file, `feature ${i} is malformed`);
    const g = f['geometry'] as Obj;
    const p = f['properties'] as Obj;
    const ok =
      (g['type'] === 'Polygon' && isPolygonCoords(g['coordinates'])) ||
      (g['type'] === 'MultiPolygon' && Array.isArray(g['coordinates']) && (g['coordinates'] as unknown[]).every(isPolygonCoords));
    if (!ok) fail(file, `feature ${i} geometry is not a valid Polygon or MultiPolygon`);
    for (const k of ['site_id', 'site', 'label', 'vehicle', 'event', 'event_time', 'reference_flight', 'altitude_source'])
      if (!isStr(p[k])) fail(file, `feature ${i} property ${k} missing`);
    for (const k of ['altitude_m', 'altitude_ft', 'plain_horizon_mi', 'reach_min_mi', 'reach_max_mi'])
      if (!isNum(p[k])) fail(file, `feature ${i} property ${k} missing`);
    if (p['mode'] !== 'day' && p['mode'] !== 'twilight') fail(file, `feature ${i} mode invalid`);
    if (p['kind'] !== 'max-q' && p['kind'] !== 'high-plume') fail(file, `feature ${i} kind invalid`);
    if (typeof p['planned'] !== 'boolean') fail(file, `feature ${i} planned invalid`);
    if (!isStr(p['color']) || !COLOR.test(p['color'])) fail(file, `feature ${i} color invalid`);
    if (p['flight_note'] !== undefined && !isStr(p['flight_note'])) fail(file, `feature ${i} flight_note invalid`);
  });
  return v as RingCollection;
}

export function asSites(v: unknown, file: string): SiteCollection {
  collection(v, file).forEach((f, i) => {
    if (!isObj(f) || !isObj(f['geometry']) || !isObj(f['properties'])) fail(file, `feature ${i} is malformed`);
    const g = f['geometry'] as Obj;
    const p = f['properties'] as Obj;
    if (g['type'] !== 'Point' || !isPos(g['coordinates'])) fail(file, `feature ${i} is not a valid Point`);
    if (!isStr(p['id']) || !isStr(p['name']) || !isStr(p['status'])) fail(file, `feature ${i} missing id, name or status`);
    if (!['active', 'planned', 'suborbital', 'no-rings'].includes(p['status'] as string)) fail(file, `feature ${i} status invalid`);
    for (const k of ['note', 'vehicle', 'vehicle_height_source', 'flight', 'flight_note', 'source', 'location_source', 'pad_elevation', 'status_source'])
      if (p[k] !== undefined && !isStr(p[k])) fail(file, `feature ${i} property ${k} invalid`);
    for (const k of ['vehicle_height_m', 'maxq_altitude_m', 'meco_altitude_m', 'lastburn_altitude_m'])
      if (p[k] !== undefined && !isNum(p[k])) fail(file, `feature ${i} property ${k} invalid`);
    for (const k of ['color_day', 'color_twilight'])
      if (p[k] !== undefined && !(isStr(p[k]) && COLOR.test(p[k]))) fail(file, `feature ${i} property ${k} invalid`);
  });
  return v as SiteCollection;
}

export function asContours(v: unknown, file: string): ContourCollection {
  collection(v, file).forEach((f, i) => {
    if (!isObj(f) || !isObj(f['geometry']) || !isObj(f['properties'])) fail(file, `feature ${i} is malformed`);
    const g = f['geometry'] as Obj;
    const c = g['coordinates'];
    if (g['type'] !== 'LineString' || !Array.isArray(c) || c.length < 2 || !c.every(isPos)) fail(file, `feature ${i} is not a valid LineString`);
    if (!isStr((f['properties'] as Obj)['label'])) fail(file, `feature ${i} label missing`);
  });
  return v as ContourCollection;
}

export function asRelief(v: unknown, file: string): ReliefInfo {
  if (!isObj(v) || !isStr(v['image']) || !isStr(v['source'])) fail(file, 'image or source missing');
  const b = v['bounds'];
  const corner = (c: unknown): boolean => Array.isArray(c) && c.length === 2 && isNum(c[0]) && isNum(c[1]);
  if (!Array.isArray(b) || b.length !== 2 || !corner(b[0]) || !corner(b[1])) fail(file, 'bounds invalid');
  return v as unknown as ReliefInfo;
}
