import L from 'leaflet';
import type { ContourCollection, Mode, ReliefInfo, RingCollection, RingFeature, RingProps, SiteCollection, SiteProps } from './types';

/** Map panes, bottom to top. Fixed z-order keeps pins above rings after any layer is switched off and on. */
export const PANES = { relief: 390, contours: 405, rings: 410, pins: 420 } as const;
export type PaneName = keyof typeof PANES;

export function makePanes(map: L.Map): void {
  for (const [name, z] of Object.entries(PANES)) {
    const pane = map.createPane(name);
    pane.style.zIndex = String(z);
  }
}

const esc = (s: string): string =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const num = (n: number): string => n.toLocaleString('en-US');
const mi = (n: number): string => n.toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const FT = 0.3048;
const mft = (m: number): string => `${num(m)} m (${num(Math.round(m / FT))} ft)`;

const ASSUMES = 'Rocket shown straight above the pad';

/** Popups open below the mode switch and layer button on a phone instead of under them. */
const POPUP: L.PopupOptions = {
  maxWidth: 330,
  autoPanPaddingTopLeft: L.point(10, 170),
  autoPanPaddingBottomRight: L.point(10, 10),
};

function popupHtml(title: string, rows: [string, string][]): string {
  return `<div class="pop"><h3>${title}</h3><table>${rows
    .map(([a, b]) => `<tr><th>${esc(a)}</th><td>${esc(b)}</td></tr>`)
    .join('')}</table></div>`;
}

function ringPopup(p: RingProps): string {
  const rows: [string, string][] = [
    ['Shows', p.label],
    ['Vehicle', p.vehicle + (p.planned ? ', planned' : '')],
    ['Altitude', `${num(p.altitude_m)} m (${num(p.altitude_ft)} ft)`],
    ['Moment', `${p.event}, ${p.event_time}`],
    ['Flight', p.reference_flight],
  ];
  if (p.flight_note) rows.push(['Why this flight', p.flight_note]);
  rows.push(
    ['Source', p.altitude_source],
    ['Horizon over flat ground', `${mi(p.plain_horizon_mi)} mi`],
    ['Ring reaches', `${mi(p.reach_min_mi)} to ${mi(p.reach_max_mi)} mi`],
    ['Assumes', ASSUMES],
  );
  return popupHtml(esc(p.site + (p.planned ? ', planned' : '')), rows);
}

/** Planned rings sit in their own group so they can be switched off without hiding active sites. */
export interface RingLayers {
  active: L.LayerGroup;
  planned: L.LayerGroup;
}

export function ringLayers(data: RingCollection, mode: Mode): RingLayers {
  const active = L.layerGroup();
  const planned = L.layerGroup();
  // Outer lines first, then max-Q areas on top so the filled areas stay tappable.
  const order = (f: RingFeature): number => (f.properties.kind === 'high-plume' ? 0 : 1);
  const feats = data.features.filter((f) => f.properties.mode === mode).sort((a, b) => order(a) - order(b));
  for (const f of feats) {
    const p = f.properties;
    const maxq = p.kind === 'max-q';
    const style: L.PathOptions = {
      color: p.color,
      weight: maxq ? 2 : 3.5,
      opacity: 1,
      fill: maxq && !p.planned,
      fillColor: p.color,
      fillOpacity: mode === 'day' ? 0.3 : 0.38,
      ...(p.planned ? { dashArray: '9 7' } : {}),
    };
    const layer = L.geoJSON(f, { pane: 'rings', style: () => style });
    layer.bindPopup(ringPopup(p), POPUP);
    (p.planned ? planned : active).addLayer(layer);
  }
  return { active, planned };
}

function siteLabel(p: SiteProps): string {
  if (p.status === 'suborbital') return `${esc(p.name)}<br>${esc(p.note ?? '')}`;
  if (p.status === 'planned') return `${esc(p.name)}<br><span class="tag-sub">Planned</span>`;
  return esc(p.name);
}

