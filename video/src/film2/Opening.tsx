import { AbsoluteFill, interpolate, random, Sequence, useCurrentFrame } from 'remotion'
import { C, H, MONO, W } from '../shared/theme'
import { ease } from '../shared'
import { geoPath, PhotoBG, projection, type GeoData } from '../shared/geo'
import geo from '../geo/uae.json'
import { PHOTO2 } from './photos'

const G = geo as GeoData

/** Film 2 — ouverture (35 s). Carte stylisée des Émirats ; le réseau de paiements s'éteint. Attaque fictive. */

const CYAN = '#22d3ee'
const CITIES = [
  { name: 'Abu Dhabi', lon: 54.37, lat: 24.45 }, { name: 'Dubai', lon: 55.27, lat: 25.2 }, { name: 'Sharjah', lon: 55.4, lat: 25.36, right: true },
  { name: 'Ras Al Khaimah', lon: 55.95, lat: 25.78 }, { name: 'Fujairah', lon: 56.33, lat: 25.12, right: true }, { name: 'Al Ain', lon: 55.76, lat: 24.21 },
  { name: '', lon: 55.47, lat: 25.41 }, { name: '', lon: 55.55, lat: 25.56 },
]
const LINKS: [number, number][] = [[0, 1], [1, 2], [2, 3], [1, 4], [0, 5], [1, 5], [2, 6], [6, 7], [7, 3], [0, 2], [5, 4]]
const FAIL = 345 // 07:40 — frame où le règlement interbancaire s'arrête

