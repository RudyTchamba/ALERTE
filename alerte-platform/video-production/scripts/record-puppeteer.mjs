import puppeteer from 'puppeteer-core';
import {spawn,spawnSync} from 'node:child_process';
import {mkdir} from 'node:fs/promises';

const token=process.env.ALERTE_TOKEN; // jeton fourni par l'environnement, jamais écrit dans le code
const base='http://127.0.0.1:5173';
const wait=(ms)=>new Promise(r=>setTimeout(r,ms));
await mkdir(new URL('../out/',import.meta.url),{recursive:true});

const browser=await puppeteer.launch({
  headless:false,
  executablePath:'/usr/bin/google-chrome',
  userDataDir:'/tmp/alerte-puppeteer-facilitator',
  args:['--no-sandbox','--disable-gpu','--start-maximized','--window-size=1920,1080','--disable-features=Translate'],
  defaultViewport:{width:1920,height:1048},
  env:{...process.env,DISPLAY:':1'}
});

const page=(await browser.pages())[0];
await page.goto(`${base}/access`,{waitUntil:'networkidle2',timeout:30000});

const tokenInput=await page.waitForSelector('input[name="token"]',{visible:true,timeout:10000});
await tokenInput.click({clickCount:3});
await page.keyboard.type(token,{delay:18});
await wait(400);

const signIn=await page.waitForSelector('button[type="submit"]',{visible:true,timeout:10000});
await signIn.click();
await page.waitForFunction(()=>location.pathname!=='/access',{timeout:15000}).catch(()=>{});
await wait(5000);

if(page.url().includes('/access')) throw new Error(`Facilitator sign-in failed: ${page.url()}`);

const pid=browser.process()?.pid;
if(pid){
  const ids=spawnSync('xdotool',['search','--onlyvisible','--pid',String(pid)],{encoding:'utf8',env:{...process.env,DISPLAY:':1'}}).stdout.trim().split(/\s+/).filter(Boolean);
  for(const id of ids) spawnSync('xdotool',['windowactivate','--sync',id],{encoding:'utf8',env:{...process.env,DISPLAY:':1'}});
}

const out=new URL('../out/uae-live-puppeteer-facilitator.mp4',import.meta.url).pathname;
const ff=spawn('ffmpeg',['-y','-f','x11grab','-framerate','30','-video_size','1920x1048','-i',':1+0,32','-f','lavfi','-i','anullsrc=channel_layout=stereo:sample_rate=44100','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-shortest',out],{stdio:'inherit',env:{...process.env,DISPLAY:':1'}});
await wait(2500);

async function navigate(path,label,seconds=7000){
  await page.goto(`${base}${path}`,{waitUntil:'networkidle2',timeout:30000}).catch(()=>{});
  if(label){
    try{
      const locator=page.locator(`::-p-text(${label})`).first();
      await locator.hover().catch(()=>{});
    }catch{}
  }
  await wait(seconds);
}

await navigate('/','Prepare',8000);
await navigate('/studio/countries?tab=countries','Countries',8000);
await navigate('/studio/countries?tab=institutions','Institutions',9000);
await navigate('/studio/knowledge/01M965VTPP1M5HV12FDVFW20E8','Knowledge',10000);
await navigate('/studio/agents','Agents',8000);
await navigate('/studio/scenarios/01M965YA3G0DFJM7D4BC829PN8','BLACKOUT',12000);
await navigate('/studio/exercises/01M9663H8XFBAEGZT5Q6EGMN7V','EX-027',12000);
await navigate('/room/01M9663H8XFBAEGZT5Q6EGMN7V','Room',12000);
await navigate('/gaps','Gaps',10000);
await navigate('/audit/01M9663H8XFBAEGZT5Q6EGMN7V','Audit',12000);

await page.screenshot({path:new URL('../out/uae-live-puppeteer-facilitator-final.png',import.meta.url).pathname,fullPage:false});
ff.kill('SIGINT');await wait(3000);await browser.close();
console.log(out);
