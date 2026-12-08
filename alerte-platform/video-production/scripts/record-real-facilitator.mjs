import {spawn,spawnSync} from 'node:child_process';

const base='http://127.0.0.1:5173';
const token=process.env.ALERTE_TOKEN; // jeton fourni par l'environnement, jamais écrit dans le code
const wait=(ms)=>new Promise(r=>setTimeout(r,ms));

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
  throw new Error(`CDP unavailable on ${port}`);
}

async function rect(send,selector){
  const r=await send('Runtime.evaluate',{returnByValue:true,expression:`(()=>{const e=document.querySelector(${JSON.stringify(selector)});if(!e)return null;const x=e.getBoundingClientRect();return{x:x.left+x.width/2,y:x.top+x.height/2}})()`});
  return r.result?.value||null;
}

async function clickText(send,text,timeout=4000){
  const r=await send('Runtime.evaluate',{returnByValue:true,expression:`(()=>{const needle=${JSON.stringify(text)};const e=[...document.querySelectorAll('a,button,[role=tab]')].find(x=>(x.textContent||'').trim().toLowerCase().includes(needle.toLowerCase()));if(!e)return null;const x=e.getBoundingClientRect();return{x:x.left+x.width/2,y:x.top+x.height/2}})()`});
  const p=r.result?.value;if(!p)return false;
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:p.x,y:p.y});await wait(150);
  await send('Input.dispatchMouseEvent',{type:'mousePressed',x:p.x,y:p.y,button:'left',clickCount:1});
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:p.x,y:p.y,button:'left',clickCount:1});await wait(timeout);return true;
}

async function record(name,port,output,scenes){
  const chrome=spawn('google-chrome',[`--user-data-dir=/tmp/alerte-real-${name}`,'--display=:1','--no-sandbox','--disable-gpu','--disable-features=Translate','--start-maximized','--window-size=1920,1080',`--remote-debugging-port=${port}`,`${base}/access`],{stdio:'ignore',env:{...process.env,DISPLAY:':1'}});
  await wait(5000);const cdp=await connect(port);
  await wait(3000);
  const input=await rect(cdp.send,'input[name=token]');
  if(input){
    await cdp.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:input.x,y:input.y});
    await cdp.send('Input.dispatchMouseEvent',{type:'mousePressed',x:input.x,y:input.y,button:'left',clickCount:1});
    await cdp.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:input.x,y:input.y,button:'left',clickCount:1});
    await cdp.send('Input.insertText',{text:token});await wait(500);
  }
  await clickText(cdp.send,'Sign in',8000);
  const location=await cdp.send('Runtime.evaluate',{returnByValue:true,expression:'location.pathname'});
  const path=location.result?.value||'';
  if(path.includes('/access')) throw new Error(`Sign-in failed for ${name}: ${path}`);

  const wins=spawnSync('xdotool',['search','--onlyvisible','--pid',String(chrome.pid)],{encoding:'utf8',env:{...process.env,DISPLAY:':1'}}).stdout.trim().split(/\s+/).filter(Boolean);
  for(const id of wins)spawnSync('xdotool',['windowactivate','--sync',id],{env:{...process.env,DISPLAY:':1'}});

  const out=`/home/pharaminus/Documents/AI4GOOD_HACK/alerte/ALERTE/alerte-platform/video-production/out/${output}`;
  const ff=spawn('ffmpeg',['-y','-f','x11grab','-framerate','30','-video_size','1920x1048','-i',':1+0,32','-f','lavfi','-i','anullsrc=channel_layout=stereo:sample_rate=44100','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-shortest',out],{stdio:'inherit',env:{...process.env,DISPLAY:':1'}});
  await wait(2500);

  for(const scene of scenes){
    await cdp.send('Page.navigate',{url:base+scene.path});await wait(scene.load||7000);
    for(const id of wins)spawnSync('xdotool',['windowactivate','--sync',id],{env:{...process.env,DISPLAY:':1'}});
    if(scene.click) await clickText(cdp.send,scene.click,4000);
    await wait(scene.seconds*1000||7000);
  }

  ff.kill('SIGINT');await wait(3000);cdp.ws.close();chrome.kill('SIGTERM');await wait(2000);console.log(out);
}

await record('uae',9254,'uae-live-exercise-recording.mp4',[
  {path:'/',seconds:8},
  {path:'/studio/countries?tab=countries',seconds:8,click:'Countries'},
  {path:'/studio/countries?tab=institutions',seconds:8,click:'Institutions'},
  {path:'/studio/knowledge/01M965VTPP1M5HV12FDVFW20E8',seconds:10},
  {path:'/studio/agents',seconds:8},
  {path:'/studio/scenarios/01M965YA3G0DFJM7D4BC829PN8',seconds:12},
  {path:'/studio/exercises/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12},
  {path:'/room/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12},
  {path:'/gaps',seconds:10},
  {path:'/audit/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12}
]);
