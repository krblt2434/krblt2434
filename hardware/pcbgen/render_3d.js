// hardware/3d/index.html görüntüleyicisinden PNG render'lar alır.
// Kullanım: node render_3d.js <3d klasörü> <çıktı klasörü>
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const dir = path.resolve(process.argv[2]);
const out = path.resolve(process.argv[3]);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png',
                '.glb': 'model/gltf-binary' };

const server = http.createServer((req, res) => {
  const p = path.join(dir, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(dir) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) {
    const idx = path.join(dir, 'index.html');
    if (req.url === '/') { res.writeHead(200, { 'Content-Type': 'text/html' }); return fs.createReadStream(idx).pipe(res); }
    res.writeHead(404); return res.end();
  }
  res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});

server.listen(0, async () => {
  const port = server.address().port;
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1100 }, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error') console.error('konsol:', m.text()); });
  await page.goto(`http://127.0.0.1:${port}/`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 180000 });
  await page.evaluate(() => document.getElementById('ui').style.display = 'none');
  await page.evaluate(() => document.getElementById('status').style.display = 'none');
  for (const v of ['iso', 'top', 'bottom']) {
    await page.evaluate((v) => window.setView(v), v);
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(out, `tulpar_3d_${v}.png`) });
    console.log('yazıldı', v);
  }
  await browser.close();
  server.close();
});
