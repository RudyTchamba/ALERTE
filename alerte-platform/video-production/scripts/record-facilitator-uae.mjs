import {spawn,spawnSync} from 'node:child_process';

const base='http://127.0.0.1:5173';
const token=process.env.ALERTE_TOKEN; // jeton fourni par l'environnement, jamais écrit dans le code
const wait=(ms)=>new Promise(r=>setTimeout(r,ms));

function xdo(args){spawnSync('xdotool',args,{encoding:'utf8',env:{...process.env,DISPLAY:':1'}})}

async function connect(port){
  for(let i=0;i<160;i++){
    try{
      const targets=await(await fetch(`http://127.0.0.1:${port}/json`)).json();
      const page=targets.find(t=>t.type==='page');
      if(page){
        const ws=new WebSocket(page.webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
        let id=0;const pending=new Map();
        ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.j(new Error(m.error.message)):p.r(m.result)}};
        const send=(method,params={})=>new Promise((r,j)=>{const n=++id;pending.set(n,{r,j});ws.send(JSON.stringify({id:n,method,params}))});
        await send('Page.enable');await send('Runtime.enable');await send('Emulation.setDeviceMetricsOverride',{width:1920,height:1048,deviceScaleFactor:1,mobile:false});
        return {ws,send};
      }
    }catch{}
    await wait(250);
  }
  throw new Error('Chrome CDP unavailable');
}

async function clickText(send,text,timeout=6000){
  const result=await send('Runtime.evaluate',{awaitPromise:true,returnByValue:true,expression:`(()=>{const needle=${JSON.stringify(text)};const els=[...document.querySelectorAll('a,button,[role=tab]')];const e=els.find(x=>(x.textContent||'').trim().toLowerCase().includes(needle.toLowerCase()));if(!e)return null;const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()`});
  const p=result?.result?.value;if(!p)return false;
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:p.x,y:p.y});await wait(180);
  await send('Input.dispatchMouseEvent',{type:'mousePressed',x:p.x,y:p.y,button:'left',clickCount:1});
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:p.x,y:p.y,button:'left',clickCount:1});
  await wait(timeout);return true;
}

const port=9244;
const chrome=spawn('google-chrome',[`--user-data-dir=/tmp/alerte-facilitator-uae`,'--display=:1','--no-sandbox','--disable-gpu','--disable-features=Translate','--start-maximized','--window-size=1920,1080',`--remote-debugging-port=${port}`,`${base}/access`],{stdio:'ignore',env:{...process.env,DISPLAY:':1'}});
await wait(5000);
const cdp=await connect(port);
await cdp.send('Runtime.evaluate',{expression:`sessionStorage.setItem('alerte.token',${JSON.stringify(token)});sessionStorage.setItem('alerte.role','facilitator');sessionStorage.setItem('alerte.lang','en');location.href=${JSON.stringify(base+'/')}`});
await wait(7000);

const wins=spawnSync('xdotool',['search','--onlyvisible','--pid',String(chrome.pid)],{encoding:'utf8',env:{...process.env,DISPLAY:':1'}}).stdout.trim().split(/\s+/).filter(Boolean);
for(const id of wins)xdo(['windowactivate','--sync',id]);

const out='/home/pharaminus/Documents/AI4GOOD_HACK/alerte/ALERTE/alerte-platform/video-production/out/uae-live-exercise-recording.mp4';
const ff=spawn('ffmpeg',['-y','-f','x11grab','-framerate','30','-video_size','1920x1048','-i',':1+0,32','-f','lavfi','-i','anullsrc=channel_layout=stereo:sample_rate=44100','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-shortest',out],{stdio:'inherit',env:{...process.env,DISPLAY:':1'}});
await wait(2500);

for(const id of wins)xdo(['windowactivate','--sync',id]);
await wait(8000);
await clickText(cdp.send,'Prepare',5000);
await wait(7000);
await clickText(cdp.send,'Countries',5000);
await wait(7000);
await clickText(cdp.send,'Institutions',5000);
await wait(8000);
await clickText(cdp.send,'Knowledge',5000);
await cdp.send('Page.navigate',{url:`${base}/studio/knowledge/01M965VTPP1M5HV12FDVFW20E8`});await wait(10000);
await clickText(cdp.send,'Agents',5000);await wait(8000);
await clickText(cdp.send,'Scenarios',5000);await wait(5000);
await cdp.send('Page.navigate',{url:`${base}/studio/scenarios/01M965YA3G0DFJM7D4BC829PN8`});await wait(12000);
await clickText(cdp.send,'Exercises',5000);await wait(5000);
await cdp.send('Page.navigate',{url:`${base}/studio/exercises/01M9663H8XFBAEGZT5Q6EGMN7V`});await wait(12000);
await cdp.send('Page.navigate',{url:`${base}/room/01M9663H8XFBAEGZT5Q6EGMN7V`});await wait(12000);
await clickText(cdp.send,'Gaps',5000);await wait(10000);
await cdp.send('Page.navigate',{url:`${base}/audit/01M9663H8XFBAEGZT5Q6EGMN7V`});await wait(12000);

ff.kill('SIGINT');await wait(3000);cdp.ws.close();chrome.kill('SIGTERM');await wait(2000);
console.log(out);
