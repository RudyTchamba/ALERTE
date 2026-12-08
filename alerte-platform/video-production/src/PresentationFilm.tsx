import React from 'react';
import {AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

const C = {
  ink:'#07131A', panel:'#0B202A', teal:'#52D6C7', cyan:'#83CBE4', amber:'#F1B45B', white:'#F4F7F6', muted:'#9CB2BA'
};

const fade=(f:number,a:number,b:number)=>interpolate(f,[a,b],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});

export type FilmProps={title:string;accent?:string;folder:'cameroon-flood'|'blackout-uae';kind:'cameroon'|'uae';};

function Header({eyebrow,title,sub,accent}: {eyebrow:string,title:string,sub:string,accent:string}){
  return <div style={{position:'absolute',left:110,top:90,width:920}}>
    <div style={{fontSize:18,letterSpacing:'7px',textTransform:'uppercase',color:accent}}>{eyebrow}</div>
    <div style={{fontSize:72,lineHeight:1.02,fontWeight:750,letterSpacing:'-2.5px',marginTop:22}}>{title}</div>
    <div style={{fontSize:26,lineHeight:1.35,color:C.muted,maxWidth:820,marginTop:24}}>{sub}</div>
  </div>
}

function Disclaimer(){return <div style={{position:'absolute',left:110,bottom:72,padding:'13px 18px',borderLeft:`4px solid ${C.amber}`,background:'rgba(4,12,16,.88)',fontSize:17,letterSpacing:'2px',fontWeight:700}}>FICTIONAL EXERCISE · NOT A REAL ALERT OR INCIDENT</div>}

function Network({accent,uae}:{accent:string,uae:boolean}){
  const nodes=uae
    ? ['CBUAE','BANK','CSC','TDRA','NCEMA','DFSA','FSRA','MOF','UAEDO']
    : ['MET','DPC','OPS','CTD','MED','LOCAL','TELCO','MINSANTE','MEDIA'];
  return <div style={{position:'absolute',right:85,top:150,width:760,height:700}}>{nodes.map((n,i)=>{
    const x=70+(i%3)*310+(i===1?35:0), y=70+Math.floor(i/3)*210+(i%2)*25;
    return <div key={n} style={{position:'absolute',left:x,top:y,width:210,height:92,border:'1px solid rgba(131,203,228,.35)',background:'rgba(11,32,42,.92)',borderRadius:10,display:'flex',alignItems:'center',justifyContent:'center',fontSize:20,letterSpacing:'2px',color:i===0?accent:C.white,boxShadow:i===0?`0 0 38px ${accent}55`:'none'}}>{n}</div>
  })}</div>
}

function Capture({folder,file}:{folder:string,file:string}){
  return <div style={{position:'absolute',left:110,right:110,top:420,bottom:112,border:'1px solid rgba(131,203,228,.28)',borderRadius:14,overflow:'hidden',background:C.panel,boxShadow:'0 24px 80px rgba(0,0,0,.38)'}}>
    <Img src={staticFile(`captures/${folder}/${file}`)} style={{width:'100%',height:'100%',objectFit:'cover',objectPosition:'top'}} />
  </div>
}