function sitePopup(p: SiteProps): string {
  const rows: [string, string][] = [];
  if (p.status === 'suborbital') {
    rows.push(['Flights', p.note ?? 'Suborbital only'], ['Rings', 'None drawn']);
  } else if (p.status === 'no-rings') {
    if (p.note) rows.push(['Site', p.note]);
    rows.push(['Rings', 'None drawn']);
  } else {
    rows.push(['Status', p.status === 'planned' ? 'Planned Starship site' : 'Active']);
    if (p.vehicle !== undefined && p.vehicle_height_m !== undefined)
      rows.push(['Vehicle', `${p.vehicle}, ${mft(p.vehicle_height_m)} tall`]);
    if (p.vehicle_height_source) rows.push(['Height source', p.vehicle_height_source]);
    if (p.maxq_altitude_m !== undefined) rows.push(['Max-Q', mft(p.maxq_altitude_m)]);
    if (p.meco_altitude_m !== undefined) rows.push(['First-stage cutoff', mft(p.meco_altitude_m)]);
    if (p.lastburn_altitude_m !== undefined) rows.push(['Last-burn cutoff', mft(p.lastburn_altitude_m)]);
    if (p.flight) rows.push(['Flight', p.flight]);
    if (p.flight_note) rows.push(['Why this flight', p.flight_note]);
    if (p.source) rows.push(['Source', p.source]);
    if (p.location_source) rows.push(['Location', p.location_source]);
    if (p.pad_elevation) rows.push(['Pad elevation', p.pad_elevation]);
    if (p.status_source) rows.push(['Status source', p.status_source]);
  }
  return popupHtml(siteLabel(p), rows);
}

/** Where each permanent label sits. The planned LC-39A pin is about 12 km from the Cape Canaveral pin,
 *  so its label goes above the pins while the Cape Canaveral label stays to the right. The Starbase,
 *  Louisiana label sits to the left of its pin, so it doesn't run east over the LC-39A label. */
type Side = 'left' | 'right' | 'top';
const LABEL_SIDE: Record<string, Side> = { 'lc39a-starship': 'top', 'starbase-louisiana': 'left' };
const LABEL_OFFSET: Record<Side, [number, number]> = { left: [-12, 0], right: [12, 0], top: [0, -16] };

export function siteLayer(data: SiteCollection, mode: Mode): L.LayerGroup {
  const g = L.layerGroup();
  // Planned pins go in first so an active pin sitting next to one (Cape Canaveral beside LC-39A) takes the tap.
  const ordered = [...data.features].sort((a, b) => Number(b.properties.status === 'planned') - Number(a.properties.status === 'planned'));
  for (const f of ordered) {
    const p = f.properties;
    const [lon, lat] = f.geometry.coordinates;
    if (lon === undefined || lat === undefined) continue;
    const color = (mode === 'day' ? p.color_day : p.color_twilight) ?? (mode === 'day' ? '#2B2B2B' : '#FFFFFF');
    const planned = p.status === 'planned';
    const dot = L.circleMarker([lat, lon], {
      pane: 'pins',
      radius: 9,
      color: planned ? color : '#FFFFFF',
      weight: planned ? 3.5 : 2.5,
      fillColor: planned ? '#FFFFFF' : color,
      fillOpacity: 1,
      interactive: false,
    });
    // A clear 44 px circle on top of the dot is what takes the tap.
    const hit = L.circleMarker([lat, lon], { pane: 'pins', radius: 22, stroke: false, fillColor: '#000', fillOpacity: 0 });
    hit.bindPopup(sitePopup(p), POPUP);
    const side: Side = LABEL_SIDE[p.id] ?? 'right';
    hit.bindTooltip(siteLabel(p), {
      permanent: true,
      direction: side,
      offset: LABEL_OFFSET[side],
      className: `site-label${p.status === 'suborbital' ? ' site-label-strong' : ''}`,
    });
    g.addLayer(dot).addLayer(hit);
  }
  return g;
}

export function contourLayer(data: ContourCollection): L.GeoJSON {
  return L.geoJSON(data, {
    pane: 'contours',
    style: () => ({ color: '#6B5B45', weight: 1, opacity: 0.6, className: 'contour' }),
    onEachFeature: (f, layer) => {
      layer.bindTooltip(esc(f.properties.label), { sticky: true, className: 'contour-label' });
    },
  });
}

export function reliefLayer(info: ReliefInfo, base: string): L.ImageOverlay {
  return L.imageOverlay(`${base}/${info.image}`, info.bounds, { pane: 'relief', opacity: 1, interactive: false, className: 'relief' });
}
