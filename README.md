# Globe Radio

Spin the globe, click a dot, hear what's on air there.

![The globe, station list and tuning dial](docs/screenshot.png)

<sub>Screenshot uses generated test stations.</sub>

Globe Radio is a world radio explorer in one HTML page. It has no backend, account or API key. Stations come live from the community-run [Radio Browser](https://www.radio-browser.info) directory.

## Features

- Globe with a dot for every station that has coordinates, and live day and night shading
- Country names and borders, with states and regions as you zoom in
- Search across the whole directory by name, country and genre
- Tuning dial for moving through nearby stations
- Random station button that skips dead streams
- Saved and recent stations, sleep timer, media keys, and a phone layout with a pull-up station list
- Reconnects by itself when the signal drops
- Installs as an app from the hosted site, and opens offline (live radio still needs a connection)

| Key | Action |
| --- | --- |
| `Space` | Play or stop |
| `←` `→` | Previous or next station |
| `R` | Random station |
| `F` | Save station |
| `T` | Show or hide place names and borders |
| `/` | Search |

## Run it

Requires Node.js.

```bash
npm ci
npm run build
```

Open `dist/index.html` in a browser. It works straight from disk.

## Project layout

| Path | What it is |
| --- | --- |
| `src/app.html` | The whole app: markup, styles and script |
| `src/labels.json` | Place names and positions, made by `tools/make_labels.py` |
| `src/borders.json` | Country borders, made by `tools/make_borders.py` |
| `public/` | App manifest, icons and service worker |
| `build.js` | Packs everything into `dist/` |
| `tools/make_icons.py` | Draws the app icons in `public/` |
| `tools/make_splash.py` | Draws the iPhone launch screens in `public/` |
| `test/smoke.py` | Browser test against simulated stations |

To run the test:

```bash
pip install playwright
playwright install chromium
npm test
```

## Deploy

Any static host can serve `dist/`. For GitHub Pages, set **Settings > Pages > Source** to **GitHub Actions**, then run the **Deploy to GitHub Pages** workflow.

## Known limits

- Browsers block plain HTTP audio on HTTPS sites, so the hosted version hides stations that only stream over HTTP. Opening `dist/index.html` from disk shows them all.
- Place names cover UN members, UN observers and uncontested dependencies. Territories with a sovereignty dispute are left unlabelled, though their stations still appear. The rules are at the top of `tools/make_labels.py`.
- Disputed borders and lines of control are dashed. Western Sahara's northern line follows the 27°40′ parallel, as on UN maps.
- Region names come from Natural Earth 5.1.2, so recent administrative changes may be missing. Kenya and Ivory Coast have none because their entries are marked as expired.
- Some listed streams are dead or blocked in certain countries.
- The first visit downloads the station map, which is then cached for 24 hours.

## Credits

- [Radio Browser](https://www.radio-browser.info): station directory
- [D3](https://d3js.org), [TopoJSON](https://github.com/topojson/topojson-client) and [World Atlas](https://github.com/topojson/world-atlas): map drawing
- [Natural Earth](https://www.naturalearthdata.com): land shapes and place names (public domain)
- [hls.js](https://github.com/video-dev/hls.js): HLS playback, loaded from jsDelivr when a station needs it

Broadcasts belong to their stations. Globe Radio links to their public streams and doesn't host or record them.

## License

[MIT](LICENSE). Bundled libraries keep their own licenses, listed in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).
