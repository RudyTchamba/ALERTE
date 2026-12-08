import {spawn,spawnSync} from 'node:child_process';
import {mkdir} from 'node:fs/promises';

const base='http://127.0.0.1:5173';
const token=process.env.ALERTE_CAPTURE_TOKEN;
if(!token) throw new Error('ALERTE_CAPTURE_TOKEN is required');
const wait=(ms)=>new Promise(r=>setTimeout(r,ms));
await mkdir(new URL('../out/',import.meta.url),{recursive:true});

function xdo(args){
  spawnSync('xdotool',args,{encoding:'utf8',env:{...process.env,DISPLAY:':1'}});
}

async function cdp(port){
  for(let i=0;i<80;i++){
    try{
      const page=(await(await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t=>t.type==='page');
      if(page){
        const ws=new WebSocket(page.webSocketDebuggerUrl);
        await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
        let id=0;const pending=new Map();
        ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.j(new Error(m.error.message)):p.r(m.result)}};
        const send=(method,params={})=>new Promise((r,j)=>{const n=++id;pending.set(n,{r,j});ws.send(JSON.stringify({id:n,method,params}))});
        await send('Page.enable');await send('Runtime.enable');
        await send('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:1,mobile:false});
        return {ws,send};
      }
    }catch{}
    await wait(250);
  }
  throw new Error(`CDP unavailable on ${port}`);
}

async function clickByHref(chrome,send,href){
  const result=await send('Runtime.evaluate',{returnByValue:true,expression:`(()=>{const e=[...document.querySelectorAll('a[href],button')].find(x=>(x.getAttribute('href')||x.textContent||'').includes(${JSON.stringify(href)}));if(!e)return null;const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()`});
  const p=result.result?.value;if(p&&p.x&&p.y){xdo(['mousemove','--sync',String(Math.round(p.x)),String(Math.round(p.y+32))]);await wait(220);xdo(['click','1']);await wait(800);}
}

async function record(name,port,output,stages){
  const profile=`/tmp/alerte-record-clean-${name}`;
  const chrome=spawn('google-chrome',[`--user-data-dir=${profile}`,'--display=:1','--no-sandbox','--disable-gpu','--disable-features=Translate','--start-maximized','--window-size=1920,1080',`--remote-debugging-port=${port}`,`${base}/access`],{stdio:'ignore',env:{...process.env,DISPLAY:':1'}});
  await wait(4000);
  const con=await cdp(port);
  await con.send('Runtime.evaluate',{expression:`sessionStorage.setItem('alerte.token',${JSON.stringify(token)});sessionStorage.setItem('alerte.role','auditor');sessionStorage.setItem('alerte.lang','en');location.href=${JSON.stringify(base+'/')}`});
  await wait(7000);
  const wins=spawnSync('xdotool',['search','--onlyvisible','--pid',String(chrome.pid)],{encoding:'utf8',env:{...process.env,DISPLAY:':1'}}).stdout.trim().split(/\s+/).filter(Boolean);
  for(const id of wins)xdo(['windowactivate','--sync',id]);
  xdo(['mousemove','--sync','960','540']);

  const ff=spawn('ffmpeg',['-y','-f','x11grab','-framerate','30','-video_size','1920x1048','-i',':1+0,32','-f','lavfi','-i','anullsrc=channel_layout=stereo:sample_rate=44100','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-shortest',new URL(`../out/${output}`,import.meta.url).pathname],{stdio:'inherit',env:{...process.env,DISPLAY:':1'}});
  await wait(2500);

  for(const stage of stages){
    for(const id of wins)xdo(['windowactivate','--sync',id]);
    await con.send('Page.navigate',{url:base+stage.path});
    await wait(stage.load||5000);
    for(const id of wins)xdo(['windowactivate','--sync',id]);
    await clickByHref(chrome,con.send,stage.hover||'');
    await wait(stage.seconds*1000||8000);
  }

  ff.kill('SIGINT');await wait(3000);con.ws.close();chrome.kill('SIGTERM');await wait(2000);
}

/* Cameroon capture already recorded separately.
await record('cameroon',9233,'cameroon-live-exercise-recording.mp4',[
 {path:'/',seconds:8,hover:'Prepare'},
 {path:'/studio/countries?tab=countries',seconds:7,hover:'Countries'},
 {path:'/studio/countries?tab=institutions',seconds:8,hover:'Institutions'},
 {path:'/studio/knowledge/01M81WX8806G2PAAZH44AZYRKY',seconds:10,hover:'Knowledge'},
 {path:'/studio/agents',seconds:8,hover:'Agents'},
 {path:'/studio/scenarios/01M81XDMY7PXKMF52D9YNQMVFX',seconds:12,hover:'Extrême-Nord'},
 {path:'/studio/exercises/01M83JQB606160N644EY9HEVHQ',seconds:12,hover:'EX-020'},
 {path:'/room/01M83JQB606160N644EY9HEVHQ',seconds:12,hover:'Room'},
 {path:'/gaps',seconds:10,hover:'Gaps'},
 {path:'/audit/01M83JQB606160N644EY9HEVHQ',seconds:12,hover:'Audit'}
]);
*/
await record('uae',9234,'uae-live-exercise-recording.mp4',[
 {path:'/',seconds:8,hover:'Prepare'},
 {path:'/studio/countries?tab=countries',seconds:7,hover:'Countries'},
 {path:'/studio/countries?tab=institutions',seconds:8,hover:'Institutions'},
 {path:'/studio/knowledge/01M965VTPP1M5HV12FDVFW20E8',seconds:10,hover:'Knowledge'},
 {path:'/studio/agents',seconds:8,hover:'Agents'},
 {path:'/studio/scenarios/01M965YA3G0DFJM7D4BC829PN8',seconds:12,hover:'BLACKOUT'},
 {path:'/studio/exercises/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12,hover:'EX-027'},
 {path:'/room/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12,hover:'Room'},
 {path:'/gaps',seconds:10,hover:'Gaps'},
 {path:'/audit/01M9663H8XFBAEGZT5Q6EGMN7V',seconds:12,hover:'Audit'}
]);
