const {Resvg} = require('@resvg/resvg-js');
const fs = require('fs');
const path = require('path');
const dir = path.join(__dirname, 'node_modules/flag-icons/flags/4x3/');
const outDir = path.join(__dirname, '..', 'flags');
fs.mkdirSync(outDir, {recursive: true});
for (const f of fs.readdirSync(dir)) {
  const svg = fs.readFileSync(dir + f);
  const png = new Resvg(svg, {fitTo: {mode: 'width', value: 800}}).render().asPng();
  fs.writeFileSync(path.join(outDir, f.replace('.svg', '.png')), png);
}
console.log('done');
