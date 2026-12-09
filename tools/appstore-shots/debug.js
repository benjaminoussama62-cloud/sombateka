const puppeteer = require('puppeteer-core');
(async () => {
  const b = await puppeteer.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: 'new', args: ['--no-sandbox'],
  });
  const p = await b.newPage();
  p.on('console', m => console.log('[console]', m.text().slice(0, 160)));
  p.on('requestfailed', r => console.log('[FAIL]', r.url().slice(0, 130), r.failure() ? r.failure().errorText : ''));
  p.on('response', r => {
    const u = r.url();
    if (u.includes('font') || u.includes('gstatic') || u.includes('googleapis') || u.includes('assets'))
      console.log('[res]', r.status(), u.slice(0, 130));
  });
  await p.setViewport({ width: 430, height: 932 });
  await p.goto('https://sombatekaonline.com/#/main', { waitUntil: 'networkidle2', timeout: 90000 });
  await new Promise(r => setTimeout(r, 20000));
  await b.close();
})();
