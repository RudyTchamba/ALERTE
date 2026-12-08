import {spawn,spawnSync} from 'node:child_process';
import {mkdir} from 'node:fs/promises';

const base = process.env.ALERTE_PUBLIC_URL || 'https://serfish-dixie-dimensionally.ngrok-free.dev';
const token = process.env.ALERTE_CAPTURE_TOKEN;
if (!token) throw new Error('ALERTE_CAPTURE_TOKEN is required');

await mkdir(new URL('../out/', import.meta.url), {recursive:true});

const wait=(ms)=>new Promise(r=>setTimeout(r,ms));

async function connectCDP(port) {
  for(let i=0;i<80;i++){
    try {
      const targets=await (await fetch(`http://127.0.0.1:${port}/json`)).json();
      const page=targets.find(t=>t.type==='page');
      if(page){
        const ws=new WebSocket(page.webSocketDebuggerUrl);
        await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject});
        let id=0; const pending=new Map();
        ws.onmessage=(event)=>{const m=JSON.parse(event.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(new Error(m.error.message)):p.resolve(m.result)}};
        const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}))});
        await send('Runtime.enable'); await send('Page.enable');
        await send('Network.enable');
        await send('Network.setExtraHTTPHeaders',{headers:{
          'ngrok-skip-browser-warning':'true',
          'Accept':'application/json,text/html,*/*'
        }});
        await send('Page.bringToFront');
        await send('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:1,mobile:false});
        return {ws,send};
      }
    }catch{}
    await wait(250);
  }
  throw new Error(`Chrome CDP not ready on port ${port}`);
}

const activateChrome=(pid)=>{
  let ids='';
  const r=spawnSync('xdotool',['search','--onlyvisible','--pid',String(pid)],{encoding:'utf8',env:{...process.env,DISPLAY:':1'}});
  ids=(r.stdout||'').trim();
  if(!ids){
    const n=spawnSync('xdotool',['search','--onlyvisible','--name','ALERTE|Stress-test|Institutional crisis'],{encoding:'utf8',env:{...process.env,DISPLAY:':1'}});
    ids=(n.stdout||'').trim();
  }
  for(const id of ids.split(/\s+/).filter(Boolean)){
    spawnSync('xdotool',['windowactivate','--sync',id],{encoding:'utf8',env:{...process.env,DISPLAY:':1'}});
  }
};

async function recordOne(name,port,output,stages){
  const profile=`/tmp/alerte-live-record-${name}`;
  const chrome=spawn('google-chrome',[
    `--user-data-dir=${profile}`,'--display=:1','--no-sandbox','--disable-gpu',
    '--disable-features=Translate','--start-maximized','--window-size=1920,1080',
    `--remote-debugging-port=${port}`,`${base}/access`
  ],{stdio:'ignore',env:{...process.env,DISPLAY:':1'}});

  await wait(4000);
  activateChrome(chrome.pid);
  const cdp=await connectCDP(port);
  await cdp.send('Runtime.evaluate',{expression:`sessionStorage.setItem('alerte.token',${JSON.stringify(token)});sessionStorage.setItem('alerte.role','auditor');sessionStorage.setItem('alerte.lang','en');location.href=${JSON.stringify(base+'/')}`});
  await cdp.send('Page.bringToFront');
  await wait(5000);

  const outUrl=new URL(`../out/${output}`,import.meta.url).pathname;
  const ffmpeg=spawn('ffmpeg',[
    '-y','-f','x11grab','-framerate','30','-video_size','1920x1080','-i',':1',
    '-f','lavfi','-i','anullsrc=channel_layout=stereo:sample_rate=44100',
    '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',
    '-c:a','aac','-b:a','128k','-shortest',outUrl
  ],{stdio:'inherit',env:{...process.env,DISPLAY:':1'}});

  await wait(3000);
  for(const stage of stages){
    activateChrome(chrome.pid);
    await cdp.send('Page.navigate',{url:base+stage.path});
    await cdp.send('Page.bringToFront');
    await wait(stage.seconds*1000||8000);
  }

  ffmpeg.kill('SIGINT');
  await wait(3000);
  cdp.ws.close();
  chrome.kill('SIGTERM');
  await wait(2000);
  console.log(outUrl);
}

await recordOne('cameroon',9223,'cameroon-live-exercise-recording.mp4',[
  {path:'/',seconds:8},
  {path:'/studio/countries?tab=countries',seconds:7},
  {path:'/studio/countries?tab=institutions',seconds:8},
  {path:'/studio/knowledge/01M81WX8806G2PAAZH44AZYRKY',seconds:9},
  {path:'/studio/agents',seconds:8},
  {path:'/studio/scenarios/01M81XDMY7PXKMF52D9YNQMVFX',seconds:10},
  {path:'/studio/exercises/01M83JQB606160N644EY9HEVHQ',seconds:12},
  {path:'/room/01M83JQB606160N644EY9HEVHQ',seconds:12},
  {path:'/gaps',seconds:10},
  {path:'/audit/01M83JQB606160N644EY9HEVHQ',seconds:12},
]);

await recordOne('uae',9224,'uae-live-exercise-recording.mp4',[
  {path:'/',seconds:8},
  {path:'/studio/countries?tab=countries',seconds:7},
  {path:'/studio/countries?tab=institutions',seconds:8},
  {path:'/studio/knowledge/01M965VTPP1M5HV12FDVFW20E8',seconds:9},
  {path:'/studio/agents',seconds:8},
  {path:'/studio/scenarios/01M965YA3G0DFJM7D4BC829PN8',seconds:10},
  {path:'/studio/exercises/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12},
  {path:'/room/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12},
  {path:'/gaps',seconds:10},
  {path:'/audit/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12},
]);
