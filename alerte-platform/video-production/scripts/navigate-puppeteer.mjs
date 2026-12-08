import puppeteer from 'puppeteer-core';

const base = 'http://127.0.0.1:5173';
const token = process.env.ALERTE_TOKEN; // jeton fourni par l'environnement, jamais écrit dans le code
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const browser = await puppeteer.launch({
  headless: false,
  executablePath: '/usr/bin/google-chrome',
  userDataDir: '/tmp/alerte-puppeteer-navigation',
  args: ['--no-sandbox', '--disable-gpu', '--start-maximized', '--window-size=1920,1080', '--disable-features=Translate'],
  defaultViewport: {width: 1920, height: 1048},
  env: {...process.env, DISPLAY: ':1'}
});

const page = (await browser.pages())[0];
await page.goto(`${base}/access`, {waitUntil: 'networkidle2', timeout: 30000});

await page.waitForSelector('input[name="token"]', {visible: true, timeout: 15000});
await page.click('input[name="token"]', {clickCount: 3});
await page.keyboard.type(token, {delay: 12});
await page.waitForSelector('button[type="submit"]', {visible: true, timeout: 10000});
await Promise.all([
  page.click('button[type="submit"]'),
  page.waitForNavigation({waitUntil: 'networkidle2', timeout: 30000}).catch(() => null)
]);

await wait(5000);
if (page.url().includes('/access')) {
  throw new Error(`Sign-in did not leave /access: ${page.url()}`);
}

async function clickLink(href, fallbackText) {
  const found = await page.evaluate(({href, fallbackText}) => {
    const exact = [...document.querySelectorAll('a[href]')].find((a) => a.getAttribute('href') === href);
    const partial = [...document.querySelectorAll('a[href],button')].find((e) => (e.textContent || '').trim().toLowerCase().includes((fallbackText || '').toLowerCase()));
    const el = exact || partial;
    if (!el) return false;
    el.scrollIntoView({block:'center'});
    el.click();
    return true;
  }, {href, fallbackText});
  if (!found) throw new Error(`Could not find navigation link: ${fallbackText || href}`);
  await wait(3000);
}

async function openRoute(href, label, tab) {
  await page.goto(`${base}${href}`, {waitUntil: 'networkidle2', timeout: 30000}).catch(() => null);
  await wait(3000);
  if (tab) {
    const clicked = await page.evaluate((tabName) => {
      const el = [...document.querySelectorAll('button,[role="tab"]')].find((e) => (e.textContent || '').trim().toLowerCase().includes(tabName.toLowerCase()));
      if (!el) return false;
      el.click();
      return true;
    }, tab);
    await wait(clicked ? 4000 : 1500);
  }
  console.log(`Navigated: ${page.url()}${label ? ` — ${label}` : ''}`);
}

await openRoute('/', 'Overview');
await openRoute('/studio/countries?tab=countries', 'Countries', 'Countries');
await openRoute('/studio/countries?tab=institutions', 'Institutions', 'Institutions');
await openRoute('/studio/countries?tab=mandates', 'Mandates', 'Mandates');
await openRoute('/studio/knowledge', 'Knowledge');
await openRoute('/studio/knowledge/01M965VTPP1M5HV12FDVFW20E8', 'UAE corpus');
await openRoute('/studio/agents', 'Agents');
await openRoute('/studio/scenarios', 'Scenarios');
await openRoute('/studio/scenarios/01M965YA3G0DFJM7D4BC829PN8', 'BLACKOUT UAE');
await openRoute('/studio/exercises', 'Exercises');
await openRoute('/studio/exercises/01M9663H8XFBAEGZT5Q6EGMN7V', 'EX-027');
await openRoute('/room/01M9663H8XFBAEGZT5Q6EGMN7V', 'Exercise room');
await openRoute('/gaps', 'Gaps');
await openRoute('/audit/01M9663H8XFBAEGZT5Q6EGMN7V', 'Audit');

console.log(`Navigation complete. Browser remains open at ${page.url()}`);
await new Promise(() => {});
