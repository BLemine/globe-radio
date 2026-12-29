"""Builds src/labels.json (map label names and positions) from Natural Earth.

Only needed when changing labels:  python3 tools/make_labels.py [folder with the two source files]
Without a folder it downloads them (about 44 MB).
"""
import json, math, re, sys, urllib.request
from collections import defaultdict
from pathlib import Path

SOURCE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/'

# Labels follow one rule: UN members and observers, plus dependencies nobody contests.
# Other territories with a sovereignty dispute get no label. Stations there still show.
SKIP_COUNTRIES = {'EH', 'XK', 'TW', 'FK', 'GS', 'IO', '-99', '-1', ''}
SKIP_REGIONS = {
    'Crimea', 'Autonomous Republic of Crimea', 'Sevastopol', 'Donetsk', 'Luhansk', 'Kherson', 'Zaporizhzhia',
    'Jammu and Kashmir', 'Ladakh', 'Azad Kashmir', 'Gilgit-Baltistan', 'Arunachal Pradesh', 'Abkhazia',
    'Transnistria', 'Quneitra', 'Jerusalem', 'West Bank', 'Ceuta', 'Melilla',
}
# Natural Earth marks these countries' regions as expired. No name beats a wrong one.
OUTDATED = {'KE', 'CI'}

# Countries stored as many small districts, shown as their larger regions instead.
GROUPED = {'FR', 'IT', 'ES', 'GB', 'PH', 'SI', 'MT'}
RENAME = {
    'Piemonte': 'Piedmont', 'Lombardia': 'Lombardy', 'Toscana': 'Tuscany', 'Sicilia': 'Sicily', 'Sardegna': 'Sardinia',
    'Apulia': 'Puglia', "Valle d'Aosta": 'Aosta Valley', 'Cataluña': 'Catalonia', 'Andalucía': 'Andalusia',
    'País Vasco': 'Basque Country', 'Foral de Navarra': 'Navarre', 'Castilla y León': 'Castile and León',
    'Castilla-La Mancha': 'Castilla–La Mancha', 'Islas Baleares': 'Balearic Islands', 'Canary Is.': 'Canary Islands',
    'Valenciana': 'Valencia', 'Bretagne': 'Brittany', 'Normandie': 'Normandy', 'Corse': 'Corsica',
    'Guyane française': 'French Guiana', "Provence-Alpes-Côte-d'Azur": "Provence-Alpes-Côte d'Azur",
    'East': 'East of England', 'North West': 'North West England', 'North East': 'North East England',
    'South West': 'South West England', 'South East': 'South East England', 'Greater London': 'London',
    'West Wales and the Valleys': 'Wales', 'East Wales': 'Wales', 'Highlands and Islands': 'Scotland',
    'North Eastern': 'Scotland', 'Eastern': 'Scotland', 'South Western': 'Scotland',
}
# Morocco's regions since 2015. Natural Earth still has the earlier sixteen.
MOROCCO = [
    ('Tanger-Tétouan-Al Hoceïma', -5.2, 35.1, 130), ('Oriental', -2.6, 33.4, 285), ('Fès-Meknès', -4.6, 33.7, 200),
    ('Rabat-Salé-Kénitra', -6.3, 34.0, 134), ('Béni Mellal-Khénifra', -6.3, 32.4, 168), ('Casablanca-Settat', -7.6, 33.0, 141),
    ('Marrakech-Safi', -8.4, 31.7, 198), ('Drâa-Tafilalet', -5.2, 31.2, 298), ('Souss-Massa', -8.4, 30.0, 232),
    ('Guelmim-Oued Noun', -10.2, 28.8, 214),
]

def load(name):
    if len(sys.argv) > 1:
        return json.loads((Path(sys.argv[1]) / f'{name}.json').read_text())['features']
    with urllib.request.urlopen(f'{SOURCE}{name}.geojson') as r:
        return json.load(r)['features']

def size_km(geometry):
    """Rough width of the largest piece, used to decide when a label has room."""
    polys = geometry['coordinates'] if geometry['type'] == 'MultiPolygon' else [geometry['coordinates']]
    best = 0
    for ring in (p[0] for p in polys):
        lat = sum(p[1] for p in ring) / len(ring)
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))) / 2
        best = max(best, area * math.cos(math.radians(lat)))
    return max(1, round(math.sqrt(best) * 111.2))

def tidy(name, code):
    name = re.sub(r'\s*\((?:Region )?[^)]*\)$', '', name).strip()
    name = re.sub(r' (Prefecture|Voivodeship|Regional Corporation|Governorate|Province|Region|Oblast|County|Department)$', '', name)
    return re.sub(r' State$', '', name) if code == 'NG' else name

countries = []
for f in load('ne_50m_admin_0_countries'):
    p = f['properties']
    if p['ISO_A2_EH'] not in SKIP_COUNTRIES:
        countries.append([p['ISO_A2_EH'], p['NAME_LONG'], round(p['LABEL_X'], 2), round(p['LABEL_Y'], 2), size_km(f['geometry'])])

groups = defaultdict(list)
for f in load('ne_10m_admin_1_states_provinces'):
    p = f['properties']
    code = p['iso_a2']
    if code in SKIP_COUNTRIES | OUTDATED | {'MA'} or not f['geometry']:
        continue
    name = p['region'] if code in GROUPED else p['name_en'] or p['name']
    if not name:
        continue
    name = tidy(name, code)
    if code in GROUPED:
        name = RENAME.get(name, name)
    if name in SKIP_REGIONS or name == p['admin']:
        continue
    groups[code, name].append((p['longitude'], p['latitude'], size_km(f['geometry'])))

regions = [list(r) for r in MOROCCO]
for (code, name), parts in groups.items():
    if code not in GROUPED:
        parts = [max(parts, key=lambda a: a[2])]
    total = sum(k * k for *_, k in parts)
    lon, lat = (sum(a[i] * a[2] ** 2 for a in parts) / total for i in (0, 1))
    regions.append([name, round(lon, 2), round(lat, 2), round(math.sqrt(total))])

# Biggest first, so large places win when two labels would overlap.
countries.sort(key=lambda c: -c[4])
regions.sort(key=lambda r: -r[3])
rows = lambda a: '[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in a) + '\n]'
out = Path(__file__).resolve().parent.parent / 'src/labels.json'
out.write_text(f'{{"countries":{rows(countries)},\n"regions":{rows(regions)}}}\n', encoding='utf-8')
print(len(countries), 'countries,', len(regions), 'regions,', out.stat().st_size // 1024, 'KB')
