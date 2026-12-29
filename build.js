// Packs src/app.html, the map libraries and the land data into dist/index.html.
const fs = require('fs'), path = require('path');
const mod = p => fs.readFileSync(path.join(__dirname, 'node_modules', p), 'utf8').trim();
const parts = {
  '/*LIBS*/': ['d3-array/dist/d3-array.min.js', 'd3-geo/dist/d3-geo.min.js', 'topojson-client/dist/topojson-client.min.js'].map(mod).join('\n'),
  '/*LAND110*/': mod('world-atlas/land-110m.json'),
  '/*LAND50*/': mod('world-atlas/land-50m.json'),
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
console.log(`dist/index.html ${(Buffer.byteLength(html) / 1024).toFixed(0)} KB`);
