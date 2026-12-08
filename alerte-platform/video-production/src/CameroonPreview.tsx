import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

const colors = {
  ink: '#07131A',
  panel: '#0B202A',
  teal: '#52D6C7',
  cyan: '#83CBE4',
  amber: '#F1B45B',
  white: '#F4F7F6',
  muted: '#9CB2BA',
};

const fade = (frame: number, start: number, end: number) => interpolate(frame, [start, end], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

export const CameroonPreview: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pan = interpolate(frame, [0, 900], [1080, 760], {extrapolateRight: 'clamp'});
  const introOpacity = fade(frame, 0, 30);

  const titleSpring = spring({frame: frame - 210, fps, config: {damping: 200}});
  const disclaimerOpacity = fade(frame, 660, 720) * (1 - fade(frame, 840, 900));

  return (
    <AbsoluteFill style={{background: `radial-gradient(circle at 68% 42%, #123746 0%, ${colors.ink} 58%, #03090D 100%)`, fontFamily: 'Noto Sans, DejaVu Sans, sans-serif', color: colors.white, overflow: 'hidden'}}>
      <div style={{position:'absolute', inset:0, opacity: introOpacity * 0.16, backgroundImage: 'linear-gradient(rgba(131,203,228,.12) 1px, transparent 1px), linear-gradient(90deg, rgba(131,203,228,.12) 1px, transparent 1px)', backgroundSize:'80px 80px'}} />

      {/* abstract Cameroon silhouette */}
      <svg width="1200" height="1080" viewBox="0 0 1200 1080" style={{position:'absolute', left: pan - 280, top: -20, opacity: fade(frame, 20, 150) * 0.72}}>
        <defs>
          <filter id="glow"><feGaussianBlur stdDeviation="7" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
        </defs>
        <path d="M390 120 L520 145 L575 210 L540 290 L620 335 L595 420 L650 500 L610 590 L665 680 L585 760 L510 735 L470 655 L390 620 L350 520 L290 470 L320 390 L280 310 Z" fill="#163843" stroke="#52D6C7" strokeWidth="3"/>
        {[{x:390,y:300,r:'DOUALA',c:colors.teal},{x:470,y:700,r:'FAR NORTH',c:colors.amber}].map((p,i)=>(
          <g key={p.r} filter="url(#glow)">
            <circle cx={p.x} cy={p.y} r="18" fill={p.c} opacity="0.95"/>
            <circle cx={p.x} cy={p.y} r="38" fill="none" stroke={p.c} strokeWidth="2" opacity={0.25 + ((frame+i*20)%60)/120}/>
            <text x={p.x+52} y={p.y+8} fill={colors.white} fontSize="22" letterSpacing="3">{p.r}</text>
          </g>
        ))}
        <path d="M390 300 C430 400 510 520 470 700" fill="none" stroke="#83CBE4" strokeWidth="3" strokeDasharray="12 12" opacity="0.75"/>
      </svg>

      {/* rain field */}
      {Array.from({length:38}).map((_,i)=>{
        const x=(i*137)%1920;
        const y=((i*83+frame*7)%1240)-100;
        return <div key={i} style={{position:'absolute', left:x, top:y, width:1, height:34+(i%5)*9, background:'linear-gradient(to bottom, transparent, #83CBE4)', opacity:0.08+(i%4)*0.03, transform:'rotate(14deg)'}} />;
      })}

      <div style={{position:'absolute', left:112, top:86, display:'flex', alignItems:'center', gap:18, opacity:fade(frame,30,70)}}>
        <div style={{width:8,height:8,borderRadius:'50%',background:colors.amber,boxShadow:`0 0 24px ${colors.amber}`}} />
        <div style={{fontSize:18,letterSpacing:'5px',color:colors.muted,textTransform:'uppercase'}}>AI for Good Sandbox Hackathon 2026</div>
      </div>

      <div style={{position:'absolute', left:112, top:210, width:850, opacity:fade(frame,120,180)}}>
        <div style={{fontSize:22,letterSpacing:'8px',color:colors.teal,textTransform:'uppercase',marginBottom:26}}>CAMEROON FLOOD CRISIS</div>
        <div style={{fontSize:84,lineHeight:1.02,fontWeight:700,letterSpacing:'-3px'}}>When a forecast<br/>becomes a decision.</div>
        <div style={{marginTop:38,width:660,height:3,background:`linear-gradient(90deg, ${colors.teal}, transparent)`,transform:`scaleX(${fade(frame,180,240)})`,transformOrigin:'left'}} />
        <div style={{marginTop:24,fontSize:28,color:colors.muted}}>Coordination. Evidence. Human review.</div>
      </div>

      <div style={{position:'absolute', right:92, bottom:78, width:430, padding:'26px 30px', border:'1px solid rgba(131,203,228,.26)', background:'rgba(7,19,26,.84)', opacity:titleSpring, transform:`translateY(${interpolate(titleSpring,[0,1],[40,0])}px)`}}>
        <div style={{fontSize:16,letterSpacing:'4px',color:colors.amber}}>TEAM RAGNAROK</div>
        <div style={{fontSize:48,fontWeight:700,marginTop:8}}>ALERTE</div>
      </div>

      <div style={{position:'absolute', left:112, bottom:58, padding:'16px 22px', borderLeft:`4px solid ${colors.amber}`, background:'rgba(4,12,16,.82)', opacity:disclaimerOpacity, maxWidth:1280}}>
        <div style={{fontSize:20,letterSpacing:'2px',fontWeight:700}}>FICTIONAL EXERCISE · HYDROSENSE IS INVENTED</div>
        <div style={{fontSize:16,color:colors.muted,marginTop:6}}>Not a real alert · No automatic institutional decision</div>
      </div>

      <div style={{position:'absolute', right:48,bottom:42,fontSize:16,letterSpacing:'3px',color:'rgba(244,247,246,.55)',opacity:fade(frame,260,300)}}>
        00:{String(Math.floor(frame/30)).padStart(2,'0')} / 00:30
      </div>
    </AbsoluteFill>
  );
};
