/**
 * Illustrations vectorielles d'ALERTE : même trait, mêmes couleurs (variables du thème), donc cohérentes en clair comme en sombre.
 * Toutes décoratives (aria-hidden) : l'information est toujours aussi donnée en texte.
 */
import type { SVGProps } from 'react'

const B = 'var(--brand)'
const BS = 'var(--brand-soft)'
const A = 'var(--accent)'
const AS = 'var(--accent-soft)'
const OK = 'var(--ok)'
const S = 'var(--surface)'
const S2 = 'var(--surface-2)'
const L = 'var(--border)'
const M = 'var(--text-muted)'

type P = SVGProps<SVGSVGElement>

/** Accueil : une salle de crise vue d'en haut — carte, institutions reliées, alerte qui se propage, décisions vérifiées. */
export function HeroIllustration(p: P) {
  const nodes: [number, number, string][] = [[150, 120, 'MIN'], [250, 82, 'BC'], [340, 140, 'CYB'], [205, 205, 'COM'], [318, 232, 'TEL']]
  return (
    <svg viewBox="0 0 480 360" fill="none" aria-hidden {...p}>
      <defs>
        <linearGradient id="hero-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={BS} /><stop offset="1" stopColor={S2} /></linearGradient>
        <radialGradient id="hero-pulse"><stop offset="0" stopColor={A} stopOpacity=".35" /><stop offset="1" stopColor={A} stopOpacity="0" /></radialGradient>
      </defs>
      <rect x="24" y="24" width="432" height="312" rx="28" fill="url(#hero-bg)" />
      {/* écran principal */}
      <rect x="56" y="48" width="360" height="236" rx="18" fill={S} stroke={L} />
      <circle cx="78" cy="66" r="4" fill={A} /><circle cx="92" cy="66" r="4" fill={L} /><circle cx="106" cy="66" r="4" fill={L} />
      <path d="M96 150c10-38 52-62 96-58 26 2 36-16 66-16 40 0 64 26 98 34 30 7 40 40 28 66-14 30-4 52-40 62-40 11-62-6-98 2-36 8-74 10-104-14-26-21-54-38-46-76z" fill={S2} stroke={L} />
      <circle cx="270" cy="160" r="70" fill="url(#hero-pulse)" />
      {[26, 46].map((r) => <circle key={r} cx="270" cy="160" r={r} stroke={A} strokeOpacity=".55" strokeDasharray="4 5" className="spin-slow" style={{ transformOrigin: '270px 160px' }} />)}
      <circle cx="270" cy="160" r="7" fill={A} />
      <g stroke={B} strokeWidth="1.6" strokeOpacity=".7">
        <path d="M150 120L250 82L340 140M250 82L205 205M205 205L318 232" />
      </g>
      <path d="M340 140L326 186" stroke={A} strokeWidth="1.6" strokeDasharray="3 4" />
      {nodes.map(([x, y, l]) => (
        <g key={l}>
          <circle cx={x} cy={y} r="13" fill={S} stroke={B} strokeWidth="2" />
          <text x={x} y={y + 3.5} textAnchor="middle" fontSize="8" fontWeight="700" fill={B} fontFamily="var(--font-sans)">{l}</text>
        </g>
      ))}
      {/* carte flottante : décision vérifiée */}
      <g className="float" style={{ animationDelay: '0s' }}>
        <rect x="300" y="250" width="150" height="62" rx="12" fill={S} stroke={L} />
        <circle cx="322" cy="272" r="9" fill={OK} /><path d="M317.5 272l3 3 5.5-6" stroke={S} strokeWidth="2" strokeLinecap="round" />
        <rect x="338" y="266" width="86" height="7" rx="3.5" fill={M} opacity=".55" />
        <rect x="338" y="280" width="60" height="6" rx="3" fill={L} />
        <rect x="314" y="294" width="54" height="10" rx="5" fill={BS} /><rect x="374" y="294" width="40" height="10" rx="5" fill={S2} />
      </g>
      {/* carte flottante : alerte */}
      <g className="float" style={{ animationDelay: '1.2s' }}>
        <rect x="18" y="214" width="140" height="56" rx="12" fill={S} stroke={L} />
        <rect x="32" y="228" width="26" height="26" rx="8" fill={AS} />
        <path d="M45 234l7 13h-14z" fill={A} />
        <rect x="66" y="232" width="74" height="7" rx="3.5" fill={M} opacity=".55" />
        <rect x="66" y="245" width="50" height="6" rx="3" fill={L} />
      </g>
      {/* mini graphique */}
      <g>
        <rect x="360" y="70" width="44" height="54" rx="8" fill={S2} />
        {[[368, 22], [378, 34], [388, 16], [398, 28]].map(([x, h]) => <rect key={x} x={x - 3} y={116 - h} width="6" height={h} rx="2" fill={x === 388 ? A : B} opacity={x === 388 ? 1 : 0.6} />)}
      </g>
    </svg>
  )
}

