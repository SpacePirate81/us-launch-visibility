# Where you can see a US launch

Terrain-shaped visibility rings for US launch sites, drawn from altitudes read off launch webcasts.
Each ring stops where mountains block the view from the ground. Four ways to use it:

- **Web map:** a Leaflet map over OpenStreetMap, with a Daytime / Twilight switch (`index.html`, `src/`).
- **uMap:** `data/us-launch-visibility.umap`, ready to import into [uMap](https://umap.openstreetmap.fr).
- **Google Earth:** `kml/us-launch-visibility.kmz`, with Daytime and Twilight folders you can switch on and off.
- **Printed maps:** `maps/launch-visibility-day-v9.png` and `maps/launch-visibility-twilight-v8.png`, 1920 × 1080.

All of them use the same ring shapes from `data/rings-day.geojson` and `data/rings-twilight.geojson`.

## How to open the maps

There are three ways to open the maps. Each one shows the same Daytime and Twilight rings.

### 1. uMap (runs on OpenStreetMap)

OpenStreetMap itself doesn't host custom maps, so the OpenStreetMap version runs on uMap, a free map site built on OpenStreetMap. It works in any browser, including on a phone.

1. Download [`data/us-launch-visibility.umap`](data/us-launch-visibility.umap): open it on GitHub and tap the **Download raw file** button.
2. Go to [umap.openstreetmap.fr](https://umap.openstreetmap.fr/en/) and click **Create a map**. The new map opens in edit mode. You don't need an account.
3. On the right side, click **Import data** (the upload icon), or press Ctrl+I.
4. Choose the `us-launch-visibility.umap` file. If the format isn't picked for you, choose **umap** in the format list.
5. Click the button at the bottom of the panel to bring the data in. The map takes the name "Where you can see a US launch" and gets four layers: Daytime rings, Twilight rings (hidden at start), Launch sites, and Contours every 1,000 m (hidden at start).
6. Click **Save**. If you made the map without an account, uMap shows a secret edit link at the top of the screen. Copy it and keep it, because it's the only way back in to edit the map. You can find it again under the key icon on the right.

To switch to Twilight, open the layers list and turn Twilight rings on and Daytime rings off. uMap can't hold an image layer, so the shaded relief is only on the web map. Both ring layers use the darker daytime colors in uMap, because uMap shows standard light map tiles.

### 2. Google Earth

Download [`kml/us-launch-visibility.kmz`](kml/us-launch-visibility.kmz) first (open it on GitHub and tap **Download raw file**).

**On the web (computer):**
1. Go to [earth.google.com](https://earth.google.com/) and sign in.
2. Click **New**, then **Import file**, then **Upload from device**, and pick the KMZ.
3. When Google Earth asks **How do you want to add this data?**, choose **Map features** and click **Import**.

To view it without adding it to a project: on the home screen, click **Open local KML editor** at the bottom left, then **Open KML from device**.

**On a phone or tablet (Google Earth app):**
1. Tap **New**.
2. Tap **Import file to project from device** and pick the KMZ.
3. Choose **Map features**, tap **Import**, then tap **Back** to see the map.

**Google Earth Pro (desktop app):**
1. Click **File**, then **Open**, and pick the KMZ.
2. It shows up under **Temporary Places**. To keep it, drag it into **My Places** and use **File** > **Save** > **Save My Places**.

The KMZ has a **Daytime** folder and a **Twilight** folder. Daytime is on at start. Tick Twilight and untick Daytime to switch. Each site has its own folder inside, so you can turn single sites on and off too. The rings are clamped to the ground, so they lie over Google Earth's own 3D terrain. Google Earth can't draw dashed lines, so each planned ring is drawn as a chain of 12 km dashes with 8 km gaps.

### 3. Web map (GitHub Pages)

GitHub Pages can serve the web map from this repository at a web address, with nothing to install.

1. On the repository page, click **Settings** (the gear tab at the end of the tab row).
2. In the left sidebar, under **Code, planning, and automation**, click **Pages**.
3. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
4. In the branch list that shows **None**, pick **main**. Leave the folder as **/ (root)**.
5. Click **Save**.

It can take up to 10 minutes to publish. Then the map opens at **https://spacepirate81.github.io/us-launch-visibility/**, and a **Visit site** button appears at the top of the Pages settings. The web map only loads once the built files (the `dist/` folder, made by `npm run build`) are in the repository.

## What the map shows

| On the map | Daytime | Twilight |
|---|---|---|
| Filled area | Visible near max-Q | Visible near max-Q |
| Solid outer line | High plume only: main engine cutoff (MECO) altitude, when the first stage shuts down | High plume only: last-burn cutoff altitude |
| Dashed lines | Planned Starship sites, same two altitudes | Planned Starship sites, same two altitudes |

Tap or click a ring to see the altitude, the flight it came from and how far the ring reaches. Tap a pin for the site's altitudes and sources.

Every ring assumes the rocket is straight above its pad at each altitude. Real rockets fly downrange, so the true area of view shifts along the flight path.

## Altitudes

Every altitude was read from the onboard telemetry shown on the operator's own webcast, at the event time in the operator's timeline.

| Site | Vehicle | Reference flight | Max-Q | Main engine cutoff (MECO) | Last-burn cutoff |
|---|---|---|---|---|---|
| Vandenberg | Falcon 9 | OneWeb 21, Dec 7, 2026, SLC-4E | 9,800 m (32,152 ft), T+1:05 | 55,100 m (180,774 ft), T+2:12 | 178,000 m (583,990 ft), SECO-1 T+8:08 |
| Starbase | Starship | Flight 15, Nov 13, 2026, Pad 2 | 7,500 m (24,606 ft), T+0:58 | 55,900 m (183,399 ft), T+2:19 | 162,000 m (531,496 ft), ship engine cutoff T+8:09 |
| Cape Canaveral | Falcon 9 | MDA CHORUS, Dec 4, 2026, SLC-40 | 10,600 m (34,777 ft), T+1:08 | 55,100 m (180,774 ft), T+2:15 | 167,000 m (547,900 ft), SECO-1 T+7:57 |
| Wallops | Electron | Night Owls Never Sleep, Nov 27, 2026 (NZDT), Launch Complex 1, New Zealand | 11,000 m (36,089 ft), T+1:09 | 66,000 m (216,535 ft), T+2:32 | 189,000 m (620,079 ft), second-stage cutoff about T+9:02 |

Sources: SpaceX webcast telemetry (spacex.com/launches) and Rocket Lab webcast telemetry and mission control callouts.
Wallops uses the latest orbital Electron flight, launched from New Zealand, because the recent flights from Wallops Launch Complex 2 (as of December 2026) have been suborbital.

Vehicle heights shown in the pin details come from the operators' vehicle pages: Falcon 9 70 m (230 ft), spacex.com/vehicles/falcon-9; Starship 124 m (407 ft), spacex.com/vehicles/starship; Electron 18 m (59 ft), rocketlabcorp.com/launch/electron. The heights don't change the rings.

### Planned Starship sites (dashed)

Both use the Starship Flight 15 altitudes above.

| Site | Point used | Where the point comes from | Status |
|---|---|---|---|
| LC-39A Starship, Kennedy Space Center | 28.6079, -80.6038 | NASA HAER FL-8-11-F, UTM zone 17, 538713 E, 3164403 N (datum not stated; read as NAD27) | FAA Record of Decision for Starship at LC-39A, Jan 2026 |
| Starbase, Louisiana | 29.6466076, -92.4531922 | USGS GNIS 543568, Pecan Island populated place, Vermilion Parish. Pad coordinates not found. | Louisiana Economic Development release, Aug 25, 2026: construction 2027, first launch as soon as 2029 |

Pad elevation: LC-39A 48 ft (NASA HAER FL-8-11-F) and 20 ft (USGS 100 m elevation grid); Pecan Island 3 m (10 ft) (USGS 100 m elevation grid). The rings treat each altitude as height above sea level, so pad elevation does not change them.

### Pins without rings

- **Spaceport America:** Suborbital only.
- **Kodiak, Alaska:** Pacific Spaceport Complex.

The points for Vandenberg (34.73, -120.57), Starbase (26.0, -97.16), Cape Canaveral (28.5, -80.6), Wallops (37.84, -75.48), Spaceport America and Kodiak are rounded map points near the launch complexes, the same points used on the earlier versions of these maps. They are not surveyed pad positions.

## How the rings are worked out

The steps below are method choices made for this map, not sourced values.

1. **Horizon over flat ground:** R = 3.57 × (√2 + √H) km, for a person whose eyes are 2 m above the ground looking at a rocket H meters up.
2. **Terrain:** from each site, 1,800 lines of sight (one every 0.2°) are traced in 1 km steps across the USGS 100-Meter Resolution Elevation of the Conterminous United States, resampled to 1 km, with the Earth's curve included (R = 6,371 km).
3. **Where a ring stops:** along each line, the ring ends at the last point that can see the rocket before the first blocked stretch of 15 km or more.
4. **Smoothing:** the shape is cleaned on a grid of 2,995 m per cell, the same as the printed maps (opening with a disk 10 cells across in radius, about 30 km; closing with a 6-cell radius, about 18 km; then a light blur), so single valleys don't draw spikes.
5. **Ring reaches:** the near and far distances in each ring's details are measured from the pad to the edge of the drawn shape.
6. **Ground with no elevation data** (Cuba, the Bahamas, far southern Mexico, parts of Canada) counts as flat, so the ring there falls back to the flat-ground horizon.

The shaded relief and the contours every 1,000 m on the web map come from the same USGS elevation grid. Contour labels are in feet: 3,281 ft, 6,562 ft and 9,843 ft. There is no 4,000 m (13,123 ft) line, because after the contour grid is smoothed no area stays above 4,000 m. Where the elevation data ends, no contour is drawn, so the edge of the data doesn't show as a false line.

## Run the web map

```bash
npm install
npm run build        # type-checks with tsc (strict), then bundles to dist/
npx esbuild --servedir=.   # or any static file server, then open index.html
```

`npm run serve` rebuilds on each page load while you work. The page reads the files in `data/` at load time and checks them before drawing, so a broken data file shows an error instead of a wrong map.

To publish with GitHub Pages, build first and publish the repository root with `index.html`, `dist/` and `data/`.

## Rebuild the data

The scripts in `tools/` rebuild everything from the USGS elevation files, downloaded from the USGS National Map (`prd-tnm.s3.amazonaws.com`): `elev48i0100a.tif_nt00828.tar.gz` (1.18 GB, conterminous US) and the Alaska file `elevaki0100a` (205 MB):

```bash
pip install -r tools/requirements.txt
python tools/prep_dem.py l48/elev48i0100a.tif data_l48_1km.npz 10   # conterminous US, 1 km
python tools/prep_dem.py ak/elevaki0100a.tif data_ak_2km.npz 20      # Alaska, for the Kodiak inset
python tools/basegrid.py                                         # printed-map grid
python tools/make_landmask.py                                    # land and water on that grid
python tools/run_viewshed.py && python tools/run_ksc.py && python tools/run_la.py
python tools/build_data.py .     # rings and sites GeoJSON  (run from the folder holding the .pkl files)
python tools/build_terrain.py .  # contours and relief
python tools/build_exports.py .  # uMap file and KMZ
python tools/render_png.py out.png day    # or twilight: the printed maps
```

Run them from one working folder that holds the elevation files; each script reads and writes there.

Map tiles &copy; OpenStreetMap contributors. Elevation: USGS.
