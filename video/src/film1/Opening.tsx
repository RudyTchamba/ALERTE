import { AbsoluteFill, interpolate, random, Sequence, useCurrentFrame } from 'remotion'
import { C, H, MONO, W } from '../shared/theme'
import { ease } from '../shared'
import { geoPath, PhotoBG, projection, type GeoData } from '../shared/geo'
import geo from '../geo/cameroon.json'
import { PHOTO1 } from './photos'

/** Film 1 — ouverture (35 s) : photo réelle du Logone, puis carte réelle (Natural Earth) avec zoom sur l'Extrême-Nord. */

const G = geo as GeoData
const CITIES = [
  { name: 'Kousseri', lon: 15.03, lat: 12.08, key: true }, { name: 'Maroua', lon: 14.32, lat: 10.59, key: true },
  { name: "N'Djamena (Chad)", lon: 15.05, lat: 12.13, key: false, far: true }, { name: 'Yaoundé', lon: 11.52, lat: 3.87, key: false }, { name: 'Douala', lon: 9.7, lat: 4.05, key: false },
]

const Statements = () => {
  const f = useCurrentFrame()
  const out = 1 - ease(f, 225, 258)
  const lines = [{ t: 'Real institutions.', at: 30 }, { t: 'Real texts.', at: 78 }, { t: 'An invented flood.', at: 126, color: C.water }]
  return (
    <AbsoluteFill style={{ opacity: out }}>
      <PhotoBG src={PHOTO1.logone.src} credit={PHOTO1.logone.credit} side="none" dim={0.62} dur={9} />
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        {lines.map((l) => {
          const v = ease(f, l.at, l.at + 22)
          return <div key={l.t} style={{ fontSize: 92, fontWeight: 800, letterSpacing: -1.5, lineHeight: 1.15, color: l.color ?? C.ink, textShadow: '0 4px 30px #000c', opacity: v, transform: `translateY(${(1 - v) * 24}px)`, filter: `blur(${(1 - v) * 8}px)` }}>{l.t}</div>
        })}
      </AbsoluteFill>
    </AbsoluteFill>
  )
}