/** Étape 1 — préparer : textes officiels, institutions, mandats. */
export function PrepareIllustration(p: P) {
  return (
    <svg viewBox="0 0 160 110" fill="none" aria-hidden {...p}>
      <rect x="10" y="8" width="140" height="94" rx="18" fill={BS} />
      <rect x="34" y="26" width="52" height="64" rx="6" fill={S} stroke={L} transform="rotate(-6 60 58)" />
      <rect x="46" y="22" width="52" height="64" rx="6" fill={S} stroke={L} />
      {[34, 42, 50, 58].map((y, i) => <rect key={y} x="54" y={y} width={i === 3 ? 22 : 36} height="4" rx="2" fill={i === 0 ? B : L} />)}
      <circle cx="88" cy="74" r="9" fill={A} /><path d="M84 74l3 3 5-6" stroke={S} strokeWidth="2" strokeLinecap="round" />
      <path d="M104 52h32l-16-12z" fill={B} />
      <rect x="106" y="54" width="28" height="22" fill={S} stroke={B} strokeWidth="1.5" />
      {[111, 118, 125].map((x) => <rect key={x} x={x} y="58" width="3.5" height="14" fill={B} opacity=".6" />)}
      <rect x="102" y="76" width="36" height="4" rx="1" fill={B} />
    </svg>
  )
}

/** Étape 2 — jouer : les institutions échangent, l'alerte se propage. */
export function PlayIllustration(p: P) {
  return (
    <svg viewBox="0 0 160 110" fill="none" aria-hidden {...p}>
      <rect x="10" y="8" width="140" height="94" rx="18" fill={AS} />
      <g stroke={B} strokeWidth="1.5" strokeOpacity=".6"><path d="M46 70L80 40L114 66M46 70L114 66" /></g>
      {[[46, 70], [80, 40], [114, 66]].map(([x, y], i) => (
        <g key={i}><circle cx={x} cy={y} r="11" fill={S} stroke={i === 1 ? A : B} strokeWidth="2" /><circle cx={x} cy={y} r="4" fill={i === 1 ? A : B} /></g>
      ))}
      <circle cx="80" cy="40" r="20" stroke={A} strokeOpacity=".5" strokeDasharray="3 4" />
      <rect x="92" y="20" width="44" height="18" rx="9" fill={S} stroke={L} /><rect x="99" y="27" width="30" height="4" rx="2" fill={M} opacity=".5" />
      <rect x="22" y="30" width="38" height="16" rx="8" fill={S} stroke={L} /><rect x="28" y="36" width="26" height="4" rx="2" fill={B} opacity=".6" />
    </svg>
  )
}

/** Étape 3 — analyser : les lacunes ressortent, preuves à l'appui. */
export function AnalyseIllustration(p: P) {
  return (
    <svg viewBox="0 0 160 110" fill="none" aria-hidden {...p}>
      <rect x="10" y="8" width="140" height="94" rx="18" fill={'var(--ok-soft)'} />
      <rect x="28" y="24" width="72" height="62" rx="8" fill={S} stroke={L} />
      {[[38, 30], [50, 44], [62, 22], [74, 36], [86, 14]].map(([x, h], i) => <rect key={x} x={x - 4} y={78 - h} width="8" height={h} rx="2" fill={i === 2 ? A : B} opacity={i === 2 ? 1 : 0.55} />)}
      <circle cx="108" cy="58" r="20" fill={S} fillOpacity=".7" stroke={B} strokeWidth="3" />
      <path d="M122 72l14 14" stroke={B} strokeWidth="5" strokeLinecap="round" />
      <path d="M108 48v12M108 65v1" stroke={A} strokeWidth="3" strokeLinecap="round" />
    </svg>
  )
}

export type Hazard = 'flood' | 'cyber' | 'health' | 'generic'

/** Devine le type de crise d'après le titre (à défaut : générique). */
export function hazardOf(text: string): Hazard {
  const s = text.toLowerCase()
  if (/crue|inond|flood|water|pluie|rain|fleuve|river|eaux/.test(s)) return 'flood'
  if (/cyber|blackout|ransom|rançon|financ|bank|banque|hack|données|data/.test(s)) return 'cyber'
  if (/chol[ée]ra|épidém|epidem|virus|santé|health|pandém|pandem/.test(s)) return 'health'
  return 'generic'
}

const COVER_BG: Record<Hazard, [string, string]> = {
  flood: ['#1f5fd1', '#5aa7f0'],
  cyber: ['#1b1f4b', '#4a3fb8'],
  health: ['#0d7a62', '#3fbf9b'],
  generic: ['#7a2f12', '#f0612e'],
}

