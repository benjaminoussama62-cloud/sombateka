// Phase 1 — captures brutes du PWA SombaTeka (routes réelles, viewport iPhone)
const puppeteer = require('puppeteer-core');
const path = require('path');
const fs = require('fs');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const BASE = 'https://sombatekaonline.com';
const OUT = path.join(__dirname, 'raw');
fs.mkdirSync(OUT, { recursive: true });

// Routes hash Flutter — on vise les écrans publics/convaincants
const SHOTS = [
  { name: 'home',     url: `${BASE}/#/main`,          wait: 25000 },
  { name: 'detail',   url: `${BASE}/#/detail?id=16`,  wait: 25000 },
  { name: 'search',   url: `${BASE}/#/search`,        wait: 25000 },
  { name: 'publish',  url: `${BASE}/#/publish`,       wait: 20000 },
  { name: 'messages', url: `${BASE}/#/messages`,      wait: 20000 },
];

(async () => {
  const browser = await puppeteer.launch({
    executablePath: CHROME,
    headless: 'new',
    args: ['--no-sandbox', '--disable-gpu', '--force-device-scale-factor=2'],
  });
  const page = await browser.newPage();
  // iPhone 14/15 Pro — viewport logique, DSR 2 → 860×1864 px
  await page.setViewport({ width: 430, height: 932, deviceScaleFactor: 2 });
  await page.setUserAgent(
    'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
  );

  for (const s of SHOTS) {
    try {
      await page.goto(s.url, { waitUntil: 'networkidle2', timeout: 90000 });
      // Attendre que Flutter monte sa vue
      await page.waitForSelector('flutter-view, flt-glass-pane', { timeout: 30000 }).catch(() => {});
      await new Promise(r => setTimeout(r, s.wait));
      // Fermer le popup "Télécharger dans l'App Store" (X en haut à droite de la carte)
      await page.keyboard.press('Escape').catch(() => {});
      await page.mouse.click(371, 270).catch(() => {});
      await new Promise(r => setTimeout(r, 1500));
      await page.mouse.click(371, 270).catch(() => {});
      await new Promise(r => setTimeout(r, 1500));
      // Scroll léger pour déclencher le lazy-load + attente fonts
      await page.evaluate(() => window.scrollBy(0, 320));
      await new Promise(r => setTimeout(r, 4000));
      await page.evaluate(() => window.scrollBy(0, -320));
      await new Promise(r => setTimeout(r, 5000));
      const file = path.join(OUT, `${s.name}.png`);
      await page.screenshot({ path: file });
      console.log('OK', s.name, '->', file);
    } catch (e) {
      console.log('FAIL', s.name, e.message.split('\n')[0]);
    }
  }
  await browser.close();
})();