export const PresentationFilm:React.FC<FilmProps>=(props)=>{
  const frame=useCurrentFrame(); const {fps}=useVideoConfig();
  const accent=props.accent||C.teal;
  const section=frame<900?0:frame<1950?1:frame<3000?2:frame<4200?3:frame<6900?4:frame<8100?5:6;
  const local=frame-[0,900,1950,3000,4200,6900,8100][section];
  const reveal=spring({frame:local,fps,config:{damping:220}});

  const introOpacity=fade(frame,0,45);
  const paperOpacity=interpolate(frame,[0,900],[.18,.06],{extrapolateRight:'clamp'});
  const rain=frame%900;

  const captures=props.folder==='cameroon-flood'
    ? ['01-workspace.png','02-institutions.png','03-knowledge-base.png','05-cameroon-scenario.png','06-exercise-run.png','01-workspace.png']
    : ['01-workspace.png','02-uae-institutions.png','03-corpus-coverage.png','05-blackout-scenario.png','06-exercise-run.png','01-workspace.png'];

  let content:React.ReactNode;
  if(section===0){
    content=<>
      <Header eyebrow="CAMPAIGN · 01" title={props.title} sub={props.kind==='cameroon'?'A fictional flood crisis becomes a test of institutional coordination.':'A fictional cyber-crisis becomes a test of national and financial coordination.'} accent={accent}/>
      <div style={{position:'absolute',right:125,bottom:150,width:470,height:470,border:'1px solid rgba(131,203,228,.25)',borderRadius:'50%',background:'radial-gradient(circle, rgba(82,214,199,.14), transparent 65%)',opacity:reveal}}>
        <div style={{position:'absolute',left:'50%',top:'50%',width:18,height:18,borderRadius:'50%',background:accent,boxShadow:`0 0 40px ${accent}`}} />
        {Array.from({length:8}).map((_,i)=><div key={i} style={{position:'absolute',left:235+Math.cos(i*Math.PI/4)*170,top:235+Math.sin(i*Math.PI/4)*170,width:12,height:12,borderRadius:'50%',background:i%2?C.amber:C.cyan}} />)}
      </div>
    </>;
  } else if(section===1){
    content=<><Header eyebrow="CRISIS" title={props.kind==='cameroon'?'Two warnings. One coordination gap.':'One disruption. Six phases.'} sub={props.kind==='cameroon'?'Douala and the Far North reveal different forms of uncertainty, delay and exclusion.':'From settlement degradation to public communication and liquidity pressure.'} accent={accent}/>
      <div style={{position:'absolute',right:110,top:390,width:760,height:390,borderLeft:`3px solid ${accent}`,padding:'20px 35px'}}>
        {(props.kind==='cameroon'?['HEAVY RAIN · DOUALA','FALSE-ALARM ALERT','SENSOR OUTAGE · FAR NORTH','LOCAL WARNING','LANGUAGE & COVERAGE GAP']:['SETTLEMENT DARK','CARDS & ATMS FAIL','DATA LEAK CLAIM','VIRAL RUMOURS','LIQUIDITY SQUEEZE','NATIONAL COORDINATION']).map((x,i)=><div key={x} style={{height:58,fontSize:24,letterSpacing:'1.5px',color:i%2?C.white:C.muted}}><span style={{display:'inline-block',width:28,height:28,borderRadius:'50%',background:i===0?accent:C.panel,border:`1px solid ${accent}`,marginRight:20}} />{x}</div>)}
      </div>
    </>;
  } else if(section===2){
    content=<><Header eyebrow="INSTITUTIONAL COORDINATION" title={props.kind==='cameroon'?'Who acts, approves and reaches the public?':'Who contains, supervises and communicates?' } sub="The platform makes overlapping mandates and missing evidence visible—not automatic decisions." accent={accent}/><Network accent={accent} uae={props.kind==='uae'}/></>;
  } else if(section===3){
    content=<><Header eyebrow="ALERTE" title="Evidence before institutional action" sub="Country knowledge. Proposed mandates. Human validation. Traceable exercise messages." accent={accent}/>
      <div style={{position:'absolute',left:110,right:110,bottom:145,height:250,display:'grid',gridTemplateColumns:'repeat(5,1fr)',gap:18}}>
        {['COUNTRY','KNOWLEDGE','MANDATES','AGENTS','EXERCISE'].map((x,i)=><div key={x} style={{border:'1px solid rgba(131,203,228,.28)',background:C.panel,borderRadius:12,padding:'28px',display:'flex',flexDirection:'column',justifyContent:'space-between',opacity:fade(local,120+i*90,180+i*90)}}><div style={{fontSize:16,color:accent}}>0{i+1}</div><div style={{fontSize:26,fontWeight:700}}>{x}</div></div>)}
      </div>
    </>;
  } else if(section===4){
    const ci= Math.min(captures.length-1,Math.floor(local/450));
    content=<><Header eyebrow="REAL PLATFORM DEMONSTRATION" title={props.kind==='cameroon'?'The Cameroon exercise in ALERTE':'The BLACKOUT UAE exercise in ALERTE'} sub="Live application capture · scenario, evidence and review remain distinct." accent={accent}/><Capture folder={props.folder} file={captures[ci]}/></>;
  } else if(section===5){
    content=<><Header eyebrow="RESULTS, LIMITS & GAPS" title="Visibility creates readiness" sub="The strongest output is a reviewable map of missing evidence, incomplete mandates and unresolved coordination." accent={accent}/>
      <div style={{position:'absolute',left:110,right:110,bottom:145,display:'grid',gridTemplateColumns:'1fr 1fr',gap:24}}>
        {[['STRENGTH','Provenance · Human review · Traceability'],['BOUNDARY','Corpus · Retrieval · Model behavior · Jurisdiction']].map(([h,t])=><div key={h} style={{height:220,border:'1px solid rgba(131,203,228,.28)',background:C.panel,borderRadius:12,padding:'34px'}}><div style={{color:accent,fontSize:18,letterSpacing:'5px'}}>{h}</div><div style={{fontSize:28,lineHeight:1.35,marginTop:28}}>{t}</div></div>)}
      </div>
    </>;
  } else {
    content=<><Header eyebrow="TEAM RAGNAROK · AI FOR GOOD 2026" title="Better coordination begins with a traceable question." sub="ALERTE keeps humans, evidence and responsibility at the center." accent={accent}/><Disclaimer/></>;
  }

  return <AbsoluteFill style={{background:`radial-gradient(circle at 72% 38%, ${props.kind==='uae'?'#12354A':'#123746'} 0%, ${C.ink} 58%, #03090D 100%)`,fontFamily:'Noto Sans, DejaVu Sans, sans-serif',color:C.white,overflow:'hidden'}}>
    <div style={{position:'absolute',inset:0,opacity:paperOpacity,backgroundImage:'linear-gradient(rgba(131,203,228,.13) 1px, transparent 1px), linear-gradient(90deg, rgba(131,203,228,.13) 1px, transparent 1px)',backgroundSize:'80px 80px'}} />
    {Array.from({length:24}).map((_,i)=><div key={i} style={{position:'absolute',left:(i*191)%1920,top:(i*97+frame*5)%1180-100,width:1,height:25+(i%5)*7,background:'linear-gradient(transparent,#83CBE4)',opacity:.05+(i%4)*.025,transform:'rotate(12deg)'}} />)}
    <div style={{opacity:fade(local,0,35),transform:`translateY(${interpolate(reveal,[0,1],[20,0])}px)`}}>{content}</div>
    <div style={{position:'absolute',right:48,bottom:38,fontSize:16,letterSpacing:'3px',color:'rgba(244,247,246,.55)'}}>{String(Math.floor(frame/30/60)).padStart(2,'0')}:{String(Math.floor(frame/30)%60).padStart(2,'0')}</div>
  </AbsoluteFill>
};
