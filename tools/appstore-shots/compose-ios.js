// Phase 2 — composition marketing : mockup iPhone + titres, 1290×2796 & 1284×2778
const puppeteer = require('puppeteer-core');
const path = require('path');
const fs = require('fs');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const OUT67 = path.join(__dirname, 'out-6.7');
const OUT65 = path.join(__dirname, 'out-6.5');
[OUT67, OUT65].forEach(d => fs.mkdirSync(d, { recursive: true }));

const SLIDES = [
  { img: 'home',     f: 'raw-ios/home.jpg',   h: 'Achetez & vendez<br>en <span class="accent">toute confiance</span>', s: 'Paiement séquestre — zéro arnaque' },
  { img: 'pro',      f: 'raw-ios/pro.jpg',    h: 'Des boutiques<br><span class="accent">certifiées</span>',               s: 'Vendeurs vérifiés, qualité contrôlée' },
  { img: 'search',   f: 'raw-ios/search.jpg', h: 'Trouvez tout,<br>partout en <span class="accent2">RDC</span>',          s: 'Catégories, filtres et recherche par photo' },
  { img: 'publish',  f: 'raw/publish.png',    h: 'Vendez en<br><span class="accent">quelques minutes</span>',              s: 'Votre boutique, votre tableau de bord' },
  { img: 'messages', f: 'raw/messages.png',   h: 'Discutez<br>en <span class="accent2">direct</span>',                    s: 'Messagerie intégrée, acheteurs et vendeurs' },
];

(async () => {
  const browser = await puppeteer.launch({
    executablePath: CHROME, headless: 'new', args: ['--no-sandbox', '--allow-file-access-from-files'],
  });
  const page = await browser.newPage();

  for (const [dir, w, h] of [[OUT67, 1290, 2796], [OUT65, 1284, 2778]]) {
    await page.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
    for (const s of SLIDES) {
      const url = 'file:///' + path.join(__dirname, 'template.html').replace(/\\/g, '/') +
        `?f=${encodeURIComponent(s.f)}&h=${encodeURIComponent(s.h)}&s=${encodeURIComponent(s.s)}`;
      await page.goto(url, { waitUntil: 'networkidle0', timeout: 30000 });
      await new Promise(r => setTimeout(r, 1200));
      const file = path.join(dir, `${s.img}.png`);
      await page.screenshot({ path: file });
      console.log('OK', path.basename(dir), s.img);
    }
  }
  await browser.close();
})();
