// Packs src/app.html, the map libraries and the land data into dist/index.html,
// then adds the install files (manifest, icons, service worker) from public/.
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const mod = p => fs.readFileSync(path.join(__dirname, 'node_modules', p), 'utf8').trim();
const parts = {
  '/*LIBS*/': ['d3-array/dist/d3-array.min.js', 'd3-geo/dist/d3-geo.min.js', 'topojson-client/dist/topojson-client.min.js'].map(mod).join('\n'),
  '/*LAND110*/': mod('world-atlas/land-110m.json'),
  '/*LAND50*/': mod('world-atlas/land-50m.json'),
  '/*LABELS*/': fs.readFileSync(path.join(__dirname, 'src/labels.json'), 'utf8').trim(),
};
let html = fs.readFileSync(path.join(__dirname, 'src/app.html'), 'utf8');
for (const [mark, text] of Object.entries(parts)) {
  if (!html.includes(mark)) throw Error(`src/app.html is missing ${mark}`);
  html = html.replace(mark, () => text);
}
const notices = fs.readFileSync(path.join(__dirname, 'THIRD_PARTY_NOTICES.txt'), 'utf8').replace(/--+/g, '');
html = html.replace('<head>', () => `<head>\n<!--\n${notices}\n-->`);
fs.mkdirSync(path.join(__dirname, 'dist'), { recursive: true });
fs.writeFileSync(path.join(__dirname, 'dist/index.html'), html);

// The cache name changes whenever any shipped file does, so visitors get updates.
const pub = path.join(__dirname, 'public'), hash = crypto.createHash('sha256').update(html);
for (const f of fs.readdirSync(pub).sort()) hash.update(fs.readFileSync(path.join(pub, f)));
for (const f of fs.readdirSync(pub)) fs.copyFileSync(path.join(pub, f), path.join(__dirname, 'dist', f));
const sw = path.join(__dirname, 'dist/sw.js');
fs.writeFileSync(sw, fs.readFileSync(sw, 'utf8').replace('__VERSION__', hash.digest('hex').slice(0, 10)));
console.log(`dist/index.html ${(Buffer.byteLength(html) / 1024).toFixed(0)} KB`);
