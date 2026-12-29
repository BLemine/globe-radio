"""Builds src/borders.json (country borders) from Natural Earth.

Only needed when changing borders:  python3 tools/make_borders.py [folder with the two source files]
Without a folder it downloads them.

A line is dashed when Natural Earth marks it as disputed, indefinite or a line of control, or when any
country it tracks does not recognise it. Everything else is solid.
"""
import json, sys, urllib.request
from pathlib import Path

SOURCE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/'
SOLID = 'International boundary (verify)'

def load(name):
    if len(sys.argv) > 1:
        features = json.loads((Path(sys.argv[1]) / f'{name}.json').read_text())['features']
    else:
        with urllib.request.urlopen(f'{SOURCE}{name}.geojson') as r:
            features = json.load(r)['features']
    for f in features:
        g = f['geometry']
        yield ({k.upper(): v for k, v in f['properties'].items()},
               g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']])

def simplify(line, tolerance):
    """Douglas-Peucker: drops points that sit within `tolerance` degrees of a straight run."""
    keep, stack = {0, len(line) - 1}, [(0, len(line) - 1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = line[a][:2], line[b][:2]
        dx, dy = x1 - x0, y1 - y0
        length, worst, at = dx * dx + dy * dy, 0, None
        for i in range(a + 1, b):
            x, y = line[i][:2]
            t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / length)) if length else 0
            d = (x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2
            if d > worst:
                worst, at = d, i
        if at is not None and worst > tolerance ** 2:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [line[i] for i in sorted(keep)]

def pack(line):
    """Hundredths of a degree, each point stored as the step from the one before."""
    out, px, py = [], 0, 0
    for x, y in ((round(p[0] * 100), round(p[1] * 100)) for p in line):
        out += [x - px, y - py]
        px, py = x, y
    return out

solid, dashed = [], []
for p, lines in load('ne_50m_admin_0_boundary_lines_land'):
    contested = p['FEATURECLA'] != SOLID or 'Unrecognized' in [v for k, v in p.items() if k.startswith('FCLASS_')]
    # In Western Sahara this file follows the berm. The line on the 27°40' parallel is used instead, below.
    if p['FEATURECLA'].startswith('Line of control') and any(21 < y < 22 and -17.1 < x < -16.9 for x, y, *_ in (l[-1] for l in lines)):
        continue
    (dashed if contested else solid).extend(lines)
extra = [l for p, lines in load('ne_50m_admin_0_boundary_lines_disputed_areas') if 'Western Sahara' in (p.get('NOTE') or '') for l in lines]
assert len(extra) == 1, 'Western Sahara line not found'
dashed += extra

detail = lambda tolerance: [[pack(simplify(l, tolerance)) for l in group] for group in (solid, dashed)]
out = Path(__file__).resolve().parent.parent / 'src/borders.json'
out.write_text(json.dumps({'hi': detail(.01), 'lo': detail(.2)}, separators=(',', ':')).replace('],[', '],\n[') + '\n')
print(len(solid), 'solid,', len(dashed), 'dashed,', out.stat().st_size // 1024, 'KB')
