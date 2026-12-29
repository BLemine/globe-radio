"""Draws the app icons into public/.  python3 tools/make_icons.py   (needs playwright, and npm ci first)"""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
LIBS = ['d3-array/dist/d3-array.min.js', 'd3-geo/dist/d3-geo.min.js', 'topojson-client/dist/topojson-client.min.js']
DRAW = """(land, r) => {
  const p = d3.geoPath(d3.geoOrthographic().rotate([-8, -14]).translate([256, 256]).scale(r).clipAngle(90)), k = r / 200;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs><radialGradient id="s" cx=".35" cy=".3" r=".8">
    <stop offset="0" stop-color="#284861"/><stop offset="1" stop-color="#132331"/></radialGradient></defs>
    <rect width="512" height="512" fill="#080f16"/><circle cx="256" cy="256" r="${r}" fill="url(#s)" stroke="#7bd0ff" stroke-opacity=".45" stroke-width="${3 * k}"/>
    <path d="${p(topojson.feature(land, land.objects.land))}" fill="#5d7890"/>
    <g fill="none" stroke="#7bd0ff" stroke-width="${11 * k}"><circle cx="256" cy="256" r="${62 * k}"/><circle cx="256" cy="256" r="${100 * k}" opacity=".5"/></g>
    <circle cx="256" cy="256" r="${32 * k}" fill="#ff5a36"/></svg>`;
}"""
# Android crops maskable icons to its own shape and iOS rounds the corners, so those keep a wider margin.
ICONS = [('icon-192', 192, 214), ('icon-512', 512, 214), ('icon-180', 180, 172), ('icon-maskable-512', 512, 172)]

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROME'), args=['--no-sandbox'])
    page = browser.new_page()
    for lib in LIBS:
        page.add_script_tag(content=(ROOT / 'node_modules' / lib).read_text())
    land = (ROOT / 'node_modules/world-atlas/land-110m.json').read_text()
    for name, size, radius in ICONS:
        svg = page.evaluate(f'() => ({DRAW})({land}, {radius})')
        shot = browser.new_page(viewport={'width': size, 'height': size})
        shot.set_content(f'<style>*{{margin:0}}svg{{display:block;width:100vw;height:100vh}}</style>{svg}')
        shot.screenshot(path=ROOT / f'public/{name}.png')
    browser.close()
