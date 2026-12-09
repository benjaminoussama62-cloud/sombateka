// Bannieres marketing SombaTeka style TALA — header 3840x1646 + search 3840x2560 + 1920x1280
const puppeteer = require('puppeteer-core');
const path = require('path');
const fs = require('fs');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const OUT = path.join(__dirname, 'out-banners');
fs.mkdirSync(OUT, { recursive: true });

const SHOTS = [
  {
    file: 'header_3840x1646.png', w: 3840, h: 1646,
    tl: 'Acheter <span class="dot">&middot;</span> Vendre <span class="dot">&middot;</span> En confiance',
    st: 'LA MARKETPLACE CONGOLAISE', img: 'raw-ios/home.jpg',
  },
  {
    file: 'search_3840x2560.png', w: 3840, h: 2560,
    tl: 'La marketplace congolaise',
    st: 'SOMBATEKAONLINE.COM', img: 'raw-ios/search.jpg',
  },
  {
    file: 'search_1920x1280.png', w: 1920, h: 1280,
    tl: 'La marketplace congolaise',
    st: 'SOMBATEKAONLINE.COM', img: 'raw-ios/search.jpg',
  },
];

(async () => {
  const browser = await puppeteer.launch({
    executablePath: CHROME, headless: 'new', args: ['--no-sandbox', '--allow-file-access-from-files'],
  });
  const page = await browser.newPage();
  for (const s of SHOTS) {
    await page.setViewport({ width: s.w, height: s.h, deviceScaleFactor: 1 });
    const url = 'file:///' + path.join(__dirname, 'banner.html').replace(/\\/g, '/') +
      `?f=${encodeURIComponent(s.img)}&tl=${encodeURIComponent(s.tl)}&st=${encodeURIComponent(s.st)}`;
    await page.goto(url, { waitUntil: 'networkidle0', timeout: 30000 });
    await new Promise(r => setTimeout(r, 1000));
    await page.screenshot({ path: path.join(OUT, s.file) });
    console.log('OK', s.file);
  }
  await browser.close();
})();
