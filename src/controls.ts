import L from 'leaflet';
import type { Mode, SiteCollection } from './types';

/** Daytime / Twilight switch. Large buttons so it works with a thumb on a phone. */
export function modeControl(initial: Mode, onChange: (m: Mode) => void): L.Control {
  const ctl = new L.Control({ position: 'topright' });
  ctl.onAdd = () => {
    const box = L.DomUtil.create('div', 'mode-switch leaflet-bar');
    const make = (m: Mode, text: string): HTMLButtonElement => {
      const b = L.DomUtil.create('button', 'mode-btn', box);
      b.type = 'button';
      b.textContent = text;
      b.setAttribute('aria-pressed', String(m === initial));
      L.DomEvent.on(b, 'click', (e) => {
        L.DomEvent.stop(e);
        box.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', 'false'));
        b.setAttribute('aria-pressed', 'true');
        onChange(m);
      });
      return b;
    };
    make('day', 'Daytime');
    make('twilight', 'Twilight');
    L.DomEvent.disableClickPropagation(box);
    return box;
  };
  return ctl;
}

const OUTER_NOTE: Record<Mode, string> = {
  day: 'Outer line: first-stage cutoff altitude.',
  twilight: 'Outer line: last-burn cutoff altitude.',
};

export interface Legend {
  control: L.Control;
  setMode: (m: Mode) => void;
}

/** Legend with a color key for each launch site, built from sites.geojson so names and colors stay in step. */
export function legendControl(sites: SiteCollection, initial: Mode): Legend {
  const ctl = new L.Control({ position: 'bottomleft' });
  let box: HTMLElement | undefined;
  const keyed = sites.features.filter((f) => f.properties.status === 'active');
  const render = (m: Mode): void => {
    if (!box) return;
    box.replaceChildren();
    const row = (cls: string, text: string, color?: string): void => {
      const r = L.DomUtil.create('div', 'lg-row', box);
      const sw = L.DomUtil.create('span', cls, r);
      if (color) sw.style.setProperty('--c', color);
      r.append(text);
    };
    const keys = L.DomUtil.create('div', 'lg-sites', box);
    for (const f of keyed) {
      const c = m === 'day' ? f.properties.color_day : f.properties.color_twilight;
      const r = L.DomUtil.create('div', 'lg-row', keys);
      const sw = L.DomUtil.create('span', 'lg-site', r);
      if (c) sw.style.setProperty('--c', c);
      r.append(f.properties.name);
    }
    row('lg-fill', 'Visible near max-Q');
    row('lg-ring', 'High plume only');
    row('lg-dash', 'Starship, planned');
    row('lg-planned', 'Planned site');
    const note = L.DomUtil.create('div', 'lg-note', box);
    note.textContent = `${OUTER_NOTE[m]} Rocket shown straight above the pad. Tap a ring or pin for details.`;
  };
  ctl.onAdd = () => {
    box = L.DomUtil.create('div', 'legend');
    L.DomEvent.disableClickPropagation(box);
    render(initial);
    return box;
  };
  return { control: ctl, setMode: render };
}