const Statements = () => {
  const f = useCurrentFrame()
  const out = 1 - ease(f, 225, 258)
  const lines = [{ t: 'Real institutions.', at: 30 }, { t: 'Real laws.', at: 78 }, { t: 'An invented attack.', at: 126, color: C.danger }]
  return (
    <AbsoluteFill style={{ opacity: out }}>
      <PhotoBG src={PHOTO2.dubaiNight.src} credit={PHOTO2.dubaiNight.credit} side="none" dim={0.6} dur={9} />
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
  const k = interpolate(f, [240, 700], [285, 330], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
  const pr = projection(54.75, 24.55, k, W / 2 + 140, H / 2 + 20)
  const px = (lon: number, lat: number) => { const [x, y] = pr(lon, lat); return { x, y } }
  const failOf = (i: number) => FAIL + Math.floor(random(`fail${i}`) * 55)
  const chip = ease(f, FAIL + 10, FAIL + 30)
  return (
    <AbsoluteFill style={{ opacity: vis }}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
        <defs><filter id="g2"><feGaussianBlur stdDeviation="5" /></filter></defs>
        <g>
          {G.countries.map((c) => <path key={c.iso} d={geoPath(c.type, c.coords, pr)} fill={c.iso === 'ARE' ? '#17264a' : '#0f1830'} stroke={c.iso === 'ARE' ? C.brand : C.line} strokeWidth={c.iso === 'ARE' ? 2 : 1} />)}
          {LINKS.map(([a, b], i) => {
            const A = px(CITIES[a].lon, CITIES[a].lat), B = px(CITIES[b].lon, CITIES[b].lat)
            const dead = f >= failOf(i)
            const col = dead ? C.danger : CYAN
            return (
              <g key={i}>
                <line x1={A.x} y1={A.y} x2={B.x} y2={B.y} stroke={col} strokeWidth={dead ? 1.5 : 2.5} opacity={dead ? 0.35 + 0.25 * Math.sin(f / 3 + i) : 0.6} strokeDasharray={dead ? '6 8' : undefined} />
                {!dead && [0, 0.5].map((o) => {
                  const k = ((f / 70 + o + random(`k${i}`)) % 1)
                  return <circle key={o} cx={A.x + (B.x - A.x) * k} cy={A.y + (B.y - A.y) * k} r={4} fill="#fff" opacity={0.9} />
                })}
              </g>
            )
          })}
          {CITIES.map((c, i) => {
            const p = px(c.lon, c.lat), dead = f >= FAIL + 20 + i * 6
            const col = dead ? C.danger : CYAN
            return (
              <g key={i}>
                <circle cx={p.x} cy={p.y} r={c.name ? 9 : 6} fill={col} />
                <circle cx={p.x} cy={p.y} r={18} fill={col} opacity={0.35} filter="url(#g2)" />
                {c.name && <text x={c.right ? p.x + 18 : p.x - 18} y={p.y + 7} textAnchor={c.right ? 'start' : 'end'} fontSize={22} fontWeight={700} fill={C.ink}>{c.name}</text>}
              </g>
            )
          })}
          <text x={px(53.2, 25.5).x} y={px(53.2, 25.5).y} fontSize={20} fontStyle="italic" fill={C.muted}>Arabian Gulf</text>
          <text x={px(56.55, 24.3).x} y={px(56.55, 24.3).y} fontSize={17} fontFamily={MONO} letterSpacing={4} fill={C.muted}>OMAN</text>
          <text x={px(52.3, 23.2).x} y={px(52.3, 23.2).y} fontSize={17} fontFamily={MONO} letterSpacing={4} fill={C.muted}>SAUDI ARABIA</text>
        </g>
      </svg>
      <div style={{ position: 'absolute', left: 120, top: 150 }}>
        <div style={{ fontFamily: MONO, fontSize: 20, letterSpacing: 6, color: C.muted }}>UNITED ARAB EMIRATES ·</div>
        <div style={{ fontSize: 64, fontWeight: 800, letterSpacing: 2 }}>PAYMENT NETWORK</div>
        <div style={{ marginTop: 14, fontFamily: MONO, fontSize: 22, color: f >= FAIL ? C.danger : CYAN }}>{f >= FAIL ? 'D1 07:40 · SETTLEMENT STOPPED' : 'D1 07:39 · SETTLEMENT RUNNING'}</div>
      </div>
      <div style={{ position: 'absolute', right: 120, top: 160, fontFamily: MONO, fontSize: 18, color: C.muted, opacity: ease(f, 280, 310) }}>MAP DATA · NATURAL EARTH</div>
      <div style={{ position: 'absolute', right: 120, bottom: 210, padding: '14px 24px', borderRadius: 14, border: `1.5px solid ${C.danger}`, background: '#f8717118', color: C.danger, fontFamily: MONO, fontSize: 22, letterSpacing: 2, opacity: chip }}>
        ● INTERBANK SETTLEMENT · OFFLINE
      </div>
    </AbsoluteFill>
  )
}

const Title = () => {
  const f = useCurrentFrame()
  const v = ease(f, 690, 735)
  const out = 1 - ease(f, 1012, 1048)
  const flick = f < 735 && random(`fl${f}`) < 0.25 ? 0.45 : 1
  return (
    <AbsoluteFill style={{ opacity: Math.min(v, out) * flick }}>
     <Sequence from={685}><PhotoBG src={PHOTO2.dubaiBlue.src} credit={PHOTO2.dubaiBlue.credit} side="none" dim={0.75} dur={12} /></Sequence>
     <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
      <div style={{ fontFamily: MONO, fontSize: 22, letterSpacing: 8, color: CYAN, marginBottom: 26, opacity: ease(f, 700, 730) }}>FILM 2 · UAE FINANCIAL CYBER CRISIS</div>
      <div style={{ fontSize: 190, fontWeight: 800, letterSpacing: interpolate(v, [0, 1], [40, 14]), lineHeight: 1, textShadow: `0 0 40px ${C.danger}55` }}>BLACKOUT</div>
      <div style={{ marginTop: 34, fontSize: 32, color: C.muted, opacity: ease(f, 750, 780) }}>A fictional crisis exercise, simulated with <span style={{ color: C.ink, fontWeight: 800, letterSpacing: 4 }}>ALERTE</span></div>
     </AbsoluteFill>
    </AbsoluteFill>
  )
}

export const Opening2 = () => {
  const f = useCurrentFrame()
  return (
    <AbsoluteFill>
      {f < 262 && <Statements />}
      {f >= 236 && f < 702 && <MapScene />}
      {f >= 685 && <Title />}
    </AbsoluteFill>
  )
}
