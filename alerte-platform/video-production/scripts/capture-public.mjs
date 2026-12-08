import {spawn} from 'node:child_process';
import {mkdir, writeFile} from 'node:fs/promises';

const base = process.env.ALERTE_PUBLIC_URL || 'https://serfish-dixie-dimensionally.ngrok-free.dev';
const token = process.env.ALERTE_CAPTURE_TOKEN;
if (!token) throw new Error('ALERTE_CAPTURE_TOKEN is required');

const outRoot = new URL('../shared/assets/captures/', import.meta.url);
await mkdir(new URL('./cameroon-flood/', outRoot), {recursive:true});
await mkdir(new URL('./blackout-uae/', outRoot), {recursive:true});

const chrome = spawn('google-chrome', [
  '--headless=new','--no-sandbox','--disable-gpu','--remote-debugging-port=9222',
  '--user-data-dir=/tmp/alerte-capture-profile','--window-size=1920,1080',
  `${base}/access`
], {stdio:'ignore'});

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
for (let i=0;i<40;i++) {
  try { const r=await fetch('http://127.0.0.1:9222/json'); if (r.ok) break; } catch {}
  await wait(250);
}

const targets = await (await fetch('http://127.0.0.1:9222/json')).json();
const page = targets.find((t) => t.type === 'page');
if (!page) throw new Error('Chrome page target not found');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((resolve,reject) => {ws.onopen=resolve; ws.onerror=reject;});
let id=0;
const pending=new Map();
ws.onmessage=(event)=>{const m=JSON.parse(event.data); if(m.id&&pending.has(m.id)){const {resolve,reject}=pending.get(m.id); pending.delete(m.id); m.error?reject(new Error(m.error.message)):resolve(m.result);}};
const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id; pending.set(n,{resolve,reject}); ws.send(JSON.stringify({id:n,method,params}));});

await send('Runtime.enable');
await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:1,mobile:false});
await send('Runtime.evaluate',{expression:`sessionStorage.setItem('alerte.token', ${JSON.stringify(token)}); sessionStorage.setItem('alerte.role','auditor'); sessionStorage.setItem('alerte.lang','en'); location.href=${JSON.stringify(base+'/')}`});
await wait(7000);

const captures = [
  ['cameroon-flood','01-workspace.png','/'],
  ['cameroon-flood','02-institutions.png','/studio/countries'],
  ['cameroon-flood','03-knowledge-base.png','/studio/knowledge/01M81WX8806G2PAAZH44AZYRKY'],
  ['cameroon-flood','05-cameroon-scenario.png','/studio/scenarios/01M81XDMY7PXKMF52D9YNQMVFX'],
  ['cameroon-flood','06-exercise-run.png','/studio/exercises/01M83JQB606160N644EY9HEVHQ'],
  ['blackout-uae','01-workspace.png','/'],
  ['blackout-uae','02-uae-institutions.png','/studio/countries'],
  ['blackout-uae','03-corpus-coverage.png','/studio/knowledge/01M965VTPP1M5HV12FDVFW20E8'],
  ['blackout-uae','05-blackout-scenario.png','/studio/scenarios/01M965YA3G0DFJM7D4BC829PN8'],
  ['blackout-uae','06-exercise-run.png','/studio/exercises/01M9663H8XFBAEGZT5Q6EGMN7V'],
];

for (const [folder,name,path] of captures) {
  await send('Page.navigate',{url:base+path});
  await wait(9000);
  await send('Runtime.evaluate',{expression:'window.scrollTo(0,0); document.documentElement.lang="en";'});
  const {data}=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
  const file=new URL(`./${folder}/${name}`,outRoot);
  await writeFile(file,Buffer.from(data,'base64'));
  console.log(file.pathname);
}

ws.close();
chrome.kill('SIGTERM');