/** Couverture d'un exercice : bandeau illustré selon le type de crise. */
export function HazardCover({ hazard, className, wide = false }: { hazard: Hazard; className?: string; wide?: boolean }) {
  const [c1, c2] = COVER_BG[hazard]
  const id = `cov-${hazard}`
  // Bandeau large : le dégradé couvre tout, le motif reste à droite à taille naturelle (pas d'agrandissement rogné).
  if (wide) {
    return (
      <div className={className} style={{ background: `linear-gradient(110deg, ${c1}, ${c2})` }} aria-hidden>
        <HazardCover hazard={hazard} className="absolute top-0 right-0 h-full w-auto opacity-90 [mask-image:linear-gradient(90deg,transparent,black_35%)]" />
      </div>
    )
  }
  return (
    <svg viewBox="0 0 320 120" preserveAspectRatio="xMidYMid slice" className={className} aria-hidden>
      <defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={c1} /><stop offset="1" stopColor={c2} /></linearGradient></defs>
      <rect width="320" height="120" fill={`url(#${id})`} />
      <g fill="none" stroke="#fff" strokeOpacity=".14">
        {[30, 60, 90].map((r) => <circle key={r} cx="260" cy="40" r={r} />)}
      </g>
      {hazard === 'flood' && (
        <g>
          <path d="M210 38c0-12 10-20 22-20 9 0 16 5 19 12 2-1 4-1 6-1 9 0 15 6 15 14H210z" fill="#fff" fillOpacity=".9" />
          {[220, 236, 252, 268].map((x) => <path key={x} d={`M${x} 52l-4 10`} stroke="#fff" strokeWidth="2.5" strokeLinecap="round" strokeOpacity=".8" />)}
          {[78, 92, 106].map((y, i) => <path key={y} d={`M0 ${y}c27-10 53-10 80 0s53 10 80 0 53-10 80 0 53 10 80 0`} stroke="#fff" strokeOpacity={0.75 - i * 0.2} strokeWidth="3" fill="none" />)}
        </g>
      )}
      {hazard === 'cyber' && (
        <g>
          <path d="M248 22l26 10v20c0 18-12 30-26 36-14-6-26-18-26-36V32z" fill="#fff" fillOpacity=".92" />
          <rect x="239" y="48" width="18" height="15" rx="3" fill={c1} /><path d="M242 48v-5a6 6 0 0 1 12 0v5" stroke={c1} strokeWidth="3" fill="none" />
          <g stroke="#fff" strokeOpacity=".45" strokeWidth="2" fill="none">
            <path d="M20 96h60l12-14h50M30 76h40l10 10M150 104h30l10-12h20" />
          </g>
          {[[92, 82], [80, 86], [210, 92], [142, 82]].map(([x, y]) => <circle key={`${x}${y}`} cx={x} cy={y} r="3.5" fill="#fff" fillOpacity=".8" />)}
        </g>
      )}
      {hazard === 'health' && (
        <g>
          <circle cx="250" cy="50" r="22" fill="#fff" fillOpacity=".92" />
          {Array.from({ length: 8 }).map((_, i) => {
            const a = (i * Math.PI) / 4
            return <g key={i}><path d={`M${250 + 22 * Math.cos(a)} ${50 + 22 * Math.sin(a)}L${250 + 32 * Math.cos(a)} ${50 + 32 * Math.sin(a)}`} stroke="#fff" strokeWidth="3" /><circle cx={250 + 34 * Math.cos(a)} cy={50 + 34 * Math.sin(a)} r="4" fill="#fff" /></g>
          })}
          {[[242, 44], [258, 54], [248, 60]].map(([x, y]) => <circle key={`${x}${y}`} cx={x} cy={y} r="4" fill={c1} fillOpacity=".7" />)}
          <path d="M20 96h40l8-16 10 30 8-14h50" stroke="#fff" strokeOpacity=".6" strokeWidth="2.5" fill="none" strokeLinejoin="round" />
        </g>
      )}
      {hazard === 'generic' && (
        <g>
          <circle cx="250" cy="50" r="6" fill="#fff" />
          <path d="M250 50L292 26" stroke="#fff" strokeWidth="2.5" strokeOpacity=".8" />
          <path d="M226 74a34 34 0 0 1 0-48M274 26a34 34 0 0 1 0 48" stroke="#fff" strokeWidth="3" fill="none" strokeOpacity=".8" />
          <path d="M60 90l12-20 12 20z" fill="#fff" fillOpacity=".85" />
        </g>
      )}
    </svg>
  )
}

/** Illustration d'état vide : une boîte ouverte, sans drame. */
export function EmptyIllustration(p: P) {
  return (
    <svg viewBox="0 0 120 90" fill="none" aria-hidden {...p}>
      <ellipse cx="60" cy="78" rx="40" ry="6" fill={S2} />
      <path d="M28 40l32-12 32 12v30l-32 10-32-10z" fill={S} stroke={L} strokeWidth="1.5" />
      <path d="M28 40l32 10 32-10M60 50v30" stroke={L} strokeWidth="1.5" />
      <path d="M28 40l-10 12 32 10 10-12M92 40l10 12-32 10-10-12" fill={BS} stroke={B} strokeOpacity=".4" strokeWidth="1.5" />
      <circle cx="60" cy="18" r="5" fill={A} opacity=".8" /><circle cx="76" cy="12" r="3" fill={B} opacity=".5" />
    </svg>
  )
}
