import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './style.css';
import { contourLayer, makePanes, reliefLayer, ringLayers, siteLayer, type RingLayers } from './layers';
import { legendControl, modeControl } from './controls';
import { asContours, asRelief, asRings, asSites } from './validate';
import type { Mode } from './types';

const DATA = 'data';

async function load<T>(file: string, check: (v: unknown, file: string) => T): Promise<T> {
  const res = await fetch(`${DATA}/${file}`);
  if (!res.ok) throw new Error(`${file}: HTTP ${res.status}`);
  return check(await res.json(), file);
}

async function start(): Promise<void> {
  const map = L.map('map', { zoomSnap: 0.25, minZoom: 2, maxZoom: 12, worldCopyJump: true });
  makePanes(map);
  // Below this zoom the site names crowd each other (on a phone the whole country fits in a few hundred pixels),
  // so the permanent labels hide and a tap on a pin shows its name instead.
  const LABEL_ZOOM = 3.75;
  const syncLabels = (): void => {
    map.getContainer().classList.toggle('labels-off', map.getZoom() < LABEL_ZOOM);
  };
  map.on('zoomend', syncLabels);
  map.fitBounds([[24.0, -125.0], [49.5, -66.5]]);
  syncLabels();
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    className: 'osm-tiles',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors | Elevation: USGS',
  }).addTo(map);

  const [day, twilight, sites, contours, relief] = await Promise.all([
    load('rings-day.geojson', asRings),
    load('rings-twilight.geojson', asRings),
    load('sites.geojson', asSites),
    load('contours-1000m.geojson', asContours),
    load('relief.json', asRelief),
  ]);

  const reliefLyr = reliefLayer(relief, DATA).addTo(map);
  const contourLyr = contourLayer(contours).addTo(map);
  const rings: Record<Mode, RingLayers> = { day: ringLayers(day, 'day'), twilight: ringLayers(twilight, 'twilight') };
  const pins: Record<Mode, L.LayerGroup> = { day: siteLayer(sites, 'day'), twilight: siteLayer(sites, 'twilight') };

  // One overlay entry per idea; switching mode swaps what each entry holds.
  const activeGroup = L.layerGroup().addTo(map);
  const plannedGroup = L.layerGroup().addTo(map);
  const pinGroup = L.layerGroup().addTo(map);

  let mode: Mode = 'day';
  const legend = legendControl(sites, mode);
  const show = (m: Mode): void => {
    mode = m;
    activeGroup.clearLayers().addLayer(rings[m].active);
    plannedGroup.clearLayers().addLayer(rings[m].planned);
    pinGroup.clearLayers().addLayer(pins[m]);
    map.getContainer().classList.toggle('twilight', m === 'twilight');
    legend.setMode(m);
  };
  show(mode);

  modeControl(mode, show).addTo(map);
  L.control
    .layers(undefined, {
      'Launch visibility rings': activeGroup,
      'Planned Starship rings': plannedGroup,
      'Launch sites': pinGroup,
      'Shaded relief': reliefLyr,
      'Contours, every 1,000 m': contourLyr,
    }, { position: 'topright', collapsed: true })
    .addTo(map);
  legend.control.addTo(map);
  L.control.scale({ imperial: true, metric: false, position: 'bottomright' }).addTo(map);
}

start().catch((err: unknown) => {
  const el = document.getElementById('map');
  if (el) {
    const msg = document.createElement('p');
    msg.className = 'load-error';
    msg.textContent = `The map data didn't load: ${String(err instanceof Error ? err.message : err)}`;
    el.replaceChildren(msg);
  }
  console.error(err);
});