const MapScene = () => {
  const f = useCurrentFrame()
  const vis = Math.min(ease(f, 240, 285), 1 - ease(f, 660, 700))
  const z = ease(f, 330, 520)
  const k = Math.exp(interpolate(z, [0, 1], [Math.log(72), Math.log(270)]))
  const p = projection(interpolate(z, [0, 1], [12.6, 14.75]), interpolate(z, [0, 1], [7.4, 11.35]), k, W / 2 + 120, H / 2 + 30)
  const river = ease(f, 430, 560)
  const flood = ease(f, 540, 660)
  const [kx, ky] = p(15.03, 12.0)
  return (
    <AbsoluteFill style={{ opacity: vis }}>
      <svg width={W} height={H}>
        <defs>
          <radialGradient id="fl"><stop offset="0%" stopColor={C.water} stopOpacity={0.6} /><stop offset="100%" stopColor={C.water} stopOpacity={0} /></radialGradient>
          <filter id="gl"><feGaussianBlur stdDeviation="5" /></filter>
        </defs>
        {G.countries.map((c) => (
          <path key={c.iso} d={geoPath(c.type, c.coords, p)} fill={c.iso === 'CMR' ? '#17264a' : '#0f1830'} stroke={c.iso === 'CMR' ? C.brand : C.line} strokeWidth={c.iso === 'CMR' ? 2 : 1} />
        ))}
        {G.lakes.map((l) => <path key={l.name} d={geoPath(l.type, l.coords, p)} fill={C.water} opacity={0.35} />)}
        <circle cx={kx} cy={ky} r={(18 + flood * 60) * k / 270} fill="url(#fl)" opacity={flood} />
        {G.rivers.map((r) => {
          const main = r.name === 'Logone' || r.name === 'Chari'
          return (
            <g key={r.name}>
              {main && <path d={geoPath(r.type, r.coords, p)} fill="none" stroke={C.water} strokeWidth={9} opacity={0.4 * river} filter="url(#gl)" />}
              <path d={geoPath(r.type, r.coords, p)} fill="none" stroke={C.water} strokeWidth={main ? 3 : 1.4} opacity={main ? 0.25 + 0.75 * river : 0.45} strokeLinecap="round" />
            </g>
          )
        })}
        {CITIES.map((c) => {
          const [x, y] = p(c.lon, c.lat)
          const o = c.key ? ease(f, 500, 540) : c.far ? ease(f, 520, 560) * 0.8 : 1 - z
          return (
            <g key={c.name} opacity={o}>
              <circle cx={x} cy={y} r={6} fill={c.key ? C.accent : C.muted} />
              {c.key && <circle cx={x} cy={y} r={6 + ((f % 45) / 45) * 18} fill="none" stroke={C.accent} strokeWidth={1.5} opacity={1 - (f % 45) / 45} />}
              <text x={c.far ? x + 14 : x - 14} y={c.far ? y - 14 : y + 7} textAnchor={c.far ? 'start' : 'end'} fontSize={c.far ? 17 : 22} fontWeight={700} fill={c.far ? C.muted : C.ink}>{c.name}</text>
            </g>
          )
        })}
        {(() => { const [x, y] = p(15.45, 11.0); return <text x={x} y={y} fontSize={20} fontStyle="italic" fill={C.water} opacity={river}>Logone</text> })()}
        {(() => { const [x, y] = p(13.75, 12.75); return <text x={x} y={y} fontSize={18} fill={C.muted} opacity={z}>Lake Chad</text> })()}
        {(() => { const [x, y] = p(16.3, 9.6); return <text x={x} y={y} fontSize={18} fontFamily={MONO} letterSpacing={4} fill={C.muted} opacity={0.7}>CHAD</text> })()}
        {(() => { const [x, y] = p(9.2, 9.6); return <text x={x} y={y} fontSize={18} fontFamily={MONO} letterSpacing={4} fill={C.muted} opacity={0.7 * (1 - z)}>NIGERIA</text> })()}
        {Array.from({ length: 150 }, (_, i) => {
          const x = random(`x${i}`) * W, sp = 18 + random(`s${i}`) * 16, len = 18 + random(`l${i}`) * 26
          const y = ((random(`y${i}`) * H + f * sp) % (H + 60)) - 60
          return <line key={i} x1={x} y1={y} x2={x - len * 0.25} y2={y + len} stroke="#9cc8ff" strokeWidth={1.3} opacity={0.1 + random(`o${i}`) * 0.16} />
        })}
      </svg>
      <div style={{ position: 'absolute', left: 120, top: 150, opacity: 1 - z }}>
        <div style={{ fontFamily: MONO, fontSize: 20, letterSpacing: 6, color: C.muted }}>REPUBLIC OF</div>
        <div style={{ fontSize: 64, fontWeight: 800, letterSpacing: 2 }}>CAMEROON</div>
      </div>
      <div style={{ position: 'absolute', left: 120, top: 150, opacity: ease(f, 470, 510) }}>
        <div style={{ fontFamily: MONO, fontSize: 20, letterSpacing: 6, color: C.muted }}>CAMEROON ·</div>
        <div style={{ fontSize: 64, fontWeight: 800, letterSpacing: 2 }}>FAR NORTH REGION</div>
        <div style={{ marginTop: 14, fontFamily: MONO, fontSize: 22, color: C.water }}>12.08° N · 15.03° E</div>
      </div>
      <div style={{ position: 'absolute', right: 26, bottom: 18, fontFamily: MONO, fontSize: 13, color: C.muted }}>Map data: Natural Earth (public domain)</div>
    </AbsoluteFill>
  )
}

const Title = () => {
  const f = useCurrentFrame()
  const v = ease(f, 690, 740)
  const out = 1 - ease(f, 1012, 1048)
  const sweep = interpolate(f, [720, 820], [-30, 130], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
  return (
    <AbsoluteFill style={{ opacity: Math.min(v, out) }}>
      <Sequence from={685}><PhotoBG src={PHOTO1.chari.src} credit={PHOTO1.chari.credit} side="none" dim={0.74} dur={12} /></Sequence>
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div style={{ fontFamily: MONO, fontSize: 22, letterSpacing: 8, color: C.water, marginBottom: 26, opacity: ease(f, 700, 730) }}>FILM 1 · CAMEROON FLOOD CRISIS</div>
        <div style={{
          fontSize: 138, fontWeight: 800, letterSpacing: interpolate(v, [0, 1], [28, -2]), lineHeight: 1,
          backgroundImage: `linear-gradient(100deg, ${C.ink} ${sweep - 20}%, #ffffff ${sweep}%, ${C.ink} ${sweep + 20}%)`, WebkitBackgroundClip: 'text', color: 'transparent',
        }}>WHEN THE LOGONE RISES</div>
        <div style={{ marginTop: 34, fontSize: 32, color: '#c6d2e6', opacity: ease(f, 750, 780) }}>A fictional crisis exercise, simulated with <span style={{ color: C.ink, fontWeight: 800, letterSpacing: 4 }}>ALERTE</span></div>
      </AbsoluteFill>
    </AbsoluteFill>
  )
}

export const Opening1 = () => {
  const f = useCurrentFrame()
  return (
    <AbsoluteFill>
      {f < 262 && <Statements />}
      {f >= 236 && f < 702 && <MapScene />}
      {f >= 685 && <Title />}
    </AbsoluteFill>
  )
}
